# Proxy Web de Acessos — Documentação Técnica

## O que é

Permite acessar a interface **web** de um equipamento (roteador, OLT, AP, etc.) cadastrado como
`Acesso` diretamente pelo browser, através do CRM — sem VPN/túnel manual do lado do operador,
mesmo quando o equipamento só é alcançável por um IP privado do cliente.

URL: `/clientes/acessos/<acesso_id>/web/<porta>/<scheme>/<path...>`

---

## Arquitetura

```
Browser
   ↕ HTTPS (crm.tomich.com.br)
Django (proxy_web_acesso, clientes/views.py)
   ↕ ProxyEngine (clientes/proxy_engine.py)
   ├── IP público → requests direto ao equipamento
   └── IP privado → túnel SSH (ProxyServer do cliente) OU rota direta se
                     um túnel OpenVPN do cliente já cobre o IP
                     (vpn_cobre_ip, views.py)
Equipamento (interface web nativa)
```

O HTML/CSS de resposta passa por `ProxyEngine.rewrite_content`, que:
- Reescreve URLs absolutas do próprio host do equipamento para o `proxy_base` (`/clientes/acessos/<id>/web/<porta>/<scheme>`)
- Isola cookies por acesso (`a<id>_NOME`) — impede que a sessão de um equipamento vaze pra outro
  (cookie gravado pelo servidor do equipamento passa por `_repassar_cookie_do_device`, em `views.py`;
  cookie gravado pelo JS dele passa pelo interceptador de `document.cookie` do script injetado)
- Injeta um `<script>` que intercepta `fetch`/`XMLHttpRequest`/`location.*`/`history.pushState`/
  `WebSocket`/`window.open`/envio de formulário, reescrevendo qualquer URL que aponte pro mesmo
  origin do CRM mas fora do `proxy_base` — necessário porque a maioria das interfaces web de
  equipamento (SPAs, principalmente) assume que está rodando na raiz do próprio domínio.

Roteado pelo nginx para o **Daphne** (não o Gunicorn) — ver comentário em
`/etc/nginx/sites-enabled/crm`, location `^/clientes/acessos/[0-9]+/web(/|$)`: o pool de conexões
SSH/TLS reaproveitadas vive em memória por processo, e um único processo Daphne mantém um pool
sempre quente (com múltiplos workers Gunicorn cada um teria que aquecer o próprio).

---

## Acesso Direto via VPN (sem ProxyServer SSH)

Clientes que só têm um túnel OpenVPN próprio (sem `ProxyServer` SSH cadastrado) também
funcionam: `vpn_cobre_ip(cliente, host)` (`clientes/views.py`) confere se o IP do equipamento cai
dentro de alguma rede roteada por uma VPN ativa do cliente — nesse caso a rota já existe no kernel
via a interface da VPN, e a conexão é feita direto, sem túnel SSH.

Desde 13/08/2026 não basta a rede estar **declarada** em `redes_privadas`: `vpn_cobre_ip` também
confere, via `ip route get` (`openvpn_tunnel_manager.rota_dev_para`), se o `dev` real da rota é a
interface daquele túnel (`tun-crm-N`). A tabela de rotas do kernel é única e roteia por destino, então
quando dois clientes declaram a mesma faixa ampla só uma rota vale — sem essa conferência o proxy
"tinha certeza" de alcançar o equipamento e entrava na rede do **outro** cliente. Não batendo, a
função retorna `False` e o chamador cai no `ProxyServer` SSH, que é o caminho correto. Se o
`ip route get` falhar, mantém-se o comportamento antigo (confia na declaração).

Desde 21/09/2026 o `WebSocketProxyConsumer` (`clientes/consumers.py`, rota `ws/proxy/...`) usa o
mesmo fallback: sem `ProxyServer` ativo ele consulta `vpn_cobre_ip` antes de recusar, em vez de
abortar direto. Ver "Console do Proxmox não abre em cliente só com VPN" abaixo.

**Atenção:** esse fallback existe em `proxy_web_acesso` (HTTP) e no `WebSocketProxyConsumer` mas
**não** em todos os consumers WebSocket que também usam IP privado (Terminal SSH, Telnet, WinBox)
— ver `docs/winbox_vnc.md` para o que já foi corrigido e o que ainda falta.

---

## Falha do proxy e conexão direta (`X-CRM-Proxy-Falha`) — Adicionado em 11/09/2026

As páginas de erro geradas pelo **próprio proxy** saem por `_falha_proxy_web` com o header
`X-CRM-Proxy-Falha: 1`: 400 (IP privado sem ProxyServer ativo e sem OpenVPN cobrindo o IP), 502
(sem resposta do equipamento) e 500 (erro interno). Resposta do equipamento, com qualquer status,
nunca leva o header.

O card usa esse header em HTTP/HTTPS com IP privado (`abrirWebProxyComFallback`): testa o proxy e,
se vier o header, der erro de rede ou passarem 15 s sem resposta, abre a conexão direta no
navegador. Detalhes em [acessos_protocolos_extras.md](acessos_protocolos_extras.md).

## Problemas Conhecidos e Soluções

### Login funciona mas a página fica voltando pra tela de login (loop) — Corrigido em 04/08/2026

**Sintoma:** em equipamentos com interface SPA própria (reproduzido com um AP Mimosa/Airspan C5c),
o login era aceito pelo equipamento (resposta `200`, `role` de usuário válido), a página carregava
o dashboard normalmente por alguns segundos, e então **recarregava por completo** de volta pra
tela de login — em loop, repetindo a cada poucos segundos.

**Diagnóstico:** o firmware do equipamento devolve um campo `"https":false` (ou `true`) na resposta
JSON de login/status, e o próprio JS dele compara isso com `location.protocol` pra decidir se deve
navegar pra `http://` ou `https://` — pensado pra equipamentos com interface própria em rede local,
onde esse campo reflete a config real do servidor web dele. Dentro do proxy isso não faz sentido:
o browser sempre fala HTTPS com o CRM, independente de estarmos falando HTTP ou HTTPS com o
equipamento por trás (o scheme real já está embutido no path, ex: `.../web/80/http/`). Como o
equipamento reportava `https:false` mas `location.protocol` (real, do CRM) é sempre `"https:"`, a
condição batia toda vez e o JS forçava `location.href = "http://..."` — nginx redireciona `http://`
de volta pra `https://` no mesmo path (`/etc/nginx/sites-enabled/crm`), mas a viagem de ida e volta
já é um reload completo da página, que apaga todo o estado da SPA (login) guardado só em memória.

**Fix (duas camadas, `clientes/proxy_engine.py`):**

1. **Guard `_isSchemeSwapNoop`** no script injetado — intercepta `location.href =`,
   `location.assign()` e `location.replace()`; se o valor novo é o `location.href` atual com o
   scheme trocado (`http` ↔ `https`), a navegação é cancelada (no-op) em vez de executada. Cobre o
   caso em que o equipamento tenta essa troca via essas três APIs.
2. **Reescrita do campo na origem** (`clientes/views.py::proxy_web_acesso`) — mais robusta que
   depender de interceptar toda navegação client-side possível (formulário, `<a>`, `window.top`,
   etc.): sempre que a resposta é `application/json` e o proxy está falando **HTTP** com o
   equipamento, `"https":false` no corpo da resposta é reescrito pra `"https":true"` antes de
   devolver ao browser — a condição que dispara a troca de protocolo nunca mais fica verdadeira,
   não importa por qual API o JS do equipamento tente fazer a navegação.

```python
# proxy_web_acesso, clientes/views.py
if scheme == 'http' and 'json' in content_type:
    content = re.sub(rb'"https"\s*:\s*false', b'"https":true', content)
```

**Como foi confirmado:** o loop foi capturado ao vivo nos logs do Daphne — o padrão característico
é o script do Google Analytics (`//www.google-analytics.com/analytics.js`, carregado uma vez por
execução real do JS de bootstrap do app) sendo buscado de novo a cada ciclo, prova de que era um
reload de página de verdade e não só uma re-renderização interna da SPA. Depois do fix, o ciclo
parou de se repetir.

---

### Grafana abre no "Page not found" dele mesmo — Corrigido em 24/08/2026

**Sintoma:** `/clientes/acessos/<id>/web/3000/http/login` carrega o Grafana, mas a tela é a
página **"Page not found — We're looking but can't seem to find this page"** do próprio
Grafana. No log do nginx **tudo responde 200** (HTML, CSS, chunks JS, fontes), o que faz
parecer erro do CRM; a pista é o `grot-not-found.svg` sendo baixado — é a ilustração do 404
do Grafana, ou seja, quem decidiu que a rota não existe foi o front dele.

**Diagnóstico:** o Grafana é uma SPA que descobre em que sub-caminho está servida pelo
`appSubUrl` do bootdata embutido no HTML (`window.grafanaBootData.settings`). Instalado na
raiz — o padrão, e o caso aqui — ele manda `"appSubUrl":""`. O router então tenta casar o
caminho **inteiro** do proxy (`/clientes/acessos/1301/web/3000/http/login`) com as rotas dele,
não acha nenhuma e renderiza o 404 interno. O backend do Grafana nunca viu problema nenhum:
ele recebeu `/login` e respondeu 200.

**Fix (`ProxyEngine._rewrite_grafana_bootdata`):** quando o HTML tem `grafanaBootData`, o
`appSubUrl` é reescrito para o `proxy_base`. Um único campo resolve as três pontas:

| Uso do `appSubUrl` no front do Grafana | Efeito da reescrita |
|---|---|
| `basename` do router | rota vira `/login`, `/d/<uid>`, etc. — casa de novo |
| prefixo das chamadas de API | `proxy_base + /api/...`, que o proxy entrega como `/api/...` |
| `__webpack_public_path__` | chunks lazy vêm de `proxy_base + /public/build/` |

O `proxy_base` nunca termina em `/` (é `.../web/<porta>/<scheme>`), que é exatamente o formato
que o Grafana espera. Páginas sem `grafanaBootData` não são tocadas.

**Confirmado ao vivo** com um harness local que replica a view sem autenticação + chromium
headless: antes, "Page not found - Grafana"; depois, a tela de login, e o login com as
credenciais do acesso abre o dashboard (`Home - Dashboards - Grafana`) sem nenhuma requisição
falhando. Zabbix no mesmo host (porta 80, path `/zabbix`) foi testado junto, antes e depois,
pra garantir que a mudança não mexeu em quem já funcionava.

---

### SPA React "simula abrir mas não abre" (TOMICH OBSERVER) — Corrigido em 15/09/2026

**Sintoma:** acesso 1116 (JMA, `172.27.38.117:80`, TOMICH OBSERVER) abre a aba e fica em branco.
No log do nginx **tudo responde 200**: HTML, `assets/index-*.js`, CSS, logo e até a API
(`/api/visibility`, `/api/updates`, `/api/license/status`). Nenhuma chamada de login depois disso.

**Diagnóstico:** o Observer é uma SPA React com `<BrowserRouter>` **sem `basename`**, com rotas
`/login`, `/portal/:slug/*`, ... e o coringa `path:"*"` → `<Navigate to="/" replace>`. O router lê
`window.location.pathname` (`/clientes/acessos/1116/web/80/http/`), não casa nada e cai no coringa.
O `Navigate` pede `/`, o `replaceState` injetado recoloca o prefixo do proxy e o router cai no
coringa de novo — nada renderiza.

O override de `Location.prototype.pathname` do script injetado **não resolve isso**: no Chrome,
`pathname` é propriedade própria (unforgeable) do objeto `location`, não do protótipo, então
redefinir no protótipo não muda o que a SPA lê.

**Fix (`ProxyEngine._rewrite_js` + helper `window.__crmRouterBase`):** mesma ideia do `appSubUrl`
do Grafana, só que no JS. Respostas `*javascript*` passam pela reescrita, que troca o default `"/"`
do `basename` do componente `Router` do react-router 6 (build de produção:
`function EG(e){let{basename:t="/",children:...`) por
`window.__crmRouterBase ? window.__crmRouterBase(e.location) : "/"`.

| Caso | `__crmRouterBase` devolve |
|---|---|
| `BrowserRouter` dentro do proxy (pathname começa com o `proxy_base`) | `proxy_base` — rota vira `/`, `/login`; `navigate()`/`<Link>` já saem com o prefixo |
| `HashRouter` (localização vem do hash, `/login`) | `"/"` — igual a antes |
| `basename` explícito na SPA | não chamado — o prop tem precedência sobre o default |
| JS aberto fora do proxy (helper não existe) | `"/"` |

O JS só é tocado se tiver `basename:` (bundle de SPA tem MB). Quando a reescrita muda o bundle,
a view tira `ETag`/`Last-Modified`/`Expires` e manda `Cache-Control: no-cache`: o Observer serve
os assets com `max-age=2592000` (30 dias) e uma cópia antiga no navegador ignoraria a correção.
Isso não alcança quem abriu o acesso **antes** do fix. Ele ainda tem o bundle original em cache, e
o F5 comum nem pede o JS: no log, logo depois do deploy, o HTML novo veio e o `index-*.js` nem
apareceu.

**Versão na URL dos scripts (`ProxyEngine._versionar_assets`):** no HTML reescrito, `<script src>`
e `<link rel="modulepreload">` do próprio device ganham `?crmv=<VERSAO_ASSETS>`. Essa URL nunca
esteve em cache, então o navegador busca o bundle já reescrito. Query só no `<script type="module">`
quebraria app Vite com code-split: um chunk que importa `./index-X.js` pediria a URL sem query, o
módulo seria carregado duas vezes e haveria dois Reacts. Por isso vai junto um **import map**
(`"<url original>": "<url versionada>"`), inserido antes do primeiro módulo. Toda importação que
resolver para a URL original cai na versionada, e fica uma instância só. Página com import map
próprio não é tocada. Script externo (`https://`, `//`) e CSS também não.

Quando uma mudança futura em `rewrite_content` precisar chegar a quem tem cache antigo, suba
`ProxyEngine.VERSAO_ASSETS`.

Antes disso foi tentado `Clear-Site-Data: "cache"` na primeira navegação. No harness abaixo, o header
saía, mas o bundle antigo continuava vindo do cache. Como não deu pra comprovar a limpeza, foi
descartado.

**Confirmado ao vivo** com Chrome headless controlado pelo DevTools Protocol (`--remote-debugging-pipe`
e `Fetch.requestPaused` respondendo cada requisição pela view real). O Chrome deste servidor não abre
socket, então a rede dele não é usada. Antes, `#root` vazio. Depois, o app vai sozinho para
`.../http/login` e mostra a tela de login do Observer, sem exceção no console. O login com as
credenciais do acesso abre o painel (Home, Hosts, Alertas, tráfego BGP), com toda a API pelo proxy.

O cache foi testado na mesma sessão do Chrome, em 4 cargas:

1. HTML e JS "antigos" (sem versão e com `max-age` de 30 dias): tela em branco.
2. Igual à carga 1: o JS **nem é pedido** (sai do cache) e a tela continua em branco. É o estado
   do navegador do usuário depois do primeiro deploy.
3. Código novo: o navegador pede `index-*.js?crmv=1` e a tela de login aparece.
4. Código novo de novo: continua abrindo.

Testes em `clientes/tests_proxy_web.py` (`RewriteReactRouterBasenameTest`).

**Não confundir** com o acesso 1455 (DS TECH, mesmo Observer): lá o HTML abre, mas o CSS/JS
voltam **502**. É MTU 4096 na interface do servidor do proxy SSH num caminho de 1500 (pacote
grande some). O CRM contorna isso, ver "Buraco negro de PMTU no servidor do proxy SSH".

---

### Menu "WhatsApp" do TOMICH OBSERVER sai do proxy — Corrigido em 10/10/2026

**Sintoma:** abrindo o Observer pelo proxy (acesso 1238), as telas nativas
navegam normalmente, mas o item **WhatsApp** do menu lateral leva para
`https://crm.../whatsapp/` (raiz do CRM, fora do proxy) e não abre.

**Causa:** o item não é do React — é injetado pelo `/whatsapp/nav-inject.js`
do device (o `/jogos/nav-inject.js` faz o mesmo), que clona um link do menu e
troca o destino com `link.setAttribute('href', '/whatsapp/')`. O proxy só
intercepta o *setter* `HTMLAnchorElement.href`, não `setAttribute`, e o nó
clonado não tem o handler do React Router: o clique vira navegação nativa
para um path absoluto do mesmo origin.

**Solução:** o script injetado escuta `mousedown`/`click`/`auxclick`/
`contextmenu`/`keydown` em captura no `document` e, antes da navegação,
passa o `href` do `<a>` clicado por `_rw()` (prefixa o `proxy_base` em path
absoluto fora dele). Ignora `#…`, `//host`, `javascript:`, `mailto:` etc.
Cobre também "abrir em nova aba" (botão do meio / menu de contexto).

### Buraco negro de PMTU no servidor do proxy SSH — Contornado em 15/09/2026

**Sintoma:** acesso 1455 (DS TECH, `10.0.100.200:80`, proxy "tunnel dstech" = ProxyIsp
`186.235.160.41:22002`). O HTML (~1 KB) volta 200, mas `assets/*.js`, `*.css` e `logo-circular.png`
voltam **502** depois de 25s. No log aparece `[TUNNEL] Erro na requisição HTTP: timed out`.

**Diagnóstico:** o problema está fora do CRM. De dentro do próprio proxy, um socket direto no
equipamento recebe **0 byte** do CSS. A `ens18` do ProxyIsp está com **MTU 4096** (vindo do
Proxmox, não do `/etc/network/interfaces`), e o caminho pelo gateway `186.235.160.100` é 1500.
O SYN anuncia MSS 4056, o equipamento manda segmentos grandes e eles se perdem. Resposta de 1
pacote passa, o resto trava. `ping -M do -s 1472` passa e `-s 1473` não.

Esse ping de 1473 faz o roteador devolver ICMP "fragmentation needed". O kernel do proxy guarda
`mtu 1500` na rota (`ip route get` mostra `cache expires ...sec mtu 1500`) por uns 10 minutos, e
nesse período conexão nova sai com MSS 1460 e tudo funciona.

**Correção certa (infra do cliente):** `mtu=1500` na placa de rede da VM no Proxmox, ou `mtu 1500`
em `iface ens18`. O usuário `isp` que o CRM usa não tem sudo.

**Contorno no CRM (`ProxyEngine._pmtu_*`, `clientes/proxy_engine.py`):**

1. Requisição pelo túnel que estoura o tempo (`TimeoutError`, 0 byte) dispara `_pmtu_sondar`.
   Por exec no proxy, roda `ping -c1 -W1 -M do -s 1473 <host>; ip route get <host>`.
2. Se a rota passar a ter `mtu N`, as conexões guardadas desse destino são descartadas (nasceram
   com o MSS grande) e a requisição é refeita **uma vez** numa conexão nova.
3. O par (proxy, host) fica marcado e o priming é renovado antes da requisição a cada
   `PMTU_RENOVAR_S` (8 min), antes de o cache do kernel expirar. Assim o timeout de 25s só acontece
   de novo depois que o Daphne reinicia (a marcação fica em memória).
4. Proxy sem exec (Mikrotik, shell restrito), host IPv6 ou rota que não aprende MTU: nada muda, o
   timeout vira 502 como antes.

Timeout por outro motivo (equipamento lento) também dispara a sondagem, mas sem `mtu N` na rota
não há nova tentativa.

Testes em `clientes/tests_proxy_engine_pmtu.py`, com servidor TCP local que trava a 1ª conexão.

---

### iDRAC9 abre o `start.html` e a tela de login fica em branco — Corrigido em 04/11/2026

**Sintoma:** acesso iDRAC da Startnet (`198.18.1.3`, acesso 1798, via proxy SSH `tunnel_zabbix-startnet`)
abria o `/restgui/start.html` (200), mas quase todo JS/CSS (`angular.min.js`, `loginapp.js`,
`custom.css`...) voltava 404. Só os arquivos pequenos (`xml2json.min.js`, `personality.css`) passavam.

**Causa:** o Apache do iDRAC9 guarda os assets do `/restgui` só em `.gz` e responde 404 se a
requisição não trouxer `Accept-Encoding: gzip`. O `_via_tunnel` descartava o `Accept-Encoding` do
navegador (que pode pedir `br`/`zstd`, que o CRM não abre) e não mandava nenhum. O caminho direto
(`_base_headers`) já mandava `gzip, deflate`, então só acessos pelo túnel tinham o problema.

Teste de dentro do proxy (`curl -sk https://198.18.1.3/restgui/js/loginapp.js`): 404 de 196 bytes;
com `-H 'Accept-Encoding: gzip'`: 200 de 3415 bytes.

**Correção:** o túnel sempre pede `Accept-Encoding: gzip, deflate`. `_build_resp` já descomprimia
antes do rewrite, e `content-encoding` está no `STRIP_HEADERS`, então o navegador recebe o corpo puro.
Testes em `clientes/tests_proxy_engine_gzip.py`, com um servidor local que se comporta como o iDRAC.

---

### Porta órfã em URL absoluta do device — Corrigido em 24/08/2026

**Sintoma:** link do próprio equipamento apontando pra ele mesmo com porta explícita
(`http://198.18.1.13:3000/d/abc`) virava `/clientes/acessos/1301/web/3000/http:3000/d/abc` —
404 do Django, sem nenhuma pista de por quê.

**Causa:** a reescrita de URL absoluta trocava `http://<host>` pelo `proxy_base` testando só
os sufixos `:80`, `:443` e vazio. Numa porta alta (Grafana 3000, Proxmox 8006, Zabbix 8080) a
troca casava pelo host "pelado" e deixava o `:3000` grudado no meio do caminho.

**Fix (`ProxyEngine._rewrite_urls_absolutas`):** a porta passa a ser lida junto com o host, por
regex, e o destino sai conforme o caso:

| URL no HTML do device | Vira |
|---|---|
| porta igual à que está sendo proxyada | `proxy_base` |
| porta explícita **diferente** (ex: `:8006` num acesso na 3000) | `.../web/8006/<scheme>` — segue dentro do proxy, na base daquela porta |
| **sem** porta (`http://198.18.1.13/x`) | `proxy_base` — a porta que já está funcionando |

O último caso é deliberado: muito firmware imprime a própria URL canônica sem porta mesmo
servindo numa porta alta, e mandar esse link pra porta 80 quebraria um acesso que funcionava.

Testes em `clientes/tests_proxy_web.py`.

---

### Proxmox (PBS/PVE novos) responde 401 em tudo depois do login — Corrigido em 14/09/2026

**Sintoma:** Proxmox Backup Server da Conecta ISP (acesso 1482, `172.18.234.5:8007`, pelo túnel
OpenVPN) abria a tela de login e aceitava usuário e senha (`POST /api2/extjs/access/ticket` → 200),
mas logo depois toda chamada da API voltava **401** e aparecia "Connection error 401: Unauthorized".

**Diagnóstico:** as versões novas do Proxmox não gravam mais o ticket pelo JS
(`PBSAuthCookie`/`PVEAuthCookie` via `document.cookie`). Quem grava é o servidor, com
`Set-Cookie: __Host-PBSAuthCookie=PBS:root@pam:…::<assinatura base64>; Secure; HttpOnly; Path=/`.
O indício no log do nginx é uma rajada de `DELETE /api2/extjs/access/ticket` ao abrir a página (o
logout que limpa esse cookie HttpOnly). O proxy repassava o cookie com `HttpResponse.set_cookie`, e o
`SimpleCookie` do Python **põe aspas** em valor com `@`, `/`, `=` etc.:

```
Set-Cookie: a1482___Host-PBSAuthCookie="PBS:root@pam:…"; Path=/
```

O browser devolvia o valor com as aspas, o proxy repassava assim, e o PBS não reconhecia o ticket.
Além disso o `Expires` do equipamento era descartado: o cookie de logout (`Expires=1970`) virava um
cookie vazio que nunca expirava.

**Fix (`clientes/views.py::_repassar_cookie_do_device`):** os dois pontos que copiam `Set-Cookie`
(resposta normal e redirect) usam o helper, que:

- mantém o nome isolado por acesso (`a<id>_NOME`);
- grava o valor **cru**, sem aspas (`Morsel.set(chave, valor, valor)`, o `coded_value` é o próprio
  valor);
- preserva `Expires`, `Max-Age` e `HttpOnly`; `Path` sempre `/`, `Domain` descartado, `SameSite=Lax` e
  `Secure` conforme a requisição;
- ignora `Set-Cookie` sem `=` e nome que o `SimpleCookie` recusa (log de warning) em vez de estourar
  500.

Vale para qualquer equipamento cujo cookie de sessão tenha caractere fora do conjunto "seguro" do
`SimpleCookie` (JWT com `/`/`+`, base64 com `=`, `user@realm`).

**Como conferir o `Set-Cookie` de um equipamento** (sem login; o `DELETE` do ticket só limpa o cookie):

```python
from clientes.proxy_engine import ProxyEngine
r = ProxyEngine(None).do_request(method='DELETE', url='https://172.18.234.5:8007/api2/extjs/access/ticket')
r.cookies_raw   # ['__Host-PBSAuthCookie=; Expires=Thu, 01 Jan 1970 00:00:00 GMT; Secure; SameSite=Lax; HttpOnly; Path=/;']
```

Com IP privado atrás de ProxyServer SSH, passe o `ProxyServer` do cliente no lugar de `None`.

---

### Console do Proxmox não abre em cliente só com VPN — Corrigido em 21/09/2026

**Sintoma:** a interface do Proxmox abre normal pelo proxy, mas ao abrir a console (noVNC ou
xterm.js) a janela fica preta com a tarja vermelha `Connection failed (Code: 1000)`. Acontecia
apenas em clientes que **não** têm `ProxyServer` SSH cadastrado e chegam ao equipamento por túnel
VPN (ex.: Conecta ISP, `172.18.234.4:8006`).

**Causa:** o HTTP e o WebSocket tomam caminhos diferentes. O HTTP passa por `proxy_web_acesso`
(`views.py`), que ao não achar `ProxyServer` ainda testa `vpn_cobre_ip()` e segue direto pela rota
da VPN — por isso a página carregava. Já o WebSocket vai para o `WebSocketProxyConsumer`
(`consumers.py`), que exigia `ProxyServer` e, sem ele, levantava exceção:

```
[WS_PROXY] Falha ao conectar: Sem proxy SSH ativo para Conecta ISP
```

Como o consumer já tinha feito `accept()` antes de montar o túnel, o `close()` chegava ao browser
como fechamento normal — daí o código 1000 genérico, sem pista da causa.

**Correção:** o consumer passou a repetir o fallback do HTTP — sem `ProxyServer`, consulta
`vpn_cobre_ip(acesso.cliente, target_host)` e, se a VPN cobre o IP, conecta direto
(`target_host:porta`). Só recusa quando não há nenhum dos dois caminhos, e a mensagem de erro
agora diz qual IP e qual cliente.

---

### Console do Proxmox cai a cada ~10 s e fica preta — Corrigido em 23/10/2026

**Sintoma:** a console (xterm.js de LXC ou noVNC de VM) abre, mostra o login e, poucos segundos
depois, aparece a tarja amarela `Disconnecting... (Detecting migration...)` e a tela fica preta;
o xterm.js reconecta sozinho e o ciclo se repete (ex.: TOMICH, acesso 1773, LXC 101). No log do
Daphne, um par por ciclo, sempre ~10 s depois do `OK`:

```
[WS_PROXY] OK acesso=1773 https://198.18.96.18:8006/api2/json/nodes/pve/lxc/101/vncwebsocket
[WS_PROXY] Erro ao ler do device: The read operation timed out
```

**Causa:** o `WebSocketProxyConsumer` abria o socket com `socket.create_connection(..., timeout=10)`
e nunca removia o timeout. A thread que lê do Proxmox (`_forward_from_device`) estourava no
primeiro intervalo de 10 s sem saída — exatamente o que acontece com uma console parada no prompt.

**Correção:** depois do handshake o socket passa a `settimeout(None)` com `SO_KEEPALIVE`; o timeout
de 10 s fica só para conectar e para o upgrade. Como o `recv` agora bloqueia indefinidamente, o
`disconnect()` faz `shutdown(SHUT_RDWR)` antes do `close()` para acordar a thread.

---

### Console de VM do Proxmox (noVNC) não renderiza — Corrigido em 25/10/2026

**Sintoma:** no Proxmox VE com `novnc-pve` 1.7 (ex.: NET PLAY, acesso 1773, VM 102), abrir o
console da VM mostra só a página do noVNC sem tela — nem o painel "Connect". A console de LXC
(xterm.js) e o resto da interface funcionam. No log do nginx/gunicorn aparece o pedido **fora do
prefixo do proxy**, e nenhuma linha `[WS_PROXY]` de `qemu/<vmid>/vncwebsocket` no Daphne:

```
"GET /novnc/app.js?ver=1.7.0-2 HTTP/1.0" 404  (referer .../acessos/1773/web/8006/https/?console=kvm&novnc=1...)
```

**Causa:** a página não tem `<script src>` para o app; ela carrega tudo por um módulo inline:

```html
<script type="module">
    import UI from "/novnc/app.js?ver=1.7.0-2";
    UI.start({ settings: { defaults: {}, mandatory: {} } });
</script>
```

A reescrita de `src`/`href` não alcança o especificador do `import`, então o navegador pedia
`/novnc/app.js` na raiz do CRM (404), o módulo não carregava e a WebSocket nunca chegava a ser
aberta. O resto do caminho (`vncproxy`, upgrade da `vncwebsocket` com `PVEAuthCookie`, túnel SSH)
já estava correto — testado direto pelo túnel, o Proxmox responde `RFB 003.008`.

**Correção:** `ProxyEngine._rewrite_imports_inline` reescreve `from "/x"`, `import "/x"` e
`import("/x")` dentro do corpo de `<script>` inline (sem `src`), prefixando o `proxy_base`.
Caminho relativo (`./x`), protocolo-relativo (`//cdn/x`) e já prefixado ficam como estão; texto
fora de `<script>` não é tocado. Teste: `clientes.tests_proxy_web.RewriteImportInlineTest`.

De quebra, `WebSocketProxyConsumer._ws_send_pong` montava o pong mas nunca o enviava (faltava o
`sendall`): um ping do equipamento ficava sem resposta.

---

### Acesso web demorando para abrir — Melhorado em 14/09/2026

**Medição** (PBS da Conecta ISP, `172.18.234.5:8007`, caminho direto pelo OpenVPN; Proxmox da
CALLFRAN, `10.201.201.2:8006`, pelo túnel SSH):

| Onde | Antes | Depois |
|---|---|---|
| Direto, requisição pequena | ~546 ms (TCP + TLS novos) | ~150–180 ms (conexão reaproveitada) |
| Direto, 6–7 assets do PBS (1ª vez) | 6,3 s | 4,2 s |
| Direto, os mesmos assets de novo | 6,3 s | 2,0 s |
| Túnel SSH, por asset depois do 1º | ~95 ms (já reaproveitava) | igual |
| Verificações do Django por requisição (`vpn_cobre_ip` + permissão + ProxyServer) | ~7 ms | igual |

**Causas e o que mudou:**

1. **Caminho direto sem reuso de conexão** (`ProxyEngine._direct`): usava `requests.request()`, que cria
   uma `Session` por chamada, e cada asset abria TCP e refazia o handshake TLS. Agora usa
   `ProxyEngine._sessao_direta()`, uma `requests.Session` única no processo (o proxy web roda num
   Daphne só), com `HTTPAdapter(pool_connections=64, pool_maxsize=16)`. **O cookie jar recusa tudo**
   (`DefaultCookiePolicy(allowed_domains=[])`): a sessão é compartilhada entre usuários e acessos, então
   o `Cookie` de cada requisição vem só do browser (`a<id>_NOME`), e o `Set-Cookie` do equipamento
   continua indo para `cookies_raw` e daí para o browser. Testes em
   `clientes/tests_proxy_engine_sessao.py`.
2. **JS/CSS iam sem compressão até o operador**: no `nginx.conf`, `gzip_proxied` e `gzip_types` estão
   comentados, então só `text/html` era comprimido e resposta de proxy nem isso. O `ext-all.js` do
   Proxmox tem 2,3 MB; com gzip, ~670 KB. A location do proxy web em `/etc/nginx/sites-enabled/crm`
   (fora do git) ganhou `gzip on; gzip_proxied any; gzip_vary on; gzip_comp_level 5;
   gzip_min_length 1024;` e `gzip_types` para CSS, JS, JSON, XML e SVG. O `ProxyEngine` já devolve o
   corpo descomprimido, então não há compressão dupla.

**O que ficou de fora, de propósito:**

- **HTTP/2 no nginx**: tiraria o limite de 6 conexões do browser, mas vale para o site inteiro e faria
  o browser disparar dezenas de requisições simultâneas contra equipamentos com CPU fraca (cada uma é
  uma thread no Daphne e, no túnel, um handshake TLS novo acima de 4 sockets ociosos). Se for ativar,
  antes limitar a concorrência por host no `ProxyEngine`.
- **gzip entre CRM e equipamento no túnel**: o `ext-all.js` foi de 478 para 411 ms; ganho pequeno, e
  resposta gzip costuma vir `chunked`, o que impede o reuso do socket (`_reusable` exige
  `Content-Length`).
- **Página inicial buscada duas vezes** (o `fetch` de teste do fallback proxy→direto e depois a aba):
  é só o HTML inicial, poucos KB.

**Como medir de novo** (rodar do diretório do código que se quer medir):

```python
import time
from clientes.proxy_engine import ProxyEngine
e = ProxyEngine(None)   # ou ProxyEngine(proxy_server) para IP privado atrás de SSH
for p in ['/', '/extjs/ext-all.js', '/js/proxmox-backup-gui.js']:
    t = time.time(); r = e.do_request(method='GET', url='https://172.18.234.5:8007' + p)
    print(p, r.status_code, len(r.content), round((time.time() - t) * 1000), 'ms')
```

---

### Login do EVE-NG não sai da tela de login (statusText vazio no HTTP/2) — Corrigido em 20/11/2026

**Sintoma:** EVE-NG (acesso 9608) abria a tela de login pelo proxy, o `POST /api/auth/login`
respondia 200, mas a página continuava no login. Recarregando, `/api/auth` já vinha 200 (a sessão
existia).

**Causa:** o `loginCtrl.js` do EVE-NG só segue quando `response.status == '200' &&
response.statusText == 'OK'`. Desde 11/11/2026 o nginx do CRM fala HTTP/2 com o navegador, e o
HTTP/2 não tem reason phrase — o navegador entrega `statusText` vazio. O login dava certo, mas o
JS ignorava a resposta.

**Correção:** o script injetado em toda página HTML do proxy (`_rewrite_html`) redefine o getter
`statusText` de `XMLHttpRequest` e `Response`: quando vem vazio, devolve a frase padrão do
HTTP/1.1 para o status (`OK`, `Bad Request`…). Texto não vazio passa intacto. Vale para qualquer
SPA antiga que compare o texto do status.

**Depois do login: 404 "/legacy/ não existe no CRM".** Com lab aberto, o `testAUTH` do `app.js`
faz `location.href ='/legacy/'`. O setter de `Location.prototype.href` do script injetado não
pega no Chrome (`href` é propriedade própria do `location`), então o navegador saía do proxy. O
`_rewrite_js` agora troca atribuição de literal com caminho absoluto (`location.href = '/x'`) por
`window.__crmUrl('/x')`, que põe o prefixo do proxy. Comparações (`==`), `//host`, URLs com host
e variáveis não são tocados.

A primeira versão desse fix não chegou ao navegador: o `app.js` já estava em cache com
`?crmv=1` e nem foi pedido de novo (o log mostra só `/` e `/api/auth`). `VERSAO_ASSETS` subiu
para `2`, e o teste `VersaoAssetsAcompanhaRewriteJsTest` agora falha se `_rewrite_js` ou os
regex dele mudarem sem subir a versão.

### Login da OLT C-DATA falha sempre com senha certa (JSON rotulado como HTML) — Corrigido em 17/11/2026

**Sintoma:** acesso 9563 (OLT C-DATA, `10.69.64.10:443`, túnel WTD): a tela `#/login` abre
normalmente, mas qualquer usuário/senha (inclusive os certos) dá o erro genérico de login.

**Causa:** a API da OLT (`lighttpd/1.4.31`, `cgi-bin/h.cgi?module=...`) responde **JSON com
`Content-Type: text/html`**. O proxy tratava a resposta como página e injetava o `<script>` do
CRM antes do JSON (`{"code":0,...}` de 59 bytes virava 13 KB). O axios da SPA não conseguia
parsear, `e.data.code` ficava indefinido e o `.catch` caía no `Login12` (erro genérico), em vez
de guardar o `token` que a OLT devolveu. O POST de login chegava e voltava 200; o problema era
só o corpo da resposta.

**Solução** (`clientes/views.py`): `_corpo_e_json()`. Quando o equipamento rotula como
`text/html` um corpo que é objeto/array JSON válido, o proxy trata como `application/json` e não
reescreve. Um corpo que só começa com `{` mas não é JSON continua sendo tratado como HTML.
Testes em `clientes/tests_proxy_web.py` (`ProxyWebJsonRotuladoHtmlTest`).

**Segunda causa (mesmo dia):** depois do login a SPA manda o token num header `token` (sem
`X-`), e o proxy só repassava `X-*`, `Authorization`, `Accept` e `CSRFPreventionToken`. A OLT
respondia `{"code":2,"description":"Token is not valid"}` e a SPA voltava para `#/login`. Agora
o header `token` também é repassado. Validado ao vivo: login com o cadastro → token →
`sys_dev_info` devolveu o modelo FD1608S-B1-PSA0.

**Atenção no deploy:** a rota `/clientes/acessos/<id>/web/` é atendida pelo **Daphne**, não
pelo Gunicorn (nginx, `location ~ ^/clientes/acessos/[0-9]+/web`). Mudança no proxy web exige
`systemctl restart daphne`. A primeira correção ficou fora do ar até esse restart.

---

### Senha digitada certa e não loga (MikroTik SwOS / HTTP Digest) — Corrigido em 30/09/2026

**Sintoma:** acesso 475 (switch SwOS): a janela de senha do navegador aparecia, a senha correta
era digitada e ela voltava a aparecer sem logar.

**Causa:** o SwOS usa HTTP **Digest**. O hash que o navegador calcula inclui a URI
(`/clientes/acessos/475/web/80/http/sys.b`), diferente da que o switch recebe (`/sys.b`), então o
`ProxyEngine` descarta o `Authorization: Digest` do navegador e refaz o handshake com
`acesso.usuario/senha`. Com a senha do cadastro desatualizada, nada que se digitasse funcionava.

**Solução** (`clientes/views.py`):
- `_digest_para_basic()` — num 401 do equipamento, troca `WWW-Authenticate: Digest …` por
  `Basic realm="…"` (mesmo realm). O trecho navegador→CRM é HTTPS.
- `_credenciais_basic_do_browser()` — se o navegador mandar `Authorization: Basic`, esse
  usuário/senha tem prioridade sobre o cadastro e o proxy calcula o Digest para o equipamento
  (`_compute_digest_auth` no túnel, `HTTPDigestAuth` no acesso direto).
- Com a senha do cadastro correta, nada muda: o proxy loga sozinho e a janela nem aparece.

---

### Conexões do Postgres esgotadas por painel SPA (01/12/2026)

**Sintoma:** o CRM inteiro passou a dar "ERRO 500 — Erro interno do sistema" em toda página.
Log do Gunicorn: `FATAL: remaining connection slots are reserved for roles with the SUPERUSER
attribute`. Em `pg_stat_activity`, 92 das 100 conexões eram do Daphne, `idle`, todas paradas na
consulta de `ProxyServer` do cliente.

**Causa:** no Daphne cada requisição HTTP roda numa thread própria. `proxy_web_acesso` consulta o
banco (acesso, proxy) e depois fica bloqueada na rede esperando o equipamento — e a conexão do
banco continuava presa à thread durante toda a espera. O painel do acesso 1455 (SPA que dispara
dezenas de `api/traffic/...`, `api/problems` etc. em paralelo) bateu num equipamento que não
respondia (`Timeout opening channel`): ~90 threads esperando = ~90 conexões presas.

**Correção:** `_proxy_web_executar` chama `_soltar_conexao_banco()` logo antes de
`engine.do_request` (vale para o card dos Acessos e o "Acessar roteador" das Ferramentas). Se algo
depois precisar do banco, o Django reabre sozinho; dentro de transação não fecha. Para conferir:

```bash
sudo -u postgres psql -Atc "select application_name, state, count(*) from pg_stat_activity where usename='crm_user' group by 1,2"
```

Remédio imediato se acontecer de novo: `systemctl restart daphne` solta as conexões.

**Disjuntor do canal (`DisjuntorCanal` em `proxy_engine.py`):** cada falha ao abrir o canal SSH
(`direct-tcpip`) até o equipamento custa 10 s. Depois de 3 falhas em 30 s para o mesmo
(proxy, host, porta), esse destino fica 20 s respondendo na hora "Sem resposta" (502), sem tocar no
proxy: o painel SPA que repete dezenas de chamadas não empilha mais threads. Um canal aberto com
sucesso rearma; passados os 20 s, a próxima requisição tenta de novo. Log:
`[TUNNEL] Disjuntor aberto por 20s para (proxy_id, host, porta)`.

**Teto de conexões do Daphne (opcional):** `deploy/postgres_papel_daphne.sh` cria o login
`crm_daphne` (CONNECTION LIMIT 40, membro de `crm_user` e já abrindo a sessão como `crm_user`) e liga
`CRM_DB_USER=crm_daphne` no `daphne.service`. Com isso, um vazamento no Daphne fica limitado a 40 das
100 conexões, e Gunicorn/Celery continuam no ar. Sem o script, `CRM_DB_USER` não existe e tudo segue
entrando como `crm_user`.

---

## Como Testar Manualmente

```bash
# Acompanhar em tempo real as requisições de um acesso específico
journalctl -u daphne -f | grep -E "acesso.*<ID>|/clientes/acessos/<ID>/web"
```

Não existe mais um flag de debug hardcoded pra um `acesso_id` específico (havia um, `DBG891`,
usado durante o diagnóstico do bug acima — removido depois do fix por logar usuário/senha em texto
puro no log do Daphne). Se precisar depurar um host específico de novo, prefira adicionar
`logger.debug(...)` temporário (nunca a senha) e reverter antes de commitar.

---

**Última atualização:** 01/12/2026
**Autor:** CampeloSuporte

## IP público que não abre direto → túnel do cliente — Adicionado em 2026-12-03

Antes, o proxy web só usava o proxy SSH do cliente para IP privado. IP público saía sempre
direto do servidor do CRM e, se o firewall do cliente só liberasse a porta para dentro da rede
dele, a página dava "Sem resposta". O caso que levantou isso foi o RPKI da DS TECH
(acesso 9680, `186.235.160.40:3000`): o direto do CRM dá timeout, e pelo proxy `dstech`
(186.235.160.41, mesma /25) abre.

Agora `proxy_web_acesso` passa o proxy do host (`tunel_host.proxy_para`) também para IP
público, com `ProxyEngine(..., tunel_se_direto_falhar=True)`:

1. Tenta direto, com 5 s de conexão (antes eram 8 s).
2. Se a conexão TCP **não abre** (`ConnectTimeout`, recusada, sem rota, ver `_nao_conectou`),
   repete a mesma requisição pelo túnel e marca `(host, porta)` em
   `ProxyEngine._direto_inacessivel_ate` por 10 min. Nesse prazo, CSS, JS e as próximas páginas
   já vão direto pelo túnel, sem esperar o timeout de novo. Depois o direto volta a ser tentado.
3. Quem conectou e respondeu mal (timeout de leitura, fechou sem responder) **não** cai para
   o túnel: lá o erro seria o mesmo, só mais lento.

A WebSocket do proxy web (`consumers.py`) consulta `ProxyEngine.direto_inacessivel()` e vai
pelo mesmo túnel quando o HTTP já caiu para ele. A marca fica na memória do processo do Daphne
e some no restart. Na página de erro, se os dois caminhos falharam, aparece
"nem direto do servidor, nem via proxy …". Cliente sem proxy SSH continua só com o direto.
"Acessar roteador" (aba Ferramentas) não muda: continua sempre pelo túnel.
Testes: `clientes/tests_proxy_engine_fallback.py`.

### O card também cai para o proxy (mesmo dia)

O fallback acima só agia dentro do proxy web, e o botão **Acessar** do card abria IP público
**direto no navegador** (`terminal_tab_manager.js`), sem passar pelo CRM. Agora, para IP público
(acesso padrão e protocolo extra), o card chama antes `GET /clientes/acessos/<id>/web-rota/?porta=`
(`views.acesso_web_rota`). Esse endpoint testa uma conexão TCP de até 3 s a partir do servidor do CRM:

- abriu, ou o host não tem proxy SSH: `{"via": "direto"}`, e o navegador abre a URL direta como antes;
- não abriu: `{"via": "proxy"}`, a aba abre `/clientes/acessos/<id>/web/<porta>/<scheme>/` e o
  `(host, porta)` fica marcado em `ProxyEngine._direto_inacessivel_ate`. Assim o proxy web vai
  direto pelo túnel, sem pagar o timeout de novo.

Se a consulta falhar, o card abre direto. RPKI da DS TECH (acesso 9680): `via proxy (tunnel dstech)`
em 3 s; registro.br e 45.180.38.2:443 continuam `direto`.
