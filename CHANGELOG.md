# Changelog — CRM NOC

Todas as mudanças relevantes do projeto são registradas aqui.  
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/).

---

## [Não publicado] — 2026-12-17 (Geolocalização: IP2Location só lê geofeed do registro)

### Alterado

- **IP2Location: o envio por e-mail virou verificação da publicação.** A IP2Location respondeu ao
  pedido de 16/12 que não trata correção por e-mail e não quer link nem arquivo de geofeed: ela só
  processa o geofeed que descobre sozinha no registro do bloco (atributo `geofeed:` no WHOIS, RFC
  9632, ou link no RDAP, RFC 9877), hospedado no domínio do provedor. O botão **IP2Location** de
  cada bloco alocado agora abre um checklist ao vivo: WHOIS da LACNIC, RDAP, domínio próprio/HTTPS,
  arquivo abrindo de fora com certificado válido, prefixos dentro do bloco e país/região ISO. Saíram
  o envio por e-mail, o destino IP2Location do modal de correção e a conferência a cada 2 horas no
  Celery. O `186.65.76.0/22` passou em todos os itens. Ver `docs/GEOLOCALIZACAO_IP.md`.
## [Não publicado] — 2026-12-16 (Scripts: calibração do SFP em OLT Parks)

### Adicionado

- **Calibração do SFP das PONs em OLT Parks.** Nova entrada
  `[Parks OLT] Calibração do SFP das PONs (sfp type)` no ⚡ Scripts, dentro da aba ONU Parks.
  Ela lê a calibração atual e o SFP de cada PON (`show interface gponX/Y` e `... sfp`) e a lista
  de calibrações da própria OLT (`sfp type ?`). Depois recomenda como o tutorial da Parks:
  `any-reset-preamble` nas 300xx/400xx, e nas 100xx/200xx a calibração do part-number do SFP.
  Para aplicar, troca o `sfp type` das PONs marcadas, relê cada porta para confirmar e salva
  com `copy running-config startup-config`. Antes de executar, a tela avisa quantas ONUs vão
  perder o link. Fica auditado em `AcaoOltPon` (`calibrar_sfp`, migração 0134). Ver
  `docs/olt_provisionamento_parks.md`.

### Adicionado

- **IP2Location: o que ela mostra hoje × o geofeed, e rascunho de e-mail.** A verificação do bloco
  consulta a IP2Location (API pública, cache de 30 min) num IP de cada prefixo do geofeed e mostra
  lado a lado o local do geofeed e o da base dela, com ✓/✗ por prefixo. Também gera uma resposta em
  inglês ao ticket: diz que os dois passos pedidos estão cumpridos, mostra a tabela e pede a
  confirmação de que o feed foi descoberto e de quando entra na base. O CRM não envia esse e-mail:
  é para copiar. Em 17/12/2026, `186.65.76-78` ainda apareciam em Amsterdã e `186.65.79` no Rio de
  Janeiro.
- **IP2Location como 7ª fonte** da consulta de geolocalização e do "Verificar aplicação" do
  Histórico, que passou a comparar a cidade sem acento.

## [Não publicado] — 2026-12-16 (Geolocalização: envio do geofeed à IP2Location)

### Adicionado

- **Envio do geofeed à IP2Location, com confirmação de recebimento.** A IP2Location não tem
  formulário de correção nem API: o pedido vai por e-mail para `support@ip2location.com` com o
  **link** do geofeed do bloco alocado (ela não aceita CSV anexado), pedindo o tipo de uso ISP em
  vez de Data Center. Dá para enviar de dois lugares em Ferramentas → Geolocalização de IP: o
  botão **IP2Location** em cada linha de "URLs por bloco alocado" (com ASN, organização e
  observação) e o novo destino **IP2Location** no modal de correção. Cada envio vai para o
  Histórico. A cada 2 horas o Celery procura na caixa IMAP a resposta da IP2Location (pelo
  Message-ID do e-mail ou pelo bloco citado) e marca "IP2Location recebeu", com data e assunto.
  O botão "Conferir recebimento IP2Location" faz a mesma busca na hora. O e-mail lista cada
  prefixo do bloco com o seu local e pede a atualização de cada um (um e-mail por bloco alocado,
  não um por /24). Ver `docs/GEOLOCALIZACAO_IP.md`.

### Corrigido

- **Geofeed da CONECTA ISP: cidade do `186.65.78.0/24`.** Estava "Realengo", que é bairro; passou
  a "Rio de Janeiro", como pede a coluna City do RFC 8805. Em seguida o geofeed de
  `186.65.76.0/22` foi enviado à IP2Location (correção nº 20 no Histórico).

## [Não publicado] — 2026-12-15 (Scripts: provisionamento de ONU em OLT Parks)

### Adicionado

- **Aba "ONU Parks" no painel ⚡ Scripts do terminal**, como já existe para Huawei e Datacom.
  Com uma OLT Parks selecionada, o menu ganha "Provisionar ONU (único)", "Provisionar ONUs em
  massa" e "Criar perfis" (bridge, router veip e PPPoE pela OLT). O CRM busca as ONUs pendentes
  ao vivo (`show gpon onu unconfigured` + `show gpon blacklist`) e sugere flow-profile,
  vlan-translation, portas LAN e FEC pela maioria das ONUs do mesmo fabricante na PON (lidos do
  backup). Cada ONU é cadastrada pelo serial; se o serial já existir a OLT recusa e nada é
  tocado, e uma recusa depois do cadastro desfaz com `no onu`. No fim, salva na flash. A criação
  de perfis faz bandwidth, flow, vlan-translation e a VLAN (vlan database, uplinks e PONs). Ver
  `docs/olt_provisionamento_parks.md`.
- **Comandos úteis (💡) da OLT Parks.** O terminal agora reconhece a Parks e mostra comandos de
  sistema, ONU (resumo por PON, pendentes, blacklist, estado/potência/RSSI, erros de configuração),
  interfaces e SFP (`show sfp`, `show interface gponX/Y sfp`), todos conferidos numa OLT real. Com
  confirmação: reiniciar ONU, liberar a blacklist, salvar, enviar o backup para FTP, restaurar o
  backup do FTP e enviar o tech-support.

### Corrigido

- **Provisionamento Parks: filtro `| include` ignorado.** Com `terminal length 0` a Parks devolve a
  config inteira. A conferência do nome do flow lia ~34 KB à toa (o resultado não errava). Comando
  com `|` agora liga a paginação só durante ele.

## [Não publicado] — 2026-12-10 (Looking Glass: histórico BGP e vazamento de rota)

### Adicionado

- **Aba "Histórico / Vazamento" na Pesquisa Looking Glass.** Informe o prefixo e o período (até 7
  dias, hora de Brasília): o CRM busca no RIPE RIS a tabela BGP no início e todos os anúncios e
  retiradas do período, do prefixo e dos sub-blocos até /24, e mostra minuto a minuto quantos
  coletores viam cada um. Conclui se houve **sequestro** (outra origem, com RPKI), **possível
  vazamento** (caminho em "vale" entre Tier‑1 ou upstream novo) ou só anúncio de **mais
  específico**, com a tabela de eventos, o gráfico de cada evento, os trechos das atualizações do
  RRC15 e os links do RIPEstat como evidência. Botão para copiar o resumo em texto e atalho a
  partir da aba Looking Glass. Ver `docs/LG_HISTORICO_VAZAMENTO.md`.
- **Relatório em PDF da análise de histórico BGP.** Botão "Baixar relatório em PDF" no resultado:
  conclusão, eventos, gráfico minuto a minuto de cada evento, prefixos com origem/RPKI e AS paths,
  evidências do RIPE (trechos e links) e histórico de origem — pronto para mandar ao cliente.

## [Não publicado] — 2026-12-08 (Terminal: hosts em pastas por função)

### Adicionado

- **Hosts do Terminal SSH em pastas.** No menu lateral "Hosts SSH", os hosts de cada cliente ficam
  em pastas pela função do equipamento (BRAS, CGNAT, BORDA…), com contagem; "Sem função" por
  último. Clique abre/fecha, e as pastas abertas ficam lembradas no navegador. O filtro abre as
  pastas com resultado. Ver `docs/TERMINAL_HOSTS_PASTAS.md`.
- **Alerta de "Copiado para a área de transferência" no Terminal.** Ao selecionar texto e clicar
  com o botão direito, aparece um alerta no topo com o começo do texto copiado. Ver
  `docs/TERMINAL_ALERTAS.md`.
- **Alerta de conexão perdida no Terminal.** Se a sessão com o host cai, aparece um alerta
  vermelho com o host e o botão "↻ Reconectar", e a aba fica marcada até voltar.

## [Não publicado] — 2026-12-04 (Atendimento: resposta em chamado já encerrado)

### Adicionado

- **Aba "Em Andamento" no Atendimento, para todos.** Ao lado de "Atendimentos", mostra todos os
  chamados ativos da instância, de qualquer atendente, com o nome do responsável. A aba
  "Atendimentos" continua igual (sem responsável + os meus). Abrir o chamado de um colega por ela
  não o assume nem marca as mensagens como lidas. Ver `docs/ATENDIMENTO.md`.

### Corrigido

- **Botões de enviar e de gravar áudio sumiam ao responder uma mensagem longa.** A barra
  "Respondendo a…" mostra o texto citado numa linha só. A coluna do chat crescia até a largura
  desse texto e empurrava o campo de mensagem para fora da tela. Agora a coluna do chat nunca
  passa da largura da tela (`grid-template-columns: minmax(0, 1fr)` no `.chat-main`). Há um teste
  no Chrome que cobre o caso (`ChatNaoEstouraLarguraNavegadorTest`).
- **Mensagem enviada não aparecia no chamado.** O WhatsApp recebia, mas o chamado aberto não
  mostrava a resposta. A tela estava num chamado que outra pessoa já tinha encerrado, e o cliente
  tinha aberto um chamado novo no mesmo grupo. A resposta ia para o chamado encerrado. Agora a
  mensagem (texto ou mídia) vai para o chamado aberto do grupo, e a tela abre esse chamado. Sem
  chamado aberto no grupo, nada muda. As 3 respostas de hoje no TOMICH - DSTECH foram movidas do
  #2354 para o #2417. Ver `docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-12-03 (OpenVPN: .ovpn já vem com usuário e senha)

### Corrigido

- **OpenVPN conectava, mas não acessava a rede interna (VTX e outras).** A RB mandava ao cliente
  um gateway fora da faixa dele (o local-address do profile, 10.255.255.255, com o cliente em
  10.35.2.x/24). O cliente recusava as rotas, e o tráfego saía pela internet local. Agora o CRM
  cria na RB o profile `<profile>-OVPN`, com local-address dentro da faixa, só para os usuários
  OpenVPN. O L2TP/PPTP não muda. Para as VPNs que já existem: `openvpn_route_gateway --aplicar`.
  A primeira versão da correção punha `route-gateway` no .ovpn, e o OpenVPN Connect recusava o
  arquivo ("Connection failed"). O download agora tira essas linhas.
  Ver `docs/openvpn_mikrotik_servidor.md`.
- **FRIENDLY_NAME "ME" no .ovpn da VTX.** O sistema pegava o porte da empresa ("... LTDA - ME") como
  nome fantasia. Agora ME/EPP/LTDA/EIRELI são ignorados.
- **`.ovpn` com `remote 168.181.144.0: 61194` não conectava (VTX).** O IP tinha sido salvo no
  formulário com dois-pontos no fim, e o valor ia sem mudança para o arquivo. Agora o IP é limpo
  ao criar a VPN (sem `:`, sem `:porta`, sem `http://`), e o download corrige a linha `remote`
  dos arquivos que já existiam. O cadastro da VTX também foi corrigido.

### Adicionado

- **O `.ovpn` da VPN do cliente já vem pronto para importar.** Antes, cada arquivo baixado tinha
  que ser editado à mão para incluir `setenv FRIENDLY_NAME "..."` e o bloco `<auth-user-pass>`.
  Agora o CRM coloca os dois sozinho: o nome do perfil sai do nome do cliente (o trecho depois do
  " - ") e o usuário/senha são os do PPP secret. Vale também para arquivos gerados antes, porque o
  download completa o arquivo na hora.
- **Usuário adicional tem botão "Baixar .ovpn" ao lado do nome.** O arquivo traz as credenciais
  daquele usuário, e o perfil se chama "<cliente> - <usuário>". Ver `docs/openvpn_mikrotik_servidor.md`.

## [Não publicado] — 2026-12-03 (Proxy web: IP público cai para o túnel do cliente)

### Adicionado

- **Acesso web a IP público que não abre direto do servidor do CRM vai pelo túnel do cliente.**
  Antes, IP público era sempre acessado direto e, com o firewall do cliente liberando a porta só
  para a rede dele, dava "Sem resposta" (RPKI da DS TECH, `186.235.160.40:3000`). Agora, se a
  conexão direta não abre, a mesma requisição é repetida pelo proxy SSH do host. Por 10 min, CSS,
  JS e a WebSocket já vão direto pelo túnel. Ver `docs/proxy_web_acessos.md`.
- **O botão Acessar do card também usa o túnel quando o IP público não abre.** Antes, ele abria
  a URL direta no navegador e o fallback do proxy web nem entrava. Agora o card pergunta antes
  ao CRM (`web-rota`): se o servidor não alcança o host, a aba abre pelo proxy web.

## [Não publicado] — 2026-12-03 (Terminal Telnet: o que se digita volta a aparecer)

### Corrigido

- **Backup MikroTik com erro toda madrugada (VTX FIBRA, CCR-02 e mais 2).** O modelo cadastrado
  era "SW HUAWEI S6730" e o template era MikroTik, então o `/export` ia para o executor Huawei,
  que esperava o prompt do VRP e cortava por timeout ("o prompt não voltou"). Agora o template
  MikroTik prevalece sobre o modelo. Ver `docs/backup_automatico.md`.
- **SSH em porta abaixo de 1024 abria como Telnet.** O terminal ignorava o protocolo do cadastro
  e deduzia pela porta, então um SSH na porta 222 (VTX FIBRA) era aberto como Telnet e caía com
  `Protocol mismatch` / "telnet connection closed". Agora, com o cadastro dizendo SSH, vai por SSH
  em qualquer porta. Ver `docs/terminal_ssh.md`.
- **Telnet sem eco (OLT ZTE C320 e afins).** O terminal recusava o eco que o equipamento oferece
  (`telnetlib` responde `DONT ECHO`/`DONT SGA` por padrão), então nada do que se digitava aparecia
  e os comandos chegavam picados (`%Error 20200`, `Ambiguous command`). Agora o Telnet do terminal
  (direto, por VPN e via proxy) aceita `ECHO` e `SGA` do equipamento (`_telnet_abrir` em
  `clientes/consumers.py`). Ver `docs/terminal_ssh.md`.

## [Não publicado] — 2026-12-02 (OpenVPN: nova VPN sem mexer na que já existe)

### Adicionado

- **Gerar uma nova VPN OpenVPN numa RB que já tem uma em produção.** O modal *Nova Configuração
  OpenVPN* (aba VPN) ganhou **"O que fazer na RB"**. A opção nova, **"Nova VPN no servidor que já
  existe"**, só adiciona um certificado de cliente assinado pela CA do servidor existente e um usuário
  PPP. CA, servidor, pool, profile, NAT e firewall ficam como estão, e se o nome do certificado ou do
  usuário já existir a geração é recusada (nada é removido). O `.ovpn` segue a porta, o protocolo,
  a cifra e o auth do servidor que já está na RB. O fluxo antigo apagava e recriava a CA e o
  `Servidor-OPEN`, e com isso o `.ovpn` de todo mundo que já usava a VPN parava de funcionar.
  Novos campos em `OpenVPNConfig` (`modo`, `ca_nome`, `ovpn_*`, migração 0132). Ver
  `docs/openvpn_mikrotik_servidor.md`.

## [Não publicado] — 2026-12-02 (Atendimento: reenviar mensagem que falhou)

### Corrigido

- **Mensagem com ⚠ vermelho não tinha como ser reenviada.** O ícone só dizia "envie de novo" e
  clicar nele não fazia nada, então o atendente tinha que colar o texto no chat outra vez (e
  ficavam dois balões iguais). Agora o ⚠ é o botão **Reenviar**: manda a mesma mensagem (texto ou
  mídia) pelo mesmo balão e só volta o ✓✓ com a Evolution confirmando
  (`POST api/message/<id>/resend/`, `ConversationService.reenviar_mensagem`).
- **Falha passageira de DNS derrubava o envio.** Em 02/12 o servidor não resolveu o host da
  Evolution por alguns segundos (`NameResolutionError`). `EvolutionAPIClient._post` agora tenta
  mais 2 vezes (1 s e 3 s depois) quando a conexão nem abriu. Timeout de leitura não repete, para
  o cliente não receber a mensagem duas vezes. Ver `docs/ATENDIMENTO.md`.

## [Não publicado] — 2026-12-01 (Proxy web esgotava o Postgres)

### Corrigido

- **CRM inteiro em "ERRO 500" com as conexões do Postgres esgotadas.** O proxy web dos Acessos
  segurava a conexão do banco durante toda a espera pelo equipamento; um painel SPA (acesso 1455)
  disparou ~90 chamadas em paralelo contra um equipamento mudo e ocupou 92 das 100 conexões pelo
  Daphne. Agora `_proxy_web_executar` solta a conexão antes da requisição de rede
  (`_soltar_conexao_banco`). Ver `docs/proxy_web_acessos.md`.
- **Disjuntor no proxy web para equipamento que não abre canal.** Depois de 3 falhas de
  `direct-tcpip` em 30 s para o mesmo proxy/host/porta, o destino responde "Sem resposta" na hora
  por 20 s, em vez de cada chamada esperar 10 s (`DisjuntorCanal`).

### Adicionado

- `deploy/postgres_papel_daphne.sh`: login `crm_daphne` com teto de 40 conexões para o Daphne
  (variável `CRM_DB_USER` no `settings.py`; sem ela continua `crm_user`).

## [Não publicado] — 2026-11-28 (Agent NOC: grafo de conhecimento)

### Adicionado

- **Grafo de conhecimento da rede no Agent NOC (abordagem Graphify).** Em cliente grande, o system
  prompt deixa de levar o backup de todos os hosts em cada chamada: vai a lista compacta de hosts e
  o resumo do grafo (hosts, interfaces, sessões BGP, enlaces por /30 e pela topologia). O agente
  busca o detalhe com as tools novas `consultar_grafo` e `detalhe_host`, que não acessam
  equipamento. Sartor: 222 mil → 63 mil chars por chamada (~63 mil → ~18 mil tokens); Startnet
  128 mil → 44 mil. Cliente pequeno (seção de hosts < 12 mil chars) e sessão global não mudam.
  Chave "Grafo de conhecimento" em Sistema → Configurações → Agent NOC (ligada); qualquer falha volta
  ao prompt completo. Migração `clientes.0131`. Comando `manage.py agent_grafo` mostra, consulta e
  exporta o grafo no formato `graph.json` do Graphify.

---

## [Não publicado] — 2026-11-26 (Atendimento: aba única)

### Adicionado

- **Tag "Novo atendimento" piscando** nos chamados sem responsável, com o tempo que está em aberto
  ("aberto há 3 min"), atualizado a cada minuto.
- **Tag roxa "Cliente respondeu · aguardando há N min"** nos chamados já assumidos quando o cliente
  manda mensagem e ninguém respondeu; some quando o atendente responde.
- **Atendente offline libera o chamado para a equipe.** Se o cliente escreve num chamado de quem
  está offline, além do alerta no NOC o chamado volta para a fila, aparece para todos com aviso na
  tela e a tag rosa "Atendente offline · liberado há N min"; quem responder primeiro assume.
  Migração `atendimento.0022`.
- **Atendente sem o atendimento aberto também conta como offline.** O WebSocket do módulo grava a
  presença; sem nenhuma aba conectada (2 min, ou ~20 s depois de fechar a última), os chamados dele
  são liberados para a equipe quando o cliente escreve. Auditoria mostra "desconectado".
  Migração `atendimento.0023`.
- **Menu Auditoria (só administrador)** em Atendimento → Análise: por atendente, o que está com
  ele agora, não lidas, SLA estourado, assumidos, resolvidos, mensagens, notas, tempo médio de 1ª
  resposta; detalhe com chamados, linha do tempo e mensagens enviadas; fila sem responsável.

### Corrigido

- **Lista lateral "Atendimentos" vazia** (badge com número, nenhum chamado): um `</div>` a mais
  no Inbox tirava a lista de dentro do painel.
- Abrir o chamado de outro atendente não marca mais as mensagens dele como lidas.

### Alterado

- **Inbox do atendimento com uma aba só, "Atendimentos"**, no lugar de Assumidos / Abertos /
  Em Andamento. Mostra os chamados sem responsável (chegam para toda a equipe) e os do próprio
  atendente; quando alguém assume ou responde, o chamado some da lista dos demais na hora.

---

## [Não publicado] — 2026-11-24 (UNM2000 Web pela VPN)

### Corrigido

- **UNM2000 Web abre em cliente que só tem túnel OpenVPN.** O acesso da Conecta ISP (172.18.234.246)
  falhava com "UNM2000 em IP privado exige um proxy SSH ativo": o modo UNM só sabia sair por proxy
  SSH. Sem proxy, o namespace da sessão agora sai por um SOCKS5 local (`unm_vnc.SocksVPN`, socket
  UNIX) que conecta com a origem do túnel e só entrega nas redes declaradas nele.

---

## [Não publicado] — 2026-11-24 (Atendimento: "abrir tarefa" sem resposta)

### Corrigido

- **"abrir tarefa" num grupo sem cliente vinculado agora avisa no chamado.** Antes o comando era
  descartado só no log do Celery e a nota ficava sem resposta; agora sai uma nota interna dizendo
  para vincular o grupo a um cliente em Atendimento → Grupos.
- **"abrir tafera" (letras trocadas) também abre a tarefa**, com o texto depois do gatilho como título.

---

## [Não publicado] — 2026-11-23 (Atendimento: iniciar conversa com grupo)

### Corrigido

- **Iniciar conversa com grupo não dá mais "Erro de conexão" depois de um novo login.** O shell do
  atendimento guardava o token CSRF do carregamento da página; após logar de novo (outra aba ou
  sessão expirada) o Django recusava o POST com 403. Todo `fetch` do atendimento agora usa o cookie
  `csrftoken` atual, e resposta não-JSON mostra "recarregue a página" em vez do erro genérico.

---

## [Não publicado] — 2026-11-20 (Proxy web: login do EVE-NG)

### Corrigido

- **Login do EVE-NG pelo proxy web dos Acessos voltou a funcionar.** O EVE-NG só aceita o login
  quando `statusText == 'OK'`, e no HTTP/2 (nginx do CRM desde 11/11) o navegador entrega o
  `statusText` vazio: o login dava 200 e a tela ficava parada. O script injetado pelo proxy agora
  repõe a frase padrão do status em `XMLHttpRequest` e `fetch` quando ela vem vazia.
- **Depois do login, o EVE-NG não cai mais no 404 "/legacy/ não existe no CRM".** O JS faz
  `location.href ='/legacy/'`, o que tirava o navegador do proxy. A reescrita de JS do proxy agora
  põe o prefixo do proxy nesse tipo de atribuição (`location.href = '/caminho'`).
- **JS reescrito pelo proxy não fica mais preso no cache do navegador.** O `app.js` antigo do
  EVE-NG seguia em cache e a correção acima não chegava. A versão dos assets (`?crmv=`) subiu, e
  um teste agora obriga a subir essa versão sempre que a reescrita de JS mudar.

---

## [Não publicado] — 2026-11-17 (Proxy web: login da OLT C-DATA)

### Corrigido

- **Login da OLT C-DATA pelo proxy web dos Acessos voltou a funcionar.** A API da OLT
  (`cgi-bin/h.cgi`) responde JSON com `Content-Type: text/html`, e o proxy injetava o `<script>`
  dele antes do JSON. A SPA não conseguia ler a resposta e mostrava erro de login mesmo com a
  senha certa. Agora um corpo JSON válido rotulado como HTML passa sem reescrita
  (`_corpo_e_json` em `clientes/views.py`).
- **O token da OLT C-DATA agora chega ao equipamento.** Depois do login a SPA manda o header
  `token`, que o proxy não repassava. A OLT respondia "Token is not valid" e voltava para o login.

---

## [Não publicado] — 2026-11-17 (ONU Datacom: lote em massa recusava IDs repetidos)

### Corrigido

- **Provisionamento em massa Datacom não trava mais em "ONU N de PON pedida duas vezes no
  lote".** A busca de ONUs pendentes preenchia o "ID ONU" de cada cartão com o primeiro livre
  da PON calculado isoladamente, então todas as ONUs da mesma PON vinham com o mesmo ID. Agora
  a sugestão reserva o ID para a lista inteira (`olt_datacom.sugerir(..., reservados)`) e cada
  cartão sai com um ID diferente.

---

## [Não publicado] — 2026-11-16 (Monitoramento: gráfico rápido e busca de interface)

### Adicionado

- **Campo "Interface" no modal do gráfico.** Depois do host, lista as interfaces de tráfego com o
  valor atual de ↓ e ↑; busca sem acento, várias palavras em qualquer ordem, realce e teclado
  (↑/↓/Enter/Esc). Escolher a interface preenche Download e Upload juntos.
- **Escolher "Bits received" preenche o "Bits sent" da mesma interface** (e vice-versa), pelo
  par que o servidor calcula (chave `net.if.in[X]` ↔ `net.if.out[X]`, nome, interface).

### Alterado

- **Gráfico da aba Monitoramento carrega bem mais rápido.** Download e Upload numa requisição e
  num `history.get` só; a sonda direto × túnel do Zabbix de IP público fica guardada por 10 min
  (rodava a cada poll, até 6 s); nas janelas de 12h/24h o poll pede ao Zabbix só o trecho novo
  (cliente 90: 2–12 s → ~0,2 s); reabrir a aba desenha na hora o último resultado e depois
  atualiza. Aba do navegador em segundo plano não faz poll.
- O modal só escolhe a interface sozinho quando o host tem uma única; antes pegava a primeira
  porta da lista.

### Corrigido

- Painel com Zabbix sem responder ficava eterno em "Aguardando dados..."; agora mostra o erro.

---

## [Não publicado] — 2026-11-16 (IPAM: filtro por faixa)

### Adicionado

- **Filtro por prefixo na Documentação de Rede → Prefixos & Sub-redes.** Um select acima da
  árvore mostra só o prefixo escolhido e tudo o que está dentro da faixa dele (ex.: só o que
  mora em `10.0.0.0/8`), inclusive prefixos sem pai gravado mas contidos pelo CIDR. A pasta do
  escolhido já abre, e a escolha fica lembrada por cliente no navegador.
- **O filtro abre o que foi mexido por último na faixa.** Ao escolher um prefixo no filtro,
  a árvore abre o caminho até o prefixo ou a sub-rede criado ou alterado mais recentemente
  dentro da faixa, rola a tela até ele e destaca a linha por alguns segundos.

### Alterado

- **Seletor de faixa redesenhado.** O `<select>` nativo virou um seletor no visual da tela: botão
  com a faixa escolhida e × para limpar, painel com busca por CIDR ou descrição, árvore com
  guias de recuo, grupos IPv4/IPv6, contagem de sub-redes e navegação por teclado.

---

## [Não publicado] — 2026-11-13 (proxy web: meta refresh)

### Corrigido

- **Acesso web ao ESXi abria em branco** (ex.: acesso 9514, VM02-VMWARE da SICONECT). A raiz do
  ESXi responde só com `<meta http-equiv="refresh" content="0;URL='/ui'">`, e o proxy web
  removia todo meta refresh, então a página nunca chegava ao `/ui`. Agora o destino do refresh
  é reescrito para dentro do proxy (`ProxyEngine._rewrite_meta_refresh`); só o refresh sem URL
  (recarregar a própria página) continua removido.

---

## [Não publicado] — 2026-11-13 (limite de memória)

### Corrigido

- **A VM travou por falta de memória (13/11, 12:25–13:11).** A memória foi de 3,8 GB para 96 %
  em menos de 14 minutos e o container ficou em thrashing até o reinício manual. Os indícios
  apontam para o Daphne: o proxy web lia a resposta do equipamento inteira para a RAM, sem
  teto. Agora ele recusa respostas acima de 256 MB (`MAX_RESPOSTA_PROXY`), inclusive gzip/deflate
  já descomprimido (cobre gzip-bomba), sem derrubar o pool SSH.
- **Upload pelo proxy web limitado a 100 MB no nginx.** Antes o nginx aceitava até 2 GB e o
  Daphne guardava o corpo inteiro na RAM, só para o Django recusar acima de 100 MB depois.

### Adicionado

- **Limite de memória por serviço** (`tools/memoria/dropins/`): daphne 6G/8G, gunicorn 3G/4G,
  celery 3G/4G e celery-atendimento-ia 1,5G/2G (`MemoryHigh`/`MemoryMax`). Um vazamento derruba
  e religa só aquele serviço, não o container.
- **`crm-memoria-guard.service`**: com menos de 25 % de memória livre, grava os maiores
  processos em `/var/log/crm-memoria.log`. Com menos de 6 % em 2 leituras seguidas, mata o maior
  processo não protegido. Doc: `docs/limite_memoria.md`.

### Segurança

- **Porta 5432 do Postgres fechada para a internet** (`deploy/firewall/crm-postgres.nft`, tabela
  nft `inet crm_postgres`). Passam só o loopback e `179.48.70.165`, os mesmos acessos que o
  `pg_hba.conf` libera. Havia milhares de tentativas de login de IPs aleatórios.

## [Não publicado] — 2026-11-12 (scripts da OLT Datacom)

### Adicionado

- **⚡ Scripts: provisionamento de ONU em OLT Datacom DmOS (DM4610/DM4615).** Com uma OLT Datacom
  selecionada, o menu SCRIPT ganha "Provisionar ONU (único)", "Provisionar ONUs em massa",
  "Criar perfis ONU Bridge" e "Criar perfis ONU Router", e aparece a aba **ONU Datacom**. As ONUs
  pendentes vêm do `show interface gpon discovered-onus`. Modo (bridge ou router/veip),
  service-profile, line-profile, GEM e VLAN são sugeridos pela maioria da PON no backup (primeiro
  as do mesmo fabricante). Cada ONU entra num `commit` só (`onu` + `service-port`). Na primeira
  recusa, o CRM faz `abort` e nada fica pela metade.
- **IDs conferidos ao vivo.** No DmOS, entrar numa `onu N` ou num `service-port S` que já existem
  edita o assinante que está lá. O CRM tira os IDs do backup e confirma na OLT
  (`element does not exist`) antes de gravar. Se o ID estiver ocupado, ele tenta o próximo. No
  teste de leitura na OLT03 do G5, isso pegou um caso real: a ONU 127 estava livre no backup e
  já estava em uso na OLT.
- **Criar perfis e VLAN:** bandwidth-profile (existente ou novo), line-profile (ethernet ou veip,
  VLAN ou `any`), service/onu-profile, `dot1q` com a uplink e `service vlan`, só o que falta e
  num commit só. Nome que já existe é recusado. Depois de criar, roda um backup.
- **🗑 Remover ONU** recém-provisionada, conferindo antes que o ID ainda é daquela SN.
- Doc: `docs/olt_provisionamento_datacom.md`. Validado ao vivo na OLT-DATACOM-02: a ONU foi
  provisionada (`Commit complete.`) e depois removida, voltando a ficar pendente.

---

## [Não publicado] — 2026-11-12 (ativar/desativar porta no Huawei)

### Adicionado

- **💡 Comandos úteis do Huawei VRP: ativar e desativar porta.** Em Interfaces, "Desativa a porta"
  (`shutdown`) e "Ativa a porta" (`undo shutdown`) entram no `system-view`, na interface do campo
  Porta e voltam com `return`. Também há `save` para gravar. Os três são marcados com ⚠ e o ▶ pede
  confirmação antes de executar.
- **Datacom DmOS: ativar e desativar porta.** Também em Interfaces: `config`, `interface {porta}`,
  `shutdown` ou `no shutdown`, `commit` e `end`. O `commit` já grava. O exemplo do campo Porta
  passou para o formato do config (`gigabit-ethernet 1/1/1`), igual ao das sugestões do backup.

---

## [Não publicado] — 2026-11-11 (lista de túneis presa em "Carregando...")

### Corrigido

- **Aba Túneis presa em "Carregando...".** O servidor respondia em 10 ms, mas o pedido nem saía do
  navegador. O nginx só falava HTTP/1.1, e nesse modo o Chrome abre no máximo 6 conexões por site,
  somando todas as abas. Com atendimento, proxy web e Zabbix abertos, o resto ficava na fila. O
  nginx agora serve HTTP/2 (`listen 443 ssl http2`). Os WebSockets seguem em HTTP/1.1.
- A lista de túneis OpenVPN desiste em 15 s e mostra o erro com um botão "Tentar de novo", em vez
  de girar para sempre.

---

## [Não publicado] — 2026-11-11 (túnel de acesso por host)

### Adicionado

- **Escolher no host qual túnel usar.** Cliente com mais de um túnel (proxy SSH e/ou OpenVPN, cada
  um numa rede) ganha o campo "Túnel de acesso" no Novo/Editar/Duplicar acesso. Com um túnel só, o
  campo não aparece. Host fixado numa VPN nunca cai no outro túnel. Vale para terminal, WinBox,
  navegador/proxy web, RDP/VNC, backup, scripts, OLT e Zabbix. Detalhes em
  `docs/tunel_openvpn_mikrotik.md`.

### Alterado

- **Escolha automática pela rede mais específica.** Com dois OpenVPN no cliente, o IP vai pelo
  túnel cuja rede declarada é a mais específica (antes, o mais novo que entregasse o IP).

### Corrigido

- `ProxyServer` estava definido duas vezes em `clientes/models.py`. A cópia antiga, sem cliente,
  impedia criar FK para o modelo e foi removida (não muda o banco).

---

## [Não publicado] — 2026-11-11 (mensagens do chat que não chegavam no WhatsApp)

### Corrigido

- **Agendada marcada como enviada sem ter saído.** O envio pela Evolution rodava numa thread, e a
  task marcava `sent` antes da resposta. Às 08:00 a Evolution deu timeout, e as agendadas da
  INFOLINE (2 imagens) e da GREEN TELECOM (texto) ficaram como enviadas sem chegar. Agora o
  agendador espera a confirmação (wamid). Na falha, tenta de novo no minuto seguinte, até 5 vezes.
- **Link para arquivo grande travava o envio.** O link do Windows Server na SICONECT redirecionava
  para uma ISO de 7 GB. A Evolution tentava montar a prévia e o `sendText` ficava preso por mais de
  2 min. Links que não são página HTML (ou que não respondem em 4 s) agora saem sem prévia.
- **Falha de envio invisível.** O balão mostrava ✓✓ mesmo quando o WhatsApp não recebia. Agora
  aparece um ⚠ vermelho "Não chegou no WhatsApp — envie de novo". Detalhes em `docs/ATENDIMENTO.md`
  (Troubleshooting).

---

## [Não publicado] — 2026-11-11 (retenção das gravações da auditoria)

### Adicionado

- **Gravações de tela da auditoria apagadas após 60 dias.** Os vídeos de WinBox/WebFig/RDP/UNM
  em `media/gravacoes_acessos` cresciam sem limite (28 GB, ~15 GB/mês). A task diária
  `limpar_gravacoes_auditoria` (03:20) apaga os `.mp4` com mais de
  `AUDITORIA_GRAVACOES_RETENCAO_DIAS` (60) dias. O registro da sessão, os comandos e o transcript
  continuam no banco. Detalhes em `docs/AUDITORIA_ACESSOS.md`.

---

## [Não publicado] — 2026-11-10 (cliente do Administrador sem instância)

### Corrigido

- **Operador não via cliente cadastrado pelo Administrador.** O cadastro esperava o campo
  "instância", mas a tela não tinha esse campo. O cliente nascia sem instância e só o
  Administrador o via (caso do `guilherme` com o SICONECT). Agora o cadastro e a edição mostram
  ao Administrador o seletor de instância, com a Principal já selecionada.
- **Dados:** os clientes 93 (Powerlink), 94 (OPCOESNET), 95 (SICONECT) e 96 (WOW/WTD) passaram
  para a instância Principal. Detalhes em `docs/PERMISSOES_CONSULTOR.md`.

---

## [Não publicado] — 2026-11-09 (acesso VM Windows da Conecta ISP restaurado)

### Corrigido (dados)

- **Acesso 9556 "VM WINDOWNS" (Conecta ISP) voltou ao original.** Ele tinha sido editado para
  "VM SITE CONECTA" quando a intenção era duplicar. Os dados originais (RDP 172.18.234.246:3389,
  Administrator e as senhas) vieram do dump do banco de 09/11 às 03:06. O cadastro novo foi
  preservado como acesso **9572**. Procedimento documentado em `docs/AUDITORIA_ACESSOS.md`
  ("Desfazer uma edição de acesso"). Sem mudança de código.

---

## [Não publicado] — 2026-11-09 (racks: equipamento avulso e marca do fabricante)

### Adicionado

- **Botão "Adicionar equipamento" na tela de racks.** Abre um formulário para montar o que não está
  na topologia, como fonte retificadora, servidor ou nobreak. O formulário pede tipo, nome, fabricante,
  modelo, altura, U e face.
- **Novo tipo "Fonte retificadora"** (2U). Desenha os módulos retificadores com LED e o display -48V.
- **Marca do fabricante no desenho do rack.** Cada equipamento mostra uma placa com a marca na cor
  do fabricante (HUAWEI, DATACOM, MikroTik…) e o modelo embaixo do nome. A marca vem do fabricante
  digitado ou do modelo do host no CRM. Se nenhum dos dois existir, é reconhecida pelo modelo
  (S5730 → Huawei, DM4370 → Datacom).

---

## [Não publicado] — 2026-11-06 (RDP Web com porta que não responde)

### Corrigido

- **RDP Web não fica mais na tela preta quando a porta não responde.** Antes de abrir o `xfreerdp`,
  o CRM testa o host e a porta pelo mesmo caminho da sessão (proxy SSH, túnel OpenVPN ou direto).
  Se não houver resposta, mostra "RDP <host>:<porta> não respondeu — confira a porta do acesso". O
  acesso 9556 (Conecta ISP) estava com a porta 22 e passou para a 3389.

---

## [Não publicado] — 2026-11-05 (backup FiberHome pelo modo debug)

### Alterado

- **Novo template "Backup fiberhome 6k"** (`config` / `terminal length 0` / `show startup-config`)
  para as OLTs FiberHome da série 6k, que não têm `cd service` nem `lll`. Vinculado a 10 OLTs da
  Sartor que estavam em ERRO. O backup segue também a paginação `--Press any key to continue--`
  da FiberHome. Template com "fiberhome" no nome agora sempre roda no shell
  interativo, mesmo sem `cd` e mesmo com modelo Huawei no cadastro.
- **Template "Backup fiberhome" usa o modo debug.** Agora roda `lll` + `show running-config` em vez
  de `show startup-config`. A OLT FB JUINA recusava o `show startup-config` ("cli not have enough
  memory") e nunca tinha tido backup; agora grava 2,3 MB. Validado antes em 5 FiberHome que já
  funcionavam, sem regressão.
- **Backup vazio diz o motivo.** Quando o equipamento recusa o comando e explica por quê (CLI sem
  memória, ocupado, sem privilégio), o erro do backup agora mostra isso em vez de "nenhum comando do
  template retornou configuração". Caso real: OLT FB JUINA responde "vty out fail, cli not have
  enough memory" ao `show startup-config`; o problema é na OLT (fechar sessões presas ou reiniciar a
  controladora), não no CRM.

---

## [Não publicado] — 2026-11-04 (acessar roteador pela aba Ferramentas)

### Adicionado

- **Acessar Roteador na aba Ferramentas.** Nova sub-aba: digita o IP e a porta de um equipamento da
  rede do cliente e o CRM abre a interface web dele numa aba nova, pelo proxy SSH do cliente (ou
  túnel VPN que cubra o IP), sem precisar cadastrar um Acesso. No modo Automático tenta HTTPS e,
  sem resposta, HTTP (sem porta: 443 e depois 80). Usa o mesmo motor do acesso web dos cards
  (reescrita de links, cookies isolados, WebSocket). Mesmas permissões das outras Ferramentas; o
  CRM nunca conecta direto do servidor ao IP digitado. Detalhes em `docs/FERRAMENTAS_REDE_CLIENTE.md`.
- Com túnel VPN ativo mas sem a rede do IP digitado no campo "Redes", a mensagem agora diz isso
  (antes dizia que não havia túnel nenhum).

## [Não publicado] — 2026-11-04 (tarefa do cliente para assumir)

### Corrigido

- **Tarefa criada pelo cliente no portal não aparecia para a equipe.** O painel flutuante "Tarefas a
  concluir" só mostrava as tarefas do próprio usuário. Agora a tarefa aberta pelo portal e ainda sem
  responsável aparece no painel de todos os atendentes da instância e dos Administradores, com o
  botão **Assumir**. Quem assume vira o responsável e ela passa a aparecer só no painel dele (se dois
  clicarem juntos, o segundo recebe "outra pessoa já assumiu"). Detalhes em `docs/TAREFAS.md`.

## [Não publicado] — 2026-11-04 (enviar arquivo pelo WinBox Web)

### Adicionado

- **Enviar arquivo do PC para o Files do MikroTik pela tela do WinBox Web.** Botão 📁 (ou arrastar o
  arquivo para a tela), pasta opcional, barra de progresso. O WinBox roda no servidor e não enxerga
  o PC, então o CRM grava no equipamento por SFTP na porta SSH do host (mesmo caminho do backup:
  proxy/VPN/direto), em segundo plano. Exige SSH ativo e policy `ftp` no usuário. Registrado na
  auditoria da sessão. Detalhes em `docs/winbox_vnc.md` (Enviar arquivo para o Files).

### Corrigido

- **Envio dava "HTTP 500" no primeiro uso.** O temporário ia para uma pasta fixa em `/tmp` que um
  teste rodado como root criou com 0700; o gunicorn (www-data) não gravava nela. Agora o temporário
  vai direto no `/tmp`, sem subpasta.
- **Arquivo enviado não fica no servidor.** O temporário já era apagado ao fim da cópia; agora também
  quando algo falha antes da cópia começar, e sobras de cópia cortada por restart do gunicorn (> 6 h)
  são varridas a cada envio novo.

## [Não publicado] — 2026-11-04 (excluir usuário)

### Adicionado

- **Excluir usuário em `/auth/cadastrar_usuario/`.** Até agora só dava para cadastrar, editar e
  desativar. Lixeira na linha de cada usuário, com confirmação; Administrador exclui qualquer um,
  Consultor só Operadores e logins de portal da própria instância. Recusa o próprio login, um
  Administrador (para quem não é) e o **login principal de um cliente** — excluir esse apagaria o
  cliente inteiro junto, por causa do CASCADE. Feito em 18/08 num branch que não tinha entrado no
  `main`. Detalhes em `docs/PERMISSOES_CONSULTOR.md` (Excluir usuário).

## [Não publicado] — 2026-11-04 (conferência do Git)

### Documentação

- **Conferência do que está no `main`, no GitHub e parado em branches.** `main` e GitHub estão iguais.
  Ficaram fora do `main` a exclusão de usuário (branch de 18/08), o token ipinfo/IPligence (28/07)
  e uma reescrita do `listar.html` nunca commitada (02/08); o resto já está no `main`. Detalhes em
  `docs/CONFERENCIA_GIT_2026-11-04.md`.

## [Não publicado] — 2026-11-04 (menção no grupo aparecia como número)

### Corrigido

- **Atendimento: pessoa marcada no grupo aparecia como número no chat.** No grupo DIGICONN (#2043) a
  mensagem "@137245797413081 consegue verificar essa questão?" chegava com o id interno (`@lid`) do
  WhatsApp e o CRM gravava assim. Agora a menção é trocada pelo nome (`@Alex`) usando a lista de
  participantes do grupo e os nomes já conhecidos; sem nome, mostra o telefone formatado. As mensagens
  já gravadas com menção numérica foram corrigidas. Detalhes em `docs/ATENDIMENTO.md` (Histórico).

---

## [Não publicado] — 2026-11-04 (CRM lento quando o Zabbix de um cliente oscila)

### Corrigido

- **CRM inteiro lento enquanto alguém via os gráficos de um cliente com Zabbix instável.** Cada
  gráfico esperava 15 s no `history.get` e mais 15 s no `trend.get`, ocupando uma das 12 threads do
  Gunicorn. Uma aba com 6–8 gráficos tomava a maioria delas e o resto do sistema ficava na fila
  (atendimento chegou a 5,6 s às 12:26). Agora, depois de um timeout, a mesma URL do Zabbix falha na
  hora por 30 s. Detalhes em `docs/ZABBIX_VINCULO_ACESSOS.md` (Desempenho).

---

## [Não publicado] — 2026-11-04 (iDRAC pelo proxy abria em branco)

### Corrigido

- **Acesso web pelo proxy SSH: iDRAC9 da Startnet abria só o esqueleto da página.** O iDRAC só entrega
  os JS/CSS se o pedido aceitar gzip, e o túnel não mandava esse cabeçalho, então quase todos voltavam
  404 e a tela de login ficava em branco. O túnel agora pede `gzip, deflate`, como o acesso direto já
  fazia. Detalhes em `docs/proxy_web_acessos.md`.

---

## [Não publicado] — 2026-11-04 (UNM2000 da Infoline: "Unknown Command" no NE Manager)

### Corrigido

- **UNM2000 Web: telas do NE Manager da Infoline davam "[Device Return Error]Unkown Command".** O
  servidor só tinha um cliente instalado, da versão da Sartor. Na Infoline, de outra versão, a
  capacidade da OLT não decodificava e o UNM mandava comandos que a OLT não conhece. Cada servidor
  agora pode ter o cliente da própria versão em `/opt/unm2000/servidores/<ip>`, e a Infoline já tem o
  dela. Detalhes em `docs/winbox_vnc.md`.

---

## [Não publicado] — 2026-11-04 (Alerta de erro de backup preso num erro antigo)

### Corrigido

- **Painel do cliente: "Erro de Backup" listava host com backup em dia.** Depois de uma falha, os
  backups "sem mudanças" não criam registro novo, e o alerta continuava mostrando o erro antigo. Isso
  afetava 20 hosts da Startnet, presos no erro do proxy de 02/11. O alerta agora some quando uma
  verificação posterior dá certo. Detalhes em `docs/backup_automatico.md`.

---

## [Não publicado] — 2026-11-04 (Backup cortado no meio era gravado como SUCESSO)

### Corrigido

- **Backups Huawei e FiberHome saíam pela metade e eram gravados como SUCESSO.** O CRM dava o comando
  por terminado após 3 s sem dados. Se o equipamento pausasse no meio da config, o backup ficava
  cortado. Agora a leitura vai até o prompt do equipamento voltar. Config Huawei sem o `return` final,
  ou comando que não devolve o prompt, vira ERRO "Backup incompleto" e não substitui o último backup
  bom. Afetava Switch Huawei Servidores Core CPD Sinop, SW-BRAVIN, SW-HU-CORE (Friends), SW Huawei
  Villaggio Business (2), OLT CORE SORRISO 01, OLT FB COLNIZA e OLT-NBR.
- **"Sem mudanças" escondia o backup completo.** A comparação era feita com qualquer backup antigo:
  a config completa casava com um de julho, e o cortado continuava como o mais recente. Agora compara
  só com o último. Detalhes em `docs/backup_automatico.md`.
- **OLTs FiberHome "ocupadas" gravavam só o erro como backup.** A resposta `system busy, please try
  later` era aceita como configuração (15 OLTs). Agora o CRM espera e tenta de novo até 3 vezes. Se a
  OLT continuar ocupada, o backup vira ERRO.
- **Backup só com mensagem de erro do equipamento aparecia como SUCESSO (54 hosts).** Respostas como
  "Invalid command", "Unknown command", "senha incorreta" e "sem privilégio" agora viram ERRO, com o
  motivo. Quando falta privilégio, a mensagem diz que o usuário precisa ser liberado no equipamento.

### Adicionado

- **Backup de Intelbras G16, Nokia ISAM e OLT TP-Link.** Os templates `Backup OLT Intelbras G16`,
  `Backup Nokia ISAM` e `Backup OLT TP-Link` usam o roteiro de cada CLI. Antes esses equipamentos
  nunca tinham backup de verdade.

### Corrigido (complemento)

- **OLT Huawei MA5800 cortava a config em toda madrugada.** O keepalive SSH do CRM fazia a OLT
  derrubar a sessão no meio do backup. Ele foi desligado para as OLTs Huawei.
- **OLT TP-Link parava na primeira página.** O CRM agora segue o `--More ( Press 'Q' to quit )--`.

---

## [Não publicado] — 2026-11-03 (IPAM: auto-documentar via backup quebrava com IP repetido)

### Corrigido

- **IPAM → "Analisar e Documentar" dava `JSON.parse: unexpected character`.** Um IP cadastrado duas
  vezes no IPAM do cliente fazia a análise estourar (500). A task de 3 em 3 dias também parava nesse
  cliente e não chegava aos seguintes. Quando há repetição, a análise usa o registro mais antigo.
  Detalhes em `docs/ipam.md`.

---

## [Não publicado] — 2026-11-02 (Túneis OpenVPN: cliente não abre conexão com o servidor)

### Segurança

- **Túneis OpenVPN: o lado do cliente não abre mais conexão com o servidor do CRM.** Pelo IP da tun,
  a rede do cliente alcançava FTP, TFTP, SSH e HTTP do servidor. A tabela nftables `inet crm_tuneis`
  deixa passar só as respostas ao que o CRM abriu e o ping, em todas as `tun-crm-*`. Detalhes em
  `docs/tunel_openvpn_mikrotik.md`.

---

## [Não publicado] — 2026-10-31 (Diagrama de transportes por empresa)

### Adicionado

- **Documentação de Rede → Empresas: botões Imagem e PDF.** Baixam o desenho "Transportes: cliente x
  empresa", com os hosts ligados pelos serviços L2VPN marcados e pelos enlaces de transporte da
  topologia. O mesmo serviço marcado nas duas pontas vira uma linha só, e host com 4 destinos ou mais
  vira estrela. Serviço sem a outra ponta é listado no fim do arquivo. Detalhes em
  `docs/topologia_l2vpn.md`.

---

## [Não publicado] — 2026-10-30 (Sala Virtual: chamar atenção mais forte)

### Corrigido

- **Chamar atenção passava despercebido.** A notificação do navegador só saía com a aba oculta, então
  quem estava com o navegador atrás de outro programa não recebia nada. Agora ela sai sempre e fica
  até a pessoa responder. O alerta passou a ocupar a tela toda e aparece em todas as abas do
  atendimento; som mais alto e agudo, repetido com a tremida a cada 3 s por até 30 s. Se as
  notificações estiverem bloqueadas, o alerta explica como liberar. `docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-10-30 (Sala Virtual: chamar atenção)

### Adicionado

- **Sala Virtual: chamar a atenção de um atendente, igual ao MSN.** Clicar no card do colega agora
  oferece "Chamar atenção": ele ouve um som, a tela treme e aparece um alerta com o botão Escutar,
  que abre a sala e desfaz o que o impede de ouvir (sala silenciada ou conversa privada com outra
  pessoa). Limite de uma chamada a cada 10 s por par. `docs/ATENDIMENTO.md`.

### Corrigido

- **Página `/atendimento/sala/` não funcionava.** O nome do atendente ia sem aspas para o JavaScript,
  o script inteiro quebrava e a pessoa ficava parada na tela de permissão do microfone.

---

## [Não publicado] — 2026-10-30 (aba ONU mostra só o script escolhido)

### Corrigido

- **Aba ONU misturava criar perfis e provisionar na mesma tela.** Ao escolher um script no menu
  SCRIPT, a aba agora mostra só o fluxo dele: criar srv/line profile esconde a busca e as ONUs, e
  provisionar esconde a criação de perfis. Sem script ONU escolhido, os dois continuam aparecendo.

## [Não publicado] — 2026-10-30 (nome do host na topologia)

### Corrigido

- **Renomear um acesso não mudava o nome na topologia.** O nome novo agora chega aos mapas, sub-mapas e grupos
  do cliente, mesmo com o editor aberto. Rótulo editado à mão no mapa é mantido.

---

## [Não publicado] — 2026-10-30 (UNM2000 abria como SSH)

### Corrigido

- **Acessar de um host UNM2000 abria o terminal SSH e dava timeout no proxy.** A versão do
  `terminal_tab_manager.js` na URL não tinha mudado, e o navegador seguia com o JS antigo. A tela de terminal
  também passou a encaminhar o UNM2000 para a página dele.

---

## [Não publicado] — 2026-10-30 (Login e permissão em /ws/proxy/ e /ws/agent/)

### Segurança

- **`/ws/proxy/` não conferia login:** qualquer um na internet alcançava a porta de qualquer host
  cadastrado pelo túnel do CRM. Agora exige login e permissão no acesso, como o proxy HTTP.
- **`/ws/agent/` não conferia permissão no host nem no `?cliente=`** vindos do navegador. Agora confere
  antes de criar a sessão do Agent. `docs/winbox_vnc.md` → "Permissão".

---

## [Não publicado] — 2026-10-30 (Permissão nos WebSockets de WinBox, RDP e WebFig)

### Segurança

- **`/ws/vnc/` e `/ws/winbox/` agora checam permissão no acesso.** Só a página checava: abrindo o
  WebSocket direto pelo id, qualquer login abria a sessão de qualquer host, com a senha salva. A
  regra é a mesma das páginas (`pode_acessar_acesso`). `docs/winbox_vnc.md` → "Permissão".

---

## [Não publicado] — 2026-10-30 (UNM2000 Web)

### Adicionado

- **Acessos: UNM2000 (FiberHome) pelo navegador**, como o WinBox Web. Protocolo novo "UNM2000" no
  cadastro; o Acessar abre o cliente rodando no servidor, com login automático e gravação na
  auditoria. Em IP privado, todo o tráfego do cliente sai pelo proxy SSH do cliente, num namespace de
  rede próprio e sem root. Migração 0129 (só opções). `docs/winbox_vnc.md` → "UNM2000 Web".

---

## [Não publicado] — 2026-10-29 (Atendente online/offline)

### Adicionado

- **Atendimento: botão Online/Offline do atendente** no rodapé do menu. Offline, toda mensagem
  nova de cliente num chamado que está com ele avisa o grupo do NOC (o mesmo dos chamados
  abertos), marcando o atendente; um aviso por chamado por período offline, repetido no máximo
  a cada 15 min. Contato restrito é avisado sem o nome. Migração 0021 (todos começam online).
  `docs/ATENDIMENTO.md` → "Atendente online / offline".

---

## [Não publicado] — 2026-10-29 (Gerador de senha com caractere especial)

### Adicionado

- **Acessos: botão ✱ para gerar senha com caractere especial** nos modais Novo, Editar e Duplicar
  Acesso (Senha e Senha Admin). O 🎲 continua gerando só letras e números; o ✱ inclui ao menos um
  símbolo de `@ - _ + = . : ,`, sem os que quebram no CLI. `docs/frontend_acessos.md`.

---

## [Não publicado] — 2026-10-29 (Provisionamento de ONU Huawei)

### Adicionado

- **⚡ Scripts → aba ONU: provisionamento de ONU/ONT em OLT Huawei, individual ou em massa.**
  "Buscar ONUs pendentes" roda `display ont autofind all` ao vivo. Cada ONU vem com VLAN, line/srv
  profile, gemport e modo sugeridos pela maioria da PON no backup (o srv profile segue o mesmo
  vendor: na SENTO SE as Huawei usam o 1001 "adaptive"). Dois modos: genérico ONU + ONT (com
  `native-vlan`) e só ONT. O `ont add` vai sem ID, a OLT devolve o `ONTID` e o `native-vlan`/
  `service-port` usam esse ID. O lote relê o autofind antes de gravar, uma falha não para as
  outras ONUs, há um lote por OLT de cada vez e cada ONU é auditada em `AcaoOltPon`
  (`provisionar`, status novo `parcial`; migração 0126). `docs/olt_provisionamento_onu.md`.

- **Aba ONU: criar srv/line profile para VLAN translate e provisionar em modo Translate.** Uma
  lista de VLANs (uma, faixa `101-105` ou lista), em que cada VLAN vira `gem add` + `gem mapping`
  até o limite de 32 GEMs. O GEM tem o mesmo número da VLAN quando cabe. Recusa ID que já existe
  (no backup e conferido ao vivo antes de criar). O modo Translate cria um service-port por GEM
  (`user-vlan` → VLAN da OLT, `tag-transform translate`). Auditoria `acao='perfil'` (migração 0127).
  No menu SCRIPT aparece como "[Huawei] Criar srv/line profile (VLAN translate)".
  Modelo "ONU com VLAN fixa" (ex.: VLAN 1): srv com `port vlan eth N translation V user-vlan V`,
  line com `omcc encrypt on` e GEM 1 `encrypt on`, provisionado em Translate (user-vlan 1 → VLAN da
  OLT). Também no menu SCRIPT. A sugestão vem em Translate quando a PON já usa `user-vlan` ≠ `vlan`.
  Modelo "Passagem de 2+ VLANs" (perfil FULLCAM: todas no GEM 1, até 8 VLANs) e modo de
  provisionamento "Passagem VLANs" (`tag-transform transparent`, um service-port por VLAN). O
  Translate também aceita várias VLANs. **VLAN na OLT + uplink:** os scripts de perfil criam
  `vlan V smart` e `port vlan V F/S P` na uplink lida do backup (0/8 0 na SENTO SE), só o que falta,
  só nos scripts que criam srv/line profile (depois de criar). O provisionamento de ONU não
  mostra esse bloco.
  No cartão da ONU, "+ VLAN" adiciona VLANs à mão (ex.: `1553,3869` no GEM 1) nos modos Passagem
  VLANs e Translate, independentemente dos gem mappings do backup.
  **Backup depois de criar perfis:** criar srv/line profile dispara um backup do equipamento (com o
  terminal aberto, a configuração é lida por ele e gravada como backup; sem terminal, roda o backup
  normal em segundo plano), e a tela recarrega os perfis, já disponíveis no provisionamento.
  O cartão sempre mostra "➕ Passar mais de uma VLAN nesta ONU" (antes, a lista só aparecia depois de
  trocar o modo), e um line profile com 2+ VLANs muda o modo para Passagem VLANs sozinho.
  **Validar MAC:** depois de provisionar, o cartão mostra "🔍 Validar MAC". O CRM pega o índice dos
  service-ports criados (`display service-port port F/S/P ont N`) e roda
  `display mac-address vlan V | include <índice>`, mostrando o MAC aprendido em cada um.
  **Remover ONU:** depois de provisionar, "🗑 Remover ONU" roda `undo service-port <índice>` +
  `ont delete`, depois de conferir pela SN que a ONT ainda é aquela. Auditoria `acao='remover'`
  (migração 0128).
  O DBA do line profile vem da lista do backup ou é criado na hora ("➕ Criar novo DBA...", padrão
  quando o backup não tem nenhum), com type1–4 e banda, antes do line profile.
- **Aba ONU: 🔍 inspecionar line/srv profile e VLAN do perfil no cartão.** A 🔍 ao lado dos
  seletores mostra as VLANs do perfil (GEM → VLAN no line, VLAN das portas no srv), quantas
  ONTs o usam e o bloco do backup. Ao trocar o line/srv nos modos ONU+ONT e Só ONT, a VLAN e o
  GEMPORT do cartão passam a ser os do perfil (antes, ficavam os da sugestão anterior), e o
  cartão avisa quando a VLAN/GEM não casa com o line profile. Cache do backup v5.
- **Criar perfis: portas por tipo, extras do line, modelo ONT roteada e três exemplos reais.**
  POTS/ETH/CATV (`adaptive`, `adaptive 8` ou fixo), GEM e índice do mapping configuráveis,
  `ring check`, `fec-upstream`, `tr069-management`, `qos-mode gem-car` e `mapping-mode`. Modelo
  novo **ONT roteada / PPPoE** (srv só com portas, VLAN só no line). Exemplos no MODELO e no menu
  SCRIPT: ARCH (1 GE + CATV, VLAN 3087), ID = VLAN (`srv-profile_110`/`line-profile_110`, tcont e
  GEM 5) e THINK + PPPOE (VLAN 128).
- **Aba ONU em massa: line e srv profile únicos para o lote.** Os seletores "Line profile" e
  "Srv profile para as marcadas" aplicam o mesmo perfil a todas as ONUs marcadas, no lugar da
  sugestão do backup.

### Corrigido

- **⚡ Scripts mostrava scripts de todos os fabricantes com a Huawei selecionada.** Ao abrir o
  painel, a carga sem filtro podia chegar depois da filtrada e sobrescrevê-la. Agora só a resposta
  mais recente vale, e a lista é filtrada pelo fabricante selecionado.
- **Aba ONU usa o terminal já aberto na OLT.** A OLT recusa um segundo login do mesmo usuário,
  então, com o terminal aberto, a busca e o provisionamento falhavam. Agora, havendo uma aba
  conectada na OLT, os comandos vão por ela (enviados e lidos pelo WebSocket da aba) e o operador
  vê tudo no terminal. Sem terminal aberto, o servidor conecta sozinho. Endpoint novo
  `onu-prov/registrar/` para a auditoria.
- **Aba ONU: "Resource shortage" ao buscar as ONUs.** A sessão de provisionamento saía com um
  `quit` só, o que não fazia logout no modo config, e as VTYs da OLT ficavam presas. Agora ela
  manda `quit` até a OLT encerrar a sessão, e a recusa aparece como "VTYs ocupadas".
- **⚡ Scripts não identificava o fabricante.** O fabricante vinha do nome do acesso ("OLT HU
  SENTO SE" ficava sem fabricante). Agora vem do Modelo cadastrado. Com OLT Huawei, o menu SCRIPT
  mostra "Provisionar ONU (único)" e "Provisionar ONUs em massa", que abrem a aba ONU.

### Alterado

- `olt_pon.executar`: a conexão (proxy/OpenVPN + Paramiko) foi para `olt_pon.conectar`/`desconectar`,
  reaproveitada pelo provisionamento. O comportamento é o mesmo.

---

## [Não publicado] — 2026-10-28 (💡 Comandos úteis: FiberHome)

### Adicionado

- **💡 Comandos úteis do terminal: OLTs FiberHome.** Duas famílias novas, `fiberhome_5k`
  (AN5516, RP1000/1200/1800 — identificada pelo cadastro) e `fiberhome_6k` (AN6000). Leitura:
  ONUs online, uptime, última queda, sinal óptico por ONU e por PON, MAC por VLAN/placa/ONU,
  CPU, alarmes, IP privado dos cards. Grupos **⚠** com configuração (autorizar/remover ONU,
  PPPoE e bridge, uplink/LAG, gerência/SNMP/syslog, usuários da CLI, backup/restore FTP,
  placas, distância da PON): título laranja e o ▶ pede confirmação. Campos novos `{usuario}`,
  `{senha}`, `{tipo_onu}`, `{placa}`, `{arquivo}`. `docs/terminal_ssh.md`.
- **Sub-menu de versão FiberHome: 5500 ou 6k.** Com uma OLT FiberHome aberta, o painel mostra
  os botões "AN5516 · 5500 | AN6000 · 6k" e lista só os comandos da versão escolhida (fica salvo
  por host). No seletor "Tipo" a FiberHome aparece uma vez só.
- **FiberHome 6k: "Alterar distância da PON" não aparecia.** O `set pon_distance` (via `cd card`)
  estava na 5500; agora fica no 6k, como na lista da equipe, num grupo próprio
  "⚠ Distância da PON" em cada versão. O filtro da 💡 passou a ignorar acento ("distancia").
- **💡 Comandos úteis: FiberHome organizada por assunto e filtro de assunto.** Cada assunto
  (Sistema, Placas, ONU — consulta, sinal óptico, autorizar/remover, PPPoE/bridge, Wi-Fi/TR-069,
  PON, MAC/L2, Uplink/LAG, Gerência/SNMP, Usuários, Backup/firmware) num grupo só, leitura
  primeiro e configuração depois — o ⚠ agora fica no comando, não num grupo separado. Chips no
  topo do painel ("Todos" + um por assunto) mostram só o assunto escolhido, em qualquer família.

## [Não publicado] — 2026-10-28 (Sala Virtual: remover atendente e conversa privada)

### Adicionado

- **Sala Virtual: clicar no card de um atendente abre um menu.** "Conversa privada" isola os
  dois — só eles se ouvem, a sala não escuta e eles não escutam a sala (o microfone deixa de ser
  enviado a quem está fora do par); faixa roxa no topo para voltar. "Remover da sala" (só
  Administrador/Consultor) derruba o atendente, avisa a sala e o impede de voltar por 2 minutos.
  Vale no painel do menu lateral (o usado no dia a dia) e na página `/atendimento/sala/`.
  `docs/ATENDIMENTO.md`.

## [Não publicado] — 2026-10-27 (Terminal SSH no celular)

### Corrigido

- **Terminal SSH no celular: teclado cobria o prompt e a tela travava.** Depois do primeiro
  comando o teclado virtual ficava na frente da saída, a página não subia mais e tocar no
  terminal não reabria o teclado. A página agora ocupa só a área visível (`visualViewport` →
  `--app-h`/`--app-top`, `interactive-widget=resizes-content`) e o prompt fica acima do teclado;
  arrastar rola o histórico em vez de reabrir o teclado; tocar com o campo já focado (teclado
  fechado pelo "voltar" do Android) reabre o teclado; digitar volta o terminal para o fim.
- **Terminal SSH no celular: depois de um tempo parava de digitar e o botão ⌨ não fazia nada.**
  O campo escondido do teclado voltava a ficar `readonly` 200 ms após perder o foco mesmo quando
  já tinha recebido o foco de novo — teclado aberto, nenhuma tecla chegava ao terminal.
  `docs/terminal_ssh.md`.

## [Não publicado] — 2026-10-27 (Envio de imagem no atendimento travando)

### Corrigido

- **Atendimento: envio de imagem ficava girando por mais de um minuto.** O servidor gravava a
  mensagem em milissegundos; a demora era subir o print colado (PNG sem compressão, 894 KB →
  1,2 MB em base64) por um link com perda. Agora a imagem acima de 200 KB vira JPEG 0.85 de até
  2048 px no navegador antes de enviar (o mesmo print cai para ~190 KB) e o botão mostra o % de
  upload. Novo `/var/log/nginx/crm_timing.log` com tempo total × tempo no gunicorn das APIs do
  atendimento. `docs/ATENDIMENTO.md`.

## [Não publicado] — 2026-10-27 (Busca de empresas pelo transporte)

### Adicionado

- **Documentação de Rede → Empresas: busca pelo transporte.** O campo de busca só olhava nome e
  CNPJ da empresa; agora acha também pelo nome/ID/VLAN/observação da L2VPN marcada e pelo
  rótulo/circuito/observação dos enlaces de transporte (ex.: `P2PJNAXSNP`, observação da VPLS
  3625, lista a CLARO NORTAO). A linha mostra os transportes que bateram e, ao abrir a empresa,
  o detalhe vem filtrado só com eles (link "mostrar todos" volta a lista inteira).
  `l2vpn_empresas_cliente` devolve `termos`; `docs/topologia_l2vpn.md`.

## [Não publicado] — 2026-10-27 (Gerador de CGNAT MikroTik v6/v7)

### Adicionado

- **Gerador de CGNAT para MikroTik dentro do CRM**, no lugar do site da Redes Brasil. Informa o bloco
  público e o privado (ex.: `131.100.240.192/29` + `100.64.0.0/23`), escolhe RouterOS v6 ou v7 e
  sai o script (netmap TCP/UDP com faixa de portas por cliente, ICMP e fallback sem porta) e a
  tabela IP privado → IP público + portas, com busca por `IP público:porta`. A saída v6 é idêntica
  à da Redes Brasil para o exemplo (64 clientes por IP, 1008 portas). Tela em Ferramentas →
  **Gerador CGNAT MikroTik** e aba **CGNAT** no ⚡ Scripts do terminal web, que cola o script no
  equipamento. Ao gerar para um cliente, o `.rsc` e o `.csv` de mapeamento entram nos Documentos
  dele. Valida CIDR, blocos trocados/sobrepostos e portas insuficientes. Ver
  `docs/cgnat_mikrotik.md`.

## [Não publicado] — 2026-10-27 (Topologia: enlace reto ao arrastar)

### Corrigido

- **Arrastar um node deixava o enlace torto.** A grade de 20 px não alinhava com vizinhos fora
  dela (vindos do draw.io, criados sem grade), e a linha centro-a-centro ficava inclinada por
  poucos pixels. Agora há um ímã: perto (12 px de tela) do x/y do vizinho do enlace, o node
  encosta no eixo e a linha sai reta — vale para node único, grupo e dobra de waypoint. Alt
  segurado desliga. `static/js/topo_main.js` (`_alinharVizinhos`), `docs/topologia.md`.

## [Não publicado] — 2026-10-27 (WinBox Web não renderizava)

### Corrigido

- **WinBox Web voltou a mostrar a tela.** A página abria e ficava em "Conectando"/tela preta (visto
  no acesso 1226), mesmo com o WinBox já conectado ao equipamento no servidor. O ajuste automático de
  tamanho feito logo ao conectar travava o x11vnc quando ele rodava com `-threads`, e nenhum quadro
  chegava mais ao navegador. O `-threads` saiu. O resize ao vivo funciona, e a latência passa de
  ~24 para ~29 ms. Ver `docs/winbox_vnc.md`.

## [Não publicado] — 2026-10-26 (credenciais também em Excel)

### Adicionado

- **E-mail de credenciais agora leva também uma planilha Excel, pronta para restaurar.** Além do PDF,
  o envio a cada 2 dias anexa `credenciais_AAAAMMDD.xlsx`: uma aba por cliente no formato do
  "Importar Excel" dos acessos, uma aba "Todos" para consulta e um índice oculto. Para restaurar,
  basta enviar o arquivo inteiro no "Importar Excel" do cliente: a aba certa é escolhida sozinha.
  Testado contra o banco: os 1530 acessos dos 42 clientes voltam iguais. Ver
  `docs/envio_credenciais_email.md`.

### Corrigido

- **Importar Excel de acessos:** RDP virava SSH e "Telnet" virava "TELNET"; acessos com o mesmo nome
  e host/credencial diferentes eram pulados; e a planilha agora também traz IPv6 e porta WinBox.

## [Não publicado] — 2026-10-26 (terminal: apagar comando longo)

### Corrigido

- **Terminal: apagar um comando grande não deixa mais o pedaço sobrando na tela.** No Huawei (VRP),
  quando o comando quebrava de linha e era apagado com Backspace, o equipamento apagava de verdade,
  mas a tela travava no começo da linha de baixo e o resto do comando continuava aparecendo. O VRP
  apaga com "cursor para a esquerda", que não sobe de linha no terminal; agora o CRM converte para
  um backspace que volta para a linha de cima. Vale para o terminal, o link externo e o modal SSH.
  Ver `SISTEMA.md` (Apagar comando longo que quebrou de linha).
- **Terminal: redimensionar a janela no meio de um comando não bagunça mais a linha.** Maximizar ou
  diminuir a janela com um comando digitado fazia o xterm redistribuir a linha na largura nova,
  mas o equipamento (o VRP ignora o resize) continuava apagando pela conta dele: sobrava pedaço
  do comando na linha de cima ou de baixo. Agora a linha do prompt é reescrita na largura nova,
  com o cursor no mesmo ponto. O "voltar várias colunas" do VRP (`ESC[nD`, usado no Ctrl+U e na
  edição no meio da linha) também passou a subir de linha.
- **Terminal: maximizar a janela deixa o prompt no rodapé.** Com a janela menor e pouco histórico
  (sessão recém-aberta ou depois do LIMPAR), ao maximizar o xterm completava a tela com linhas
  vazias embaixo e o prompt ficava no meio. Agora, se o cursor estava na última linha, as linhas que
  faltam entram no topo e o prompt continua colado embaixo (vale também ao abrir/fechar o painel do
  Agent). Programas de tela cheia (vim, top) não são afetados.

## [Não publicado] — 2026-10-26 (backup MikroTik com export travado)

### Corrigido

- **Backup MikroTik não se perde mais quando o `/export` trava no meio.** O "BGP - CENTRAL" e o
  "BORDA - CGNAT" (CCR1036, RouterOS 6.49.18) passaram de ~2 s para **182 s** por backup e
  gravavam "Backup vazio": o `/tool graphing` travou no equipamento, o export emudecia ali e o CRM
  esperava 120 s e jogava fora os 26 KB que já tinham chegado. Agora o que chegou é mantido, o
  resto vem seção a seção e só a parte travada fica de fora, com `# AVISO CRM` no arquivo e
  "Backup realizado com aviso" no log. Os dois voltaram a ter backup completo, em **44–48 s**.
  Vale para todo MikroTik. O travamento em si é do RouterOS (reboot ou mexer no graphing do
  equipamento). Ver `docs/backup_automatico.md`.

## [Não publicado] — 2026-10-26 (💡 comandos úteis no terminal)

### Adicionado

- **Terminal: lâmpada 💡 com os comandos úteis do equipamento.** O botão **💡 Comandos** (ou
  `Ctrl+Shift+L`) identifica o equipamento da aba ativa pelo cadastro (fabricante e modelo) e
  lista os comandos de verificação daquela família: sistema, interfaces, sinal óptico, L2,
  roteamento e ONU. Cobre Huawei (VRP e OLT), Datacom (switch e OLT), Cisco IOS/NX-OS, Juniper,
  MikroTik, ZTE (C300 e TITAN), Raisecom, Linux e Proxmox. A porta é preenchida uma vez e sugere as
  interfaces do último backup. **Inserir** digita sem Enter e **▶** executa. Só comandos de
  leitura. Cada comando mostra se já foi conferido ao vivo (✓) ou se é só a sintaxe do fabricante
  (○). Equipamento sem catálogo mostra um seletor de tipo. Ver `docs/terminal_ssh.md`.
- **Datacom: `show interface link` no topo de Interfaces** (switch e OLT), marcado como conferido
  com a confirmação da equipe.

## [Não publicado] — 2026-10-26 (Agent NOC: interfaces e sinal óptico Raisecom)

### Adicionado

- **Agent NOC entende switches Raisecom (ROS).** Listagem de interfaces (`show interface
  description` / `brief`) e sinal óptico por porta (`show transceiver ddm tengigabitethernet 1/1/1`),
  conferidos ao vivo em dois RAX711. O agente corrige sozinho o nome abreviado da porta (`TGE1/1/1`),
  que o ROS não aceita no DDM, e marca cada interface como física, sub-interface ou lógica. Quando a
  porta não devolve valores, explica o motivo (DDM desligado no switch ou módulo sem diagnóstico) em
  vez de parecer fibra rompida. Ver `docs/agent_noc.md`.

### Corrigido

- **SSH da plataforma desliga a paginação na Raisecom** (`terminal page-break disable`), como já
  fazia no Huawei. A saída longa parava no `--More--` e voltava cortada.

## [Não publicado] — 2026-10-26 (lista de conversas se ressincroniza sozinha)

### Corrigido

- **Atendimento: lista de conversas parava ou ficava vazia até dar F5.** A lista só era refeita
  quando chegava evento pelo WebSocket. Quando a conexão morria em silêncio (PC suspenso, troca de
  rede), as abas Assumidos/Abertos/Em Andamento ficavam paradas. Agora a lista é buscada de novo
  ao voltar para a aba, quando a rede volta e a cada minuto sem atualização com a aba à vista. O
  WebSocket da lista deixou de ser derrubado e reaberto a cada refresh (eventos se perdiam nesse
  intervalo), e o scroll da aba visível é mantido. Ver `docs/ATENDIMENTO.md`.

## [Não publicado] — 2026-10-25 (painel de tarefas só com as do usuário)

### Corrigido

- **Painel "Tarefas a concluir" voltou a mostrar só as suas tarefas.** A mudança de 23/10 listava
  todas as pendentes sem responsável da instância, então apareciam tarefas de outros atendentes.
  Agora entram só as tarefas em que você é responsável e as pendentes que você criou e ainda estão
  sem responsável. Ver `docs/TAREFAS.md`.

## [Não publicado] — 2026-10-25 (console de VM do Proxmox renderiza)

### Corrigido

- **Acessos → web: console de VM do Proxmox (noVNC) abria em branco.** O noVNC do Proxmox 1.7
  carrega o app por `import UI from "/novnc/app.js"` num `<script type="module">` inline, que o
  proxy não reescrevia — o navegador pedia o arquivo na raiz do CRM (404). Agora imports absolutos
  em scripts inline ganham o prefixo do proxy. O proxy da WebSocket também passou a responder os
  pings do equipamento (o pong era montado e não era enviado). Ver `docs/proxy_web_acessos.md`.

## [Não publicado] — 2026-10-23 (painel de tarefas mostra pendentes)

### Corrigido

- **Painel "Tarefas a concluir" mostra as pendentes.** O painel flutuante listava só tarefas em
  que o usuário era responsável — e atribuir alguém já passa a tarefa para Em Andamento, então na
  prática só apareciam as em andamento. Agora entram também as Pendentes sem responsável da
  instância, marcadas "sem responsável"; o ✓ conclui e registra quem concluiu como responsável.
  Ver `docs/TAREFAS.md`.

## [Não publicado] — 2026-10-23 (grade de IPs atualiza ao documentar)

### Corrigido

- **IP documentado aparece na grade na hora.** Na documentação de rede, documentar um IP clicando
  na grade da sub-rede salvava, mas a célula continuava "livre" até recarregar a página — e por
  isso o mesmo IP chegava a ser cadastrado mais de uma vez. Salvar ou excluir um IP agora
  recarrega as grades abertas. Ver `docs/ipam.md`.

## [Não publicado] — 2026-10-23 (fluidez do WinBox Web)

### Alterado

- **WinBox Web mais leve e mais rápido de responder.** Medido no Cgnat AFL (Startnet, via proxy):
  CPU e número de sessões não eram o problema (container ~60% ocioso, 1–2 sessões no pico). O que
  pesava era a rede e o formato da imagem. Três ajustes: (1) o túnel SSH até o proxy agora desliga o
  Nagle em toda conexão do pool, e uma rajada de 3 mensagens pequenas caiu de 84 para 50 ms; (2) o
  WinBox passa a usar imagem sem perdas no lugar de JPEG, e o quadro inteiro caiu de 80 para 25 KB
  (WinBox 3) e de 109 para 70 KB (WinBox 4), com texto mais nítido; (3) o x11vnc confere a tela a
  cada 5 ms, e a resposta à tecla caiu de 37 para 29 ms (mediana). Navegador e RDP continuam em
  JPEG. Ver `docs/winbox_vnc.md`.

## [Não publicado] — 2026-10-23 (auditoria de troca de senha no cadastro do host)

### Adicionado

- **Registro de troca de usuário/senha no cadastro do host.** Toda gravação que muda o usuário,
  a senha ou a senha ADM de um acesso passa a ser registrada: pelo Editar Acesso, pela troca de
  senhas em massa ou pelo Django admin. O registro guarda quem alterou, quando, o IP, a origem e
  os campos que mudaram. As senhas em si nunca são gravadas, só o login antigo → novo. O
  histórico aparece no modal de auditoria do host, acima das sessões, e na tela de auditoria do
  cliente, na tabela "Alterações de credenciais no cadastro". Caso de origem: o backup do Cgnat
  AFL (Startnet) passou a falhar por senha e o CRM não tinha como dizer se ela havia sido trocada
  no cadastro. Ver `docs/AUDITORIA_ACESSOS.md`.

## [Não publicado] — 2026-10-23 (automação BGP unificada entre caixas com iBGP)

### Adicionado

- **Automação de community unificada para caixas de borda ligadas por iBGP.** Quando o cliente
  tem duas (ou mais) caixas Huawei com o mesmo AS, iBGP entre elas e o mesmo padrão de
  community, a tela de Automação BGP de qualquer uma delas passa a mostrar o conjunto: os
  circuitos das duas (cada um com a caixa onde está a sessão) e os prefixos com a intenção que
  vale de fato em cada circuito. Ao escolher "prefixo → circuito → ação" uma vez, a mesma lista
  de communities é escrita na policy local do prefixo em todas as caixas que o originam. Assim
  a community aplicada num lado tem efeito no circuito do outro. Quando o prefixo só sai por uma
  caixa, o comando `peer … advertise-community` do iBGP é acrescentado se faltar. Prefixos em
  que uma caixa carimba algo que a outra ignora saem como **divergentes**, com o botão
  **sincronizar**. Há a opção "Ver só esta caixa". Caso de origem: GREEN TELECOM (BRAS CARMO +
  BRAS PATOS), onde o "c-02 com 2 prepends" de CARMO não valia porque o c-02 está em PATOS. Ver
  `docs/bgp_automacao.md`.
- Parser Huawei passa a ler `peer X advertise-community`.

## [Não publicado] — 2026-10-23 (abrir tarefa pelo comentário interno, concluir pelo painel)

### Adicionado

- **Concluir tarefa pelo painel fixo.** Cada item do painel "Suas tarefas a concluir" tem um botão
  ✓ (com confirmação) que marca a tarefa como concluída e a tira da lista na hora.

### Corrigido

- **"abrir tarefa" no comentário interno do atendimento criava tarefa sem dono.** A tarefa era
  criada no cliente do grupo, mas sem responsável, então não aparecia no painel de ninguém. Agora
  quem escreveu o comentário vira autor e responsável, e o texto depois do comando vira o título
  ("abrir tarefa: trocar a ONU do poste 12"), sem depender da IA. Ver `docs/TAREFAS.md`.
- **O primeiro "criar tarefa" depois da entrega não criou nada:** o worker `celery-atendimento-ia`,
  que executa essas ações, não tinha sido reiniciado e rodava o código antigo. Reiniciado; a
  tarefa do chamado #1970 foi recriada.

## [Não publicado] — 2026-10-23 (painel de tarefas do responsável)

### Adicionado

- **Painel "Suas tarefas a concluir" no canto inferior esquerdo, em toda página.** Atendente ou
  administrador responsável por tarefa em aberto vê a lista, com atrasadas primeiro, cliente,
  prazo e prioridade, até concluir (o cliente não vê). Não escurece a tela e pode ser
  **minimizado** numa pílula "Tarefas N", que continua minimizada ao trocar de página e reabre
  sozinha quando chega tarefa nova. Cada item abre direto a aba Tarefas do cliente
  (`?aba=tarefas`). Dá para **arrastar** o painel (pelo topo) ou a pílula para onde quiser: a
  posição fica guardada no navegador e vale em todas as páginas; duplo clique no título volta ao
  canto. Ver `docs/TAREFAS.md`.

## [Não publicado] — 2026-10-23 (restart do daphne não derruba WebSockets por 90 s)

### Corrigido

- **Cada restart do daphne deixava chat, SSH, proxy e console fora do ar por ~90 s** (143 erros 502
  em 22/10). O daphne ignora o SIGTERM com WebSockets abertos e o systemd esperava o limite padrão
  antes de matá-lo. A unidade agora tem `TimeoutStopSec=10` (ver `INSTALACAO.md`).
- **`gunicorn.service`: `ANSIBLE_REMOTE_TEMP` não era aplicado** — faltava fechar a aspa e o
  systemd ignorava a linha. Corrigido em `/etc/systemd/system/gunicorn.service`.

## [Não publicado] — 2026-10-23 (console do Proxmox para de cair)

### Corrigido

- **Acessos → web: console do Proxmox caía a cada ~10 s** ("Disconnecting... (Detecting
  migration...)" e tela preta). O socket da WebSocket com o equipamento mantinha o timeout de 10 s
  da conexão, e qualquer pausa sem saída derrubava a sessão. Agora o timeout vale só para conectar
  e fazer o upgrade. Ver `docs/proxy_web_acessos.md`.

## [Não publicado] — 2026-10-23 (L2VPN por switch abre na hora)

### Corrigido

- **Documentação de Rede → L2VPN: abrir um switch demorava até ~11 s.** O detalhe monta o mapa de
  identidade (loopback/LSR-ID) de todos os acessos do cliente, e esse cache expirava a cada 6 h e
  era lido acesso por acesso. Agora é chaveado pelo backup (imutável), lido em lote (1 query +
  1 `get_many`) e aquecido logo após cada coleta: o detalhe responde em ~0,03 s no cliente de
  254 acessos. A lista de switches e os peers sugeridos do "Clonar" usam o mesmo lote. Ver
  `docs/topologia_l2vpn.md`.

## [Não publicado] — 2026-10-22 (WinBox Web acompanha o tamanho da janela + WinBox 4.4)

### Corrigido

- **WinBox Web: ampliar a janela deixava a imagem borrada.** A sessão nascia com o tamanho do painel
  e, ao ampliar, o noVNC só esticava a imagem. Agora o Xvfb nasce do tamanho do monitor e a área
  visível (recorte do x11vnc + margens do Openbox) acompanha a janela em tempo real, voltando a
  1:1 em ~3 s. Zoom do navegador também conta. Ver `docs/winbox_vnc.md`.

### Alterado

- **WinBox 4 atualizado de 4.2 para 4.4** (build de 14/09/2026) e rótulo "Web 4.4" na escolha do
  Acessar. Binário gitignored: baixar e extrair em `static/winbox4/` em outro servidor.

---

## [Não publicado] — 2026-10-22 (Fechar atendimento só por comentário interno)

### Alterado

- **Atendimento: pedido de fechamento só vale em comentário interno.** "Fechar atendimento" (e
  variações) vindo do grupo do WhatsApp ou da caixa normal do chat não encerra mais o chamado — é
  conversa com o cliente, e foi assim que o #1978 fechou sem ninguém pedir. O gatilho de abrir
  tarefa continua nos três caminhos. Ver `docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-10-22 (Chamado fechava sozinho em conversa normal)

### Corrigido

- **Atendimento: chamado #1978 fechou sem ninguém pedir.** O atendente escreveu "estou finalizando
  uma janela de atendimento e já vejo isso com você" (falando de outro atendimento) e o gatilho de
  fechamento da IA encerrou o chamado: `_pede_fechamento_de_chamado` comparava pedaços de palavra
  (`'finaliza'` dentro de `'finalizando'`) e aceitava o alvo em qualquer ponto da mensagem. Agora
  compara palavras inteiras, só aceita o verbo como pedido (infinitivo/imperativo; nada de
  gerúndio, "fechamento" ou "concluímos") e exige o alvo colado ao verbo na mesma frase ("fechar o
  chamado", "ticket resolvido, pode encerrar"). Ver `docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-10-22 (Nota interna "fechar atendimento" não fechava)

### Corrigido

- **Atendimento: "fechar atendimento" na nota interna não fechava o chamado.** O gatilho
  disparava, mas a task da IA caía na fila padrão do Celery, cujo worker roda com concurrency 1, e
  ficava parada atrás de uma varredura AmpScan de vários minutos. As ações da IA do chat (fechar
  chamado, abrir tarefa, responder nota interna/Tomichinho) passaram para a fila `atendimento_ia`,
  com worker próprio (`celery-atendimento-ia.service`). Ver `docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-10-22 (Terminal preto depois de reconectar)

### Corrigido

- **Terminal: tela preta com a saída "escondida".** O comando rodava no equipamento e a resposta
  chegava, mas a tela continuava preta; ao clicar em "↻ Reconectar" a saída aparecia acima. A
  causa foi o renderizador WebGL ligado em 20/10, que em algumas GPUs/drivers parava de pintar. O
  terminal voltou a usar o Canvas, como antes, e redesenha a tela ao voltar para a aba do
  navegador. Visto pelo Márcio no SW3-PE-JAPURANA-CEM-01 (Startnet). Ver `docs/terminal_ssh.md`.

---

## [Não publicado] — 2026-10-22 (Documentos abrem num modal)

### Adicionado

- **Cliente › Documentos: pré-visualização no modal.** O olho (e o nome do arquivo) agora abre o
  documento num modal em vez de outra aba. Imagem, PDF, vídeo e áudio usam o leitor do navegador;
  texto/config/log/json/xml aparecem como texto; Excel (.xlsx, com uma aba por planilha), Word
  (.docx), PowerPoint (.pptx, texto dos slides), LibreOffice (.odt/.ods/.odp), CSV, Markdown e
  zip/tar são convertidos no servidor. Formatos antigos (.doc/.xls/.ppt) e binários mostram aviso
  com botão de download. Ver `docs/documentos_preview.md`.

---

## [Não publicado] — 2026-10-21 (Containers do IPAM dentro do bloco pai)

### Corrigido

- **Documentação de Rede › Endereço IP: containers soltos na raiz.** Os blocos /24 criados pela
  análise de backup ficavam sem pai e apareciam como várias redes avulsas abaixo do
  `198.18.0.0/15`, em vez de dentro dele. Agora todo prefixo criado entra na árvore do bloco que o
  contém, e uma migração corrigiu os já cadastrados (228 prefixos, em todos os clientes). As
  sub-redes ligadas ao bloco de cima, quando existe um container mais específico para elas,
  passaram para dentro desse container.

---

## [Não publicado] — 2026-10-21 (Sinal antes × depois em quedas longas)

### Corrigido

- **Agent NOC: comparação de sinal em rompimento de vários dias.** A `zabbix_comparar_sinal`
  olhava só 3 dias para trás. Numa queda mais longa, a janela já começava sem luz, o ANTES saía
  "sem leitura" e o relatório dizia "histórico expirado", mesmo com o Zabbix guardando o
  histórico. Agora a janela recua sozinha (até 90 dias) até achar o sinal de antes da queda.
  O trecho que o history não alcança é completado com as médias horárias (trends). No caso
  COTRIGUAÇU ↔ JAPURANA, o horário da queda também saiu corrigido: era 14/10 19:21, e não
  18/10 10:36, que era só o começo da janela.

---

## [Não publicado] — 2026-10-21 (Aba Transportes)

### Adicionado

- **Sub-aba Transportes em Documentação de Rede.** Todo enlace marcado como **Transporte** no
  painel do enlace da Topologia aparece ali, de todos os mapas e sem repetir os enlaces que se
  repetem nos sub-mapas. A tabela mostra as pontas A/B com porta e IP, a velocidade e a VLAN.
  Em cada enlace dá para selecionar a **empresa que faz o transporte** (já cadastrada ou nova),
  mais circuito/contrato e observação. A empresa passa a mostrar também os enlaces que transporta,
  na sub-aba Empresas. Modelo `TransporteEnlace` (migração `clientes/0123`). Detalhes em
  `docs/topologia_l2vpn.md`.

---

## [Não publicado] — 2026-10-21 (L2VPN como transporte de empresa)

### Adicionado

- **L2VPN marcada como transporte de uma empresa.** Em Documentação de Rede → L2VPN, cada
  serviço ganhou a coluna **Empresa** com o botão "Marcar transporte". Ali você escolhe uma empresa
  já cadastrada ou cria uma nova na hora. A nova sub-aba **Empresas** lista as empresas do cliente.
  Ao clicar numa delas aparecem todas as L2VPN associadas, com switch, VLAN, MTU, com qual peer
  cada uma fecha (já resolvido para o host do outro lado) e as interfaces. Serviço que sumiu do
  backup continua listado, com aviso. Modelos `L2vpnEmpresa`/`L2vpnTransporte` (migração
  `clientes/0122`). Detalhes em `docs/topologia_l2vpn.md`.

---

## [Não publicado] — 2026-10-21 (IPAM: livres nos blocos do backup)

### Corrigido

- **"Blocos livres" voltou a funcionar nos prefixos criados pelos backups.** O import cria uma
  sub-rede `Bloco <cidr> (auto)` igual ao /24, e ela era contada como ocupando o bloco inteiro
  ("0 endereços livres" no `198.18.104.0/24` da Sartor). Agora, quando há sub-redes mais
  específicas dentro, ela é tratada como contêiner no seletor de livres, nos gaps e nas
  subdivisões do prefixo. Detalhes em `docs/ipam.md`.

---

## [Não publicado] — 2026-10-21 (Gerador de senha sem símbolos)

### Alterado

- **O gerador de senha não usa mais símbolos.** O 🎲 dos modais de acesso, o gerador da Troca de
  Senha em Massa e a senha sugerida pelo backend geram 16 caracteres só com letras e números,
  sempre com maiúscula, minúscula e número. Senha com `$`, `&`, `*` dava problema para digitar no
  CLI do equipamento. Detalhes em `docs/frontend_acessos.md`.

---

## [Não publicado] — 2026-10-20 (Auditoria de terminal: senhas mascaradas)

### Segurança

- **Senha não fica mais crua na auditoria de comandos nem no transcript.** A troca de senha dos
  NE8000 da Sartor deixou as senhas nova e antiga legíveis no histórico. Agora vira `******`
  a resposta a prompt de senha (`Password:`, `Please enter old password:`...), o valor depois de
  `password`/`secret`/`authentication-key`/`password=` e da community SNMP, e a senha cadastrada
  nos acessos do cliente. A digitação com Tab (`pa\ti i\tSENHA`) é coberta lendo o eco do
  equipamento.
- **Registros antigos limpos** com `python manage.py mascarar_senhas_auditoria`. Em 20/10/2026
  foram 510 comandos e 1529 transcripts.

Detalhes em `docs/AUDITORIA_ACESSOS.md`. Testes: `clientes/tests_auditoria_mascara.py`.

---

## [Não publicado] — 2026-10-20 (Topologia: conexão traçada ponto a ponto e transportes)

### Adicionado

- **Traçar uma conexão pelo mapa.** Puxar da âncora de um host e soltar no vazio não descarta mais
  a conexão: o ponto vira a primeira dobra e a linha segue o mouse. Cada clique no mapa marca outra
  dobra e o clique num host fecha o enlace com esse caminho. Clicar na âncora sem arrastar também
  começa o traçado. `Backspace` desfaz a última dobra, `Esc` cancela, e arrastar no vazio continua
  movendo o mapa para alcançar um host fora da tela.
- **Conexão de transporte.** O painel da conexão tem a caixa **Transporte**: a linha passa a ser
  magenta (`#ff2e97`), por cima da cor da interface, e entra na legenda.
- **Botão "Transportes" na barra.** Esmaece todo o resto e deixa acesos só os enlaces de transporte
  e os hosts nas pontas deles. Clicar de novo volta ao normal. Sem transporte marcado, só avisa.

Detalhes em `docs/topologia.md`. Teste de navegador: `clientes/tests_topologia_rota_navegador.py`.

---

## [Não publicado] — 2026-10-20 (Terminal SSH: busca, copiar/colar, atalhos)

### Adicionado

- **Busca no histórico do terminal.** `Ctrl+Shift+F` ou **🔍 Buscar** abre uma barra com contador,
  próximo/anterior, maiúsculas e regex. Todas as ocorrências ficam destacadas. O histórico subiu
  para 20 mil linhas, então um running-config inteiro cabe e pode ser buscado.
- **Copiar e colar como num terminal de verdade.** `Ctrl+C` com seleção copia (sem seleção continua
  sendo `^C`). `Ctrl+Shift+C/V` também funcionam. Selecionar já copia (como no PuTTY), e o botão
  direito copia ou cola. Colar mais de uma linha pede confirmação mostrando o host e as linhas.
- **Atalhos de teclado.** `Alt+1…9` e `Ctrl+Shift+←/→` trocam de aba. `Ctrl+Shift+D` divide a tela,
  `Ctrl+Shift+O` alterna a orientação e `F6` troca de metade. `Ctrl +/-/0` muda a fonte e
  `Ctrl+Shift+K` limpa a tela. `F1` (ou **⌨ Atalhos**) lista os atalhos e as preferências.
- **Tela dividida redimensionável.** A divisa entre as metades pode ser arrastada (duplo clique volta
  ao meio). Um botão alterna entre lado a lado e um em cima do outro. Tamanho e orientação ficam
  salvos no navegador.

### Alterado

- **Renderização por GPU (WebGL)** nas primeiras 10 abas, com troca automática para Canvas se o
  contexto cair ou o navegador não tiver WebGL. Saída grande rola mais leve. *(Removido em
  22/10/2026: deixava a tela preta em GPUs reais.)*

Detalhes em `docs/terminal_ssh.md`. Arquivo novo fora do git: `static/js/xterm-addon-search.min.js`.

## [Não publicado] — 2026-10-20 (Topologia: busca de host)

### Adicionado

- **Busca de host na topologia.** A lupa na barra (ou Ctrl+F / "/") abre um campo que aceita nome,
  IP ou função. Escolher um resultado leva o mapa até o host, que fica selecionado e com o anel
  piscando. Host que está dentro de um grupo leva até o ícone do grupo. Detalhes em
  `docs/topologia.md`.

## [Não publicado] — 2026-10-20 (Topologia: caneta)

### Adicionado

- **Caneta na topologia.** O botão de lápis na barra permite rabiscar por cima do mapa para ilustrar.
  Clicar de novo apaga tudo. O rabisco acompanha zoom e pan, não seleciona nem move nada, e nunca é
  salvo no diagrama. Detalhes em `docs/topologia.md`.

## [Não publicado] — 2026-10-20 (Topologia: rótulos de link)

### Corrigido

- **IP e interface sobrepostos em link com dobra.** Os rótulos das pontas seguiam a reta entre os
  dois nodes, ignorando os waypoints. Agora cada ponta usa o próprio trecho até a dobra. No mapa da
  Sartor, as sobreposições caíram de 25 para 10; as que sobram são de links diferentes chegando pelo
  mesmo lado.

### Alterado

- **IP fica logo abaixo da interface.** Em cada ponta do link, interface e IP formam um bloco único
  e alinhado, com a porta em cima e o IP embaixo, do mesmo lado da linha. Antes ficavam em lados
  opostos.

### Adicionado

- **Rótulos de link arrastáveis.** IP, interface e a caixa de banda/VLAN/cost podem ser arrastados.
  A posição fica salva no link (`rotulos`), e o painel do link tem o botão "Voltar rótulos à
  posição automática". Detalhes em `docs/topologia.md`.

## [Não publicado] — 2026-10-19 (Túneis: texto do modal OpenVPN)

### Corrigido

- **Modal "Novo Túnel OpenVPN" dizia que faixa ampla colide com outro cliente.** Desde 12/10 cada
  túnel tem tabela de rotas própria (1000+N) e dois clientes podem declarar a mesma faixa privada;
  o aviso agora diz isso. A única recusa que sobra é repetir rede entre túneis do mesmo cliente.
- **Modal já vem com todas as faixas declaradas** (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`,
  `100.64.0.0/10`, `198.18.0.0/15`) em vez dos /24 tirados dos acessos cadastrados.

## [Não publicado] — 2026-10-19 (Agent NOC: sinal antes × depois do rompimento)

### Adicionado

- **Agent NOC compara o sinal antes do rompimento com o atual** (tool `zabbix_comparar_sinal`).
  Acha sozinho o rompimento no histórico do Zabbix (RX em -40 dBm = sem luz) e devolve, ramo a
  ramo, o **SINAL DE RECEPÇÃO ANTES**, o **DEPOIS** (atual) e a **DIFERENÇA** (aumentou/diminuiu,
  em dB), com um resumo — no mesmo padrão do relatório manual do NOC. Funciona com as duas pontas
  do enlace numa chamada só. Detalhes em `docs/agent_noc.md`.

### Corrigido

- **Comparar sinal achava "sem DDM" em switch que tem DDM** (Guarantã ↔ Nova Santa Helena,
  SWITCH-HUAWEI-JURUENA). A busca exigia todas as palavras do pedido na descrição da porta
  ("nova santa helena" × `P2P-SW-NOVA-SANTA`) e o nome exato do host (`sw-hu-juruena`). Agora pega
  os itens em dBm do host pela unidade, larga as palavras do fim até casar e, se não achar, devolve
  as portas com RX para o agent tentar de novo.
- **Uma leitura isolada em -40 dBm não conta mais como rompimento**: o lado com só um soluço herda
  o horário do outro lado do enlace, em vez de mostrar um "rompimento" de 5 min em outra hora.

## [Não publicado] — 2026-10-19 (PDF do padrão de communities BGP)

### Adicionado

- **PDF das communities na Automação BGP** (Huawei). Botão **📄 PDF das communities** no card
  "Anúncios por community" gera, a partir do padrão descoberto no snapshot, um PDF dizendo a
  qual circuito/grupo global cada community pertence e o que ela aplica (anunciar, prepend,
  no-export, blackhole, bloquear, origem), com a legenda do padrão, divergências e as
  communities carimbadas em cada prefixo. Detalhes em `docs/bgp_automacao.md`.

## [Não publicado] — 2026-10-19 (Desativar usuário)

### Adicionado

- **Desativar/reativar o login de um usuário** em Sistema → Usuários. A conta desativada não
  entra mais (nem com a senha certa), quem estava logado cai no próximo clique e o token da API
  para; nada é apagado e o selo **Desativado** aparece na linha. Administrador alcança todos;
  Consultor, os usuários da própria instância. Detalhes em `docs/SEGURANCA.md`.

## [Não publicado] — 2026-10-14 (Hermes no Agent NOC do terminal)

### Corrigido

- **Aviso de cota do Hermes virava resposta.** Quando o modelo por trás do Hermes falha (ex.:
  Gemini no plano gratuito, `429 RESOURCE_EXHAUSTED`), o API Server dele responde 200 com um
  aviso para o terminal dele ("rate-limited … send /retry … Provider said: …"). O CRM agora
  reconhece esse aviso (`atendimento.ai.hermes_erro_provedor`) e trata como falha: no
  atendimento cai no fallback/erro registrado em vez de virar nota interna ou resolução de
  chamado; no Agent NOC mostra "❌ Hermes indisponível" sem gravar no histórico.

### Adicionado

- **Hermes Agent como provedor do Agent NOC no terminal web** (card Hermes em Sistema →
  Configurações → Agent NOC, com Testar conexão). Usa a URL/chave da Integração IA do
  atendimento. O Hermes ignora o function calling da API, então as ferramentas do CRM vão
  descritas no prompt e ele as pede em blocos ```` ```tool ```` — o CRM executa com a mesma
  aprovação de comandos de escrita. Grupos WhatsApp continuam no Claude com a chave de cada
  grupo.

## [Não publicado] — 2026-10-13 (Backup com Permission denied)

### Corrigido

- **Backup de alguns hosts falhando com `[Errno 13] Permission denied`** (ex. NUCLEO-UNIAO-2):
  8 pastas de `media/backups/` tinham sido criadas por `root` em backups rodados pelo shell, e o
  app (`www-data`) não gravava mais nelas. Dono corrigido com `chown -R www-data:www-data`; sem
  mudança de código. Diagnóstico e como testar sem repetir o problema em
  `docs/backup_automatico.md`.

## [Não publicado] — 2026-10-13 (Desativar host)

### Adicionado

- **Botão "Desativar host" no Editar Acesso**: o host continua cadastrado e acessível, mas deixa
  de gerar qualquer tentativa de backup — manual, agendado e a habilitação automática diária, que
  religava o backup de quem só tinha o checkbox desmarcado. No card ele aparece apagado com o
  selo "Desativado"; "Reativar host" no mesmo lugar devolve às rotinas com a configuração de
  backup preservada. Novo campo `Acesso.ativo` (migração `0120`). Detalhes em
  `docs/backup_automatico.md`.

## [Não publicado] — 2026-10-13 (RPKI "não disponível" intermitente)

### Corrigido

- **Alerta "Validação RPKI não disponível" que ia e voltava** (ex. CALLFRAN 45.228.38.0/24): o
  fallback do Cloudflare RPKI dava 404 (API extinta), então qualquer falha pontual do RIPE Stat
  marcava o bloco como `Unknown`. Fallbacks agora são os Routinator da LACNIC e do RIPE NCC, erro
  HTTP do RIPE Stat também usa o fallback, e quando nenhuma fonte responde o bloco mantém o
  último status conhecido. Detalhes em `docs/RPKI_IRR.md`.

## [Não publicado] — 2026-10-12 (Template de backup OLT VSOL)

### Adicionado

- **Template "Backup OLT VSOL"** (`enable` + `terminal length 0` + `show running-config`) com executor próprio
  (`_executar_comandos_vsol`): responde ao `Login:/Password:` interno da CLI, entra no `enable`
  com a senha ADM do acesso (ou a do login) e segue o `--More--`. Ativado pelo nome do template,
  sem mexer nas OLTs FiberHome/CDATA cadastradas com modelo VSOL. Detalhes em
  `docs/backup_automatico.md`.

## [Não publicado] — 2026-10-12 (Túneis OpenVPN com rotas isoladas por cliente)

### Alterado

- **Rotas de cada túnel OpenVPN numa tabela própria** (`1000+N`), usada só pelo tráfego com a
  origem do túnel (`ip rule from 10.91.x.y`). A tabela main do servidor não tem mais nenhuma
  rede de cliente: o tráfego do próprio CRM vai pela internet, mesmo para IP dentro de uma faixa
  que algum cliente declarou. Quem instala é o unit `crm-ovpn-rotas@server-crm-N` (puxado por
  drop-in em toda `openvpn-server@`), não um `up` do OpenVPN — o `LimitNPROC=10` do unit dele barra
  o fork no container. Arquivos em `deploy/openvpn/`; redes em `/etc/openvpn/server/server-crm-N.rotas`.
- Clientes diferentes podem declarar a mesma faixa; a validação de conflito vale só entre
  túneis do mesmo cliente.
- Terminal SSH/Telnet, WinBox, WinBox Web/VNC, console WebSocket, proxy web, backup, scripts,
  diagnóstico PON, ping/porta/traceroute, Zabbix e exec do Agent conectam com a origem do túnel
  (`clientes/vpn_rota.py`: bind de origem ou relay local).

### Corrigido

- Hermes do atendimento (`http://198.18.1.2:8642/v1`) caía no túnel da Conecta ISP, que declara
  `198.18.1.0/24`, e recebia RST. Com a tabela main livre de redes de cliente, o CRM chega no
  Hermes pelo gateway do servidor (`eth0`), sem passar por VPN.

## [Não publicado] — 2026-10-11 (Hermes Agent no atendimento)

### Adicionado

- **Hermes Agent como provedor de IA do atendimento** (Configurações → Integração IA): URL do
  API Server, `API_SERVER_KEY` e modelo (`hermes-agent`). Usa a API compatível com a OpenAI;
  manda `X-Hermes-Session-Key: crm-<id do chamado>` para a memória do Hermes não misturar
  chamados. Timeout 90s (é agente, não modelo cru). Se o provedor escolhido falhar, cai nos
  outros que tiverem credencial salva.
- **`@hermes` (ou "tomichinho") em comentário interno**: a IA responde com outra nota interna,
  usando o histórico do chamado — nada sai pro WhatsApp. Se a nota pede ação
  ("Hermes, fechar o atendimento"), só a ação roda, sem resposta extra.
- Fechamento por IA ("Hermes, fechar o atendimento") usa o provedor configurado — com Hermes
  selecionado, é ele quem redige a resolução. Respostas do assistente em nota interna ficam
  fora da resolução de fallback.
- Botão **Testar conexão** do Hermes na Integração IA (testa com os valores digitados, sem salvar).
- Agent NOC (terminal) **não** foi alterado.

### Corrigido

- Comentário de template `{# … #}` em duas linhas aparecia como texto no topo da Integração IA
  (`{# #}` do Django é só de uma linha) — trocado por `{% comment %}`. Instruções do Hermes viraram
  um bloco informativo no padrão da página.

---

## [Não publicado] — 2026-10-11 (Excluir backup sem recarregar a página)

### Corrigido

- **Excluir backup na aba Backups** não recarrega mais a página: o botão chama
  `/clientes/backups/deletar/<id>/` via fetch (responde JSON quando vem com `X-Requested-With`),
  tira a linha da lista e reaplica a pesquisa digitada — o usuário continua na mesma consulta.
  Sessão expirada vira aviso legível em vez de erro genérico.

---

## [Não publicado] — 2026-10-11 (Quantidade de hosts por função)

### Adicionado

- **Contador de hosts nas abas de função** da página do cliente (CGNAT, BORDA, BRAS...): cada aba
  mostra quantos acessos tem; a aba ativa destaca o número em azul.

---

## [Não publicado] — 2026-10-11 (Login do cliente vai direto para os acessos)

### Removido

- **Tela de dashboard do cliente**: `/clientes/dashboard/` agora redireciona direto para a página de
  acessos do cliente vinculado (`/clientes/listar/?id=…`); a rota continua porque o login e o
  atendimento apontam para ela. Saiu também o botão "Voltar ao Dashboard" da barra do cliente.

---

## [Não publicado] — 2026-10-11 (Aba Ferramentas na página do cliente)

### Alterado

- **Ferramentas de Rede saíram do dashboard e viraram a aba "Ferramentas"** da página do cliente,
  no lugar de "Testes de Rede": Ping, Traceroute, MTR, Portas, Qualidade e Calculadora IP como
  sub-abas, seguidas de Conectividade e DNS (que já existiam). O dashboard do cliente ficou só com
  o botão "Ir para Acessos". O módulo `testes_rede` passou a se chamar "Ferramentas de Rede" na
  liberação de módulos (migração `usuario.0015`, só rótulo). O endpoint agora é
  `POST /clientes/ferramentas-rede/` com `cliente_id` e respeita a liberação do módulo.

---

## [Não publicado] — 2026-10-11 (Ferramentas de rede nativas no portal do cliente)

### Adicionado

- **Ferramentas de Rede do dashboard do cliente agora são nativas**: Ping, Traceroute, MTR, Teste
  de Portas e Teste de Qualidade (latência/jitter/perda) rodam a partir do proxy SSH do próprio
  cliente, com resultado em tabela e indicadores; a Calculadora IP (IPv4/IPv6) é calculada no
  servidor. Antes os cartões abriam páginas do tomich.com.br num iframe, testando a partir de lá.
  Ver `docs/FERRAMENTAS_REDE_CLIENTE.md`.

### Segurança

- **Injeção de comando na aba "Testes de Rede"**: `teste_rede_cliente` montava o shell do proxy
  com o destino digitado sem validar; agora só aceita IP ou hostname.

---

## [Não publicado] — 2026-10-11 (Página do cliente no celular)

### Corrigido

- **Página do cliente deformada no iPhone**: os alertas de erro de backup e RPKI/IRR quebram
  caminhos e mensagens longas em vez de estourar a caixa; as abas principais e as de função
  (CGNAT, BORDA...) ficam numa linha só com rolagem horizontal; a busca de acessos ocupa a linha
  inteira e os botões (Adicionar, Importar Host, Auditoria, Sincronizar Zabbix) quebram embaixo
  sem esmagar o campo.
- **Toast "Operação concluída" transparente**: o tema genérico `.alert-success { background: …08
  !important }` sobrescrevia o fundo do `.terminal-alert` e o texto da página aparecia por trás.
  Ajuste feito em `static/css/style.css` (servido direto pelo nginx, fora do git).

---

## [Não publicado] — 2026-10-10 (Backup Huawei falhava calado)

### Corrigido

- **Backup de switch Huawei sem "huawei" no nome/modelo saía vazio e marcado como SUCESSO**: a
  detecção de fabricante do `realizar_backup` agora também considera o fabricante do template de
  backup. Antes, hosts como "SW-HU-TUTILANDIA" (modelo vazio) rodavam um `exec_command` por
  comando, o VRP derrubava a sessão e o `display current-configuration` voltava
  "SSH session not active" — 9 switches da Sartor e 1 de outro cliente, toda madrugada.
- **Banner do `screen-length` não conta mais como conteúdo**: `_backup_tem_conteudo` ignora a
  saída dos comandos de paginação; backup só com o banner de login passa a ser registrado como
  erro. Ver `docs/backup_automatico.md`.
- **Backup Huawei cortado no `---- More ----`**: quando o `screen-length 0 temporary` se perde no
  banner de login (VRP V200R010), o coletor agora segue as páginas com espaço em vez de gravar só a
  primeira.

---

## [Não publicado] — 2026-10-10 (Proxy web: links injetados por script)

### Corrigido

- **Menu "WhatsApp" do TOMICH OBSERVER não abria pelo proxy web**: o link é criado por um script
  do próprio equipamento com `setAttribute('href','/whatsapp/')`, que escapava da reescrita do
  proxy e mandava o navegador para a raiz do CRM. Agora o proxy corrige o `href` de qualquer
  `<a>` no momento do clique (inclusive nova aba). Ver `docs/proxy_web_acessos.md`.

---

## [Não publicado] — 2026-10-09 (Diálogos no padrão da plataforma)

### Alterado

- **Confirmações e alertas no visual do CRM**: os ~45 `confirm()` e ~135 `alert()` nativos do
  navegador (caixa cinza do sistema, fora do padrão — p.ex. ao desativar um cliente) foram trocados
  pelo diálogo da plataforma (`uiConfirm` / `uiAlert`), com título, ícone e botão de ação próprios
  (vermelho para excluir, laranja para atenção, azul para ações comuns). Vale para clientes,
  financeiro, segurança, atendimento, BGP, topologia, racks, terminal e scripts.
- O componente saiu de dentro do `base.html` para `static/js/ui_dialogs.js`, carregado também nas
  telas que não herdam do base (atendimento, terminal, BGP, topologia, racks, portal). Fila de
  diálogos, Esc/Tab/Enter, foco no Cancelar em ação destrutiva e `data-confirm` em formulários.
  Ver `docs/DIALOGOS_PADRAO.md`.

---

## [Não publicado] — 2026-10-09 (Desativar cliente)

### Adicionado

- **Botão de desativar/reativar cliente** (ícone ⏻ na lista de Clientes, ao lado de Editar/Excluir):
  o cliente fica marcado como **Inativo** (selo na linha, com a data no tooltip) e deixa de receber
  cobranças — a rotina diária de WhatsApp (8:30) ignora as faturas dele e o envio manual pelo
  financeiro é recusado com aviso. Cadastro, acessos, histórico e faturas continuam intactos; reativar
  volta tudo ao normal. Campos novos `Cliente.ativo` / `desativado_em` (migração `clientes/0119`).
  Ver `docs/FINANCEIRO.md`.

---

## [Não publicado] — 2026-10-09 (Atendimento: arrastar arquivo para o chat)

### Adicionado

- **Arrastar arquivo direto para o chat**: igual ao WhatsApp Web, soltar um arquivo em cima da conversa
  mostra "Solte o arquivo para enviar" e abre o mesmo preview do botão "+" (legenda opcional + enviar),
  sem precisar abrir o menu de anexo. Imagem, áudio, vídeo e documento são reconhecidos pelo tipo; um
  arquivo por vez (o limite de 15 MB continua). Arrastar texto não ativa a área, e soltar o arquivo fora
  do chat não faz mais o navegador abrir o arquivo e sair do CRM. Ver `docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-10-08 (Módulo Hotspot removido)

### Removido

- **Módulo Hotspot**: a aba Hotspot da tela do cliente, as telas internas (criar/editar, aplicar no
  MikroTik, banners, leads, integração disparo) e a permissão `hotspot` saíram da plataforma. As
  permissões já gravadas com essa chave são apagadas na migração `usuario/0014_remove_hotspot`.
- O captive portal público continua no ar porque há MikroTiks de clientes apontando para ele, e os
  dados (hotspots, leads, integrações) ficam no banco. Ver `docs/HOTSPOT_REMOCAO.md`.

---

## [Não publicado] — 2026-10-08 (BGP: peer desativado continuava "ativa")

### Corrigido

- **Automação BGP: Desativar/Ativar sessão não atualizava o painel**: o comando ia certo para o
  equipamento (`peer X ignore` no Huawei), mas a sessão seguia "ativa" com o botão Desativar até o
  próximo backup. Os botões mandam a sessão só em `alvo` e a atualização otimista do snapshot procurava
  em `params.sessao` (vazio). Agora usa o `alvo` como fallback nesses dois tipos.

---

## [Não publicado] — 2026-10-06 (Quedas falsas no gráfico de tráfego)

### Corrigido

- **Gráfico do Monitoramento mostrava quedas que não aconteceram**: o contador de octetos de alguns
  equipamentos é atualizado fora do ritmo da coleta do Zabbix e a série bruta vem em zigue-zague
  (22,7 → 14,5 → 23,3 → 14,5 Gbps com ~18,7 reais). Pico e vale que se compensam agora viram a média do
  trecho (volume preservado); queda real continua aparecendo. A linha do gráfico deixou de usar spline
  que ultrapassava os pontos. Vale também para os gráficos Zabbix dos Acessos. Ver `docs/monitoramento.md`.
- Segunda rodada: o pico que compensa o vale pode vir até 2 coletas depois, e a série ganhou suavização
  1-2-1 (preserva volume). Link caído (< 20% da mediana) continua aparecendo cru.

---

## [Não publicado] — 2026-10-06 (Transcrição dos áudios do chat)

### Adicionado

- **Áudio do chat vira texto**: todo áudio do atendimento (do cliente ou do atendente) ganha o texto
  falado embaixo do player, transcrito **no próprio servidor** pelo faster-whisper (Whisper offline, em
  CPU), sem IA paga nem API externa. Roda numa fila Celery própria (`celery-transcricao.service`) para
  não atrasar SLA e agendadas. Áudios reais medidos com o modelo `small`: 31 s em 7 s e 93 s em 15 s.
  A transcrição também aparece na citação do áudio, no mini-chat e no modal do chamado, e entra no
  contexto da IA do chamado. Ver `docs/ATENDIMENTO.md` → "Transcrição dos áudios do chat".

---

## [Não publicado] — 2026-10-05 (Backup do banco no Google Drive)

### Adicionado

- **Backup diário do banco** (`tools/backup_drive/`): o `crm_db` não tinha backup — o git leva só o
  código. Às 03:00 o `crm-backup-drive.timer` tira um `pg_dump` (~20 MB), confere que ele é legível,
  guarda 7 dias em `/var/backups/crm/` e envia para a pasta `backup-banco-crm` do Google Drive com
  conteúdo criptografado (rclone crypt, escopo `drive.file`), mantendo 30 dias. Restauração testada
  a partir da cópia do Drive: 169/169 tabelas e 584/584 índices, sem erros. Ver
  `docs/backup_banco_drive.md`.

---

## [Não publicado] — 2026-10-03 (Terminal: reconectar sem apagar o histórico)

### Alterado

- **Reconectar no terminal não apaga mais a tela**: o botão ↻ Reconectar (e o Ctrl+R) abre a nova
  conexão mantendo todo o histórico de comandos e saídas; só aparece uma linha
  "↻ Reconectando..." marcando onde começa a nova sessão. Vale também para o terminal em modal.

---

## [Não publicado] — 2026-10-04 (Gráficos: porta sem luz aparece DOWN)

### Corrigido

- **Porta down sem indicador no sinal óptico**: templates cujo LLD de interfaces filtra
  `{#IFOPER}=^1$` (caso Sartor) só criam o item de status para portas UP, então a porta down não
  tem status no Zabbix. Sem item de status e sem luz (RX ou TX ≤ −40 dBm), a porta agora aparece
  DOWN, com o motivo no tooltip. Ex.: XGigabitEthernet0/0/2 do switch Lucas do Rio Verde.

---

## [Não publicado] — 2026-10-04 (Gráficos: porta UP/DOWN no sinal óptico e nas interfaces)

### Adicionado

- **Estado da porta (UP/DOWN) no sinal óptico e na lista de interfaces** dos gráficos do Zabbix:
  bolinha verde (up), vermelha (down/lowerLayerDown/notPresent) ou amarela (testing/dormant), pelo
  status operacional do Zabbix (`net.if.status`, `ifOperStatus[...]`, `datacom.if.status`). Porta
  sem item de status no Zabbix fica sem indicador.

### Corrigido

- **Limiares do módulo óptico apareciam como interfaces no sinal óptico** ("100GE0/3/0: High
  Threshold", "Low Warning"): ficam de fora. No NE8000 Juína, de 23 grupos para os 7 reais.

---

## [Não publicado] — 2026-10-04 (Acessos: temperatura do equipamento no card)

### Adicionado

- **Temperatura no card do acesso vinculado ao Zabbix**, com o sensor mais quente (amarelo a partir
  de 70 °C, vermelho a partir de 85 °C; os outros sensores no tooltip). O clique abre o histórico na
  nova aba "Temperatura" dos gráficos. Só entra a temperatura do equipamento (CPU, placa, chassi):
  SFP, transceiver, porta PON, limites e "Tempo de resposta" ficam de fora, assim como leituras 0 e
  absurdas. Encontrada em 243 hosts dos clientes com Zabbix.

---

## [Não publicado] — 2026-10-03 (Monitoramento: clonar gráfico)

### Adicionado

- **Botão Clonar nos gráficos da aba Monitoramento**: abre a janela já preenchida com o host, o
  título e os itens do gráfico de origem; ao salvar, cria um gráfico novo na aba atual (com o mesmo
  período), sem alterar o original. Basta trocar a interface.

---

## [Não publicado] — 2026-10-03 (Gráficos: descrição da porta no sinal óptico)

### Corrigido

- **Sinal óptico sem a descrição da interface**: o template de módulo óptico costuma trazer só
  "XGigabitEthernet0/0/1"; a descrição vem dos itens de tráfego e agora aparece também no óptico
  ("XGigabitEthernet0/0/1(HUAWEI NE8000)"), inclusive no filtro por nome.
- **Porta sem leitura aparecia como "-0,01 dBm" em verde** (Huawei S67xx devolve -0,01 em vez de
  0): agora conta como sem leitura e fica oculta por padrão, como as de 0 dBm.

---

## [Não publicado] — 2026-10-03 (Gráficos: RX e TX da mesma interface numa linha)

### Corrigido

- **Sinal óptico listava RX e TX em linhas separadas** em templates como o Datacom ("Potência
  Recebida (RX) na Interface hundred-gigabit-ethernet-1/1/1 - ... - Ramo 1"): agora cada interface é
  uma linha com o pior RX e o TX, e o gráfico mostra as séries como "RX ramo 1", "TX ramo 1" (RX em
  verdes, TX em azuis). Ex.: switch Datacom Reg Juína passou de 18 linhas para 3.

---

## [Não publicado] — 2026-10-03 (Zabbix: status em 5.0/5.2, cadastro em dobro, confirmação escondida)

### Corrigido

- **Cards sem status do Zabbix em clientes com Zabbix 5.0/5.2** (Sartor, cliente 37): até a 5.2 a
  disponibilidade fica no host, não na interface, e a consulta quebrava. Vale também para a
  topologia da aba Monitoramento.
- **Confirmação do cadastro abria por trás do painel "Cadastrar no Zabbix"**, e cliques repetidos
  criavam o host em dobro. A confirmação agora fica por cima, o botão trava no primeiro clique e o
  servidor recusa um segundo cadastro do mesmo acesso.
- **Zabbix configurado com a página aberta não aparecia nos cards**: salvar a configuração já
  vincula os acessos pelo IP (e diz quantos), e a aba Acessos percebe o Zabbix novo sem recarregar.

---

## [Não publicado] — 2026-10-03 (Zabbix: SNMP configurado no MikroTik e voltagem no card)

### Adicionado

- **Cadastro no Zabbix configura o SNMP no MikroTik por SSH** antes de criar o host: a community
  fica liberada só para o IP do Zabbix (`addresses=<ip>/32`) e o SNMP é ligado; a configuração é
  conferida lendo de volta, e se o equipamento recusar o host não é criado. A prévia mostra os
  comandos e avisa quando o IP da API não é o que o equipamento libera hoje (NAT/rede interna).
- **Voltagem no card do acesso**, com histórico ao clicar. Como os templates de MikroTik do Zabbix
  não têm voltagem, o cadastro cria o item, e MikroTik já monitorado ganha o botão **Ativar**.
  Ver `docs/ZABBIX_VINCULO_ACESSOS.md`.

---

## [Não publicado] — 2026-10-03 (Acessos: cadastrar o host no Zabbix pelo card)

### Adicionado

- **Botão "Cadastrar" no card do acesso que não casou com nenhum host do Zabbix**: abre uma
  prévia com template, grupos, SNMP e proxy sugeridos — o padrão que o cliente já usa em hosts do
  mesmo modelo ou fabricante, ou o template oficial do modelo lido no backup (ex.: MikroTik
  CCR1009 → "MikroTik CCR1009-7G-1C-1S+ by SNMP" + sinal SFP). A community é conferida no backup
  do equipamento. Tudo editável antes de criar; o host criado já fica vinculado ao acesso.
  Funciona do Zabbix 5.0 ao 7.4. Ver `docs/ZABBIX_VINCULO_ACESSOS.md` → "Cadastrar no Zabbix".

---

## [Não publicado] — 2026-10-03 (Acessos: CPU, uptime e gráficos do Zabbix no card)

### Adicionado

- **CPU e uptime no card do acesso** vinculado a um host do Zabbix, e botão de **gráficos** na linha
  Zabbix: tráfego das interfaces, sinal óptico (RX/TX em dBm, multilane pela média) e CPU, nos
  períodos de 1h a 30 dias. Acesso sem host vinculado não mostra nada disso. Os itens são
  reconhecidos por chave, nome e unidade, porque cada cliente usa um template (Huawei, Datacom,
  MikroTik, Cisco, OLTs, Linux). Ver `docs/ZABBIX_VINCULO_ACESSOS.md` → "CPU, uptime e gráficos".

### Corrigido

- **Gráficos não eram encontrados no card**: o clique no nome do host abria o seletor de host e o
  botão de gráfico era só um ícone apagado. Agora o nome do host vinculado abre os gráficos, há um
  botão **Gráficos** com texto ao lado e a troca de host fica no lápis.

---

## [Não publicado] — 2026-10-03 (Acessos: status do Zabbix no card)

### Adicionado

- **Linha "Zabbix" nos cards da aba Acessos**: o host do Zabbix do cliente é casado pelo IP do
  acesso (todas as interfaces do host, IPv4 e IPv6) e o card mostra o status dele — disponível,
  com alerta ou indisponível; a bolinha do card acompanha até alguém testar o Ping. Quando há
  mais de um host no mesmo IP, desempata por nome idêntico; senão, escolhe-se o host na própria
  linha (com busca por nome/IP), e essa escolha manual não é desfeita pelo sincronismo. Botão
  **Sincronizar Zabbix** na barra da aba e sincronismo diário às 05:20. Funciona com Zabbix em
  IP privado (túnel do proxy). Ver `docs/ZABBIX_VINCULO_ACESSOS.md`.

### Corrigido

- **Aba Monitoramento cortava a lista de hosts do Zabbix em 300**: cliente com 355 hosts não
  via 55 deles no seletor da topologia.

---

## [Não publicado] — 2026-10-01 (Agent NOC: comandos em MikroTik não executavam)

### Corrigido

- **Agent NOC não executava nada em MikroTik RouterOS**: o comando era enviado por shell
  interativo, que no RouterOS fica esperando a detecção de terminal e devolve só o banner — o agent
  respondia que o shell estava "preso" e pedia acesso manual (caso SW REG_TUTLANDIA, acesso 1318).
  Agora o RouterOS é executado por exec sem PTY, inclusive em acesso sem modelo cadastrado. Ver
  `AGENT_NOC.md` → "Execução de comando em MikroTik RouterOS".

---

## [Não publicado] — 2026-09-30 (Acesso web: login em equipamento com HTTP Digest)

### Corrigido

- **Senha certa não logava no acesso web de equipamento com HTTP Digest** (ex.: MikroTik SwOS,
  acesso 475): o proxy descartava a senha digitada e insistia na do cadastro. Agora o CRM pede a
  senha ao navegador como Basic (via HTTPS) e calcula ele mesmo o Digest para o equipamento; a
  senha digitada tem prioridade sobre a cadastrada. Ver `docs/proxy_web_acessos.md`.

---

## [Não publicado] — 2026-09-30 (Agent NOC: aviso de falta de crédito na API Claude)

### Alterado

- **Agent NOC sem crédito / com chave inválida**: em vez de devolver ao grupo o JSON cru da
  Anthropic (`Error code: 400 … credit balance is too low`), responde com um aviso legível e
  alerta o grupo NOC interno (`wa_grupo_noc`) informando grupo, cliente e qual chave acabou —
  no máximo 1 alerta a cada 6h por grupo. Ver `AGENT_NOC.md` → "Sem crédito / chave inválida".
- **Grupo NOC interno escolhido na lista**: em Configurações → Agent NOC, o campo onde se digitava
  o JID virou uma seleção dos grupos WhatsApp sincronizados; o JID é gravado sozinho.

---

## [Não publicado] — 2026-09-30 (Topologia: cost OSPF do backup no link)

### Adicionado

- **Cost OSPF no link da topologia**: ao escolher o IP P2P de cada lado, o editor lê do backup o
  cost OSPF setado na interface dona do endereço e preenche "Cost OSPF" do lado A/B; o rótulo do
  link mostra `OSPF cost N` (ou `A ↔ B` se assimétrico). Cobre Huawei/ZTE/Cisco (`ospf cost`),
  Datacom/IOS-XR (`router ospf … interface … cost`), MikroTik v6/v7 e Juniper (`metric`).
  Links antigos com IP e sem cost recebem a sugestão ao abrir o painel. Ver `docs/topologia.md`.

---

## [Não publicado] — 2026-09-29 (Sala Virtual: escolher o microfone)

### Adicionado

- **Seletor de microfone na Sala Virtual do atendimento**: seta ao lado do botão do microfone
  lista as entradas de áudio do computador; a troca vale na hora, sem derrubar a chamada
  (`replaceTrack`), e a escolha fica salva no navegador. Se o aparelho salvo for desplugado,
  volta para o microfone padrão. Detalhes em `docs/ATENDIMENTO.md` → "Escolher o microfone".

### Corrigido

- O seletor tinha entrado só na página avulsa `/atendimento/sala/`; agora aparece também no
  **painel flutuante da Sala Virtual** (menu lateral do atendimento), que é o usado no dia a dia.

---

## [Não publicado] — 2026-09-25 (Terminal: dividir a tela com dois terminais)

### Adicionado

- **Botão "Dividir tela" no terminal de acesso aos hosts**: com duas ou mais abas abertas,
  aparece à direita da barra de abas e mostra dois terminais lado a lado (empilhados no
  celular). A metade em foco (borda azul) recebe o teclado; clicar numa aba escondida troca o
  terminal dessa metade. Clicar de novo volta à tela única. Detalhes em
  `docs/terminal_ssh.md` → "Tela dividida".

---

## [Não publicado] — 2026-09-25 (Agent NOC: volta a exigir @noc em toda mensagem)

### Removido

- **Continuação de conversa no WhatsApp sem `@noc`** (adicionada em 2026-09-24) foi
  revertida a pedido: mensagens sem o prefixo/menção voltam a ser ignoradas pelo agent,
  mesmo logo após uma chamada. Saiu o campo `AgentConfig.janela_continuacao_wa`
  (migração `clientes/migrations/0118_remove_agentconfig_janela_continuacao_wa.py`) e o
  campo correspondente em Agent NOC → Configurações → Claude AI. Mantidas a correção do
  `shutdown` de porta e a atualização de `AgentSessao.ultima_atividade` a cada mensagem.

---

## [Não publicado] — 2026-09-25 (Topologia e racks: salvamento automático e hosts automáticos)

### Alterado

- **Racks também salvam sozinhos**: o painel do equipamento e os diálogos de edição de rack e de cabo
  não têm mais botão Salvar — cada campo grava ao ser alterado (texto ~1 s depois de parar de
  digitar), sem tirar o cursor do campo, com status "Salvando… / ✓ Salvo". Fechar o diálogo ou clicar
  em outro equipamento com alteração pendente ainda grava. Criar rack e criar cabo seguem com botão.

- **Hosts do CRM entram sozinhos no mapa**: o botão Importar Hosts saiu. Host novo cadastrado no
  cliente aparece no mapa raiz ao abrir o editor, ao voltar para a aba ou em até 60 s com ela aberta,
  e é salvo automaticamente. Host removido do mapa à mão não volta — fica na paleta em "Hosts fora do
  mapa", de onde um clique o devolve. Sub-mapas não recebem hosts novos, e host já desenhado num
  sub-mapa não é duplicado no mapa raiz.

- **Editor de topologia salva sozinho**: o botão Salvar saiu; qualquer alteração (mover, ligar,
  apagar, propriedades, nome do mapa, desfazer/refazer) é gravada ~1 s depois, esperando soltar o
  arraste. A barra de status mostra pendente/salvando/salvo; em falha avisa uma vez e tenta de novo a
  cada 10 s. Fechar a aba com alteração pendente ainda envia o save (keepalive). O botão Racks não
  pergunta mais "Salvar e abrir?" — salva direto. `Ctrl+S` continua forçando o save na hora.

---

## [Não publicado] — 2026-09-24 (Racks: cabos criados a partir do mapa e desenhados no rack)

### Adicionado

- **Os enlaces do mapa viram cabos sozinhos**: montar as duas pontas de um enlace no rack (ou salvar a
  topologia com um enlace novo entre hosts já montados) cria o cabo com as portas das Interfaces Lado
  A/B, o tipo pela velocidade e a etiqueta pelo rótulo. Enquanto não for editado à mão, o cabo
  **acompanha o enlace**: muda junto quando a interface/velocidade muda e sai quando o enlace é apagado
  do mapa. Editou à mão, vira manual e a sincronização não mexe mais. Cabo de enlace excluído não é
  recriado ("Cabear de novo" desfaz). Porta já cabeada bloqueia a criação e a tela mostra o motivo.
- **Cabos desenhados no rack**: patch cords saindo de cada equipamento para uma calha ao lado do rack,
  com a cor do cabo; cabo para outro rack termina numa seta com o destino. Hover realça o cabo e as
  pontas, clique abre a edição; botão no cabeçalho do rack mostra/esconde.
- Aba Conexões: status "segue o mapa" / "com cabo" / "bloqueado" / "sem cabo", botão **Sincronizar** e
  selo de origem em cada cabo (mapa / editado / saiu do mapa). Toast ao montar diz quantos cabos o mapa
  criou.

---

## [Não publicado] — 2026-09-24 (Topologia: selo de rack nos hosts montados)

### Adicionado

- **Host montado em rack ganha um botão no mapa da topologia**: selo com um mini-rack no canto
  inferior esquerdo do node (tooltip com rack e U) e botão **No rack: RACK-01 · U20 →** no painel do
  host. Clicar abre a tela de racks direto no rack dele, com o equipamento selecionado e destacado
  (`?equip=`). Aparece sozinho ao montar — vem do banco (`GET /racks/cliente/<id>/posicoes/`), sem
  precisar salvar a topologia.

---

## [Não publicado] — 2026-09-24 (Racks e conexões físicas a partir da topologia)

### Adicionado

- **Racks por cliente, montados U a U** (novo app `racks`, tela `/racks/cliente/<id>/`): botão
  **Racks** na toolbar da topologia abre a tela; **Criar rack** (nome, local, 12–47U ou qualquer altura
  até 60U); arrastar equipamentos do **Catálogo** (roteador, switch, OLT, firewall, CGNAT, DWDM,
  servidor, patch panel, DIO, organizador, PDU, nobreak, bandeja, tampa cega) ou da aba **Da
  topologia** (nodes físicos de todos os mapas + hosts do CRM ainda não desenhados) até um U, com
  prévia verde/vermelha e o nome de quem ocupa; clique monta no U mais alto livre. Vista **Frente /
  Traseira**, com equipamento raso (patch panel, PDU) ocupando só a sua face.
- **Conexão física a partir do enlace da topologia**: o painel de cada link ganhou o bloco
  **Conexão física** (cabo cadastrado / criar / falta montar X). O cabo nasce com as portas das
  **Interfaces Lado A/B**, tipo de cabo e conector pela velocidade (1G → UTP/RJ45, 10G+ → fibra/LC,
  GPON → fibra/SC) e a etiqueta do rótulo do enlace — tudo editável. Aba **Conexões** lista todos os
  enlaces com a situação (pendente/pronta/com cabo), "Montar aqui" para as pontas que faltam, e os
  cabos (inclusive manuais entre racks e em patch panel/DIO).
- Regras no backend (`racks/services.py`): sem sobreposição de U por face/profundidade, uma porta com
  um cabo só (sem diferenciar maiúscula/espaço), um host montado uma vez só, não reduzir a altura do
  rack cortando equipamento, mover só para rack do mesmo cliente. Mesma permissão da topologia;
  login somente leitura só olha. Documentação em `docs/racks.md`.

### Alterado

- Mapeamento função/tipo do host → tipo do device saiu de `topologia_hosts` para
  `clientes/topologia_tipos.py` (mesma regra, agora usada também pelos racks).
- `topo.save()` devolve se salvou e mostra no toast quando o backend recusa (antes ficava em silêncio).

---

## [Não publicado] — 2026-09-24 (AS-IS da infraestrutura redigido com a IA do atendimento)

### Adicionado

- **Documentação AS-IS (`projeto_rede`) usa o agente ChatGPT já integrado** — o mesmo de
  `atendimento.ai.call_ai` que redige a resolução no fechamento de chamados — para escrever a
  prosa do **Sumário executivo**, da análise dos **Achados** e dos **Riscos** a partir dos fatos
  extraídos dos backups (novo `projeto_rede/ia.py`). Tabelas, inventário e números continuam
  vindo só da lógica determinística. Vale para gerar, "Atualizar com backups" e recalcular essas
  três seções.
- **Fallback lógico**: sem crédito (`insufficient_quota`), sem chave, timeout ou resposta
  inválida, o documento sai com o texto lógico de sempre. O editor mostra na lateral e num aviso
  se o texto veio da IA ou o motivo de ter caído na lógica (`DocumentoRede.coleta['ia']`).
- `call_ai` ganhou `timeout`/`max_retries` opcionais (padrão inalterado) para caber no timeout
  do gunicorn quando chamada dentro de uma requisição.

---

## [Não publicado] — 2026-09-24 (Despesas Operacionais: filtro padrão ao abrir a tela)

### Alterado

- **Tela de Despesas Operacionais (`/financeiro/despesas/`) abria mostrando tudo, inclusive
  as já pagas e parcelas de recorrência que só vencem daqui a muitos meses.** O
  `<select id="filtro-status">` (`financeiro/templates/financeiro/despesas.html`) não
  tinha nenhuma opção marcada como `selected`, então o navegador assumia a primeira
  (`"" — Todas`). Agora abre filtrando **vencidas + vence hoje + próximos 30 dias** por
  padrão — mesmo critério que o card "Pendentes" do resumo da própria tela já usa
  (`vencidas + hoje + proximas` em `api_despesas_dashboard`) — em vez de literalmente
  "tudo que não está pago", que incluía parcelas futuras ainda não acionáveis (ex:
  vencimento em 6+ meses). Nova opção `RELEVANTES` no dropdown e no backend
  (`api_listar_despesas`, `financeiro/views.py`): `status='PENDENTE'` com
  `data_vencimento <= hoje + 30 dias` (a condição de vencidas já cai dentro desse
  limite). O botão "Limpar" também volta para esse mesmo padrão em vez de "Todas". O
  widget de Despesas do dashboard financeiro principal não foi alterado — já abria
  filtrando só "Vencidas".

---

## [Não publicado] — 2026-09-24 (Agent NOC: shutdown de porta e continuação sem @noc)

### Corrigido

- **Agent NOC rejeitava `shutdown` de interface mesmo em grupo WhatsApp nível `admin`.**
  `BLOCKED_COMMANDS` tinha um padrão que bloqueia `shutdown` isolado (bare) **antes** de
  qualquer checagem de nível de permissão — tanto em `_is_operational_command()`
  (`home/agent_engine.py`) quanto em `aprovacao_wa()` (`home/views.py`), que reusa a
  mesma lista. Resultado: mesmo um grupo `admin` ("tudo exceto comandos destrutivos"),
  como o de gestão do Call Center, tinha `interface hundred-gigabit-ethernet 1/1/2` +
  `shutdown` rejeitado automaticamente com a mensagem "Comando rejeitado pelo operador"
  — apesar de `shutdown` já estar explicitamente liberado em nível operacional para
  Huawei (`OPERATIONAL_COMMANDS['huawei']`), evidenciando que a intenção original sempre
  foi permitir a ação (reversível com `no shutdown`/`undo shutdown`) e não tratá-la como
  destrutiva (`reboot`/`erase`/`format`/`factory`). Removido o padrão de `BLOCKED_COMMANDS`;
  adicionados `shutdown`/`no shutdown` a `OPERATIONAL_COMMANDS['cisco']` (só tinha
  `no shutdown`) e criada a entrada `OPERATIONAL_COMMANDS['datacom']` (não existia — caía
  no fallback `generico`, que não reconhece nenhum comando de interface).

### Adicionado

- **Agent NOC continua respondendo no WhatsApp por um tempo sem precisar de `@noc` de
  novo.** Antes, toda mensagem — mesmo em pleno meio de uma conversa recém-iniciada com
  `@noc` — precisava repetir o prefixo, ou era silenciosamente ignorada
  (`_processar_wa_webhook`, `home/views.py`). Agora, depois de uma chamada com prefixo,
  mensagens sem `@noc` no mesmo grupo/contato continuam sendo roteadas ao agent enquanto
  houver uma `AgentSessao` ativa com atividade dentro da janela configurada — novo campo
  `AgentConfig.janela_continuacao_wa` (padrão 5 min, editável em Agent NOC →
  Configurações → Claude AI; `0` desliga e volta a exigir o prefixo sempre). Corrigido
  também um bug correlato: `AgentSessao.ultima_atividade` (auto_now) nunca era
  atualizado após a criação da sessão porque nada chamava `.save()` na sessão —
  `QuerySet.update()` não dispara `auto_now`. Isso fazia o próprio `timeout_sessao_wa`
  (documentado como "inatividade") expirar, na prática, um tempo fixo após a *criação*
  da sessão, não após a última troca. `AgentNOCEngine.processar_mensagem()`
  (`home/agent_engine.py`) agora atualiza `ultima_atividade` explicitamente a cada
  mensagem processada, em qualquer canal.
- Migração `clientes/migrations/0117_agentconfig_janela_continuacao_wa.py`.

---

## [Não publicado] — 2026-09-21 (Console do Proxmox via proxy)

### Corrigido

- **Console do Proxmox (noVNC/xterm.js) não abria em cliente sem proxy SSH.** A página do Proxmox
  carregava pelo proxy web, mas a console ficava preta com `Connection failed (Code: 1000)`. O HTTP
  (`proxy_web_acesso`) já tinha o fallback de VPN — sem `ProxyServer` ativo, testa `vpn_cobre_ip()`
  e vai direto pela rota do túnel —, mas o `WebSocketProxyConsumer` (rota `ws/proxy/...`) exigia
  `ProxyServer` e abortava com "Sem proxy SSH ativo". Como o `accept()` acontece antes de montar a
  conexão, o browser via só um fechamento normal, sem causa. Agora o consumer repete o fallback do
  HTTP e conecta direto quando a VPN cobre o IP; a recusa restante nomeia o IP e o cliente.

---

## [Não publicado] — 2026-09-19 (Botão de Automação BGP e modal de auditoria)

### Corrigido

- **Modal de auditoria de acessos ficava sem botão de fechar.** O corpo do modal (`height:100%`)
  era uma altura de cabeçalho mais alto que o próprio modal, criando ~69px de rolagem parasita:
  rolar a lista de sessões até o fim encadeava a rolagem e levava o cabeçalho — com o "x" — para
  fora da área visível. Como não havia ESC nem clique no overlay para fechar, só recarregando a
  página. Agora o modal é flex-column com cabeçalho `flex-shrink:0` e corpo `flex:1/min-height:0`
  (cabeçalho, filtro de datas e paginação fixos, só a lista rola), e ESC/clique no overlay fecham.
  O modal de comentários tinha o mesmo defeito e recebeu o mesmo tratamento.
- **Botão "Automação BGP" do card aparecia para quem a tela recusa.** A condição era
  `request.user.is_staff`, que é True também para Consultor e Operador e ignora a ferramenta
  liberada para a instância — o botão abria a tela em 403. Passou a usar `pode_bgp`
  (`_perms.ferramenta_habilitada(user, 'bgp')`), a mesma checagem de `bgp_views.bgp_page`.

### Alterado

- **Acento no snapshot BGP quebrava a gravação inteira.** `BgpSnapshot.dados` é jsonb e o banco é
  SQL_ASCII: o encoder padrão do Django manda `\u00c7` e o jsonb recusa, então o snapshot era
  gravado só com a mensagem de erro e sem dados (3 hosts reais, dois deles com sessões BGP de
  verdade). Passou a usar `JsonUtf8Encoder` (`ensure_ascii=False`); migração `0116`, no-op no SQL.
- **Host com BGP configurado mas ainda sem peer passou a gerar snapshot** (e, portanto, botão). A
  extração desistia quando não achava sessão nenhuma; uma borda em provisionamento — com `bgp <asn>`,
  os `network` de origem e os community-filters `c-NN` no lugar, sessões ainda não criadas — ficava
  invisível, embora a automação por community funcione inteira em cima desses dados. O critério
  agora é "tem sessão **ou** tem AS local declarado", o que mantém switch/OLT sem BGP de fora
  (7 hosts da base inteira entraram por esse caminho).
- **Snapshot BGP é gerado no fim de cada backup bem-sucedido**, não só na rotina das 02:45. O botão
  de Automação BGP do card só existe para host com `BgpSnapshot`, então um host que ganhou sessões
  BGP durante o dia ficava sem botão até a madrugada seguinte — e sem botão não havia caminho até a
  tela para clicar "Atualizar agora". A extração só lê o arquivo recém-salvo e roda regex (nenhuma
  conexão); falha ali é logada e nunca derruba o backup.
- Queryset de acessos de `listar_clientes` com `select_related('bgp_snapshot')` — o `{% if %}` do
  botão fazia uma query por card.

---

## [Não publicado] — 2026-09-17 (Compartilhar arquivo: comandos de roteador Huawei VRP)

### Adicionado

- **Comandos de download para roteador/switch Huawei VRP** (NE8000, NE40E, CE, S-series) no link de
  compartilhamento: `tftp <ip> get <arquivo>` e `ftp <ip>`, cada um com a variante
  `vpn-instance __LOCAL_OAM_VPN__` de quem baixa pela porta de gerência (MEth). Até aqui o bloco
  Huawei só trazia o dialeto de OLT (`load file tftp <ip> <arquivo>`), que o VRP não entende — na
  prática sobrava colar a URL HTTP num comando `tftp`, que também não funciona.
- **Aviso de limite do TFTP**: arquivo acima de 32 MB (65535 blocos de 512 bytes) mostra, junto do
  comando TFTP, que o download trava no meio e que o caminho é FTP. Os `.cc` de NE8000 têm ~1,1 GB.

### Alterado

- O bloco Huawei do modal agora é montado pelo backend em grupos (`huawei_grupos`), com título por
  dialeto — roteador/switch VRP primeiro, OLT MA5800/MA5600 depois. O template só renderiza, em vez
  de repetir o HTML de cada protocolo.

---

## [Não publicado] — 2026-09-17 (Terminal SSH: OLT Parks sem fabricante no cadastro)

### Corrigido

- **OLT Parks abria e fechava na hora com "Aiee, segfault!"** quando o acesso não tinha modelo nem
  "parks" no tipo (ex.: OLT-IT_STO.ANT-23, via DS TECH): a conexão ia pelo Paramiko, cujo
  `invoke_shell` derruba a CLI do firmware. Agora o banner `SSH-2.0-Parks` desvia, antes da
  autenticação, para o caminho pexpect (ssh do sistema) já usado nas Parks cadastradas.

---

## [Não publicado] — 2026-09-17 (HLD reutilizável, cenário TO-BE e Change Plan)

### Adicionado

- **HLD — Arquitetura de rede** como documento estruturado e reutilizável para qualquer cliente: o
  HLD Startnet virou o modelo padrão, parametrizado pelo ASN, pelo /32 IPv6 e pelos RRs/BNGs
  sugeridos dos backups. Formulário **Convenção** (catálogo de VRFs, RTs, communities, LP, IX,
  segurança, endereçamento, underlay, MTU alvo) que recalcula o documento.
- **Communities no formato certo para o ASN**: ASN de 4 bytes usa large community `ASN:valor:0`
  (RFC 8092), porque `272648:20000` não existe como community padrão; o HLD e o plano explicam e
  validam (também RT > 16 bits e uso de 198.18.0.0/15).
- **Cenário de topologia TO-BE**: clone do mapa editado no próprio editor de topologia em modo cenário
  (grava só no cenário), com papéis-alvo múltiplos por nó (RR01/RR02/BNG01…), nós/enlaces novos ou a
  remover, loopback alvo, BNG de destino, MTU alvo, custo e lote por enlace.
- **Change Plan TO-BE** gerado pelo motor de diferenças (AS-IS + HLD + cenário + mapeamentos): waves
  0–9 com itens `atual → alvo` por enlace, equipamento, VRF, serviço L2/L3 e sessão de borda; lotes
  da Wave 1, papéis-alvo, decisões pendentes e referências. Tela **Fontes e mapeamentos** com
  sugestões (VRF legada → catálogo, contratante de cada L2VPN, papéis, BNG de destino, communities).
- Tela **Arquitetura de rede** do cliente reorganizada no fluxo HLD → AS-IS → cenário → plano.

### Corrigido

- O extrator guardava o IP das interfaces como endereço de rede (`172.24.64.0/29`); agora guarda o do
  host (`172.24.64.1/29`), o que também melhora o mapa IP → equipamento do AS-IS.
- Listas numeradas no DOCX recomeçam em 1 em cada lista (o estilo do Word continuava a numeração
  do documento inteiro).

### Detalhes

- Migração `projeto_rede/0002_hld_tobe_cenario` (campo `dados`, tipo `hld`, tabela
  `CenarioTopologia`). `topo_main.js` → `?v=48`; mudanças só valem com `window.TOPO_CENARIO`.
- Extrator Huawei lê `ospf ldp-sync`, `ospf cost`, timers de BFD, `import-route` no OSPF,
  `ppp mru`, `tcp adjust-mss` e `jumboframe`.
- 44 testes (16 novos), incluindo o modo cenário num Chrome real.

Detalhes em [docs/PROJETO_REDE_TOBE.md](docs/PROJETO_REDE_TOBE.md).

---

## [Não publicado] — 2026-09-17 (AS-IS da infraestrutura gerado dos backups)

### Adicionado

- **AS-IS da Infraestrutura de Rede** (app novo `projeto_rede`, só para o Administrador). Na aba
  *Documentação de Rede* do cliente, o botão **AS-IS da Infraestrutura** abre a tela de documentos,
  onde **Gerar AS-IS** lê o último backup de cada acesso, a topologia e o cadastro e monta o documento
  no formato do AS-IS da Startnet: capa com tabela de controle, sumário executivo, inventário de
  RRs/PEs, underlay (OSPF, LDP, RSVP-TE, BFD, MTU), achados `AS-IS-NNN` por severidade, BNG/PPPoE/CGNAT,
  upstreams e ISP downstreams (entrega, prefixos, LP, communities), VRFs e parceiros, L2VPNs,
  communities com as faixas de prepend, segurança de gerência, riscos, status formal e anexo de fontes.
- **Editor no próprio sistema**: capa e seções editáveis (rich text, tabelas com inserir/excluir
  linha e coluna, caixas de destaque, severidade), reordenar/criar/excluir seções, salvamento
  automático com detecção de conflito, revisões com versão (1.0 → 1.1), histórico com restauração,
  recálculo de uma seção ou do documento inteiro a partir dos backups mais recentes (preservando as
  seções escritas à mão).
- **Exportação** em PDF (Chrome headless, cabeçalho/rodapé com paginação) e DOCX (python-docx, com
  capa, sumário, tabelas no padrão do documento e numeração de páginas).
- Classificação das sessões eBGP **pela política** (o que recebe e o que anuncia), não pela descrição.
  Nos backups da Startnet isso revelou que a prefix-list `DEFAULT-V6` de Juruena é `:: 0 less-equal 48`
  (full routing IPv6 para MUNDONET e WEBNET, que o documento manual registrava como default).

### Alterado

- Na seção 3 do AS-IS, **Demais equipamentos cadastrados** passou a vir agrupada pela função do
  cadastro (BRAS, CGNAT, ROTEADOR, SWITCH L2…), um subtítulo com a contagem por função e a coluna de
  gerência no lugar da coluna de função.
- **Switch L3 é PE.** A função do cadastro (Switch L3 / Roteador PE) passou a definir o PE: antes
  o switch só virava PE se o backup tivesse VRF ou L2VPN (o SW3-PE-TUTI saía como "P") e os sem
  backup (SW3-PE-PARANAITA, SW3-PE-TREVO-PARANAITA) sumiam do inventário. Agora entram na tabela
  de PEs; os sem backup aparecem com o IP de gerência e "Sem backup analisado".

### Detalhes

- Dependência nova: `python-docx==1.2.0`. Migração `projeto_rede/0001_initial` (2 tabelas).
- `crm_db` é SQL_ASCII: o `JSONField` do Django não grava acento (`\u00ed` é recusado pelo jsonb).
  Os campos do documento usam `JSONTextoField` (JSON em `TextField`).
- `base.html` não emite `{% csrf_token %}`; as telas novas incluem o próprio token.
- Nenhum segredo sai dos extratores (senhas, chaves, communities SNMP só como contagem); HTML do
  editor passa por lista de permissões no cliente e no servidor.
- 26 testes, incluindo o fluxo completo num Chrome headless real.

Detalhes em [docs/PROJETO_REDE_ASIS.md](docs/PROJETO_REDE_ASIS.md).

---

## [Não publicado] — 2026-09-16 (IPAM: salvar "travado" e aba lenta em cliente grande)

### Corrigido

- **"Salvar" da sub-rede parecia travado.** O servidor recusava (sub-rede já existente), mas o
  alerta de erro abria atrás do modal do IPAM. Os alertas e as confirmações globais agora ficam
  acima de qualquer modal.
- A checagem de sub-rede duplicada compara a rede, não o texto digitado, e a mensagem diz qual
  sub-rede já existe (CIDR e descrição).
- **Documentação IP demorava ~15 s para abrir em cliente grande.** A listagem de sub-redes fazia
  2 queries por sub-rede: foram de 2.055 queries (2,6 s) para 2 (~0,3 s). Prefixos e VLANs também
  contam em lote. Além disso, a lista de sub-redes era baixada de 5 a 7 vezes ao abrir a aba, e
  agora desce uma vez só.

---

## [Não publicado] — 2026-09-16 (IPAM: excluir bloco leva as sub-redes quebradas)

### Corrigido

- **Os `/30` de um bloco excluído voltavam quando o bloco era recriado.** Excluir um prefixo só
  desligava as sub-redes dele (FK `SET_NULL`); como a árvore agrupa por CIDR, elas reapareciam
  sob o bloco novo. Agora excluir um prefixo ou uma sub-rede apaga junto as sub-redes contidas nele
  (e os IPs delas), preservando o que está dentro de um prefixo mais específico, que é reancorado
  no avô. A confirmação avisa quantas sub-redes/IPs vão junto.
- Criar sub-rede com um CIDR que já existe no cliente passou a ser recusado (gerava `/24` duplicado).

---

## [Não publicado] — 2026-09-15 (Atendimento: responder citando uma mensagem)

### Adicionado

- **Responder citando uma mensagem, igual ao WhatsApp** — seta de responder no balão (ao lado do
  lápis, da lixeira e da carinha), barra "Respondendo a…" em cima do compositor (`Esc` cancela) e o
  bloco citado dentro da bolha da resposta. Clicar no bloco rola até a mensagem original, que pisca.
  Vale para texto e para mídia.
- **A citação passou a valer nos dois sentidos.** A resposta que o cliente manda do celular chega
  como `contextInfo` pendurado no corpo da mensagem (em `extendedTextMessage` quando é texto, e
  dentro do objeto de mídia quando é foto/áudio). O CRM ignorava isso: o balão aparecia solto e
  ninguém sabia a que ele respondia. Agora liga no balão de cá pela FK `reply_to`; quando a citada
  não está no chamado (anterior à conexão atual, ou de um chamado fechado), guarda o trecho solto
  em `reply_preview`/`reply_sender_name` e o bloco aparece sem clique.
- Duas réguas em `ConversationService.pode_responder`: para o cliente, só o que existe no WhatsApp
  (mesma régua de `pode_reagir`); em comentário interno, qualquer mensagem da conversa, inclusive
  outra nota interna — a citação não sai do CRM. Escolher uma nota interna já entra no modo
  "Comentário Interno"; voltar para o modo WhatsApp desfaz a citação.

### Corrigido

- **A mídia enviada pelo CRM ficava para sempre com um id que não existe no WhatsApp**
  (`local_media_…`): `EvolutionAPIClient.send_media`/`send_audio` não devolviam o `message_id` e
  nada era gravado de volta. Por isso a foto que nós mandamos não podia ser citada, editada nem
  apagada. Agora devolvem `(ok, message_id)` como o `send_text` já fazia, e o `external_id` é
  trocado pelo wamid depois do envio.

### Detalhes

- A citação é resolvida e validada **antes** de gravar a Message, de forma síncrona — é a última
  janela para recusar com um motivo que chega à tela, já que o envio em si vai em background.
  Em grupo, sem o `participant` da mensagem citada (que vem de `find_message_key`), o envio é
  recusado em vez de sair solto, para o CRM não mostrar uma citação que o cliente não recebeu.
- `quoted` vai no corpo do próprio `sendText`/`sendMedia` da Evolution 2.x. Campo vazio na key
  (`participant` em conversa 1:1) é descartado por `montar_quoted`.
- Mensagem agendada não cita (`ScheduledMessage` não tem esses campos) — a tela avisa em vez de
  descartar a citação em silêncio.
- Migração `atendimento/0019_message_reply_to` (4 campos na `Message`).
- `ResponderMensagemTest`, 23 casos.

Detalhes em [docs/ATENDIMENTO.md](docs/ATENDIMENTO.md) → "Responder citando uma mensagem".

---

## [Não publicado] — 2026-09-15 (Proxy web: buraco negro de PMTU no servidor do proxy SSH)

### Corrigido

- **Acesso 1455 (DS TECH) abria o HTML, mas CSS/JS/imagens davam 502** — o servidor do proxy
  SSH (ProxyIsp) está com MTU 4096 num caminho de 1500. Resposta de 1 pacote passava, o resto
  travava sem nenhum byte. A correção certa é MTU 1500 na VM do cliente. Até lá o CRM contorna:
  requisição pelo túnel que estoura o tempo roda no proxy `ping -M do -s 1473 <host>`. Se a rota
  aprender o MTU (`ip route get` com `mtu N`), a requisição é refeita numa conexão nova, e o
  priming passa a ser renovado a cada 8 min para aquele proxy e host (`ProxyEngine._pmtu_*`).

Detalhes em [docs/proxy_web_acessos.md](docs/proxy_web_acessos.md) → "Buraco negro de PMTU no servidor do proxy SSH".

---

## [Não publicado] — 2026-09-15 (Proxy web: SPA React sem basename ficava em branco)

### Corrigido

- **TOMICH OBSERVER (acesso 1116) "simula abrir mas não abre" pelo proxy web** — tudo respondia
  200 (HTML, JS, CSS, API), mas a tela ficava em branco. A SPA usa `<BrowserRouter>` sem
  `basename`: o router via o caminho do proxy (`/clientes/acessos/1116/web/80/http/`), caía no
  coringa `<Navigate to="/">` e o `replaceState` injetado recolocava o prefixo, voltando pro
  coringa. O override de `Location.prototype.pathname` não pega no Chrome (`pathname` é
  propriedade própria de `location`).
- Respostas JavaScript do proxy agora passam por `ProxyEngine._rewrite_js`: o default `"/"` do
  `basename` do `Router` do react-router 6 vira `window.__crmRouterBase(location)`, helper
  injetado no HTML que devolve o `proxy_base` só quando a localização do router está dentro dele
  (HashRouter e basename explícito ficam como estavam).
- JS reescrito sai com `Cache-Control: no-cache` (sem `ETag`/`Last-Modified`/`Expires`): o
  device manda `max-age` de 30 dias.
- **Cache antigo no navegador segurava o bug mesmo depois do deploy**: quem já tinha aberto o
  acesso continuava com o bundle sem correção (o F5 nem pedia o JS). O HTML reescrito agora
  versiona `<script src>` e `modulepreload` do device com `?crmv=<versão>` e publica um import map
  da URL original para a versionada, para que um chunk importando o entry não carregue o módulo
  duas vezes. Versão em `ProxyEngine.VERSAO_ASSETS`.

Detalhes em [docs/proxy_web_acessos.md](docs/proxy_web_acessos.md) → "SPA React simula abrir mas não abre".

---

## [Não publicado] — 2026-09-15 (Topologia: IP e interface do enlace sobrepostos)

### Corrigido

- **Rótulos de IP P2P e de interface um em cima do outro em enlace inclinado** — no enlace
  quase vertical do `BA-TEI-A01-SW-CORE-01` o `198.18.96.133/30` ficava coberto pelo
  `XGigabitEthernet0/0/1` (`topo_main.js`, `_renderLink`). O afastamento da linha era 12 px fixos
  na perpendicular, o que só funciona com a perpendicular vertical: as caixas têm ~100×14 px, e
  num enlace inclinado 12 px não tiram nem metade da caixa de cima da linha. Agora cada caixa é
  afastada pela sua meia-extensão na direção da normal — a borda fica a `max(5, w/2+4)` px da linha
  em qualquer ângulo, com IP e interface em lados opostos.
- **Enlace curto**: os dois IPs (mesmo lado da linha) se sobrepunham entre si e ao rótulo
  `10 Gbps`. Rótulo de ponta que colide com o do meio ou com o vizinho do mesmo lado é empurrado
  para fora da linha.
- `topo_main.js?v=47` no `topologia_editor.html` para furar o cache do navegador.

Detalhes em [docs/topologia.md](docs/topologia.md) → "Reincidência em enlace inclinado e em enlace curto".

---

## [Não publicado] — 2026-09-15 (Usuários: login restrito por função vira somente leitura)

### Alterado

- **Login do portal com hosts restritos (por função ou host a host) só visualiza**: na aba Acessos
  somem Editar, Duplicar, Excluir, Adicionar/Importar Host, "+ protocolo" e o formulário de
  comentário, e o card não mostra mais usuário/senha. O botão **Acessar** continua funcionando
  (a credencial é lida do banco no servidor). Regra em `usuario.perms.acessos_somente_leitura`.
- APIs `buscar_acesso`, `terminal/acessos` e `topologia/hosts` devolvem usuário/senha vazios para
  esses logins; cadastrar, importar, protocolos extras e comentários respondem 403.

### Segurança

- `editar_acesso` e `deletar_acesso` não verificavam permissão: agora passam por
  `perms.pode_alterar_acesso` (host do próprio escopo e fora do modo somente leitura).

### Testes

- `usuario.tests.AcessosSomenteLeituraTest` (9 testes; 36 no app).
- Doc: [docs/HOSTS_POR_USUARIO.md](docs/HOSTS_POR_USUARIO.md).

---

## [Não publicado] — 2026-09-15 (Tarefas: checklist no Kanban do cliente e modal sem vão)

### Corrigido

- **Modal "Nova Tarefa" do Kanban do cliente com vão vazio embaixo**: abria com `display:flex`, mas
  o `style.css` global não usa mais flex no `.modal-overlay`, então o card esticava até 90% da tela.
  `align-self:flex-start` nos modais da aba Tarefas.

### Adicionado

- **Checklist no modal do Kanban do cliente** (e opcional na tarefa única do dashboard): lista de
  itens com Enter para o próximo e ✕ para remover. O modal também alterna **Tarefa única / Rotina
  mensal** para back-office, com "Repetir todo dia".
- **Adicionar e remover itens em tarefa existente** nos modais de edição (dashboard e Kanban). Item
  novo reabre tarefa concluída; remover o único pendente conclui.
- Chips com as rotinas mensais do cliente acima do Kanban.
- 10 testes novos (40 no total em `tarefas/tests.py`).

---

## [Não publicado] — 2026-09-15 (Tarefas: rotinas mensais com checklist e "Nova Tarefa" dentro das listas)

### Adicionado

- **Rotinas mensais**: tarefa que se repete todo mês no dia escolhido, feita como checklist.
  Modelos `Rotina`/`RotinaItem` e `TarefaChecklistItem`; a `Tarefa` ganhou `rotina` e
  `competencia` (migração `tarefas.0003_rotinas_checklist`, só adiciona tabelas e colunas
  nulas). No dia, uma tarefa comum é criada com prazo às 23:59, responsáveis e checklist
  copiados, e entra em Atrasadas/Minhas/Kanban como qualquer outra. Dia 31 cai no último dia
  de meses curtos; não cria ocorrência já vencida; tarefa do mês excluída não volta.
- **Seção "Rotinas mensais" no dashboard**: estado de cada rotina (agendada, vence, atrasada,
  concluída, pausada), barra de progresso, checklist expandido para marcar como verificado
  (quem e quando), editar/pausar/excluir e resumo "x de y itens verificados".
- **Checklist marcado por AJAX** (`/tarefas/checklist/<id>/marcar/`): primeiro item põe a tarefa
  em andamento e quem marcou assume; todos marcados concluem; desmarcar reabre. Aparece também
  no modal de edição do dashboard e do Kanban do cliente, com selos **Rotina** e `2/4` nas
  linhas e cartões.
- Beat `tarefas-gerar-rotinas-mensais` de hora em hora (idempotente).

### Alterado

- **Botão "Nova Tarefa" saiu do cabeçalho**: no dashboard virou **+ Adicionar tarefa** no fim de
  "Minhas Tarefas" (já atribuída a quem clicou) e de "Não Assumidas", mais **+ Nova rotina
  mensal**; o modal alterna **Tarefa única / Rotina mensal**. No Kanban do cliente, virou
  **+ Adicionar tarefa** no pé da coluna Pendente.

### Corrigido

- **Prazo no Kanban do cliente aparecia 3 h adiantado** (formatado em UTC): 23:59 saía como
  "02:59" do dia seguinte. Agora usa o fuso local.
- 30 testes em `tarefas/tests.py` (23 novos). Detalhes em `docs/TAREFAS.md` → "Rotinas mensais
  com checklist".

---

## [Não publicado] — 2026-09-14 (Ações do card de acesso todas na linha)

### Alterado

- **Rodapé do card de acesso sem o menu ⋯**: adicionar protocolo, duplicar, automação BGP e excluir
  (em vermelho) voltaram a ser ícones na mesma linha de backup, comentários, auditoria e editar. Ícones
  de 28 px; card estreito quebra a linha e o **Acessar** continua à direita. Saíram o `<details>` do
  menu, o CSS `.ac-menu*` e `fecharMenusAcesso`.

---

## [Não publicado] — 2026-09-14 (Acesso web via proxy mais rápido)

### Melhorado

- **Caminho direto do proxy web reaproveita a conexão com o equipamento**: `ProxyEngine._direct` usava
  `requests.request()`, que abre TCP e refaz o handshake TLS a cada asset. Agora usa uma
  `requests.Session` compartilhada com pool por host (`_sessao_direta`). O cookie jar recusa tudo, para
  cookie de equipamento nunca passar de um usuário para outro. PBS da Conecta ISP: requisição pequena de
  ~546 para ~170 ms; 6–7 assets de 6,3 s para 4,2 s na primeira abertura e 2,0 s nas seguintes.
- **gzip na rota do proxy web no nginx** (`/etc/nginx/sites-enabled/crm`, fora do git): JS, CSS, JSON,
  XML e SVG dos equipamentos iam crus até o operador (o `ext-all.js` do Proxmox tem 2,3 MB; comprimido,
  ~670 KB).
- `clientes/tests_proxy_engine_sessao.py` (reuso de conexão, cookie não fica na sessão, cookie do
  browser repassado). Detalhes e o que ficou de fora (HTTP/2) em `docs/proxy_web_acessos.md` →
  "Acesso web demorando para abrir".

---

## [Não publicado] — 2026-09-14 (Proxmox dava 401 depois do login pelo proxy web)

### Corrigido

- **Proxmox Backup Server (e PVE novo) respondia 401 em tudo depois do login pelo proxy web**: as
  versões novas gravam o ticket pelo servidor (`Set-Cookie: __Host-PBSAuthCookie=PBS:root@pam:…`,
  HttpOnly), e o proxy copiava o cookie com `set_cookie` do Django, que põe **aspas** em valor com `@`,
  `/` ou `=`. O browser devolvia as aspas e o PBS não reconhecia o ticket ("Connection error 401:
  Unauthorized", reproduzido no PBS da Conecta ISP). Novo `_repassar_cookie_do_device`
  (`clientes/views.py`) grava o valor cru e preserva `Expires`, `Max-Age` e `HttpOnly`; antes o
  `Expires` era descartado e o cookie de logout nunca expirava. Detalhes em
  `docs/proxy_web_acessos.md` → "Proxmox (PBS/PVE novos) responde 401".

---

## [Não publicado] — 2026-09-14 (Card de acesso piscava sem estilo ao carregar)

### Corrigido

- **Cards de acesso apareciam feios por alguns segundos ao abrir a página ou depois de editar**: o
  CSS do card novo estava num `<style>` perto da linha 6450 de `listar.html`, depois de todos os cards
  e de um `<script src>` que trava o parser. O navegador desenhava os cards só com o `style.css`
  antigo até chegar nesse bloco. Editar um acesso faz `location.reload()`, então acontecia também aí.
  O bloco foi para `{% block extra_css %}` (no `<head>`), sem mudar nenhuma regra. Teste
  `test_css_do_card_vem_antes_dos_cards`; detalhes em `docs/frontend_acessos.md` → "CSS no `<head>`".

---

## [Não publicado] — 2026-09-14 (Card de acesso: cor do fabricante e rodapé de ações)

### Alterado

- **Cabeçalho do card de acesso com a marca**: faixa de 3 px no topo, ícone da função do equipamento
  (OLT, switch, roteador, CGNAT, firewall, VM, rádio…) num quadrado e nome do fabricante na cor da
  marca. A cor sai de `Modelo_equipamento.fabricante` por CSS (`data-fabricante` + `--ac-marca`), sem
  migração; fabricante sem cor definida fica ciano. O modelo aparece sem o fabricante repetido
  (`Modelo_equipamento.nome_sem_fabricante`).
- **Ações no rodapé**: backup, comentários, auditoria e editar ficam no rodapé, ao lado do
  **Acessar**. Adicionar protocolo, duplicar, automação BGP e excluir (em vermelho, separado) vão
  para o menu **⋯**. As abas **Padrão / +** saíram do card.

### Testes

- `tests_card_acesso.py`: cabeçalho com fabricante e ícone, rodapé e menu, card sem modelo nem
  função, e `nome_sem_fabricante` (15 casos no arquivo).

---

## [Não publicado] — 2026-09-14 (Novo card de acesso)

### Alterado

- **Card de acesso redesenhado**: a tabela de `// RÓTULO … valor` (uma linha por campo) virou
  cabeçalho com nome, modelo e IP; três blocos (Ping, porta e Último acesso); linhas de Usuário,
  Senha e Senha root com botão de copiar; e uma linha **Acessos** em pílulas (padrão, extras e
  Winbox), que substitui Porta, Protocolo, Outros acessos e winbox. VLAN e IPv6 só aparecem quando
  preenchidos. O **Acessar** virou botão azul sólido com contador de opções; a escolha no meio do
  card continua igual. Ícones e abas Padrão/+ ficaram, menos o globo de ping: o bloco Ping
  substitui (o modal de ping/traceroute ficou sem botão).

### Adicionado

- **Teste de ping e porta no card**: `GET /clientes/acessos/status/<id>/` (`status_acesso`) faz
  ping de 3 pacotes e conexão TCP na porta padrão pelo mesmo caminho do ping (proxy SSH com canal
  `direct-tcpip`, túnel OpenVPN ou direto). Só roda quando alguém clica no bloco, para não abrir um
  SSH no proxy por card ao carregar a página. O ponto do cabeçalho fica verde, amarelo ou vermelho.
- **Último acesso e "acessado por"** no card, da `AcessoSessao` mais recente (anotação por
  `Subquery` em `listar_clientes`). "Acessado por" só para a equipe.
### Corrigido

- **Latência do ping nunca aparecia no servidor**: `parsear_output_ping` só reconhecia
  `min/avg/max/stddev` (macOS), e o `ping` do Linux imprime `min/avg/max/mdev`. O modal de ping
  mostrava só pacotes e perda, sem Min/Avg/Max. O regex aceita os dois formatos.

### Testes

- `clientes/tests_card_acesso.py` com 12 casos. Detalhes em `docs/frontend_acessos.md` → "Card de
  Acesso".

---

## [Não publicado] — 2026-09-11 (Reagir a mensagem com emoji no atendimento)

### Adicionado

- **Reação com emoji no chat do atendimento, igual ao WhatsApp**: uma carinha ao lado do balão
  abre as seis reações do WhatsApp (👍 ❤️ 😂 😮 😢 🙏) e um "+" com mais 24. A reação chega ao
  celular do cliente (`POST /message/sendReaction` da Evolution) e aparece como pílula com
  contorno verde. Clicar nela tira a reação. É síncrono e o WhatsApp é chamado primeiro: se
  recusar, nada aparece no CRM. Uma reação por conta, porque a instância é um número só e o
  WhatsApp guarda uma reação por número; reagir de novo troca a anterior, mesmo sendo de outro
  atendente. Em grupo, o WhatsApp só liga a reação à mensagem do cliente com o `participant` na
  key, e o CRM não guardava esse dado. A key completa passou a vir do `/chat/findMessages` da
  Evolution, então não houve migração. Sem a key, a reação à mensagem do cliente em grupo é
  recusada em vez de ficar só no CRM. Rota nova `POST /atendimento/api/message/<uuid>/react/`,
  `ReagirMensagemTest` com 17 casos. Detalhes em `docs/ATENDIMENTO.md` → "Reagir a uma
  mensagem com emoji".

---

## [Não publicado] — 2026-09-11 (Usuários adicionais somiam na edição do cliente)

### Corrigido

- **Editar um cliente desvinculava os usuários adicionais**: o modal de edição abria com as tags
  de "Usuários adicionais" vazias, porque o `editarCliente` de `static/js/cadastrar_cliente.js`
  aceitava 11 argumentos e ignorava o 12º, a lista que o template já mandava. Como o salvar grava
  exatamente o que está nas tags, qualquer edição (telefone, notas...) apagava todos os
  adicionais. Agora o template manda `{id, username}` de cada adicional e o JS preenche as tags.
  O nome vai junto porque a lista de usuários do Consultor/Operador exclui quem já está vinculado
  a um cliente. O script ganhou `?v=` para o navegador não reaproveitar a versão antiga.

---

## [Não publicado] — 2026-09-11 (Aviso de permissão repetido no portal)

### Corrigido

- **Login do portal recebia "Você não possui permissão para acessar esta página." sem motivo**:
  uma aba do atendimento de outra conta, esquecida aberta no mesmo navegador, continuava fazendo
  polling depois do login do portal. Cada consulta era redirecionada para o `quadro_geral`, cujo
  `admin_required` enfileirava o aviso na sessão nova. Resultado: uma pilha de avisos no dashboard
  do cliente, a cada 8 s. Agora o `staff_required` do atendimento responde API/AJAX com 401
  (sem sessão) ou 403 (sem acesso), sem redirect e sem aviso, e o polling do chat para ao receber
  esses status. O login do portal que abre uma tela do atendimento vai direto para o próprio
  dashboard, sem passar pelo `quadro_geral`.

---

## [Não publicado] — 2026-09-11 (Local-preference 9000 no downstream)

### Alterado

- **Sessão de cliente (downstream) entra com local-preference 9000 por padrão**: a
  route-policy de entrada gerada ao subir um downstream sempre leva
  `apply local-preference 9000`, mesmo com o campo vazio no formulário. Antes o padrão
  sugerido era 4000, e o campo vazio fazia a policy sair sem local-preference. Um valor
  informado no formulário continua valendo no lugar do padrão.

---

## [Não publicado] — 2026-09-11 (PTT novo no modelo dos PTTs da caixa)

### Alterado

- **PTT novo sai clonado de um PTT que já está no ar**: as route-policies de um IX novo
  deixaram de vir do template do código. Agora são copiadas, node a node, das policies de um
  PTT da própria caixa. Na caixa de referência, o modelo é o ix-01 (PTT-SP). A cópia troca só o
  nome, os community-filters `ix-01-*` pelos do slot novo, o ASN do prepend (com fake-as) e a
  local-preference do formulário. O resto sai igual ao modelo, como `BOGONS-V4` e
  `apply community 65109:60100` sem `additive`. O parser Huawei passou a guardar o texto de cada
  node da route-policy no snapshot (`route_policies_texto`). Operadora e CDN continuam no
  template, assim como o IX quando a caixa não tem PTT no ar ou o snapshot é anterior a isso.

---

## [Não publicado] — 2026-09-11 (PTT novo em slot preparado para outro)

### Corrigido

- **PTT novo saía com a policy de saída de outro PTT**: no "＋" de IX, o seletor abria no
  primeiro slot da lista, e ali estava o ix-02, que tem config pronta para o PTT-RJ mas nenhuma
  sessão. Ao subir o PTT-CUIABA nele, a policy de entrada saía com o nome novo, mas a de saída
  era a `AS26162-PTT-RJ-V4-OUT`, e o Cuiabá ficava nas communities 602xx do RJ. Agora o backend
  recusa um nome diferente do nome do slot preparado e indica o primeiro slot livre do tipo. No
  slot livre, as policies IN e OUT saem com o nome novo e o layout completo dos demais PTTs.
  Com o mesmo nome, o slot preparado continua sendo completado como antes.

### Alterado

- **Formulário "＋" começa num slot livre**: pré-seleciona o primeiro slot sem sessão e sem
  config de outro circuito, e não mais o primeiro da lista. Ao trocar para um slot sem nome, o
  nome digitado é mantido. Se o nome não bater com o do slot, o resumo avisa antes do preview.

---

## [Não publicado] — 2026-09-11 (Peer repetido na automação BGP)

### Corrigido

- **Peer IPv6 repetido passava pela checagem**: ao subir circuito ou downstream, o IP do peer
  era comparado como texto com o do backup. A Huawei grava IPv6 em maiúsculas
  (`2001:12F8:0:26::253`), então o mesmo peer digitado em minúsculas ou por extenso não era
  reconhecido. Os comandos iam para a caixa e o peer já existente entrava no grupo novo, mas as
  route-policies antigas, configuradas nele próprio, continuavam valendo no lugar das do grupo.
  A comparação agora usa o IP normalizado, tanto na checagem quanto no registro otimista do
  snapshot.

### Alterado

- **Erro de peer repetido diz de quem é a sessão**: a mensagem traz a descrição e o ASN da
  sessão encontrada no último backup, por exemplo `(PTT-TITANIA-V4-RS2, AS26162)`, e orienta a
  gerar backup novo caso ela já tenha sido removida. Assim fica claro na hora quando sobrou peer
  de uma config antiga. O mesmo IP informado duas vezes no formulário ganhou mensagem própria.

---

## [Não publicado] — 2026-09-11 (Protocolos extras de acesso no host)

### Adicionado

- **Mais de um protocolo de acesso no mesmo host**: a aba **+** do card do host fica ao lado de
  "Padrão" e até aqui não fazia nada. Agora ela abre no próprio card, sem modal, um formulário de
  Porta e Protocolo (SSH, Telnet, HTTP, HTTPS, RDP). IP e credenciais são os do acesso padrão.
  Os protocolos cadastrados aparecem na linha "Outros acessos", com × para remover. Novo modelo
  `AcessoProtocolo` (migração 0115), com rotas `acessos/<id>/protocolos/adicionar/` e
  `acessos/protocolos/<id>/remover/`.
- **Acessar com escolha**: se o host tem protocolo extra (ou porta Winbox, ver *Alterado*), o
  botão **Acessar** escurece o card e
  mostra no meio dele o padrão e os extras para escolher (clique fora, × ou Esc fecham); sem
  extra, abre direto como antes. A rota segue a regra do acesso padrão.
  SSH, Telnet e RDP com IP privado passam pelo proxy SSH ou pelo OpenVPN do cliente; com IP
  público, vão direto. HTTP/HTTPS com IP privado tenta primeiro o proxy web do CRM e, se ele
  falhar, abre direto; com IP público, abre no navegador. O terminal manda `protocolo_id` e o
  consumer troca porta e protocolo só em memória (`Acesso.aplicar_protocolo_extra`). Sessão compartilhada de protocolo extra tem chave
  própria, e o link externo continua só no acesso padrão.

### Corrigido

- **Acesso RDP aparecia como Winbox Web**: a página de RDP reaproveita o `winbox.html`, que
  mostrava "Preparando WinBox" fixo no carregamento e só o IP no título da aba. Agora título e
  splash seguem o modo: "RDP · IP" e "Preparando acesso RDP" (e "WebFig" no WebFig via VNC).
  A conexão em si já era RDP (xfreerdp); só o texto estava errado.

### Alterado

- **Winbox na escolha do Acessar**: host com porta Winbox também abre o painel de escolha no
  **Acessar**, com "Winbox" (Web 4.2) e "Winbox 3.43" (legado) ao lado do padrão e dos extras.
  Os dois botões grandes de Winbox Web embaixo do Acessar saíram do card. Da barra de ícones
  também saíram `</>` (terminal), Winbox, 3.43 e interface web (proxy), todos cobertos pelo
  **Acessar**.
- **Acesso web com IP privado: proxy primeiro, direto se falhar**: HTTP/HTTPS de host com IP
  privado passa a tentar primeiro o proxy web do CRM, tanto no **Acessar** padrão quanto no
  protocolo extra. Se o proxy falha, a mesma aba abre a conexão
  direta no navegador. Contam como falha: nenhum proxy SSH/OpenVPN, equipamento sem resposta,
  erro interno ou mais de 15 s. As páginas de erro do proxy levam o header `X-CRM-Proxy-Falha`,
  que separa falha do proxy de resposta do equipamento (um 401 ou 404 do device conta como proxy
  funcionando). Antes, o **Acessar** padrão abria sempre direto e o ícone de interface web ia
  sempre pelo proxy.
- **Backup busca o SSH do host**: `realizar_backup` usa `Acesso.porta_ssh()`, que dá a porta
  principal quando o protocolo principal é SSH e, se não for, a do primeiro SSH extra. Um host
  com HTTP como principal passa a fazer backup pelo SSH extra. Sem SSH cadastrado, nada muda.

Doc: [docs/acessos_protocolos_extras.md](docs/acessos_protocolos_extras.md).

---

## [Não publicado] — 2026-09-10 (OpenVPN no MikroTik: usuário no profile de VPN da RB)

### Corrigido

- **OpenVPN gerado pela aba VPN não alcançava rotas que o L2TP da mesma RB alcançava**: o túnel
  subia, mas o usuário caía no profile `OPEN_VPN`, com pool fixo `192.168.250.128-254` e regra
  `NAT_OpenVPN` mascarando **tudo** para o IP público, sem exceção para destino interno. A rede
  do cliente é montada em cima do pool do L2TP: na CONECTONLINE (192.140.66.160) o NAT do L2TP isenta
  `LOOPBACKVPNS`, as loopbacks dos sites Starlink ligados por L2TP. O usuário OpenVPN chegava nesses
  sites com origem pública e a resposta saía pela internet do site. Na 45.180.36.1, o tráfego pela
  `Procyon-VPN` sai sem NAT e a outra ponta não conhece o 192.168.250.x.

  Agora, por padrão, o usuário entra no **profile PPP de VPN que a RB já usa**
  (`_detectar_profile_vpn`: o mais usado pelos secrets L2TP/PPTP/SSTP/OVPN, com local-address e
  pool). Plano de assinante nunca é escolhido: ficam de fora o default-profile dos pppoe-servers,
  profiles usados por secrets pppoe e profiles com rate-limit. Na ALTA RADIO, um secret pptp
  apontava para o profile `pppoe`. Na dúvida, cai no pool próprio. Nesse modo, pool, profile e NAT
  próprios não são criados. O pool próprio (`OPEN_VPN`) virou
  opção em *Configurações avançadas → Profile PPP dos usuários*, e antes de criá-lo a plataforma
  confere se ele se sobrepõe a rotas da RB (`_rotas_no_pool`). Novos campos
  `OpenVPNConfig.usar_profile_existente` e `ppp_profile` (migração 0114); o profile usado aparece
  no card, e usuários adicionais entram no mesmo profile.
- **Servidor OpenVPN do cliente era sobrescrito**: no RouterOS v6 (e na maioria dos v7) só existe um
  `ovpn-server`, e o `set` trocava porta, certificado e profile do servidor que o cliente já usava
  (na 45.180.36.1 o servidor próprio da 51194 virou o da plataforma na 61194). Nos v7 com lista de
  instâncias, `remove [find]` apagava todas. Agora a execução aborta, sem alterar nada, se houver
  servidor ativo com certificado que não é o da plataforma. Em modo lista, remove só as instâncias
  da plataforma.
- **`_pool_cidr` sempre usava "IP inicial + /25"**: num pool `.2-.254` o NAT cobria só `.0/25`.
  Passou a usar o menor prefixo que cobre o pool inteiro.

Configurações antigas continuam como estão nas RBs: nada é reconfigurado sozinho. Doc:
[docs/openvpn_mikrotik_servidor.md](docs/openvpn_mikrotik_servidor.md).

---

## [Não publicado] — 2026-09-08 (Arquivos/Firmware: links de compartilhamento por IP)

### Corrigido

- **Link de compartilhamento sai com IP, e o HTTP é HTTP de verdade**: a lista de protocolos do
  modal montava HTTP, HTTPS, FTP, SFTP e o comando Cisco com o **domínio** (`crm.tomich.com.br`),
  vindo de `request.build_absolute_uri()`. Dois problemas:

  - a linha rotulada **HTTP** aparecia como `https://…`, porque a URL já nascia HTTPS (o acesso ao
    CRM é por HTTPS) e o `replace('http://', 'https://')` que gerava a linha HTTPS não tinha o que
    trocar — as duas linhas saíam idênticas;
  - OLT e roteador raramente têm DNS configurado, então o hostname não resolvia no equipamento.
    TFTP e os comandos Huawei já usavam o IP resolvido (`_resolver_ip`); o resto não.

  Agora `_gerar_links` monta **todos** os links a partir do IP resolvido, e HTTP e HTTPS são
  montados separadamente em vez de um derivar do outro. A porta só entra na URL quando não for
  80/443 (útil no `runserver`). O comando Cisco sem credenciais também deixou de repetir o caminho
  `/ferramentas/firmware/dl/…` na mão — estava **sem o prefixo `home`** do `include` da rota, ou
  seja, apontava para uma URL que não existe; passou a reusar a URL HTTP já pronta.

  Como o link HTTP por IP caía no `return 301 https://$host` do nginx e o certificado é do domínio,
  o equipamento quebrava na validação. A rota de download ganhou exceção no servidor da porta 80
  (`location ~ ^/homeferramentas/firmware/dl/`), do mesmo jeito que o portal do hotspot, com
  `proxy_buffering off` para não bufferizar imagem de firmware inteira.

  O HTTPS por IP continua batendo em certificado do domínio — para navegador, use o HTTPS e troque
  o IP pelo domínio; para equipamento, o link indicado é o HTTP.

  Arquivos: `clientes/firmware_views.py` (`_gerar_links`, `_host_porta`),
  `/etc/nginx/sites-enabled/crm`.

---

## [Não publicado] — 2026-09-06 (Arquivos/Firmware: renomear pasta)

### Adicionado

- **Renomear pastas em Ferramentas → Arquivos e Firmware**: a linha da pasta ganhou um botão de
  lápis ao lado da lixeira, abrindo um modal com o nome atual já selecionado. Antes só dava para
  criar e excluir — corrigir um nome errado significava criar a pasta certa, subir tudo de novo
  e apagar a antiga.

  Renomear não é só trocar o `nome` no banco, porque três coisas dependem dele:

  - o **diretório real** em `media/firmware/<caminho>`, movido com `os.rename`;
  - o **caminho gravado** no `FileField` de cada `FirmwareArquivo` da pasta **e de todas as
    subpastas** (`caminho_completo` é calculado, mas `arquivo.name` é literal) — sem isso os
    arquivos ficariam apontando para um diretório que não existe mais;
  - os **symlinks do root do TFTP/FTP**, que são relativos e passariam a apontar para o caminho
    antigo. Só os links que ficaram quebrados são refeitos, para não roubar o link de um arquivo
    de mesmo nome que esteja em outra pasta.

  Recusa nome vazio, nome já usado por outra pasta irmã e diretório de destino já existente no
  disco — nesse último caso antes de mover qualquer coisa. `/` e `..` são higienizados como na
  criação.

  Arquivos: `clientes/firmware_views.py` (`firmware_renomear_pasta`), `clientes/urls.py`,
  `clientes/templates/firmware.html`.

---

## [Não publicado] — 2026-09-04 (BGP: peer com outro ASN na mesma sessão de IX)

### Adicionado

- **Subir IX/PTT com o looking glass junto**: o formulário de "Subir sessão" ganhou o bloco
  **"Peer com outro ASN nesta mesma sessão"** (ASN, rótulo da descrição e IPs v4/v6). É o que a
  carta de ativação do IX.br pede — os route servers vêm sob um ASN e o LG sob outro:

  ```
  AS20121 lgc.saopaulo.sp.ix.br 187.16.216.252 - 2001:12f8::252
  AS26162 rs1.saopaulo.sp.ix.br 187.16.216.253 - 2001:12f8::253
  AS26162 rs2.saopaulo.sp.ix.br 187.16.216.254 - 2001:12f8::254
  ```

  Antes só cabia **um** ASN por sessão: o LG tinha que ser configurado na mão ou gastar um slot
  e um grupo de community só dele, sujando o catálogo. Agora ele sai na mesma config, **fora do
  peer-group** dos route servers (`peer <IP> as-number 20121` sem `peer <IP> group`) e com as
  **mesmas route-policies** de entrada e saída aplicadas nele mesmo — o arranjo de um peer
  individual apontando para as policies do IX. A descrição segue o padrão dos RS
  (`LGC.PTT-SP`, `LGC.PTT-SP-V6`).

  Como o vínculo circuito ↔ sessão é feito pela export policy, o LG volta do backup como mais
  uma sessão do mesmo `ix-NN`, e não como circuito solto. O ASN do circuito continua sendo o
  dos route servers. Vale também para operadora e CDN (lá não há grupo — é só mais um peer com
  as policies do circuito).

  Proteções: IP repetido entre o grupo e o ASN separado é recusado; ASN sem IP (ou IP sem ASN)
  é recusado em vez de gerar config pela metade; e se o peer extra tem uma família que a sessão
  não tem (um LG só IPv6), a route-policy daquela família é criada junto, senão o
  `peer … route-policy` apontaria para um nome inexistente.

  Arquivos: `clientes/bgp_community_auto.py` (`_peers_do_asn_extra`, `_bloco_sessao`,
  `_peers_das_opcoes`, `_registrar_criacao_local`), `clientes/templates/bgp_automacao.html`,
  `clientes/tests_bgp_community_auto.py` (8 testes novos), `docs/bgp_automacao.md`.

---

## [Não publicado] — 2026-09-04 (Repositório: `.pyc` versionado travava o merge do deploy)

### Corrigido

- **`git merge` abortava com "Your local changes would be overwritten by merge"** listando só
  arquivos `.pyc`, e era preciso rodar `git checkout -- '*.pyc'` na mão antes de cada merge
  (aconteceu ao mesclar `claude/topologia-modulo-lentidao-99181e`). Causa: 2.930 arquivos
  `__pycache__/*.pyc` estavam **versionados** — 100 do projeto (`clientes/migrations/`, `crm/`,
  `financeiro/`, `usuario/`, `monitoramento/`, `wiki/`, …) e 2.830 dentro de `venv/`. Como o
  Python regrava o bytecode em tempo de execução, eles ficavam permanentemente `modified` no
  `git status` de `/opt/crm`, e o merge se recusava a sobrescrever "alteração local".

  O `.gitignore` **já** trazia `__pycache__/`, `*.py[cod]` e `venv/` — mas regra de ignore não
  vale para arquivo já rastreado. A correção foi tirar todos do índice com
  `git rm -r --cached` (os arquivos continuam no disco; o Python precisa deles). Saiu junto
  `celerybeat-schedule`, o *shelve* de runtime do Celery beat, pelo mesmo motivo: também já
  estava no `.gitignore`, também era reescrito sozinho e também sujava o `git status`.

  Nenhuma linha de código mudou — não é preciso reiniciar Gunicorn, Daphne nem Celery.

  Fica pendente, fora do escopo: o `venv/` inteiro (32.122 arquivos) segue versionado.
---

## [Não publicado] — 2026-09-04 (Atendimento: apagar mensagem enviada)

### Adicionado

- **Apagar mensagem enviada no chat**, irmã da edição. Lixeira ao lado do lápis; o clique abre uma
  confirmação **no lugar do balão** (não um `confirm()` do navegador: apagar é irreversível dos
  dois lados e o diálogo nativo não diz de qual mensagem se trata).

  **Apagar é para todos** — a mensagem sai do WhatsApp do cliente e vira "Mensagem apagada" no
  CRM. Não há "apagar só no CRM": esconder do supervisor o que o cliente ainda tem na mão não é
  apagar, é maquiar o registro do atendimento.

  O WhatsApp é chamado **primeiro** e de forma síncrona; se recusar, nada muda no CRM e o motivo
  dele vai para a tela. Marcar como apagada aqui enquanto o cliente segue com a mensagem no
  celular seria a pior das duas telas.

  Três diferenças deliberadas em relação à edição:
  - **mídia pode ser apagada** (o WhatsApp não reescreve mídia, mas apaga — e mandar o arquivo
    errado é o caso em que apagar mais importa);
  - **sem prazo do lado do CRM** — a janela de "apagar para todos" é bem maior que os 15 min da
    edição e o WhatsApp já mudou esse número; fixar um limite só criaria um botão que recusa o
    que o WhatsApp aceitaria;
  - **mensagem automática (IA/fluxo) só administrador apaga** — é operação legítima, mas de
    supervisão.

  É *soft delete*: a linha fica no banco com `deleted_at`/`deleted_by`. Apagar a linha destruiria
  o histórico do chamado e liberaria o `external_id`, que é `unique` e é a chave da mensagem lá no
  WhatsApp. O **arquivo de mídia sai do disco** — deixá-lo servido em `attachment_url` faria a
  exclusão ser só de fachada.

  Fechados os caminhos por onde o apagado voltaria: o **polling** (fallback sem WebSocket) devolve
  `content` e `attachment_url` vazios, o **contexto da IA** ignora mensagem apagada (senão ela
  reescreveria o conteúdo numa resolução ou num resumo) e a **prévia da lista lateral** não usa
  mensagem apagada como última mensagem.

221 testes do módulo passando, 20 novos (`ApagarMensagemTest`) — incluindo WhatsApp recusando não
marcar nada no CRM, o arquivo saindo do disco, path traversal barrado e os dois caminhos de
vazamento.

Detalhes em [docs/ATENDIMENTO.md](docs/ATENDIMENTO.md) → "Apagar mensagem enviada".

---

## [Não publicado] — 2026-09-04 (Atendimento: a restrição não restringia quase nada)

### Corrigido

- **Contato marcado para uma pessoa continuava aparecendo para o escritório inteiro.** Relatado
  na hora: contato *Sartor* marcado só para o `lucas`, e a Sara enxergando o chamado em "Em
  andamento". A regra estava funcionando — os atendentes de verdade não viam — mas a exceção
  "administrador vê tudo" engolia o resto.

  O motivo está no cadastro, não na regra: `perms.get_role` trata todo usuário `is_staff` **sem
  `PerfilUsuario`** como *"admin legado"* (compatibilidade com contas anteriores aos perfis).
  Nesta base, **8 dos 12 usuários** caíam nisso — e **6 sem ninguém nunca ter decidido que eram
  administradores**. Na prática, "admin vê tudo" queria dizer "quase ninguém é filtrado".

  Agora **quem não está na lista não vê o chamado, seja qual for o papel** — a restrição não
  depende mais de o cadastro de perfis estar correto. Vale igual no HTTP e no WebSocket.

- **A restrição não podia virar armadilha sem volta**, então o administrador continua enxergando
  o **contato** na tela de Grupos/Contatos (para mudar a lista ou tirar a restrição), mesmo sem
  ver os **chamados** dele. Sem essa separação, um contato marcado para alguém que sai da empresa
  ficaria irreversível: ninguém veria o chamado e ninguém acharia o contato para corrigir. A tela
  de Grupos/Contatos é administração, não atendimento.

201 testes do módulo passando, 24 em `ContatoTelefoneVisibilidadeTest` — incluindo o caminho de
volta completo (esvaziar a lista devolve o chamado para todos).

---

## [Não publicado] — 2026-09-04 (Atendimento: contato de telefone e "quem atende")

### Adicionado

- **Contato de telefone (conversa 1:1)** no atendimento, ao lado dos grupos do WhatsApp. Botão
  **"Novo contato"** na tela *Grupos / Contatos* (`grupos.html`, `views.py`, `urls.py`). Mesmo
  modelo `ContactGroup`, com `is_group=False`; a tela ganhou coluna **Tipo** (GRUPO / CONTATO) e
  mostra o telefone em vez do JID cru.
- **Escolha de quem atende** cada contato **ou grupo** — botão na nova coluna *Quem atende*.
  A regra pedida, e implementada:
  - **ninguém marcado → o chamado cai em "Chamados abertos" para toda a equipe** (é o padrão, e o
    comportamento que o módulo sempre teve);
  - **alguém marcado → só essas pessoas veem os chamados daquele contato**, toda vez que ele
    aparecer, em qualquer tela.
  - **Administrador vê tudo**, marcado ou não: a escolha serve para dividir o trabalho entre
    atendentes, não para esconder do dono do sistema.

  Não há flag de "restrito" — a regra é a ausência de linhas em `UserGroupPermission`. Dois
  lugares guardando o mesmo fato saem de sincronia (marcar restrito e esquecer de escolher alguém
  esconderia o chamado de todo mundo).

  A restrição foi aplicada em **todos** os caminhos, porque uma que vale numa tela e falha em
  outra não restringe nada: listagens (`conversations_visiveis`), abertura do chamado
  (`pode_ver_conversation`), a própria lista de Grupos/Contatos (`groups_visiveis` — o nome do
  contato restrito também some), o **WebSocket da caixa de entrada** (todo mundo assina o mesmo
  canal, então o pacote leva `allowed_user_ids` e o consumer descarta na saída), o **WebSocket da
  conversa** e os **avisos automáticos no WhatsApp**.

- **Mensagem privada passou a abrir chamado — mas só de número cadastrado.** Até aqui o webhook
  descartava toda conversa 1:1 (`if not jid.endswith("@g.us"): return`), então o contato sozinho
  não produziria chamado nenhum. Agora ela entra se o número já estiver cadastrado como contato;
  quem não estiver continua sendo ignorado, senão qualquer pessoa que mandasse mensagem para o
  WhatsApp da empresa abriria um chamado.

### Corrigido

- **`UserGroupPermission` era uma tela que não fazia nada.** O modelo e a edição em Configurações
  existiam desde o começo do módulo, mas **nenhuma consulta jamais os usou** — dava para marcar
  permissões e nada acontecia. Agora a tabela é de fato a fonte da regra. A tabela estava vazia
  (0 linhas) no momento da mudança, então nada do que já estava no ar mudou de visibilidade.
- **`WebSocket` da conversa não checava nada além do acesso ao módulo** — bastava conhecer o UUID
  de uma conversa para assinar o canal dela e receber cada mensagem em tempo real, contornando o
  escopo por instância que o HTTP já aplicava (`consumers.py`).
- **Contato 1:1 nascia marcado como grupo.** `is_group` não ia no `defaults` do `get_or_create` do
  webhook, então caía no default do campo (`True`) e se passava por grupo no admin e nos filtros.
- **Aviso de "chamado sem atendimento" e resumo diário** passaram a pular contato restrito: as
  duas mensagens vão para um grupo do WhatsApp que a equipe inteira lê e carregam o **nome** do
  contato — avisar ali vazaria justamente o que a restrição protege.

199 testes do módulo passando, dos quais 22 novos (`ContatoTelefoneVisibilidadeTest`) cobrindo,
entre outros, que o chamado **não duplica** com vários atendentes marcados e que um contato
restrito **não derruba** os chamados dos contatos abertos.

Detalhes em [docs/ATENDIMENTO.md](docs/ATENDIMENTO.md) → "Contato de telefone e quem atende".

---

## [Não publicado] — 2026-09-04 (Topologia: o editor ficava pesado só de estar aberto)

### Corrigido

- **"O módulo topologia está pesado, quando eu entro fica lento"** — o editor queimava CPU sem
  parar **com o mapa parado**, e como ele roda num `<iframe>` dentro da aba Topologia do cadastro
  do cliente, derrubava a página do cliente em volta junto (`topologia_editor.html`,
  `topo_main.js`). O passe de desempenho de 2026-08-26 tinha atacado só o custo **do movimento**
  (`body.nav-busy`); o custo de repouso continuava inteiro.

  O mapa é **um `<svg>` só** e a animação de fluxo dos enlaces nunca para — cada quadro invalida
  a cena inteira, com todos os filtros de todos os hosts junto. Num mapa real (89 hosts num
  cliente, 41 enlaces em outro) isso somava, **a 60 quadros por segundo, para sempre**:
  - `filter:blur(2.5px)` no halo de cada enlace — um raster de blur por enlace, por quadro;
  - `mix-blend-mode:screen` + `drop-shadow` no fluxo de cada enlace;
  - dois `drop-shadow` em cada um dos 2 "pacotes" animados por enlace (~164 filtros em
    movimento);
  - `drop-shadow` no chassi, no ícone e no LED de **cada host** em repouso (~267 filtros);
  - `backdrop-filter:blur()` na paleta, no painel de propriedades, na dica, no zoom, na legenda
    e no toast — o desfoque é recalculado a cada quadro porque o que está *atrás* deles (o mapa)
    se mexe sempre.

  Agora **nenhum filtro roda em repouso**: `drop-shadow` ficou só no hover e na seleção (1–2
  elementos por vez), o volume do chassi vem dos gradientes que já existiam nos `<defs>`, o LED
  usa `stroke` no lugar do brilho, o halo do enlace é um traço translúcido sem blur e o fluxo
  perdeu o blend. O `backdrop-filter` saiu dos painéis (todos a ≥90% de opacidade — o desfoque
  não aparecia mesmo) e ficou só no overlay de modal. O `#grid-bg` deixou de ser um retângulo de
  20000×20000 (ele fica fora do `#viewport`, então `100%` cobre o mesmo).

### Adicionado

- **Modo leve automático** no editor de topologia. O botão "Efeitos" já existia mas ninguém
  achava, e o mapa sempre abria com tudo ligado. A decisão passou a ser tomada **antes do
  primeiro desenho**, nesta ordem: escolha explícita da pessoa (guardada em
  `localStorage['topo_efeitos']` pelo próprio botão) → `prefers-reduced-motion` do SO → **peso do
  mapa** (`hosts + enlaces × 3 > 60`). Mapa pequeno continua com fluxo e pacotes; backbone abre
  leve, com o botão dizendo *"Efeitos desligados (mapa grande) — clique para ligar"*.
  `_revisarPeso()` refaz a conta depois de "Importar Hosts" (mapa vazio abre com peso zero e pode
  ganhar 80 hosts de uma vez) — só desliga, nunca liga sozinho.
- Com os efeitos desligados os enfeites **não são mais criados no DOM**. Antes nasciam sempre e
  eram escondidos com `display:none`: sumia a pintura, mas ficavam 4 elementos por enlace — e,
  no caso dos pacotes, uma linha do tempo **SMIL viva** por elemento.

Detalhes em [docs/topologia.md](docs/topologia.md) → "Desempenho com o mapa PARADO — 2026-09-04".

---

## [Não publicado] — 2026-09-04 (Atendimento: o lápis de editar não era achável)

### Corrigido

- **"Não consegui editar a mensagem"** — o recurso funcionava, mas o botão não era achável
  (`_chat_content.html`, `base.html`, `views.py`, `services.py`). Confirmado nos logs do
  Gunicorn: **nenhum POST chegou** a `/atendimento/api/message/<id>/edit/` — o clique nunca
  aconteceu. Três causas somadas, todas de descoberta:
  - o lápis era um ícone **sem contorno com `opacity:0`**, 28px à esquerda do balão, visível só
    no hover exato da mensagem. Agora tem borda, fundo sólido e 24px;
  - **em toque não existe hover**, então no celular/tablet ele nunca aparecia — o recurso
    simplesmente não existia ali. Sob `@media (hover: none)` fica sempre visível, mais discreto;
  - **passados os 15 minutos o botão sumia**, sem dizer nada. Quem tentasse editar uma mensagem
    um pouco mais velha não via botão nenhum e não tinha como saber se o recurso existia, se
    tinha quebrado ou se estava fazendo algo errado. Agora o lápis fica, e o clique responde
    "O WhatsApp só deixa editar até 15 minutos depois do envio".
- **Duplo-clique na própria mensagem** também abre a edição — é o gesto que se tenta antes de
  procurar botão, e não depende de hover.

`ConversationService.pode_editar()` ganhou `ignorar_prazo=True`, usado **só** pela tela para
decidir se mostra o lápis. Quem autoriza a edição continua sendo a API, com a regra completa:
o botão aparecer não afrouxa nada (3 testes novos cobrem exatamente isso — inclusive que
`ignorar_prazo` não libera mensagem de outro atendente, mídia nem mensagem do cliente).

- **Guard de comentário vazado estava frouxo demais** (`ChatRenderTest`). O teste que impede um
  `{# … #}` multilinha de vazar pra tela procurava a frase `"de propósito"` em qualquer ponto
  do HTML — prosa comum, que um comentário legítimo de CSS pode conter (foi o que aconteceu
  com o comentário do lápis de editar). Passou a checar o sinal estrutural (`{#` e `{%` no HTML
  renderizado) mais a frase exata do bloco `{% comment %}` que de fato vazou na época.

---

## [Não publicado] — 2026-09-04 (Atendimento: editar mensagem enviada)

### Adicionado

- **Editar mensagem já enviada, no CRM e no WhatsApp** (`atendimento/services.py`,
  `views.py`, `_chat_content.html`, `base.html`). O atendente corrige o texto direto no balão
  do chat e a correção vale também no grupo do WhatsApp — o cliente vê a mensagem reescrita
  com o selo "Editada". Lápis no hover, textarea no lugar do balão (Enter salva, Esc cancela),
  selo "editada" antes da hora e `POST /atendimento/api/message/<id>/edit/`
  (`EvolutionAPIClient.edit_text` → `POST /chat/updateMessage/{instance}`).
  As regras vivem em `ConversationService.pode_editar()`, usada tanto pela API quanto pelo que
  a tela mostra, para o botão e o backend nunca discordarem: **só mensagem sua** (ou de um
  Administrador — a assinatura `*Fulano*` no corpo da mensagem é de quem escreveu), **só
  texto**, **até 15 minutos** (a janela do próprio WhatsApp — passado o prazo o lápis some
  sozinho da tela), nada de mensagem automática (IA/fluxo escrevem sem autor) e nada de
  mensagem cujo envio ainda não devolveu o `wamid`. Nota interna edita sem prazo e sem falar
  com o WhatsApp — nunca saiu do CRM.
  Ao contrário do envio, que roda em background, **a edição é síncrona**: se a Evolution
  recusar, o CRM não grava. Gravar assim mesmo faria a tela mostrar um texto que o cliente
  nunca viu, que é o oposto do que o recurso resolve. A edição sai com a assinatura de quem
  **escreveu**, não de quem editou. Menção com `@` troca o nome pelo número no corpo que vai
  pro grupo, como no envio, mas **não notifica**: o `updateMessageSchema` da Evolution só
  carrega `number`, `text` e `key` e o controller ignora `mentioned` — mandar o campo assim
  mesmo só daria a impressão de que funciona.
  Novo evento WebSocket `message_edited` mantém as outras abas e os outros atendentes em dia.

### Corrigido

- **Cliente editando a mensagem no celular virava um balão "[sem conteúdo]"**
  (`atendimento/services.py`). O que chega nesse caso não é mensagem nova, é um
  `protocolMessage` do tipo `MESSAGE_EDIT` com a `key` da original — não batia com nenhum
  extrator de conteúdo e caía no fallback, poluindo a conversa e deixando o balão original com
  o texto antigo. `_extrair_edicao()` reconhece as duas formas do payload (na raiz e dentro de
  `editedMessage`) e `_registrar_edicao_recebida()` atualiza o balão que já existe. Mesmo
  estrago, e mesmo tratamento, que as reações receberam em 12/08/2026.
  *Limitação conhecida:* o webhook assina apenas `MESSAGES_UPSERT`; se a versão da Evolution
  mandar a edição como `MESSAGES_UPDATE`, ela não chega ao CRM (o balão fica com o texto
  antigo, sem quebrar nada). O formato tratado é o da 2.3.7, que é a instalada.

**Testes:** `EditarMensagemTest` (19 casos) — cada regra de permissão e prazo, assinatura
original preservada no WhatsApp, menção virando número, Evolution recusando não mudando o CRM,
nota interna sem chamada externa, edição do cliente atualizando o balão sem criar mensagem
nova, e a API barrando mensagem de outro atendente e texto vazio.

---

## [Não publicado] — 2026-09-04 (Atendimento: menção com nome, silenciar a sala, arraste da tela)

### Adicionado

- **Botão "não escutar a sala"** na Sala Virtual (`atendimento/templates/atendimento/sala_virtual.html`).
  Corta todo o áudio que chega — voz de todos os atendentes e som da tela compartilhada — sem
  mexer no microfone, para atender alguém no telefone sem sair da sala. Muta o **elemento de
  saída**, não a track: o áudio volta na hora, sem renegociar offer/answer com cada peer. Quem
  entra depois também entra mudo, e a preferência fica no `localStorage` (é de quem escuta, não
  um estado da sala).
- **Zoom e arraste (pan) da tela compartilhada** na Sala Virtual: roda do mouse dá zoom de 1× a
  6× ancorado no ponto sob o cursor, arraste move de verdade (pointer events com
  `setPointerCapture`), com barra de zoom +/−, enquadrar e tela cheia. O deslocamento é clampado
  pela caixa real da imagem (não pelo elemento), senão dava para arrastar até sobrar só a tarja
  preta do `object-fit:contain` na tela.
- **`GroupMemberName`** (migração `atendimento/0014`): o CRM passa a aprender o nome de quem
  escreve nos grupos a partir do `pushName` de cada webhook, alimentando o autocomplete do "@".
  A gravação tem cache em memória de 12 h por pessoa — é chamada em toda mensagem recebida.

### Corrigido

- **Menção "@" no chat listava só telefone**, sem dar para saber quem era quem
  (`atendimento/services.py`, `views.py`, `_chat_content.html`). O `/group/participants` da
  Evolution devolve `name: null` para praticamente todo participante — só vem preenchido para
  conta Business ou contato salvo na agenda —, e o código caía para "usa o número como rótulo".
  Medido ao vivo: **1 nome por grupo**, de 11 a 13 participantes.
  `completar_nomes_participantes()` agora cruza três fontes, nesta ordem: a agenda da instância
  (`/chat/findContacts`, uma chamada resolve o grupo inteiro, cache de 10 min), os nomes
  aprendidos das mensagens (`GroupMemberName`) e os números da própria equipe
  (`AttendantContact` → nome do usuário do CRM). O cruzamento tenta todas as chaves do mesmo
  participante (`<id>@lid`, o `lid` puro, `<numero>@s.whatsapp.net` e o número), porque o
  WhatsApp identifica gente de grupo pelo **`@lid`** — o mesmo valor do campo `participant` dos
  webhooks. Resultado medido nos grupos reais: **de 1 para 8–12 nomes** por grupo. Na tela: nome
  em cima, número formatado embaixo (`+55 (27) 98176-1251`), foto do WhatsApp no avatar (com
  fallback para a inicial quando a URL expira), selo de `admin`, ordenação alfabética com os
  desconhecidos no fim, busca por nome **ou** por número ignorando a máscara, e botão para
  reler os participantes (o cache é de 5 min).
- **Arrastar a tela compartilhada "travava"** na Sala Virtual, dos dois lados. Quem assistia
  disparava o *drag nativo* do navegador (imagem fantasma no cursor) porque o `<video>` tinha
  `cursor:zoom-in` e nenhum comportamento por trás — `dragstart` agora é barrado, com
  `user-select`/`-webkit-user-drag` desligados e `touch-action:none` para o toque não virar
  scroll. Quem compartilhava capturava a 15 fps e sem ajuste de encoder: metade dos quadros do
  movimento se perdia e o navegador derrubava a resolução sozinho para caber na banda, borrando
  o texto. Agora a captura é a 30 fps (máx. 1920×1080), a track vai com
  `contentHint = 'detail'` e cada `RTCRtpSender` recebe `degradationPreference =
  'maintain-resolution'` com teto de 3 Mbps — inclusive para quem entra na sala no meio de um
  compartilhamento.

**Testes:** `NomeDosParticipantesTest` (8 casos) — cada uma das três fontes de nome, nome vindo da
Evolution não sobrescrito (sem consultar a agenda à toa), participante desconhecido saindo com
nome vazio de propósito, aprendizado idempotente pelo webhook, troca de nome e `pushName` vazio
não gravando nada. Suíte do módulo: 155 testes, tudo verde.

---

## [Não publicado] — 2026-09-03 (Terminal: equipamento com SSH legado e senha recusada)

### Corrigido

- **Host não abria de jeito nenhum quando o equipamento só fala `ssh-dss`**
  (`clientes/consumers.py`, `connect_ssh_via_proxy`). O Paramiko 4.0.0 removeu o suporte a DSA
  (`paramiko.DSSKey` não existe mais), então o handshake morria em ~0,1 s com
  `Incompatible ssh peer (no acceptable host key)` e o terminal só mostrava esse erro cru.
  Diagnosticado no acesso **OLT-CDJD (172.16.0.86, INFOLINE)**: o equipamento se anuncia como
  `SSH-1.99-IPSSH-6.6.0` e oferece **apenas** `ssh-dss` como host key e
  `diffie-hellman-group1-sha1` como KEX. Agora, ao ver `no acceptable` no erro, o consumer cai
  para o caminho pexpect + `ProxyCommand` (o `ssh` do sistema, que ainda negocia com esses
  equipamentos e já leva `HostKeyAlgorithms=+ssh-rsa,ssh-dss` e `group1-sha1`).
  `connect_ssh_parks_proxy()` ganhou o parâmetro `rotulo` e passou a servir aos dois casos em
  que o Paramiko não dá conta do peer (firmware Parks e algoritmo legado).
- **Senha errada no cadastro virava "conectado"** no caminho pexpect+proxy: depois de enviar a
  senha do equipamento o `expect` só olhava prompt ou TIMEOUT, esperava 15 s e mandava
  `connected` assim mesmo — a aba ficava "conectada" parada num prompt de senha. `Permission
  denied` / `Access denied` / `Authentication failed` agora viram erro imediato: *"Senha
  recusada pelo equipamento — confira usuário e senha no cadastro do acesso"*.

Validado ao vivo contra o 172.16.0.86 via proxy da INFOLINE: fallback dispara, o `ssh` do
sistema negocia com o equipamento e o erro que sobra é o da credencial (a senha do cadastro
está errada — o equipamento responde `Permission denied`).

---

## [Não publicado] — 2026-09-03 (Terminal: queda silenciosa da sessão e aba duplicada)

### Corrigido

- **Terminal enchia a tela de `✕ ERRO: Erro ao enviar comando: Socket is closed`**
  (`clientes/consumers.py`, `clientes/templates/terminal.html`). Quando a sessão SSH com o
  equipamento morria com o terminal aberto, a thread de leitura terminava em silêncio: a aba
  continuava marcada como conectada e cada tecla digitada gerava uma linha de erro nova, sem
  dizer o que aconteceu nem o que fazer. Visto ao vivo no BA-ALC-A01-SW-01 e no BA-TEI-BNG-01.
- **Sem keepalive na sessão com o equipamento.** O `_ProxyPool` já mantinha keepalive na
  conexão com o *proxy*, mas o transporte que fala com o equipamento (`connect_ssh_via_proxy`
  e `_connect_ssh_paramiko_direct`) não tinha nenhum — uma sessão ociosa podia ser descartada
  por NAT/firewall no caminho proxy→equipamento sem FIN, e o Paramiko só descobria na próxima
  escrita. Agora `set_keepalive(20)` nos dois; o `ServerAliveInterval` do `ssh` binário caiu
  de 60 s para 20 s. Validado ao vivo no BA-ALC-A01-SW-01 (Huawei via proxy DS TECH): sessão
  com keepalive viva e ecoando após 180 s de ociosidade.
- **Aviso único quando a sessão cai.** Novo `_notificar_sessao_encerrada()`, disparado pelo
  `finally` das quatro threads de leitura (só quando o loop caiu sozinho, não quando foi
  `_fechar_recursos_fisicos()` pedindo parada) e por `enviar_comando()` ao escrever em socket
  fechado. Manda `{"type": "error", "sessao_encerrada": true}` uma vez por sessão — em sessão
  compartilhada, para todos os espectadores. O frontend apaga a bolinha de conectado da aba e
  escreve a linha em amarelo pedindo **↻ Reconectar**.
- **Duas abas (dois logins VTY) para o mesmo host.** A janela do terminal recebia o acesso por
  dois caminhos — `localStorage['acessoPendente']` na carga da página e o `postMessage`
  `NOVA_CONEXAO` do opener (`terminal_tab_manager.js`) — e abria duas sessões SSH com ~1,5 s de
  diferença. Em Huawei o segundo login cai em `Reenter times have reached the upper limit`, e a
  aba duplicada mostrava "Senha incorreta ou acesso negado" ao lado da sessão boa.
  `abrirTerminal()` passa a ignorar a reabertura do mesmo acesso em menos de 5 s (ativa a aba
  existente) e `conectarWebSocket()` não abre um segundo socket para a mesma aba.

### Diagnóstico

- `_read_paramiko_shell` registra no log **por que** o loop terminou
  (`motivo=EOF — o outro lado fechou o canal`, `select falhou: …`, `recv falhou: …`,
  `canal já fechado`, `parada solicitada`) e se o transporte ainda estava ativo. Antes o log
  só dizia "Thread paramiko shell finalizada", sem separar queda do equipamento de
  encerramento normal.

---

## [Não publicado] — 2026-09-02 (Backup Raisecom: shell interativo e paginação do ROS)

### Corrigido

- **Backup dos switches Raisecom saía vazio marcado como SUCESSO** (`clientes/views.py`,
  `realizar_backup`). Os ~10 acessos Raisecom (RAX700/RAX711) gravavam ~790 bytes: só cabeçalho,
  os separadores dos comandos e uma linha `ERRO: ` sem mensagem, em 130s.
- **Causa 1 — caminho de execução:** sem flag `is_raisecom`, o fabricante caía no
  `_executar_comandos_sem_pty` (`exec_command`). O SSH do Raisecom
  (`SSH-1.99-Raisecom_ssh_1.01`) aceita o pedido de `exec` e nunca responde — o `stdout.read()`
  pendura até o timeout de 120s e estoura `socket.timeout`, cuja `str()` é vazia (daí o `ERRO: `
  mudo); a sessão morre e o comando seguinte volta vazio. Agora Raisecom vai para
  `_executar_comandos_cisco` (shell interativo), junto com Cisco e ZTE.
- **Causa 2 — paginação:** o ROS não tem `terminal length 0` (responde
  `Error input in the position marked by '^'`). `_executar_comandos_cisco` passou a receber
  `cmd_paginacao`, e o Raisecom envia `terminal page-break disable`; comandos de paginação vindos
  do template são ignorados no laço, já que o correto é enviado antes.
- **Causa 3 — backup vazio virava sucesso:** a única trava era `len(output) < 100`, e só os
  cabeçalhos passam disso. Novo `_backup_tem_conteudo()` descarta separadores, linhas `Comando:`
  e `ERRO:` e exige saída real. Vale para todos os fabricantes: acessos que gravavam "sucesso"
  só com cabeçalho (algumas OLTs Intelbras, Fiberhome, VSOL e Hillstone) passam a registrar ERRO.
- **`limpar_ansi` dobrava o arquivo** em equipamentos que ecoam `\r\r\n` (Raisecom, alguns ZTE):
  cada linha real vinha seguida de uma linha em branco. `re.sub(r'\r+\n', '\n', …)` colapsa os CR
  repetidos antes da normalização.

Validado ao vivo no BA-CAR-A01-SW-01 (DS TECH, via proxy SSH): 774 bytes em 134s →
6.349 bytes de `show running-config` completo em 27s.

---

## [Não publicado] — 2026-09-02 (Árvore do IPAM: prefixo filho no bloco certo)

### Corrigido

- **Prefixo filho desenhado dentro de um bloco que não o contém** (`clientes/templates/listar.html`,
  aba IPAM → Prefixos & Sub-redes). O `100.64.1.0/24` aparecia logo abaixo do `100.120.0.0/13`. O
  `pai_id` no banco estava certo; o desenho é que tratava prefixos e sub-redes como duas árvores
  paralelas — o prefixo filho era emitido **depois da árvore inteira de sub-redes do pai**, caindo
  colado na última delas.
- **`_pfxBloco()`** (recursiva, no lugar de `_ordenarArvorePrefixos`) monta uma árvore só: cada
  prefixo filho é ancorado na sub-rede mais específica da pasta do pai que o contém — o
  `100.64.1.0/24` passa a sair dentro do `100.64.0.0/12` —, e quem não tem sub-rede que o contenha
  entra na **sequência numérica** das sub-redes raiz em vez de ir para o fim.
- **Ordem por CIDR em todos os níveis** (`_cmpCidrStr`): um `/24` cadastrado como prefixo vem antes
  do `/25` que mora dentro dele.
- **Pasta e visibilidade coerentes**: a sub-rede âncora conta o prefixo pendurado nela
  (`_pfxFilhos`) e nasce clicável; `ipamAplicarVisibilidade()` esconde/mostra o prefixo ancorado
  junto com a pasta do pai e a sub-rede âncora (`_pfxOculto`, memoizada e à prova de ciclo em
  `pai_id`).
- **Sub-rede ia para a pasta do avô** (`_srAgruparPorPrefixo`): a pasta era decidida só na raiz de
  cada árvore de sub-redes e a descendência ia junto, ignorando o `prefixo_id` de cada uma. Como o
  bloco é cadastrado duas vezes (um `IPAMPrefixo` e um `IPAMSubRede` de mesmo CIDR), a sub-rede
  `100.64.1.0/24` ficava na pasta do `100.64.0.0/10` e o prefixo homônimo aparecia logo abaixo
  dela — como se um /24 estivesse dentro do outro. Agora o FK explícito abre pasta própria mesmo em
  sub-rede aninhada, senão herda a do nó pai, e o fallback por containment vale só na raiz. A
  indentação passou a usar `_depthRel` (profundidade dentro da pasta) no lugar de `_depth`.
- Sub-rede aninhada cuja raiz não tinha pasta nenhuma era descartada da árvore; com o FK valendo
  por nó, ela aparece na pasta do prefixo a que está vinculada.
- **O mesmo bloco aparecia duas vezes, uma linha embaixo da outra** — a do prefixo e a da sub-rede
  de mesmo CIDR (o sistema cadastra os dois; são 295 pares para 631 prefixos). A sub-rede de mesmo
  CIDR virou **espelho**: perde a linha, fica transparente na indentação (as filhas dela sobem pra
  raiz da pasta) e a linha do prefixo absorve o gateway, a VLAN, a utilização, o badge e o toggle
  de Pool Cheia, a grade de IPs e um botão de editar a sub-rede. Deletar continua só no prefixo —
  apagado ele, a espelho volta a aparecer como linha própria.

---

## [Não publicado] — 2026-09-02 (Resolução do chamado escrita pela IA)

### Corrigido

- **Chamado fechado pelo agente IA gravava o próprio comando como resolução** — "pode finalizar o
  chamado", "Fechar atendimento", "OK" (`atendimento/ai.py`, `atendimento/tasks.py`). Duas causas
  somadas:
  - A IA estava **fora**: a conta OpenAI configurada em Configurações → Integração IA está sem
    crédito (`429 insufficient_quota`), então `call_ai()` devolvia `None` em toda chamada. A falha
    ia só pro log em `WARNING` e o chamado fechava normalmente — nada indicava que a resolução não
    tinha sido escrita pela IA.
  - O **fallback** era "última mensagem do atendente", e o pedido de fechamento já está gravado
    como mensagem quando a task roda — ou seja, o fallback devolvia o próprio gatilho.
- **`_resolucao_de_fallback()`** substitui aquele fallback: descarta o pedido de fechamento, as
  confirmações do Tomichinho e os marcos do Sistema, e junta as últimas 3 falas úteis do atendente;
  sem nenhuma, descreve o relato do cliente. Resolução curta devolvida pela IA que seja só o
  gatilho também cai no fallback.
- **Relato original do cliente chegando ao prompt**: `_contexto_conversa()` ganhou
  `incluir_inicio`, e o fechamento prende as 4 primeiras mensagens do chamado no contexto — em
  grupo movimentado as últimas 30 linhas são só o desfecho.

### Adicionado

- **Fallback de provedor de IA** (`atendimento/ai.py`): falhou o provedor escolhido, tenta o outro,
  desde que tenha API key salva.
- **Aviso de IA indisponível**: o motivo da última falha fica em `ai_last_error`/`ai_last_error_at`,
  aparece em destaque na aba **Integração IA** das configurações e é citado na mensagem de
  encerramento quando a resolução saiu do fallback (`⚠️ Resolução montada a partir do histórico…`).
  `_motivo_legivel()` traduz o erro do SDK em ação ("conta sem crédito/quota — recarregue o saldo do
  provedor", "API key inválida ou revogada", "rate limit"…). Salvar as configurações da IA limpa o
  aviso.

### Alterado

- Log de falha da IA subiu de `WARNING` para `ERROR`, e o fechamento sem resolução da IA registra
  `Chamado #N encerrado SEM resolução da IA (<motivo>)`.

---

## [Não publicado] — 2026-09-02 (Colar de fora dentro do WinBox/RDP web)

### Corrigido

- **`Ctrl+V` com texto copiado fora do navegador não colava nada dentro da renderização do WinBox
  Web e do RDP Web** (`clientes/templates/winbox.html`, `clientes/rdp_vnc.py`). Duas causas, uma em
  cada ponta:
  - **Navegador**: o canvas do noVNC só encaminha a *tecla* — o texto precisa chegar antes ao
    clipboard X11 da sessão via `ClientCutText`. A leitura do clipboard local dependia só de
    `navigator.clipboard.readText()`, que o **Firefox nunca expôs** e que no **Chrome** pode estar
    com a permissão negada; quando falhava, o código desistia em silêncio. Agora o texto vem do
    **evento `paste` do próprio navegador** (não pede permissão nenhuma): o `keydown` de
    `Ctrl+V`/`Shift+Insert` é interceptado em captura, o foco vai para um `<textarea>` invisível
    que recebe a colagem, e `readText()` virou apenas plano B.
  - **Servidor (RDP)**: o `xfreerdp` subia sem o canal `cliprdr`, então nada atravessava até o
    Windows mesmo com o texto na seleção X11. Agora recebe `+clipboard` (forma válida no FreeRDP
    2 e 3 — o 3 já liga por padrão, o 2.x do fallback não).
- **Modificador preso na sessão remota** ao colar: com o foco no `<textarea>` invisível, o `keyup`
  do Ctrl não chegava ao noVNC. O foco volta ao canvas logo após a colagem e o `Ctrl+V` remoto é
  sintetizado inteiro (Control down → v down → v up → Control up).

### Alterado

- Painel manual de área de transferência (botão 📋) ganhou o botão **"Colar na sessão"**, que
  empurra o texto e dispara o `Ctrl+V` remoto de uma vez, e o texto de ajuda passou a dizer que o
  caminho normal é o `Ctrl+V` direto na tela.

---

## [Não publicado] — 2026-08-31 (Geofeed por bloco alocado — Registro.br)

### Corrigido

- **Registro.br recusava o Geofeed com `Prefixo IP do CSV de Geofeed não está contido no bloco
  original (linha 10)`** (`home/views.py`, `home/urls.py`, `clientes/models.py`,
  `home/templates/geo_consulta.html`). O `geofeed.csv` global mistura os prefixos de todas as
  empresas, e o portal valida o arquivo **contra o bloco em que a URL foi cadastrada** — a linha 10
  era o `187.84.126.0/24`, de outra empresa, primeira fora do `186.65.76.0/22`. Separar por empresa
  (2026-07-30) não bastava: o cadastro no Registro.br é **por bloco alocado**, então empresa com
  mais de um bloco (ou com IPv4 + IPv6) precisa de um arquivo para cada.

### Adicionado

- **Geofeed por bloco alocado** — nova rota pública
  `/homeferramentas/geo/geofeed/bloco/<bloco>.csv` (`186.65.76.0/22` → `186.65.76.0_22`), servindo só
  o bloco e seus sub-blocos. O filtro é por contenção real do prefixo (`subnet_of`), então nunca
  escapa linha de fora do bloco pedido. É esta a URL a colar em Numeração → bloco → *Configurar
  Geofeed*. Bloco inválido na URL devolve 404.
- **Campo `Bloco original (RIR)`** em `GeofeedBloco` (`bloco_rir`, migration
  `0113_geofeedbloco_bloco_rir`) — o bloco alocado que contém o prefixo; em branco vale o próprio
  prefixo. Salvar prefixo fora do bloco informado é recusado com a mesma mensagem que o Registro.br
  daria, antes de ir para o RIR.
- **UI da ferramenta** — coluna do bloco original na tabela de blocos, seletor "Arquivo" com os
  grupos *Por bloco alocado* / *Por empresa*, e lista **URLs por bloco alocado** (empresa · bloco ·
  URL · copiar/abrir) para levar uma URL por bloco ao portal.
- Blocos já cadastrados preenchidos com o `inetnum` real do WHOIS LACNIC: `186.65.76.0/22`
  (CONECTA ISP), `2804:57b0::/32` (JMA Provedor) e `187.84.124.0/22` (FLAY NET TELECOM, que estava
  sem empresa).

### Alterado

- CSV do Geofeed: cidade sem acento e sem vírgula (exigência do validador na coluna City) e sem a
  linha em branco entre o cabeçalho de comentários e os dados.

**Documentação:** `docs/GEOLOCALIZACAO_IP.md` — seções "Fix — Registro.br rejeitando o Geofeed por
empresa: é uma URL por bloco alocado" e "Como cadastrar no Registro.br (por bloco)".

---

## [Não publicado] — 2026-08-31 (Períodos do gráfico de monitoramento)

### Corrigido

- **12h e 24h no gráfico da aba Monitoramento mostravam a mesma janela curta**
  (`monitoramento/services.py`). `historico_item()` pedia ao Zabbix `sortorder: DESC` com
  `limit` (300) — os 300 pontos **mais recentes**, e não a janela pedida. Com item coletando de
  1 em 1 minuto, 12h e 24h devolviam sempre a mesma fatia de ~5h no fim do período. Agora a
  janela inteira é buscada em ordem cronológica (`ASC` + `time_till`) e a redução de pontos é
  feita no servidor por `_downsample()` (padrão 300 pontos), então o gráfico continua leve e
  cobre o período todo.

### Adicionado

- **Períodos de 7 e 30 dias** (`monitoramento/services.py`, `monitoramento/views.py`,
  `monitoramento/templates/monitoramento/tab_monitoramento.html`). O seletor de cada painel
  passou a ser `1h · 3h · 6h · 12h · 24h · 7d · 30d`, tanto no card quanto no fullscreen.
  - Janela maior que 3 dias sai de `trend.get` (médias horárias) e não de `history.get`: o
    `history` do Zabbix costuma ser expurgado em poucos dias e devolveria gráfico vazio em 30
    dias. Se a fonte preferida vier vazia, cai automaticamente na outra.
  - O poll acompanha o período — 15s até 6h, 60s em 12h/24h e 5min em 7d/30d — para não pedir
    30 dias de histórico ao Zabbix a cada 15 segundos. O badge ao lado do seletor mostra o
    intervalo em uso.
  - Eixo X com data (`dd/mm HH:MM`) nas janelas longas, onde só a hora se repetiria; o rótulo
    do "Pico" acompanha o período escolhido (ex.: "Pico (30d)").

**Documentação:** `docs/monitoramento.md` — seção "Períodos do gráfico" (fontes, downsample,
poll por período).

---

## [Não publicado] — 2026-08-31 (Hosts por função para o login do portal)

### Adicionado

- **Liberar hosts por função de equipamento** (`usuario/models.py`, `usuario/perms.py`,
  `usuario/views.py`, `usuario/templates/cadastrar_usuario.html`). A seção "Hosts liberados"
  ganhou um rádio com três modos: **todos os hosts** (padrão), **somente as funções marcadas**
  (ex.: só as OLTs) e **somente os hosts marcados** (o que já existia).
  - Modelo novo `UsuarioFuncao` (migração `usuario/0013_usuariofuncao`). Diferente da lista host
    a host, função é **regra e não retrato**: host novo com uma função liberada aparece sozinho,
    sem reeditar o usuário. É o jeito certo de dizer "esse técnico cuida das OLTs".
  - O modal lista só as funções que os hosts **daquele cliente** usam, cada uma com a contagem
    de hosts — a lista global de `Funcao_equipamento` é da plataforma inteira e encheria a tela
    de opção que não casa com host nenhum dele.
  - Host **sem função** cadastrada não entra pelo modo função (não casa com regra nenhuma); o
    modal diz quantos hosts do cliente estão nessa situação, para o admin cair no modo host.
  - Os três modos são exclusivos na tela: gravar um limpa a tabela do outro; "todos" limpa as
    duas. Nada marcado continua não sendo gravado (seria indistinguível de "sem restrição" e
    liberaria geral) — o form mantém a seleção e avisa.

### Alterado

- `perms.pode_acessar_acesso` e `filtrar_acessos_visiveis` passaram a somar as duas regras: o
  login vê os hosts liberados individualmente **mais** os hosts das funções liberadas. Sem
  registro em nenhuma das tabelas, vê todos — como sempre. Nenhum call site mudou: os ~26 pontos
  de permissão por host e as três listagens (aba Acessos, `/clientes/terminal/acessos/`, backups
  do cliente) já passavam por essas duas funções.

**Testes:** `usuario.tests.FuncoesLiberadasPortalTest` (10) + `HostsLiberadosPortalTest` (9).
Suíte do app: 27 testes, OK. Conferência no banco real com o login `leivy` (Startnet Provedor):
restrito à função BRAS, passou a ver 14 hosts (todos BRAS no combo do terminal) e 403 em host de
outra função — login devolvido ao estado original.
**Documentação:** `docs/HOSTS_POR_USUARIO.md` — modos de acesso, "função é regra; host é lista".

---

## [Não publicado] — 2026-08-31 (Hosts liberados por usuário do portal)

### Adicionado

- **Selecionar quais hosts do cliente cada login de portal enxerga** (`usuario/models.py`,
  `usuario/perms.py`, `usuario/views.py`, `usuario/templates/cadastrar_usuario.html`,
  `clientes/views.py`). Até aqui o recorte do portal ia só até a aba (`UsuarioModulo`): quem
  tinha "Acessos" via os 46 hosts do cliente. Agora **Sistema → Usuário**, ao editar um login do
  tipo *Cliente*, traz a seção **"Hosts liberados"** com os hosts do cliente vinculado a ele —
  desmarque o que esse login não deve ver.
  - Modelo novo `UsuarioAcesso` (migração `usuario/0012_usuarioacesso`). **Sem registro = vê
    todos os hosts**, como sempre foi: ninguém perde acesso no deploy e restringir é ação
    explícita do admin. É lista de *permitidos*, então host cadastrado depois nasce invisível
    para quem está restrito — e visível para quem não está.
  - Marcar todos de volta apaga os registros (volta a "sem restrição"). Desmarcar **tudo** não é
    gravado: seria indistinguível de "sem restrição" e liberaria geral — o form mantém a seleção
    e explica que o caminho é desmarcar a ferramenta "Acessos".
  - A lista de hosts do modal vem de `GET /auth/usuarios/<id>/hosts/` ao abrir a edição.
    Embutida no HTML da tela de usuários ela levava a página de 254 KB para 596 KB (dezenas de
    logins × dezenas de hosts) para alimentar um modal que abre um usuário por vez.
  - O vínculo login ↔ cliente continua na tela **Clientes**; sem vínculo o modal explica isso em
    vez de mostrar lista vazia.

### Alterado

- **Permissão de host virou ponto único** (`usuario.perms.pode_acessar_acesso` e
  `filtrar_acessos_visiveis`). Os ~26 lugares que faziam
  `pode_acessar_cliente(user, acesso.cliente)` passaram a chamar `pode_acessar_acesso(user, acesso)`
  — `clientes/views.py` (buscar acesso, backup manual, WinBox, RDP, WebFig, ping, traceroute,
  comentários, auditoria, proxy web, interfaces/VLANs/L2VPN, OLT PON), `clientes/script_views.py`,
  `clientes/bgp_views.py`, `home/views.py` e o WebSocket do Terminal SSH (`clientes/consumers.py`).
  Nada muda para Administrador, Consultor e Operador: eles respondem pelo cliente/instância
  inteiros e nunca são filtrados por host.
- Listas de host filtradas pelo mesmo critério: aba **Acessos** (mais o combo de Função e o aviso
  de backup com erro), `/clientes/terminal/acessos/` (Terminal SSH, WinBox e combos) e os
  **backups do cliente** — o arquivo de backup é a configuração do equipamento.

**Testes:** `usuario.tests.HostsLiberadosPortalTest` (9). Suíte do app: 17, OK.
`clientes` + `atendimento`: 310 testes, OK. Conferência no banco real com o login `leivy`
(Startnet Provedor, 46 hosts): restrito a 3, a aba mostrou 3, o combo do terminal 3, e host
bloqueado deu 403 em buscar/comentários/proxy web/WinBox — login devolvido ao estado original.
**Documentação:** `docs/HOSTS_POR_USUARIO.md` (novo).

---

## [Não publicado] — 2026-08-31 (VPN: portal do cliente cria usuário adicional)

### Corrigido

- **Login do portal não via o botão "Novo Usuário" na aba VPN** (`clientes/templates/listar.html`).
  O botão dependia de `window._ovpnIsAdmin`, alimentado por `{{ is_admin }}` — que nessa tela
  significa `is_backoffice()` ("não é o portal do cliente final"), não "é Administrador". Resultado:
  o cliente enxergava a config OpenVPN do MikroTik dele e o `.ovpn` principal, mas não conseguia
  gerar um acesso a mais para outro técnico da própria rede (caso do `leivy`, da Startnet Provedor).
  A flag virou `window._ovpnPodeGerenciarUsuarios = is_admin || is_cliente`, e `is_cliente` só é
  verdadeiro para o login vinculado **àquele** cliente (principal ou `usuarios_adicionais`). A aba
  continua condicionada ao módulo `vpn` do usuário e o botão só aparece em config `concluido`.

### Segurança

- **Endpoints `openvpn_*` não checavam de quem era o cliente** (`clientes/views.py`). As 11 views
  tinham só `@login_required` + `@modulo_habilitado_required('vpn')`, que responde "esse login pode
  usar VPN?" e ignora o `cliente_id`/`config_id` da URL — qualquer conta com o módulo ligado listava,
  baixava o `.ovpn`, lia os logs e deletava a configuração **de outro cliente** trocando o id.
  Novos helpers `_openvpn_cliente_ou_403`, `_openvpn_config_ou_403` e `_openvpn_usuario_ou_403`
  resolvem o objeto passando por `usuario.perms.pode_acessar_cliente` (Administrador vê tudo,
  Consultor/Operador só a própria Instancia, portal só o cliente vinculado); fora do escopo é
  `403 {"ok": false, "erro": "Sem permissão"}`.

**Testes:** `django.test.Client` logado como `leivy` — `listar` do próprio cliente `200` (config #80),
de outro cliente `403`, `logs` da própria config `200`, e o render de `listar_clientes?id=90` com
`_ovpnPodeGerenciarUsuarios = false || true` e o modal presente.
**Documentação:** `docs/MODULOS_CLIENTE.md` — seção "Atualização — 31/08/2026: aba VPN do portal cria
usuário adicional no OpenVPN".

---

## [Não publicado] — 2026-08-31 (Atendimento: chamado iniciado pela plataforma em tempo real)

### Corrigido

- **Chamado aberto por "Iniciar conversa" só aparecia em "Assumidos" depois de recarregar a
  página** (`atendimento/views.py::api_start_conversation_by_group`,
  `atendimento/templates/atendimento/base.html`, `.../inbox.html`). Era o único caminho de criação
  de chamado que não avisava ninguém: ele nasce **já assumido** por quem clicou, então não passa
  pelo webhook (`_broadcast_msg`) nem por `notify_reassignment` — que só dispara quando o dono
  *muda*. Sem evento nenhum no WebSocket, os handlers de `base.html` e `inbox.html` não tinham o
  que processar. Agora a view emite `conversation_created` e a lista se refaz sozinha: imediato
  pra quem abriu o chamado, 900ms pros demais atendentes, sem som nem toast de "transferido para
  você" (quem abriu foi o próprio atendente).
  - A lista volta do servidor já na aba **Assumidos** (`_activeInboxTab` é definido antes do POST,
    porque o evento do WS pode chegar antes da resposta da requisição).
  - Refresh de segurança 1200ms depois de entrar no chamado, para o caso de a conversa ter sido
    iniciada de uma tela cuja lista lateral não é a do Inbox (Dashboard) ou de o WebSocket estar
    fora do ar.
  - O chamado recém-criado passou a ficar destacado na lista (`window.__markActiveConvItem()`
    roda de novo ao fim do `loadPage` — a marcação otimista do início da navegação não acha um
    item que ainda não existia).

- **Chamado anterior encerrado automaticamente virava item fantasma na lista de todo mundo**
  (mesma view). "Iniciar conversa" resolve os chamados ativos do grupo para abrir um novo limpo,
  mas fazia isso em silêncio — o item continuava nas abas de todos os atendentes até um F5, e
  clicar nele abria um chamado já resolvido. Agora cada encerramento emite `conversation_status`
  (`resolved`), o mesmo evento que `finalizar_conversa` já usava.

- Falha no envio do WebSocket é logada e engolida nos dois pontos: Daphne/channel layer fora do ar
  não pode transformar o "Iniciar" em erro na tela — o chamado é o que importa.

**Testes:** `atendimento.tests.IniciarConversaTempoRealTest` (4). Suíte do módulo: 142 testes, OK.
**Documentação:** `docs/ATENDIMENTO.md` — seção "Chamado iniciado pela plataforma aparece na hora".

---

## [Não publicado] — 2026-08-31 (IPAM: loopback /32 documentado com o nome do host)

### Alterado

- **Loopback sem descrição agora é documentado com o nome do equipamento**
  (`clientes/ipam_views.py`, `clientes/tasks.py::analisar_backups_ipam`).
  A auto-documentação por backup usava o nome da interface como descrição de último recurso, e
  o IPAM ficava com 700+ endereços descritos como `LoopBack0` — justamente nos IPs que
  identificam o equipamento. Agora, endereço **/32 (ou /128) em cima de interface de loopback e
  sem `description`/`comment` na interface** recebe o **hostname declarado no próprio backup**
  (`sysname`, `/system identity set name=`, `set system host-name`, `hostname`).
  - `_eh_interface_loopback` cobre `LoopBack0`, `lo`, `lo0`, `lo0.0` e `bridge2-LOOPBACK`
    (MikroTik não tem loopback nativa — usa bridge).
  - Descrição escrita por gente nunca é tocada: só é sobrescrita a que está vazia ou é o nome
    cru da interface de rodada anterior (`_descricao_e_so_nome_de_loopback`).
  - Backup que não declara hostname nenhum (Hillstone, por exemplo) cai no nome do equipamento
    cadastrado no CRM (`Acesso.tipo`), para nenhum loopback /32 ficar descrito como "LoopBack0".
  - Efeito na base atual: 708 IPs reclassificados e 81 loopbacks novos documentados.

### Corrigido

- **Nome de VLAN longo derrubava a rotina inteira de auto-documentação**
  (`clientes/ipam_views.py::_parse_mikrotik`). `IPAMVlan.nome` é `varchar(100)` e o MikroTik
  aceita nome de interface bem maior — um `vlan1152 - L(83)PacPon Riacho de Areia, Faz. …` de
  270 caracteres estourava `DataError: value too long` no meio do `analisar_backups_ipam`, que
  não tem try/except por cliente: tudo que viria depois daquele acesso simplesmente não era
  documentado. O nome agora é cortado em 100.

- **Comentário MikroTik sem aspas era descartado** (`clientes/ipam_views.py::_parse_mikrotik`).
  O parser só lia `comment="com aspas"`; o `.rsc` omite as aspas quando o comentário não tem
  espaço (`comment=MKAUTH`, `comment=BGP`), então essas descrições sumiam do IPAM — e um
  loopback comentado passava por "sem descrição" na regra nova. As duas formas são lidas agora.
  Mesma coisa em `interface=nome-sem-aspas`, que é como a bridge de loopback costuma aparecer —
  com isso a VLAN também volta a ser identificada em `interface=vlan3010-WAN` (sem aspas):
  818 endereços que estavam sem VLAN no IPAM passam a ficar vinculados à VLAN correta.

---

## [Não publicado] — 2026-08-28 (IPAM: blocos livres completos e pasta sem recarregar)

### Corrigido

- **"Livres" só mostrava uma fatia do prefixo e o menu ficava cortado**
  (`clientes/ipam_views.py::ipam_prefixo_disponiveis`, `clientes/templates/listar.html`).
  A rota tinha dois tetos de quando o cadastro era pequeno: 6 máscaras e 40 blocos por máscara.
  Num `/16` a lista ia de `/17` a `/22` — **um `/24` não existia como opção**, e é o tamanho que
  se cadastra o dia inteiro. O painel ainda era um `position:absolute` de 260 px dentro de um
  modal com `overflow-y:auto`, então a lista era cortada na borda: o "menu bugado".
  - Máscaras agora vão de `pai+1` até `/32` em IPv4 (`_mascaras_disponiveis`); em IPv6, nibble
    até `/64` mais `/112 /126 /127 /128`, as únicas abaixo de /64 que aparecem no cadastro.
  - Sem `?prefixlen` a rota devolve os **gaps** (maiores blocos livres inteiros) e a contagem de
    livres por máscara — `_livres_contagem` soma `2^(pl - gap.prefixlen)` em vez de enumerar.
    Com `?prefixlen=N` devolve página de 240 blocos, e o salto até o `offset` é aritmético
    (`_livres_pagina`): `?prefixlen=30&offset=100000` num `/12` custa o mesmo que a 1ª página.
  - Busca por pedaço do CIDR (`?q=`) com teto de varredura de 20.000 blocos; quando para no
    meio devolve `busca_truncada` e a UI diz isso, em vez de fingir lista completa.
  - **Prefixo filho passou a ocupar espaço** (`_ocupadas_no_prefixo`): antes só `IPAMSubRede`
    contava, e um `/24` cadastrado como *prefixo* dentro do `/16` era oferecido como livre.
  - Front: o dropdown virou painel embutido de largura total (chips por máscara com contagem,
    busca, grade responsiva e "carregar mais") e o **modal de Sub-rede abre em 1040 px** — em
    720 px a grade ficava com 3 colunas e muito scroll.

- **Clicar na pasta do prefixo recarregava a árvore e jogava a página pro topo**
  (`clientes/templates/listar.html`). Os três toggles (`ipamToggleBreakdown`,
  `ipamToggleArvorePrefixo`, `ipamToggleSrChildren`) chamavam `ipamCarregarPrefixos()` — `fetch`
  mais `innerHTML` da tabela inteira —, então abrir uma pasta lá embaixo devolvia o usuário pro
  começo da página e ele tinha que rolar de novo até onde clicou.
  - As linhas de sub-rede **já estão no DOM desde o render** (fechada nasce com `display:none`),
    então `ipamAplicarVisibilidade()` só reavalia `style.display` das linhas e troca os ícones de
    pasta/caret (ids novos `#pfx-caret-*` e `#sr-folder-*`). Sem requisição e sem salto.
  - Onde o redesenho é mesmo necessário (criar/editar/excluir), `ipamCarregarPrefixos()` guarda e
    devolve `window.scrollY`, e o spinner só entra quando ainda não há árvore na tela — trocar
    uma tabela cheia por uma linha de "carregando" encolhia a página antes da resposta chegar.

---

## [Não publicado] — 2026-08-28 (BGP: AS-path na consulta de anúncios)

### Adicionado

- **A consulta ao vivo de anúncios agora devolve o AS-path de cada prefixo**, não só o prefixo
  (`clientes/bgp_actions.py::_extrair_anuncios`, `clientes/templates/bgp_automacao.html`). É a única
  forma de conferir prepend de verdade: o `apply as-path <asn> <asn> additive` da policy de saída não
  aparece em lugar nenhum da RIB local, só no que sai pela sessão.
  - Cada anunciado vira `{'prefixo', 'as_path', 'asns', 'prepends'}` e o painel mostra
    `45.187.123.0/24 · 268546 268546 (1 prepend)`.
  - `prepends` conta a repetição do PRIMEIRO ASN — `268546 268546 268546` são 2 prepends, enquanto
    `268546 26162` são dois saltos e nenhum prepend.
  - Duas gramáticas do VRP mapeadas contra captura real (transcripts dos acessos 324 e 923): a tabela
    de largura fixa do IPv4, onde o `Path/Ogn` é a última célula, e o bloco por prefixo do IPv6, onde
    o path vem em linha própria. O que ancora a célula do IPv4 é a largura do espaço (coluna = 2+
    espaços, ASNs = 1): uma regex de cauda de dígitos engole o fim do next-hop e as colunas
    MED/LocPrf/PrefVal junto.
  - `as_path: null` significa **"não consegui ler"**, não "sem prepend" — acontece em fabricante cuja
    saída ainda não foi mapeada contra captura real (Cisco/Juniper/Mikrotik) e no Huawei quando a
    paginação corta o bloco. O painel mostra `AS-path —` com tooltip, nunca um número inventado.

---

## [Não publicado] — 2026-08-28 (BGP: community de prefixo que não casa filtro nenhum)

### Adicionado

- **Aviso de community órfã na automação de anúncios BGP** (`clientes/bgp_community_auto.py`,
  `clientes/templates/bgp_automacao.html`). A route-policy local de um prefixo pode carregar uma
  community que tem a **cara** do padrão e não corresponde a community-filter nenhum do
  equipamento — config que está lá e não produz efeito. Até agora ela era tratada como qualquer
  convenção própria do cliente: preservada em silêncio a cada reescrita, sem nada na tela.
  - Achado que motivou: na borda do A2+, `65146:65203` digitado à mão no lugar de `65146:50203`
    (`c-02-export-2p`). O prefixo `45.187.123.0/24` parou de ser anunciado com 2 prepends pelo
    circuito de backup, e cada edição pelo painel reemitia o valor errado junto.
  - `_classificar_orfa` separa o que dá pra deduzir do backup do que não dá: quando a parte depois
    do `:` casa um filtro vivo e só o ASN difere (`65100:50104` numa caixa que usa `65101:50104`),
    o aviso diz qual é o destino e qual a community correta; quando o grupo não existe na caixa, o
    aviso aponta que não produz efeito e pede conferência do dígito.
  - **O padrão canônico agora vale para conferir, não só para criar** (`_grupo_canonico`,
    `GRUPOS_CANONICOS`): o grupo de um slot é uma conta (`base_grupo + numero`), então os 25 slots
    são conhecidos sem depender do que a caixa tem configurado. O aviso passa a dizer de quem é o
    grupo (`507` é do `c-07`) ou que ele não é de ninguém (`652` está fora de 501-510/601-610/
    611-615), e os circuitos existentes passam a ser conferidos contra a conta — `c-04` carimbando
    503 (bloco clonado sem trocar o número) vira aviso em vez de passar batido. Fora das faixas não
    há canônico: o `c-81` das caixas antigas é config legítima, não erro.
  - O aviso lista as communities vivas **a um dígito** da órfã — e é o que mostra por que corrigir
    sozinho seria errado: `65203` está a um dígito de `60203` (ix-02) e a dois de `50203` (c-02),
    que era a intenção real.
  - Em nenhum dos casos a automação corrige sozinha — corrigir mudaria o que o prefixo faz na rede.
    A reescrita continua preservando o valor intacto; o que muda é a **visibilidade**: entra nos
    avisos do painel (consolidados, porque a mesma órfã se repete em dezenas de prefixos) e sai em
    ⚠ na linha do prefixo. Varredura nos snapshots atuais: 3 caixas afetadas.

---

## [Não publicado] — 2026-08-27 (Topologia: rótulos sobrepostos e Áreas de documentação)

### Corrigido

- **Nome da interface cobria o IP do enlace** em links quase verticais
  (`static/js/topo_main.js`, `_renderLink`). O IP ia sempre 8 px **acima** e a interface 14 px
  **abaixo** do ponto na linha — um deslocamento fixo no eixo Y. Num enlace na horizontal isso
  separa bem, mas num enlace vertical "acima/abaixo" vira "quase no mesmo lugar" e os dois
  retângulos se empilhavam (visível na topologia com o `SW3-PE-TREVO-PARANAITA`). Agora o
  afastamento é **perpendicular à linha**: o IP sai para um lado, a interface para o lado oposto,
  então eles se separam em qualquer ângulo do enlace.

### Adicionado

- **Áreas de documentação no editor de topologia** (`static/js/topo_engine.js`,
  `static/js/topo_main.js`, `clientes/templates/topologia_editor.html`). Novo item **"Área"** no
  grupo *Anotações* da paleta de dispositivos: arraste para o canvas e ganha um retângulo de fundo
  com cor configurável e um **rótulo no topo** (ex.: "POP Central", "Sala de servidores", "Borda").
  - Desenhada numa camada própria (`#areas-layer`) **atrás** de links e equipamentos — serve para
    circundar e nomear um conjunto de nós sem atrapalhar o clique em nada.
  - O preenchimento não captura o mouse (não rouba o *pan* nem o clique nos equipamentos por cima);
    seleciona/move pela **borda** ou pela aba de título, e **redimensiona pelos quatro cantos**.
  - Nome, cor e tamanho (largura/altura) no painel de propriedades. Não entra na contagem de
    "dispositivos" da barra de status, não participa de conexões e não é capturada pelo laço de
    seleção em área.
  - Cache-busting: `topo_engine.js?v=26` e `topo_main.js?v=45`.
  - **Fix (mesma sessão):** redimensionar a área pelos cantos e clicar "Aplicar" a
    encolhia de volta — os campos Largura/Altura do painel não acompanhavam o arraste, então
    "Aplicar" relia os valores antigos. Agora os campos seguem o arraste e o painel é
    redesenhado com o tamanho final ao soltar.

---

## [Não publicado] — 2026-08-26 (Topologia: tela cheia cortada e navegação lenta)

### Corrigido

- **Tela cheia abria o editor cortado** quando ele roda embutido na aba Topologia do cadastro
  do cliente (`static/js/topo_main.js`, `clientes/templates/topologia_editor.html`). O pedido de
  fullscreen ia pro `<html>` de dentro do `<iframe>`: o navegador pintava a moldura no tamanho da
  tela, mas o **viewport do iframe continuava com a altura antiga** (`calc(100vh - 200px)`), então
  o editor aparecia espremido numa faixa no topo e o resto da tela ficava preto. Agora quem vai
  pra tela cheia é o **próprio `<iframe>`**, no documento pai (`window.frameElement`) — ele vai
  pra *top layer* em tela inteira e o viewport de dentro é redimensionado de verdade. Fora de
  iframe (aba própria) nada muda: continua sendo o `<html>` local. Junto: `_emFullscreen()` olha
  os dois documentos, o `exitFullscreen()` é pedido no documento que entrou e o listener de
  `fullscreenchange` também é registrado no pai (sem isso o botão nunca virava "sair").

### Desempenho

- **Navegação do mapa (pan, zoom e arrastar host) muito mais leve** (`static/js/topo_main.js`,
  `clientes/templates/topologia_editor.html`). O mapa é um `<svg>` só, então qualquer movimento
  rasteriza a cena inteira a cada frame — com ~35 hosts e ~40 enlaces isso derrubava o arraste a
  poucos quadros por segundo. Mudanças:
  - `mousemove` e roda do mouse agora só **agendam** o desenho: ele roda uma vez por frame
    (`requestAnimationFrame`), em vez de uma vez por evento (mouse de 1000Hz mandava ~8 por frame).
  - Arrastar um host redesenha **só os enlaces que tocam nele** — antes reconstruía os 40 enlaces
    do mapa, com `<animateMotion>` e tudo, a cada frame.
  - Arrastar um host agora só muda o `transform` do ícone, em vez de reconstruir ~15 elementos SVG
    via `innerHTML`.
  - `body.nav-busy`: enquanto o mapa está em movimento saem de cena os efeitos decorativos (fluxo
    animado, pacotes, pulso dos hosts do CRM, `drop-shadow` dos ícones, `backdrop-filter` dos
    painéis) e voltam 200ms depois que ele para. É só visual — nenhum dado muda.
  - `getBoundingClientRect()` do canvas passou a ser cacheado por frame (cada chamada no meio do
    arraste força o navegador a recalcular layout), e `_setDirty()` não reescreve mais a barra de
    status e o botão Salvar a cada frame.
- Documentação: `docs/topologia.md` — seção "Tela Cheia" reescrita com a tabela de qual elemento
  entra em fullscreen em cada situação, e nova seção "Desempenho da navegação".

---

## [Não publicado] — 2026-08-25 (Pesquisa LG: consulta IRR com bgpq4 e expansão de as-set)

### Adicionado

- **Aba "Filtro IRR (bgpq4)" na Pesquisa LG** (`home/irr_tools.py`, `home/views.py`,
  `home/urls.py`, `home/templates/lg_pesquisa.html`). Informa um ASN ou as-set
  (`AS53181`, `AS-CAMPELO`, `AS271699:AS-CLIENTES`) e sai o prefix-list/route-filter pronto
  no formato do fabricante: Cisco IOS e IOS XR, Junos (prefix-list e `route-filter-list`),
  **Huawei VRP e XPL**, **MikroTik RouterOS v6 e v7**, Nokia SR OS clássico e MD-CLI,
  SR Linux, Arista EOS, BIRD, OpenBGPD, JSON e lista simples. Opções avançadas: nome da
  lista, servidor IRRd, fontes IRR (`-S`), max-length v4/v6 (`-m`), agregação (`-A`) e
  "só ASNs com rota registrada" (`-w`). A tela mostra a contagem de prefixos por família, o
  **comando bgpq4 exato** que rodou (pra reproduzir no terminal), a config com botão Copiar,
  o botão Baixar e a lista de prefixos expandível.
- **Aba "AS-SET"**: expande o objeto e mostra os membros diretos, os **as-sets aninhados
  clicáveis** (abrem o filho, com trilha pra voltar), os ASNs do fechamento recursivo com
  nome e filtro, a contagem de prefixos IPv4/IPv6 e — o mais útil no dia a dia — **o objeto
  em cada base IRR** (RADB, LACNIC, TC, RIPE, ARIN…), com `descr`, `mnt-by`, data e
  `members` de cada uma, mais um aviso quando divergem: o upstream filtra pela base que
  *ele* consulta, e é aí que mora o "meu prefixo não passa". Botões pra copiar/baixar a
  lista de ASNs e pra pular direto pro filtro do objeto.
- `home/irr_tools.py`: cliente do protocolo IRRd na porta 43 com conexão persistente
  (`!!`, `!i<set>`, `!i<set>,1`), leitura do objeto RPSL cru de todas as bases, resolução
  de nomes de ASN em lote na RIPEstat e execução do `bgpq4` em paralelo (config e JSON,
  v4 e v6).
- Rotas `GET /home/ferramentas/lg/irr/` e `GET /home/ferramentas/lg/as-set/`, ambas com
  `@ferramenta_instancia_required('lg')` — mesma permissão da aba de Looking Glass.
- Documentação: `docs/CONSULTA_IRR_ASSET.md` (novo), com entrada em `docs/INDEX.md` e
  seção atualizada em `SISTEMA.md`.

### Detalhes de implementação

- **bgpq4, não bgpq3**: o bgpq3 está sem manutenção desde 2019; o bgpq4 (fork do NTT) tem os
  alvos que este CRM usa — MikroTik v7, Huawei VRP/XPL, Nokia MD-CLI — fala IRRd com
  pipelining e vem empacotado no Debian (`apt install bgpq4`). Sem o binário no PATH, as duas
  abas respondem 503 com mensagem clara.
- **Entrada validada antes de virar argumento**: o objeto entra na linha de comando do bgpq4
  e num socket whois, então `validar_objeto()` só aceita `AS<n>`, `AS-NOME`, `RS-NOME` e
  combinações com `:` — nada de espaço, `-` inicial (viraria flag) ou metacaractere.
  Servidor IRRd, fontes e nome da lista têm regex própria; `-m`/`-R` são validados por faixa.
- **Saída grande**: `AS-HURRICANE` dá 954 mil prefixos IPv4 (dezenas de MB). A tela recebe no
  máximo 1,5 MB de config, 8 mil prefixos e 2 mil ASNs, sempre com aviso de truncagem; os
  botões Baixar refazem a consulta **sem cache e sem limite** e devolvem o arquivo inteiro.
  A contagem de prefixos da aba AS-SET usa `-F '%n/%l'` e conta linhas, em vez de parsear
  30 MB de JSON só pra saber o total.
- **Cache Redis de 10 min** por consulta (`lg_irr:…`/`lg_asset:…`), com badge "cache" na
  tela — dado de IRR muda devagar e isso poupa o mirror do NTT.
- Timeout do bgpq4: 75 s na aba de filtro, 45 s na contagem do as-set (o gunicorn corta em
  120 s). `AS-HURRICANE` (25.456 ASNs) responde em ~11 s.

---

## [Não publicado] — 2026-08-25 (Topologia: agrupar hosts num ícone)

### Adicionado

- **Agrupar hosts num ícone só, com mapa próprio** (`static/js/topo_main.js`,
  `static/js/topo_engine.js`, `clientes/templates/topologia_editor.html`, `clientes/views.py`).
  Com 2+ dispositivos selecionados (laço de área ou Shift+clique), o botão **Agrupar** da toolbar
  (ou a tecla **G**) troca o bloco por um único node do tipo `grupo` — ícone novo de pilha de
  chassis com badge de contagem — e cria um **sub-mapa** com aqueles hosts mais uma cópia de borda
  do vizinho de onde saíam os enlaces, pra o mapa de baixo abrir já com "switch + OLTs". No mapa de
  cima, os N enlaces que cruzavam a fronteira do grupo viram **um enlace por vizinho**, herdando o
  mais rápido deles e o rótulo `N enlaces`; as interfaces e IPs do lado que aponta pro grupo saem
  (descreviam a porta de um host, e o ícone não é um host). Duplo-clique no ícone — ou o botão
  "Abrir mapa do grupo →" no painel de propriedades — abre o sub-mapa; a toolbar de lá já tinha o
  botão de voltar. O nome sugerido sai do prefixo comum dos hosts
  (`OLT-ALCOBACA-02`…`-06` → `OLT-ALCOBACA (5)`).
- **Desagrupar** no painel do grupo: devolve os hosts e os enlaces originais para o mapa pai
  (posições, ids e campos de link intactos) e exclui o sub-mapa. Remover o ícone pela lixeira segue
  sendo o caminho destrutivo, agora com confirmação explícita.
- `POST /clientes/<id>/topologia/<diagrama_id>/submapa/` passou a aceitar `dados_json` (sub-mapa
  criado já com conteúdo) e ganhou o par
  `POST /clientes/<id>/topologia/<diagrama_id>/submapa/excluir/`, que recusa o mapa raiz e
  **reponta** os sub-mapas netos para o avô antes do `delete()` — sem isso o CASCADE levaria junto
  o mapa de um grupo aninhado que tinha acabado de voltar pro mapa pai.
- `importHosts()` ignora hosts que estão dentro de um grupo (`grupo_membros`/`_idsAgrupados()`).
  Sem isso a reimportação traria as OLTs agrupadas de volta pro mapa de cima, duplicadas com as que
  já estão no sub-mapa.
- **Botão de tela cheia** no editor de topologia (`⛶` no último cluster da toolbar, ou a tecla
  **F**). Pede fullscreen no `<html>`, então toolbar e painéis vão junto do canvas. O motivo é o
  editor embutido no cadastro do cliente, cujo `<iframe>` tem `calc(100vh - 200px)` — esse iframe
  ganhou `allowfullscreen allow="fullscreen"` (`clientes/templates/listar.html`), sem o que o
  navegador recusa o pedido vindo de dentro dele. Quando a permissão não existe, o botão avisa por
  toast ("abra o editor em nova aba") em vez de não reagir; o ícone e o tooltip acompanham o estado
  por `fullscreenchange`, então sair pelo Esc também atualiza o botão.
- **Ctrl+clique** virou o gesto de selecionar vários dispositivos (`static/js/topo_main.js`,
  `_ehAditivo`) — segurar Ctrl e ir clicando nos hosts, depois **Agrupar**. Ctrl+arrastar no vazio
  também desenha o laço de seleção. **Shift** (que era o único modificador desde 2026-07-31) e
  **Cmd** no Mac continuam valendo como alias. Duplo-clique com o modificador segurado deixou de
  abrir sub-mapa: dois Ctrl+cliques seguidos no mesmo host chegam ao handler como duplo-clique, e
  num ícone de grupo isso tirava a pessoa da tela no meio da seleção.
- **O botão de voltar do sub-mapa passou a parecer um botão de voltar**
  (`clientes/templates/topologia_editor.html`). Ele já existia desde os sub-mapas, mas mostrava
  só a seta e o **nome do mapa de cima** ("Nova Topologia"), em cinza, entre a marca e o campo de
  nome — lia como título, não como navegação, e quem entrava num grupo não achava a saída. Agora
  diz **"Voltar"** em cor de destaque, com o nome do mapa pai como legenda ao lado (escondida
  abaixo de 1200px, onde a barra aperta).
- Detalhes em [docs/topologia.md](docs/topologia.md) — seção "Agrupar Hosts num Ícone".

---

## [Não publicado] — 2026-08-24 (BGP: subir circuito no Huawei parava na confirmação do VRP)

### Corrigido

- **Criar sessão/circuito BGP no Huawei morria com `Pattern not detected: '(?:VS\-BGP.*$|#.*$)'`**
  (`clientes/bgp_actions.py` → `_enviar_config_vrp`). Pego ao subir o `ix-03` (PTT-RS): o
  `send_config_set` do Netmiko espera o prompt depois de cada linha, mas o VRP responde
  `Continue? [Y/N]:` em comandos como o `undo peer <grupo> enable` da `ipv4-family unicast` (o que
  tira o peer v6 da family v4, onde ele nasce habilitado). Sem ninguém responder, a leitura estourava
  o timeout e a exceção subia **sem dizer em que comando parou** e **descartando o output já lido** —
  com metade do circuito na config candidata (o `commit` nunca chegava a rodar). Agora o Huawei envia
  comando a comando, para no prompt OU na pergunta, responde `Y` (a ação inteira já foi confirmada no
  modal) e segue; teto de 5 confirmações por comando. O prompt passa a ser reconhecido pela forma
  (`<...>`/`[...]`), não pelo nome do host, o que cobre prompt truncado e sub-views
  (`[*VS-BGP-bgp-af-ipv6]`), e o eco deixa de ser verificado (linha longa quebrada na largura do
  terminal era um segundo modo de falha). Em modo trial o `commit trial N` vai pelo mesmo caminho.
- **Erro no meio do envio deixava de mostrar o que já tinha entrado** (mesmo arquivo,
  `ErroEnvioBgp`). A ação agora registra na auditoria (`AcaoBgp`) o transcript parcial e o comando
  exato onde parou, que é o que o operador precisa pra decidir entre repetir ou limpar o que ficou
  pela metade.
- Testes novos em `clientes/tests_bgp_envio_vrp.py` (9 casos). Detalhes em
  [docs/bgp_automacao.md](docs/bgp_automacao.md).

---

## [Não publicado] — 2026-08-24 (Proxy web: Grafana e URLs com porta)

### Corrigido

- **Grafana aberto pelo proxy caía no "Page not found" dele mesmo**
  (`clientes/proxy_engine.py` → `_rewrite_grafana_bootdata`). O front do Grafana descobre o
  sub-caminho em que está servido pelo `appSubUrl` do bootdata embutido no HTML; instalado na
  raiz ele manda `""`, o router tenta casar o caminho inteiro do proxy
  (`/clientes/acessos/1301/web/3000/http/login`) e renderiza o 404 interno — com **tudo 200**
  no log do nginx, o que fazia o sintoma parecer erro do CRM. Agora o `appSubUrl` é reescrito
  para o `proxy_base`, o que conserta de uma vez o router, o prefixo das chamadas de API e o
  `__webpack_public_path__` dos chunks. Verificado ao vivo (harness local + chromium headless):
  a tela de login aparece e o login abre o dashboard, sem requisição falhando.
- **URL absoluta do device com porta explícita virava caminho quebrado**
  (`clientes/proxy_engine.py` → `_rewrite_urls_absolutas`). A reescrita só conhecia `:80`,
  `:443` e host sem porta: `http://198.18.1.13:3000/d/abc` saía como
  `/clientes/acessos/1301/web/3000/http:3000/d/abc` (404 do Django) em qualquer device de porta
  alta — Grafana 3000, Proxmox 8006, Zabbix 8080. Agora a porta é lida junto com o host: igual à
  proxyada → `proxy_base`; explícita e diferente → a base daquela porta (o link continua dentro
  do proxy); sem porta → `proxy_base`, porque muito firmware se anuncia sem porta mesmo servindo
  numa porta alta. A view passa `target_port` para a reescrita.
- Testes novos em `clientes/tests_proxy_web.py` (8 casos). Detalhes em
  [docs/proxy_web_acessos.md](docs/proxy_web_acessos.md).

---

## [Não publicado] — 2026-08-24 (Topologia: importação agrupada por função)

### Alterado

- **Hosts importados entram agrupados por função** (`static/js/topo_main.js` →
  `importHosts` / novo `_layoutImportados`, cache-buster `topo_main.js?v=39`). Abrir uma
  topologia ainda não configurada dispara a importação automática, e até agora ela jogava
  todos os hosts num grid único de 5 colunas na ordem do backend — switch, OLT, roteador e
  servidor embaralhados num bloco só. Agora cada função vira uma **faixa horizontal própria**,
  empilhada na hierarquia da rede (trânsito → core → switch L3 → switch L2 → acesso FTTH →
  wireless → servidores), com um rótulo `text_box` na cor do device à esquerda de cada faixa.
  - Rótulo tem id fixo `grp_<tipo>`: reimportar não cria um segundo "Switch L3" ao lado do
    primeiro. É node normal — dá pra mover, editar ou apagar.
  - Reimportação de host cujo tipo **já existe** no canvas coloca ele ao lado dos irmãos
    (à direita do de maior `x`), então a faixa continua junta mesmo depois de a pessoa
    arrastar tudo pra outro canto. Tipo inédito abre faixa nova **abaixo** do desenho atual,
    nunca por cima do que já foi posicionado à mão.
  - Sem host novo, a importação só sincroniza função/ícone e avisa "Nenhum host novo para
    importar" — antes ela recalculava posição em cima de índice que incluía os já existentes.
  - Detalhes e constantes de layout em [docs/topologia.md](docs/topologia.md).

---

## [Não publicado] — 2026-08-23 (Segurança: proteção contra invasão)

### Adicionado

- **Bloqueio por tentativa de login** (`seguranca/services.py`, chamado por `usuario/views.py`).
  Errar a senha **3 vezes tranca a conta por 5 minutos**; 10 falhas trancam o **IP** por 15
  minutos (o robô que testa 500 usernames inventados nunca acumularia 3 falhas no mesmo
  username). Decisões que valem registrar:
  - A verificação roda **antes do `authenticate()`** — durante o bloqueio nem a senha certa
    entra. Se passasse, o bloqueio só atrasaria quem já errou, não seguraria um ataque de
    dicionário que acerta na tentativa seguinte.
  - Janela deslizante de 15 min: falhas antigas não somam (senão dois erros em janeiro mais um
    em março trancariam a conta). Login certo zera o contador; bloqueio expirado recomeça do zero.
  - **O 2FA entrou no mesmo contador.** O `2fa_tentativas` da sessão que já existia só derrubava
    aquela sessão — trocar de aba zerava, e código de 6 dígitos é adivinhável por força bruta.
  - Usuário inexistente **não** cria linha de bloqueio de conta (evita encher a tabela); captcha
    do Turnstile reprovado **não** conta (o widget falha sozinho por rede/extensão, e trancar a
    conta por isso puniria quem nem chegou a errar a senha).
  - Mensagem na tela continua genérica (não confirma se o usuário existe); a partir da 2ª falha
    informa quantas tentativas restam.
- **Fail2ban instalado e configurado**, com duas jails: `sshd` e `crm-login` (alimentada por
  `/var/log/crm/auth.log`, escrito pelo logger `seguranca.auth`). Ban progressivo para
  reincidente (1h → 2h → … → 1 semana). Duas armadilhas resolvidas na configuração:
  - **o SSH deste servidor está na porta 22002**, então sem `port = 22002` a regra de firewall
    iria para a porta errada e não bloquearia nada;
  - **no Ubuntu o backend padrão do fail2ban é `systemd`**, e com ele a jail ignora `logpath` em
    silêncio (status mostra `Journal matches` em vez de `File list`); `crm-login` exige
    `backend = auto`.
  - O sudoers (`/etc/sudoers.d/crm-fail2ban`) libera **só** `ping|status|set … banip|unbanip|unban`
    para o `www-data` — `NOPASSWD` no binário solto seria escalada a root, porque
    `fail2ban-client set <jail> action …` executa shell.
  - Os banimentos **não** são espelhados em tabela: a fonte da verdade é o `fail2ban-client`, que
    é quem fala com o firewall. Um espelho mentiria se alguém mexesse no fail2ban por fora.
- **Filtro de injeção** (`seguranca/middleware.py`): SQL injection, path traversal e XSS refletido
  barrados na query string, no caminho e no POST urlencoded, antes de sessão/auth. Auditoria
  confirmou que o projeto **não monta SQL com string** (os dois `cursor.execute` existentes são
  literais fixos) — o middleware é cinto de segurança contra regressão futura e, principalmente,
  dá **visibilidade**: sem ele uma varredura de `sqlmap` não deixaria rastro nenhum.
  - Multipart e JSON ficam de fora **de propósito**: ler o corpo no middleware o consome antes da
    view (100 MB de upload de firmware processados no middleware, e nenhuma view poderia trocar
    os upload handlers depois).
  - Contra falso positivo: assinaturas específicas (a palavra "select" sozinha não dispara),
    prefixos isentos (`/wiki/`, `/atendimento/`, `/clientes/scripts/`, `/clientes/terminal/`…),
    campos de texto livre isentos em qualquer rota, e modo observação
    (`SEGURANCA_INJECAO_BLOQUEAR=0`).
- **Painel Sistema → Segurança** (`/seguranca/`), cinco abas: Bloqueios (com contagem regressiva,
  **Liberar** e **Liberar todos**), Tentativas de login (filtros por usuário/IP/resultado/período
  e ranking de IPs), SSH/Fail2ban (jails, blacklist, liberar, banir manual, histórico do
  `/var/log/fail2ban.log`), Injeção/SQLi e Auditoria.
  - **Administrador** vê tudo; **Consultor** vê e destrava só as contas que já gerencia
    (`perms.usuarios_gerenciaveis_por`) — bloqueio por IP, fail2ban e eventos de injeção são do
    servidor inteiro, não de uma instância. Operador e portal do cliente não entram.
  - Todo desbloqueio/banimento grava `AcaoSeguranca` com autor e IP de origem: desbloquear é
    exatamente a ação que um invasor com sessão roubada ia querer usar.
- **Endurecimento**: `SECURE_PROXY_SSL_HEADER` (sem ele o Django achava que toda requisição era
  `http` atrás do nginx, e `request.is_secure()` mentia), `SECURE_CONTENT_TYPE_NOSNIFF`,
  `SECURE_REFERRER_POLICY`, `SESSION_COOKIE_HTTPONLY`, `SameSite=Lax`. Cookies `secure` ficam
  atrás de `SEGURANCA_COOKIES_HTTPS=1` porque o servidor ainda atende em `http://` no IP bruto.
- Task Celery `seguranca.limpar_registros` (diária, 03:40) poda tentativas/eventos além de 90
  dias — a tabela cresce com tráfego de robô, que é justamente o que não para.

### Corrigido

- **Login de conta sem Cliente vinculado dava erro 500** em vez da mensagem "sua conta não possui
  acesso ao sistema": `usuario.views.redirect_user_by_role` chamava `messages.error(None, …)`, e
  `add_message` levanta `TypeError` com `None`. Agora recebe o `request` e desloga a conta nesse
  caminho — sem o logout ela ficaria autenticada e o `GET` de `/auth/login/` mandaria de volta
  para a mesma função, em laço infinito de redirect.

**Regressão:** `seguranca/tests.py` (21 testes), incluindo o caso que impede a regressão mais
perigosa — a senha certa continuar sendo recusada durante o bloqueio —, o de falso positivo
(`O'Brien Telecom`, `select-fibra`, `update de contrato` passam) e o escopo por papel (Consultor
leva 403 ao tentar desbloquear conta de outra instância ou mexer no fail2ban). Suíte existente:
288 testes OK (`usuario clientes atendimento tarefas financeiro`).

**Arquivos:** `seguranca/` (app novo), `usuario/views.py`, `crm/settings.py`, `crm/urls.py`,
`crm/celery.py`, `templates/base.html`, `docs/SEGURANCA.md`, `docs/INDEX.md`.
**Servidor:** `/etc/fail2ban/jail.d/crm.local`, `/etc/fail2ban/filter.d/crm-login.conf`,
`/etc/sudoers.d/crm-fail2ban`, `/etc/logrotate.d/crm-seguranca`, `/etc/logrotate.d/fail2ban`.

---

## [Não publicado] — 2026-08-21 (BGP: validar anúncios funciona em sessão IPv6)

### Corrigido

- **"Validar anúncios" em sessão IPv6 voltava sempre `Anunciados (0) / Recebidos (0)`**, mesmo com
  a sessão estabelecida e anunciando de verdade (caso real: acesso 20, `BDR-DNO`, sessão
  `RS1.PTT-CE-V6` — o próprio equipamento reporta `Advertised total routes: 4` e o painel mostrava
  zero). Duas causas, ambas confirmadas ao vivo no equipamento:
  - Os comandos de consulta eram só da árvore **IPv4**. `comandos_validar_anuncios` /
    `comando_contar_recebidos` agora trocam de address-family quando o `peer_ip` é v6
    (`_sessao_e_v6`): Huawei usa `display bgp ipv6 routing-table peer X ...` e `display bgp ipv6
    peer X verbose`; Cisco/Datacom usam `show bgp ipv6 unicast neighbors X ...` (inclusive no
    fallback `routes`); Mikrotik lê os recebidos de `/ipv6 route` no lugar de `/ip route`. Juniper
    não muda — infere a family pelo endereço do peer.
  - `_extrair_prefixos` só reconhecia CIDR IPv4. Agora também extrai CIDR IPv6 (validando o
    candidato com `ipaddress.IPv6Network`) e o par `Network : X   PrefixLen : N` do Huawei, que
    **não** imprime o prefixo v6 em CIDR.
  - Validado ao vivo nos três fabricantes com sessão v6 nesta base: Huawei acesso 20 (4 prefixos),
    Cisco acesso 887 (`2804:57B0:EFF0::/44` anunciado, `::/0` recebido) e Mikrotik acesso 390
    (4 prefixos). Sessões IPv4 seguem com exatamente os mesmos comandos de antes.
  - `clientes/tests_bgp_validar_v6.py` (10 testes) cobre os comandos por fabricante/família e o
    parser de prefixos.

---

## [Não publicado] — 2026-08-21 (BGP: route-policy local vazia volta a ser editável)

### Corrigido

- **Prefixos com route-policy local ainda "crua" apareciam como não editáveis** no painel de
  automação BGP, com o aviso errado *"a route-policy X referenciada pelo network não foi
  encontrada"* — quando ela existe na caixa, só está **vazia** (`route-policy RT-BGP-LOCAL-57B0-34
  permit node 10`, sem `apply community` nenhum). `parse_huawei` guarda em `community_nodes`
  apenas os nós que mexem com community, então essas policies só chegavam ao mapa via `policies`
  e o seletor "Anunciar como" ficava desabilitado. Na borda do AS268080 (JMA) isso travava 7 dos
  12 prefixos originados, incluindo todos os `/34` de IPv6.
  - `bgp_community_auto._node_local_vazio` adota o node vazio — o caso mais seguro de editar que
    existe (não há community pra preservar nem `if-match` que possa deixar de casar). Só quando a
    policy tem **um único** node, `permit`, sem `if-match` e sem `apply as-path`.
  - `_comandos_reescrever_intencao` omite o `undo apply community` quando o node não tem nenhuma
    community configurada: o VRP recusa o undo de um atributo inexistente e a sessão abortaria
    antes do `apply`.
  - `aplicar_efeito_local` cria o node em `community_nodes` no primeiro anúncio, senão o painel
    seguiria mostrando "não anunciado" até o backup seguinte mesmo com o comando já aplicado.
  - Aviso novo e específico pra policy local que existe mas **não** é adotável (mais de um node,
    ou node com `if-match`): *"não tem um node único e vazio onde a automação possa carimbar
    community com segurança"*.

**Regressão:** `clientes.tests_bgp_community_auto.PolicyLocalVaziaTest` (5 testes). Suítes BGP: 70 OK.

**Arquivos:** `clientes/bgp_community_auto.py`, `clientes/tests_bgp_community_auto.py`,
`docs/bgp_automacao.md`.

---

## [Não publicado] — 2026-08-21 (Excluir tarefa pelo painel do dashboard)

### Adicionado

- **Botão "Excluir" nas tarefas do painel do dashboard** (`quadro_geral` e
  `quadro_instancia`), com confirmação. Antes o painel só tinha "Assumir" e "Editar": a
  única exclusão existente era a do kanban da página do cliente
  (`tarefa_kanban_excluir`), que lista tarefa **por cliente** — então uma tarefa de
  plataforma (`cliente = NULL`, criada pelo modal "Nova Tarefa" sem escolher cliente)
  não aparecia em kanban nenhum e ficava impossível de excluir por qualquer caminho.
  - `tarefas.views.tarefa_excluir` (`POST /tarefas/<id>/excluir/`): `backoffice_required`
    + `require_POST`, escopo por `Tarefa.objects.visiveis_para` — **404** (não 403) fora
    da instância, pra não revelar que a tarefa existe do outro lado. A checagem não passa
    por `pode_acessar_cliente`, que é justamente o que permite excluir a tarefa sem
    cliente.

**Regressão:** `tarefas.tests.ExcluirTarefaTest` (7 testes). Suíte completa: 287 OK.

**Arquivos:** `tarefas/views.py`, `tarefas/urls.py`, `tarefas/tests.py`,
`tarefas/templates/tarefas/_linha.html`, `tarefas/templates/tarefas/_painel.html`,
`docs/TAREFAS.md`.

---

## [Não publicado] — 2026-08-21 (Atendimento passa a ser exclusivo da instância principal)

### Alterado

- **O módulo de Atendimento é exclusivo da instância principal** — a operação própria do
  Administrador. Consultor e Operador de revenda não entram mais: nem tela, nem API, nem
  WebSocket. Antes o módulo escopava os dados por instância; agora a porta é fechada antes disso.
  - `Instancia.principal` (novo campo, migrações `usuario.0010` e `0011`) marca essa operação. A
    migração de dados marca a instância "Principal". Sem nenhuma marcada, o módulo fica só com o
    Administrador — nunca cai aberto por falta de configuração.
  - Regra em `usuario.perms.pode_acessar_atendimento`, usada por
    `atendimento.views.staff_required`, pelos três consumers de `atendimento/consumers.py` e pelo
    menu (`pode_atendimento_bo`).
  - Não dá pra resolver tirando o `is_staff` de Consultor/Operador: eles precisam dele para os
    Scripts de Automação e para o WebSocket de firmware.

### Corrigido

- **WebSockets do atendimento sem autorização**: `ConversationConsumer`, `InboxConsumer` e
  `VirtualRoomConsumer` checavam só `is_authenticated`. Qualquer conta logada — inclusive login de
  portal do cliente final — assinava `atendimento_inbox` e recebia em tempo real toda mensagem que
  passasse pelo módulo, mesmo sem conseguir abrir a tela.
- **`api_tags_list` não tinha decorator nenhum** — leitura e criação de tag abertas.
- **As sete APIs de kanban** tinham só `@login_required`: qualquer conta logada lia e escrevia nos
  quadros.
- `sala_virtual` estava com `@login_required`; é tela do módulo, passou pro mesmo gate.

**Regressão:** `atendimento.tests.AtendimentoExclusivoDaPrincipalTest` (8 testes) e
`EscopoDeDadosNoAtendimentoTest` (8 testes, reescrita da anterior).

**Arquivos:** `usuario/models.py`, `usuario/perms.py`, `usuario/context_processors.py`,
`usuario/migrations/0010_instancia_principal.py`,
`usuario/migrations/0011_marcar_instancia_principal.py`, `atendimento/views.py`,
`atendimento/consumers.py`, `templates/base.html`, `atendimento/tests.py`,
`docs/ATENDIMENTO.md`.

---

## [Não publicado] — 2026-08-21 (Segurança: Consultor via os clientes das outras instâncias)

### Corrigido

- **Falha de isolamento entre instâncias.** O Consultor `mmarinho` (2 clientes) enxergava os 47
  clientes da instância Principal. Causa: `is_staff` passou a ser `True` também para
  Consultor/Operador (necessário para o módulo de atendimento), mas `admin_required` continuou
  usando `is_staff` como se fosse "é o Administrador" — abrindo todas as telas globais, que
  listam `Cliente.objects.all()` sem escopo. Crawl autenticado nas 795 rotas encontrou **21
  rotas** devolvendo cliente de outra instância; hoje são **0**, para Consultor e Operador, sem
  nenhuma mudança de acesso para o Administrador.
  - `admin_required` (em `clientes/decorators.py` e o alias de `atendimento/views.py`) passou a
    checar o papel via `usuario.perms.is_admin`. `cliente_login_required` e
    `cliente_or_admin_required` usam `is_backoffice` em vez de `is_staff`.
  - Menus de plataforma nos templates saíram de `request.user.is_staff` para `is_admin_bo`.
  - **`atendimento/scope.py` (novo)**: `clientes_visiveis`, `conversations_visiveis`,
    `groups_visiveis`, `pode_ver_conversation`, `pode_ver_group` — aplicados em todas as
    listagens do atendimento, mais **10 guardas em conversas e 4 em grupos** que fecharam os
    IDOR por id na URL (enviar mensagem, mesclar, agendar, taguear, e `api_conversation_hosts`,
    que entregava os hosts do cliente de qualquer instância).
  - Telas que são operação legítima do Consultor viraram `backoffice_required` **com queryset
    escopado**: relatório de backups, chamados por status, config de backup por acesso (agora
    valida `pode_acessar_cliente`), catálogos de modelo/função e as correções de GeoIP
    (dono = `solicitante`).
  - Seletores de usuário (`conversation_detail`, `tarefas`, `kanban`) saíram de
    `User.objects.filter(is_active=True)` para `perms.colegas_de_instancia` — o kanban listava
    até os logins de portal dos clientes alheios.
  - **Financeiro**: `api_painel_blocos_ip`, `listar_contratos_aluguel` e `assinatura_locador`
    tinham só `@login_required` — qualquer autenticado listava os aluguéis de IP de todos os
    clientes. Passaram a `@acesso_financeiro_restrito`.

**Regressão:** `atendimento.tests.IsolamentoInstanciaTest` (8 testes; 6 falham se o escopo for
desligado). Suíte completa: 272 testes OK.

**Arquivos:** `atendimento/scope.py` (novo), `atendimento/views.py`, `clientes/decorators.py`,
`home/views.py`, `financeiro/views.py`, `modelo_equipamento/views.py`,
`funcao_equipamento/views.py`, `templates/base.html`,
`atendimento/templates/atendimento/{base,dashboard}.html`, `home/templates/geo_consulta.html`,
`atendimento/tests.py`, `docs/PERMISSOES_CONSULTOR.md`.

Detalhes em `docs/PERMISSOES_CONSULTOR.md`.

---

## [Não publicado] — 2026-08-20 (Agent NOC: Zabbix via API — histórico e gráficos)

### Adicionado

- **O Agent NOC agora consulta o Zabbix do cliente e responde com gráfico**: perguntas de
  histórico ("me traga o histórico do tráfego do link da Wirelink", "sinal óptico antes e depois
  do rompimento") deixaram de depender de SSH — quem guarda o passado é o Zabbix.
  - `zabbix_buscar_item(host, item)` — acha hosts e itens monitorados; o termo do item casa em
    **nome e key** do item, então buscar pela descrição da interface ("painera", "wirelink") basta.
    Sem achar, lista o que existe naquele host em vez de responder "não encontrei".
  - `zabbix_historico(itemids, periodo|inicio+fim, marcador, titulo)` — até **4 itens no mesmo
    gráfico**, com mín/méd/máx/último e amostras da janela, e o **PNG enviado ao usuário**
    (mídia no WhatsApp, `<img>` no chat do terminal web).
  - `marcador` desenha linha vermelha tracejada na hora do evento — é o "antes e depois do
    rompimento" com as duas pontas do enlace no mesmo gráfico.
- **Sem cadastro novo**: o Zabbix sai do `ZabbixConfig` do cliente ou, na falta dele, de um
  **acesso HTTP/HTTPS com "zabbix" no tipo** (usuário/senha do próprio acesso). A URL tolera os
  formatos reais de cadastro (`ip:porta/zabbix`, `ip/zabbix/`, `ip` + porta) e o acesso passa pelo
  **mesmo túnel SSH do ProxyServer** que a aba Monitoramento usa quando o Zabbix está em IP privado.
  A combinação que respondeu fica em cache por 30 min.
- **`monitoramento/chart.py`** — gráfico de série temporal em PNG com Pillow (sem matplotlib):
  eixo Y formatado pela unidade do item (`4.05 Gbps`, `-23.87 dBm`), horas no fuso do Django e
  legenda com mín/méd/máx por série.
- **`historico_janela()`** em `monitoramento/services.py` — janela absoluta com fallback automático
  entre `history.get` e `trend.get` (médias horárias), então evento de dias atrás ainda tem gráfico
  mesmo com o histórico bruto já expirado. Contadores de octetos viram taxa em bps.

**Validado ao vivo** (Startnet Provedor, Zabbix em IP privado via túnel SSH): "@noc me traga o
histórico do tráfego das últimas 3 horas do link paineiras no switch brasnorte" → o agent buscou os
itens da `100GE0/0/4(LINK-PAINEIRAS)`, trouxe os números das duas direções e enviou o gráfico.

**Arquivos:** `monitoramento/agent_zabbix.py` (novo), `monitoramento/chart.py` (novo),
`monitoramento/services.py`, `home/agent_engine.py`, `home/views.py`,
`clientes/templates/terminal.html`, `docs/agent_noc.md`, `docs/monitoramento.md`, `AGENT_NOC.md`.

---

## [Não publicado] — 2026-08-20 (Acessos: RDP abria terminal SSH)

### Corrigido

- **Acesso RDP abria o terminal SSH**: clicar em "Acessar" num acesso com protocolo `RDP` levava
  para `/clientes/terminal/?cliente=<id>` e o CRM tentava conectar por SSH, em vez de abrir a área
  de trabalho remota em `/clientes/rdp/<id>/`.
  - `static/js/terminal_tab_manager.js` — a implementação de `acessarEquipamento()` que a listagem
    de clientes realmente carrega tratava `HTTP/HTTPS` e `WINBOX`, mas não `RDP`; todo protocolo
    não previsto caía no ramo final "SSH, Telnet, etc". Agora há ramo explícito para `RDP`.
  - O caso `RDP` que existia em `static/js/acessar_equipamento.js` nunca rodava — nenhum template
    inclui esse arquivo.
  - Backend (`clientes/rdp_vnc.py` + `VncConsumer` em modo `rdp`, com túnel via ProxyServer para
    IP privado) já estava pronto; só faltava o front chegar nele.

- **RDP abria só tela preta**: o `RdpVNCManager` forçava `/sec:tls` no `xfreerdp`, e Windows Server
  com NLA obrigatório recusa TLS puro (`HYBRID_REQUIRED_BY_SERVER`). O cliente RDP morria em ~100 ms
  enquanto Xvfb e x11vnc seguiam de pé — o noVNC transmitia um display vazio.
  - Sem `/sec:...`, o FreeRDP negocia sozinho (NLA → TLS → RDP legado), atendendo servidor novo e
    antigo.
  - O stderr do `xfreerdp` deixou de ir pra `DEVNULL`: é lido num thread e vai pro log do daphne.
  - Se o cliente RDP morrer nos 2 s iniciais, o erro é traduzido ("Usuário ou senha inválidos",
    "O servidor exige NLA…", "Não foi possível abrir a conexão TCP…") e aparece na tela do usuário,
    em vez de tela preta silenciosa.
  - Linhas que o FreeRDP marca como `[ERROR]` mas ocorrem em sessão saudável (Kerberos sem realm)
    ou no encerramento normal (`fsig_term_handler`, `ERRCONNECT_CONNECT_CANCELLED`) vão pro log em
    DEBUG — no log do daphne, `ERROR` de `xfreerdp` é falha de verdade.

---

## [Não publicado] — 2026-08-20 (Atendimento: marcar alguém do grupo com "@" no chat)

### Adicionado

- **Menção com "@" no compositor do chat**: digitar `@` abre a lista de participantes do grupo do
  WhatsApp (clique ou setas + Enter/Tab para escolher). O nome entra no texto como `@João Silva` e a
  pessoa recebe a notificação de menção no WhatsApp.
  - `EvolutionAPIClient.get_group_participants_info()` — participantes **com nome**, lendo
    `phoneNumber`/`id`/`jid` e `name`/`pushName`/`notify` (variam entre versões da Evolution); sem
    nome, o número vira o rótulo.
  - `GET /atendimento/api/conversation/<id>/participants/` — alimenta o autocomplete, com cache de
    5 min por grupo (`?refresh=1` força releitura). Sem cache, cada `@` digitado viraria uma chamada
    HTTP externa no meio da conversa.
  - `services.aplicar_mencoes()` + `ConversationService.send_message(..., mentions=[{nome, phone}])`:
    **o CRM guarda `@João Silva`, o WhatsApp recebe `@<número>`** — é o número no corpo, batendo com
    o `mentioned` do envio, que faz o WhatsApp destacar a menção e notificar; guardar isso no
    histórico encheria o chat do CRM de números.
  - Nome mais longo primeiro na substituição: com "João" e "João Silva" no mesmo grupo, trocar o
    curto antes deixaria `@5511... Silva` na frase.
  - Nota interna não menciona ninguém (a lista nem abre — nada sai pro grupo); `@` no meio de
    palavra não abre a lista (`fulano@empresa.com` não é pedido de menção); e só vai como menção o
    nome que continua escrito na mensagem na hora do envio.

### Testes

- `MencaoNoChatTest` — substituição nome→número e a ordem por tamanho, texto intacto sem menção,
  envio guardando o nome no CRM e mandando o número em `mentions`, nota interna sem `send_text`, API
  repassando as menções, endpoint de participantes servindo do cache na segunda chamada. Suíte do
  módulo: 122 testes, OK.

### Documentação

- `docs/ATENDIMENTO.md` — seção "Marcar alguém do grupo com @ no chat".

---

## [Não publicado] — 2026-08-20 (Correção: modal do chamado não abria; cabeçalho da tabela sobrepondo)

### Corrigido

- **Clicar no chamado não abria nada.** O modal de detalhe foi criado com `z-index:2000` inline, mas
  `.modal-overlay` já é `z-index:9999` no `static/css/style.css` — o modal abria *atrás* do modal da
  lista, escondido pelo overlay preto. Passou a `10050`. Ele também é movido para o `<body>` ao
  abrir: nascendo dentro da aba Tarefas, qualquer ancestral com `transform`/`filter` viraria o
  containing block do `position:fixed` e o prenderia dentro do outro modal.
- **Cabeçalho da tabela por cima dos chamados ao rolar.** O `<th>` é `position:sticky` mas tinha
  fundo translúcido (`rgba(255,255,255,.02)`), então as linhas apareciam por baixo dos títulos.
  Agora usa `var(--card-bg)` sólido, `z-index:2` e uma linha de separação.

---

## [Não publicado] — 2026-08-20 (Clientes: filtros no "Listar Chamados")

### Adicionado

- **Barra de filtros no modal de chamados** da aba Tarefas, tudo aplicado no servidor (vale pro
  histórico inteiro do cliente, não só pelos 300 chamados já carregados):
  - **Busca** por protocolo — aceitando o `#123`/`T-123` como aparece na tela, não só o número —,
    grupo, responsável, categoria, assunto e **texto da resolução**; com debounce de 350ms.
  - **Status** ("Em aberto" = new/open/pending, "Encerrados" = resolved/closed, ou um status
    específico), **Responsável** (incluindo "Sem responsável") e **Categoria** (incluindo "Sem
    categoria"). Os selects são montados só com o que aquele cliente tem, e uma única vez —
    recriá-los a cada filtro apagaria a seleção em curso.
  - **Período** com `date_from`/`date_to` e um seletor de **qual data filtrar**: abertura, última
    mensagem ou encerramento. "Chamados de julho" quer dizer coisas diferentes dependendo de quem
    pergunta — quem abriu no mês não é quem fechou no mês.
  - **Atalhos de período**: Hoje, 7 dias, 30 dias, Este mês, Este ano. A data é montada em horário
    local (não `toISOString()`, que à noite no UTC-3 jogaria o "hoje" pro dia seguinte).
- **Resumo do conjunto filtrado** acima da tabela: Chamados, Em aberto, Encerrados e **tempo médio de
  resolução** (`closed_at - created_at`, formatado `2d 4h` / `3h 12min` por `_duracao_humana`). Os
  três primeiros são clicáveis e aplicam o status correspondente.
- Coluna **Encerrado em** na tabela e aviso quando o resultado passa de 300 chamados ("mostrando os
  300 mais recentes — refine o período").

### Testes

- `ChamadosDoClienteFiltrosTest` — período por abertura vs. encerramento (mesma janela, conjuntos
  diferentes), status agrupado, responsável, busca por `#protocolo` e por texto da resolução, resumo
  acompanhando o filtro e opções trazendo só os responsáveis daquele cliente. Suíte do módulo: 115
  testes, OK.

### Documentação

- `docs/ATENDIMENTO.md` — tabela de filtros na seção "Listar Chamados".

---

## [Não publicado] — 2026-08-20 (Clientes: chamado abre dentro do CRM, sem ir pro Atendimento)

### Alterado

- **Clicar no chamado abre a conversa num modal do próprio CRM**, na página do cliente — antes
  abria `/atendimento/conversation/<id>/` em outra aba. Chat somente leitura com a mesma leitura do
  módulo (cliente à esquerda, equipe à direita, separador por dia, imagem/áudio/vídeo/anexo), com
  status, responsável, datas e resolução no cabeçalho.
- **A lista de chamados deixou de ser staff-only** (`@staff_required` → `@login_required` +
  `pode_acessar_cliente`, no helper `_cliente_do_request`): o próprio cliente, logado no portal,
  acompanha e valida os chamados dele por essa tela. Quem não tem vínculo com o cliente leva 403, e
  o botão voltou a ser renderizado para todo mundo que enxerga a aba Tarefas.

### Adicionado

- **API `GET /atendimento/api/cliente/<cliente_id>/conversations/<conversation_id>/`**
  (`api_cliente_conversation_detail`): cabeçalho do chamado + mensagens, somente leitura.
  **Nota interna não sai para quem não é staff** (filtra `is_internal`/`sender_type='internal'`) —
  é conversa da equipe sobre o chamado, não algo que o cliente deva ler. O chamado precisa pertencer
  ao cliente da URL (404 caso contrário), senão um id de conversa viraria porta de entrada pro
  histórico de outro cliente. Teto de 1000 mensagens por chamado.

### Testes

- `ChamadoDetalheDoClienteAPITest` (staff vê nota interna, cliente do portal não vê, chamado de
  outro cliente dá 404) e dois casos novos em `ChamadosDoClienteAPITest` (usuário do portal vendo os
  próprios chamados, 403 para quem não tem vínculo). Suíte do módulo: 107 testes, OK.

---

## [Não publicado] — 2026-08-20 (Clientes: botão "Listar Chamados" na aba Tarefas)

### Adicionado

- **Botão "Listar Chamados"** na aba Tarefas da página do cliente (`clientes/templates/listar.html`),
  ao lado de "Nova Tarefa": abre um modal com o histórico de chamados daquele cliente no módulo de
  Atendimento, no mesmo formato da tela `/atendimento/historico/` (protocolo, grupo, status,
  categoria, agente, criado em, última mensagem). Clicar numa linha abre o chamado em
  `/atendimento/conversation/<id>/`, em nova aba. Busca no cliente por protocolo, grupo, agente,
  categoria, status e resolução.
- **API `GET /atendimento/api/cliente/<cliente_id>/conversations/`**
  (`atendimento.views.api_cliente_conversations`): busca os chamados por `Conversation.cliente`
  **ou** `group.cliente` — chamados antigos, abertos antes de o grupo do WhatsApp ser vinculado ao
  cliente, ficaram sem `Conversation.cliente` e o histórico apareceria pela metade. Exclui o status
  `pre` (buffer de pré-abertura), marca chamado em tarefa como `T-N` e devolve a resolução junto.
  Protegida por `@staff_required` + `pode_acessar_cliente` (403 para staff de outra instância); o
  botão só é renderizado para `request.user.is_staff`, já que o destino do clique é staff-only.

### Testes

- `ChamadosDoClienteAPITest` — lista com resolução e URL do chamado, vínculo só pelo grupo, `pre`
  fora da lista, acesso negado a quem não é staff. Suíte do módulo: 103 testes, OK.

### Documentação

- `docs/ATENDIMENTO.md` — seção "Listar Chamados na aba Tarefas do cliente (20/08/2026)".

---

## [Não publicado] — 2026-08-20 (Atendimento: agente IA encerra o chamado com a resolução)

### Adicionado

- **Fechamento de chamado pelo agente IA** — o "Tomichinho" já abria tarefa a partir da mensagem;
  agora também **encerra o chamado escrevendo a resolução**, tanto por mensagem no grupo do WhatsApp
  quanto por comentário interno no CRM:
  - Gatilho `_pede_fechamento_de_chamado` (`atendimento/services.py`): exige alvo
    (`chamado`/`atendimento`/`ticket`/`protocolo`) **e** verbo de fechamento
    (`fechar`/`encerrar`/`finalizar`/`concluir` e flexões), tolerante a acento errado. É mais
    exigente que o gatilho de tarefa de propósito — fechar chamado errado custa caro: "pode fechar a
    porta do rack" (sem alvo), "fechar a tarefa" (outro alvo), "o chamado ainda não está resolvido"
    (adjetivo, não verbo) e "não pode fechar o chamado ainda" (`_FECHAR_NEGADO`) não disparam.
  - Task `fechar_chamado_ia` (`atendimento/tasks.py`): lê as últimas 30 mensagens do chamado e pede à
    IA um JSON `{"resolucao": "..."}` orientado a usar **principalmente as respostas do atendente e
    as notas internas** (o que foi verificado e feito), com as mensagens do cliente servindo só para
    descrever o problema — e sem inventar o que não está no histórico.
  - Confirmação `✅ Chamado #N encerrado. 📝 Resolução: ...` sai no mesmo canal do pedido: no grupo,
    se veio do WhatsApp; só como nota interna, se veio de comentário interno (nada que começou
    privado vaza pro cliente).
  - Sem IA configurada ou com falha na chamada, o chamado fecha do mesmo jeito (o pedido foi
    explícito) usando a última resposta do atendente como resolução. Chamado já `resolved`/`closed`
    é ignorado — repetir o pedido não sobrescreve a resolução anterior.

### Alterado

- **`services.finalizar_conversa()`** — o encerramento (status, `closed_at`, resolução, atividade
  `status_changed`, aviso da caixa de entrada por WebSocket, mensagem de encerramento configurada e
  marco "✅ Chamado concluído! 📋 Protocolo #N" no histórico interno) saiu de dentro de
  `views.api_update_conversation` e virou serviço. A view passou a chamá-lo, então tela e agente IA
  fecham chamado exatamente do mesmo jeito. No caminho da IA a mensagem de encerramento configurada
  não é disparada — a confirmação da própria IA já avisa o grupo, e duas mensagens seguidas só
  poluiriam a conversa.

- **Gatilhos do agente IA na caixa normal do chat** — `ConversationService.send_message` só olhava
  os gatilhos quando a mensagem era **nota interna**: "Tomichinho fechar atendimento" (ou "criar
  tarefa") digitado na caixa de resposta do chat não fazia nada, funcionava só se a mesma frase
  viesse do WhatsApp. O novo `_disparar_acoes_ia()` centraliza as AÇÕES (abrir tarefa / fechar
  chamado) e roda nos três caminhos: webhook, caixa normal do chat e comentário interno. A resposta
  conversacional a "tomichinho" continua só no grupo do WhatsApp — no que o atendente manda pela
  plataforma ela viraria mais uma mensagem pro cliente.
- Chamado já `resolved`/`closed` não chega a enfileirar `fechar_chamado_ia` (a task já descartava,
  agora nem dispara): a "Mensagem de encerramento" das configurações ("Finalizamos seu
  atendimento...") sai por `send_message` logo após o fechamento e casava com o gatilho.

### Testes

- `GatilhoFechamentoIATest` (gatilhos e não-gatilhos, negação, nota interna, caixa normal do chat,
  mensagem de encerramento não realimentando o gatilho) e
  `FecharChamadoIATaskTest` (resolução da IA gravada no chamado, prompt recebendo a resposta do
  atendente, pedido interno sem `send_text`, fallback sem IA, chamado já encerrado, marco com
  protocolo). Suíte do módulo: 99 testes, OK.

### Documentação

- `docs/ATENDIMENTO.md` — seção "Agente IA fecha o chamado com a resolução (20/08/2026)".

---

## [Não publicado] — 2026-08-19 (CRM: remove widgets globais de conversas)

### Removido

- **Widgets globais de conversas** (`templates/base.html`), a pedido do usuário — conversas passam
  a ser tratadas exclusivamente dentro do módulo de Atendimento
  (`atendimento/templates/atendimento/base.html`, que é standalone e não foi tocado):
  - Ícones flutuantes por conversa (`#gchatBubbles`) e o modal de chat rápido (`#gchatModal`) que
    apareciam sobre qualquer página do CRM para usuários staff, permitindo responder um atendimento
    sem entrar no módulo.
  - Toast/pop-up de notificação de novo chamado ou mensagem (`#globalTicketToasts`, `showToast`,
    conexão websocket em `/ws/atendimento/inbox/`) que aparecia no canto da tela em qualquer página.
  - Removido em duas passadas na mesma sessão: a primeira review deixou o toast de propósito (achava
    que "ícone de conversas" era só as bolhas+modal), mas o usuário reportou que "os widgets ainda
    estão aparecendo" — o toast também conta como widget de conversa e foi removido.

  O badge de não lidos no botão "Atendimento" da barra lateral (`#globalAtendBtn`) foi mantido, pois
  é o próprio link de entrada no módulo, não um widget de conversa — só perdeu a fonte que o
  alimentava (o toast), então hoje não mostra mais contagem (nenhuma outra rotina escreve nele).

---

## [Não publicado] — 2026-08-19 (Tarefas: aba Kanban na página do cliente, corrige bug de layout)

### Corrigido

- **Aba "Tarefas" aparecia sempre visível, empilhada abaixo da aba "Acessos"**
  ([`clientes/templates/listar.html`](clientes/templates/listar.html)): a `div#tab-tarefas` nascia
  com `style="display: {% if ... %}block{% else %}none{% endif %}"` — o mesmo padrão usado pela aba
  padrão "Acessos" — em vez de `display: none` como as demais abas não-padrão. Resultado: as duas
  ficavam com `display:block` ao mesmo tempo até o usuário clicar em qualquer aba (o JS
  `trocarAba()` já escondia/mostrava corretamente, só a div nascia errada). Corrigido para nascer
  oculta, igual às outras abas.
- **Causa por trás do bug ter sobrevivido a deploy, refresh forçado e aba anônima**: em produção
  `DEBUG=False` e o `TEMPLATES` deste projeto não define `loaders` explicitamente — o Django então
  ativa sozinho o `django.template.loaders.cached.Loader`, que guarda cada template compilado em
  memória por processo. Os workers do `gunicorn` já estavam de pé havia horas (de antes da correção
  no arquivo), então continuavam servindo a versão antiga mesmo com o `.html` já corrigido em disco —
  confirmado batendo direto no socket do gunicorn com uma sessão real antes/depois do
  `systemctl restart gunicorn`. **Mudança em template só entra em produção depois de reiniciar o
  `gunicorn`** (Daphne não serve estas páginas — só `/ws/` e o proxy web de acessos).

### Adicionado

- **Aba "Tarefas" (Kanban) na página do cliente** (`clientes/templates/listar.html`, API em
  [`tarefas/views.py`](tarefas/views.py) — `tarefas_kanban_json`, `tarefa_kanban_criar`,
  `tarefa_kanban_mover`, `tarefa_kanban_editar`, `tarefa_kanban_excluir`,
  [`tarefas/urls.py`](tarefas/urls.py)): colunas Atrasada/Pendente/Em Andamento/Concluída/Cancelada
  com drag-and-drop (SortableJS) escopadas ao cliente da página — tarefa com prazo vencido cai
  sozinha em "Atrasada". Aba controlada pelo módulo `tarefas` em `InstanciaFerramenta`/
  `UsuarioModulo` (migrações `usuario/0007`, `usuario/0009` — adicionam a choice `tarefas`).
- **Tarefa passa a aceitar múltiplos responsáveis** ([`tarefas/models.py`](tarefas/models.py)):
  `Tarefa.assigned_to` (FK) virou `Tarefa.responsaveis` (M2M). Migração de dados
  (`tarefas/migrations/0002_...`, editada à mão) copia cada `assigned_to` existente para
  `responsaveis` antes de remover o campo antigo, com reversão best-effort (guarda só o primeiro
  responsável por ordem de id, já que o FK antigo não suportava múltiplos). Todo lugar que lia
  `assigned_to` foi ajustado: `home/views.py` (`_contexto_tarefas`, quadro geral),
  `tarefas/templates/tarefas/_linha.html` e `_painel.html`, `tarefas/admin.py`.
- **Quem pode ser escolhido como responsável** ([`tarefas/services.py`](tarefas/services.py) —
  `usuarios_atribuiveis`, agora recebe `cliente` em vez de `instancia`): Administradores reais do
  sistema (excluindo contas sem e-mail — sobra de instância de teste), atendentes
  (Consultor/Operador) da instância do cliente, e usuários de portal vinculados a esse cliente
  (principal + adicionais), para o próprio cliente poder participar do vínculo. Nova
  `usuario.perms.colegas_de_instancia` dá a mesma base (back-office da instância) para outros
  seletores futuros de "atendente" (ex. transferir chamado).

---

## [Não publicado] — 2026-08-17/19 (Diversos: 2FA dispositivo confiável, Wiki editável pelo Consultor, sessão de 7 dias, backup em massa, VLAN de switch, Zabbix com IP público bloqueado)

### Adicionado

- **2FA: "confiar neste navegador por 30 dias"** ([`usuario/totp.py`](usuario/totp.py) —
  `criar_dispositivo_confiavel`/`verificar_dispositivo_confiavel`, model `DispositivoConfiavel` em
  [`usuario/models.py`](usuario/models.py), migração `usuario/0008_dispositivoconfiavel`,
  checkbox em [`templates/verificar_2fa.html`](templates/verificar_2fa.html)): marcando a opção na
  verificação do código, um token aleatório é gerado e só o hash (mesmo padrão dos backup codes) vai
  pro banco — o valor original existe só o suficiente pra virar cookie, nunca é persistido.
  Pula o pedido de código nas próximas vezes nesse navegador até expirar ou o dispositivo ser
  revogado.
- **Wiki: Consultor pode criar/editar artigo** (`usuario/perms.py` — `pode_editar_wiki`,
  `clientes/decorators.py` — `wiki_edicao_required`): antes só quem tinha `is_admin_bo` via os
  botões de criar/editar nas 3 telas da Wiki (`buscar.html`, `dashboard.html`,
  `visualizar_artigo.html`). Agora Consultor também vê os botões se a ferramenta `wiki` estiver
  liberada pra instância dele — Operador e portal do cliente final continuam só leitura. Deletar
  artigo segue exclusivo do Administrador (a Wiki é uma base global, sem `instancia`/`cliente` no
  model — o artigo que um Consultor edita é o mesmo que todas as instâncias leem).
- **Backup em massa de hosts** (`clientes/views.py` — `listar_acessos_backup_habilitado`,
  `listar_acessos_sem_backup`, `configurar_backup_massa`, rotas em
  [`clientes/urls.py`](clientes/urls.py)): tela pra ver de uma vez quais acessos já têm backup
  automático habilitado e quais não têm, e ligar/desligar em lote em vez de host por host.
- **Backup de VLANs de switch por cliente** (`clientes/views.py` — `l2vpn_switches_cliente`,
  `vlans_switches_cliente`, `vlans_backup_acesso`, extensão de
  [`clientes/l2vpn_parser.py`](clientes/l2vpn_parser.py)): lista os switches do cliente e guarda um
  snapshot das VLANs configuradas em cada um, no mesmo espírito do inventário de portas PON já
  existente pra OLT.

### Corrigido

- **Zabbix com IP público, mas só acessível de dentro da rede do cliente**
  (`monitoramento/views.py` — `_responde_como_zabbix`, `_get_config_com_tunel`): antes, IP público
  do Zabbix = sempre conexão direta, sem tentar o túnel SSH do proxy. Caso real: DS TECH
  (186.235.160.21) tem IP público mas o acesso externo à API é bloqueado — de fora cai num redirect
  do Apache pro site institucional, e o gráfico de Monitoramento simplesmente não teve dado nenhum.
  Agora, se a conexão direta não responder como Zabbix de verdade (`apiinfo.version` sem `result` no
  JSON) e o cliente tiver um proxy SSH cadastrado, cai pro túnel automaticamente.
- **Sessão expirava em 1h no meio de navegação longa** ([`crm/settings.py`](crm/settings.py) —
  `SESSION_COOKIE_AGE`): 1 hora era curto demais pra sessões mais longas dentro do proxy web de
  acessos, por exemplo. Ampliado pra 7 dias de inatividade (o timer renova a cada request,
  `SESSION_SAVE_EVERY_REQUEST=True`).
- **Badge "Assumidos" ficava com contagem fantasma** (`atendimento/templates/atendimento/base.html`
  — `window.__syncOpenBadges`): ao resolver ou transferir o último chamado assumido, o item saía da
  lista mas nada recalculava o `#badge-mine` — sobrava um "1" sobre uma aba vazia até dar F5. Passou
  a contar os itens que restaram na própria lista, igual às outras abas. O SPA do Inbox
  (`_chat_content.html`) tinha o mesmo problema pra `.inbox-tab-list` — corrigido junto.
- **Login perdia o destino após erro** ([`templates/login.html`](templates/login.html)):
  formulário não reenviava o parâmetro `next`, então um erro de senha ou token expirado no
  login jogava o usuário pro dashboard em vez de voltar pra página que ele tentou acessar
  originalmente. Adicionado `<input type="hidden" name="next">`.

---

## [Não publicado] — 2026-08-19 (Wiki: vendors de GPON/OLT nas escolhas de fabricante)

### Adicionado

- **ZTE, Fiberhome, Parks, VSOL, Intelbras e Raisecom** adicionados a `ArtigoWiki.FABRICANTES`
  ([`wiki/models.py`](wiki/models.py), migração `wiki/migrations/0003_alter_artigowiki_fabricante.py`) —
  vendors de OLT/GPON pedidos pelo usuário. Escopo intencionalmente restrito à Wiki: o projeto tem mais 3
  listas de fabricante (`BackupTemplate`, `ScriptCRM`, `AgentKnowledge`), mas nenhuma é "a" lista de GPON —
  o conceito de OLT/GPON no sistema hoje usa texto livre (`Modelo_equipamento.fabricante`) com
  reconhecimento heurístico em `clientes/tasks.py`, sem choices fixas; mexer em `BackupTemplate` exigiria
  também ajustar essa lógica de seleção de template pra não regredir cadastros já existentes — fora do
  pedido desta vez. Os formulários de cadastro/edição/busca de artigo já iteram sobre `FABRICANTES`
  genericamente, então os novos vendors aparecem sem mudança de template. Cobertura de teste:
  `wiki/tests.py` (`FabricantesGponTest`).

---

## [Não publicado] — 2026-08-19 (Wiki: filtro por fabricante dentro da categoria)

### Adicionado

- **Filtro por fabricante dentro da tela de categoria** ([`wiki/views.py`](wiki/views.py) — `listar_por_categoria`,
  [`wiki/templates/wiki/listar_artigos.html`](wiki/templates/wiki/listar_artigos.html)): o campo
  `ArtigoWiki.fabricante` já existia, mas só dava pra filtrar por ele na tela de busca geral ou numa URL à
  parte (`wiki/fabricante/<x>/`), nunca combinado com uma categoria específica. Agora, ao entrar numa
  categoria (ex. "BGP"), aparece uma barra de pills com os fabricantes que **realmente têm artigo naquela
  categoria** (ex. MikroTik (2), Huawei (1)) — clicar filtra a lista via `?fabricante=X` no servidor, sem
  misturar contagem com outras categorias. Sem alteração de modelo/migration — o dado já existia, faltava
  só a UI e o filtro combinado categoria+fabricante. Cobertura de teste: `wiki/tests.py`
  (`ListarPorCategoriaFabricanteTest`).

---

## [Não publicado] — 2026-08-19 (Atendimento: erro de acentuação no gatilho de tarefa)

### Corrigido

- **"tarefá" (acento errado) não disparava a criação de tarefa** ([`atendimento/services.py`](atendimento/services.py) —
  `_normalizar_texto`, `_pede_abertura_de_tarefa`, `_disparar_agente_ia`): caso real, "Tomichinho, criar
  tarefá de configuração do radius do erp hubsoft." (nota interna) não criou tarefa nenhuma — a comparação
  era caractere a caractere e "tarefá" ≠ "tarefa". Agora o texto é normalizado (acentos removidos via
  `unicodedata`) antes de qualquer checagem de gatilho, tanto pra "tomichinho" quanto pro pedido de tarefa
  — cobre erro de digitação com acento em qualquer uma das palavras-chave. Cobertura de teste:
  `atendimento/tests.py` (`test_erro_de_acentuacao_em_tarefa_ainda_dispara`,
  `test_nota_interna_com_acento_errado_em_tarefa_ainda_dispara`).

---

## [Não publicado] — 2026-08-19 (Usuários: Consultor/Operador nasciam sem is_staff e sumiam do atendimento)

### Corrigido

- **CRÍTICO — todo Consultor e Operador criado ou editado ficava trancado fora do atendimento**
  ([`usuario/views.py`](usuario/views.py) — `cadastrar_usuario`, `editar_usuario`, novo helper
  `_is_staff_para_role`): `is_staff` só era setado como `True` quando o role era Administrador
  (`is_staff=(role == PerfilUsuario.ROLE_ADMIN)`) — Consultor e Operador sempre recebiam `is_staff=False`,
  mesmo sendo back-office de verdade (`perms.is_backoffice`). Como TODO o módulo de atendimento é protegido
  por `staff_required` (checa `request.user.is_staff` cru), isso significava: nenhum Consultor/Operador
  conseguia sequer abrir a tela de atendimento, e nenhum aparecia na lista de "atendentes" pra transferir
  chamado (`api_agents_list` também filtra por `is_staff=True`). Achado ao investigar por que um Operador
  específico (Guilherme) não aparecia como atendente — na checagem, **100% das contas Consultor/Operador
  do banco** (4 de 4) estavam com `is_staff=False`, não era um caso isolado.
  `is_staff` agora é `True` para Admin, Consultor e Operador (só "cliente"/portal fica de fora), tanto na
  criação quanto na edição. As 4 contas já existentes foram corrigidas diretamente no banco (mesma regra).
  Cobertura de teste: `usuario/tests.py` (`IsStaffParaRoleTest`, `CadastrarUsuarioIsStaffTest`).

---

## [Não publicado] — 2026-08-19 (Atendimento: tarefa criada pela IA agora usa a mensagem do cliente)

### Corrigido

- **"abrir tarefa" só olhava pro próprio comando, não pro problema relatado** ([`atendimento/tasks.py`](atendimento/tasks.py) —
  `abrir_tarefa_ia`, `_contexto_conversa`): o comando que dispara a tarefa é quase sempre curto e sem
  detalhe ("Tomichinho, criar tarefa") — o pedido de verdade está na mensagem do cliente logo antes. A IA
  só recebia o comando isolado, então o título saía genérico tipo "Criar tarefa para Tomichinho". Agora
  `abrir_tarefa_ia` manda o histórico recente da conversa (até 12 mensagens) pra IA, com instrução explícita
  pra montar a tarefa a partir do que o CLIENTE relatou, não do comando em si. Sem IA configurada, o
  fallback também melhorou: usa a última mensagem do cliente como título em vez do comando vazio. Caso real
  testado: cliente relatou problema de MTU (pacotes acima de 1442 bytes não passavam) e "Tomichinho, criar
  tarefa" sozinho não dizia nada — agora a tarefa sai com "Verificar MTU" e a descrição do problema.
  `responder_tomichinho` foi ajustado pra usar o mesmo helper de histórico (`_contexto_conversa`), sem
  mudança de comportamento. Cobertura de teste: `atendimento/tests.py` (novos casos em `AbrirTarefaIATaskTest`).

---

## [Não publicado] — 2026-08-19 (Atendimento: "criar tarefa" não disparava o agente IA)

### Corrigido

- **Gatilho de tarefa só reconhecia o literal "abrir tarefa"** ([`atendimento/services.py`](atendimento/services.py) —
  `_pede_abertura_de_tarefa`): caso real relatado, "Tomichinho, criar tarefa" não criava tarefa nenhuma
  porque a mensagem não continha exatamente a frase "abrir tarefa". Trocado por uma checagem mais tolerante
  (palavra "tarefa" perto de um verbo comum de criação: abrir/criar/gerar/nova), usada tanto no gatilho por
  WhatsApp quanto por nota interna. "essa tarefa está atrasada" continua não disparando nada.

---

## [Não publicado] — 2026-08-19 (Atendimento: nota interna vazava pro WhatsApp do cliente)

### Corrigido

- **CRÍTICO — "Comentário Interno" nunca foi realmente interno**
  ([`atendimento/services.py`](atendimento/services.py) — `ConversationService.send_message`,
  [`atendimento/views.py`](atendimento/views.py) — `api_send_message`): o toggle "Comentário Interno" do
  chat manda `is_internal: true` pro backend desde que a tela existe, mas `api_send_message` nunca lia esse
  campo — toda mensagem, marcada como nota interna ou não, seguia o mesmo caminho e era enviada de verdade
  pro grupo do WhatsApp do cliente como se fosse uma resposta normal (`sender_type` sempre `'agent'`).
  Ou seja: qualquer anotação privada da equipe sobre o cliente (cobrança, reclamação interna, etc.)
  digitada com o toggle ligado estava sendo entregue ao próprio cliente.
  `send_message` agora aceita `is_internal` de verdade: quando ligado, salva a mensagem com
  `sender_type='internal'`, **não** dispara o envio ao WhatsApp, e não conta como primeira resposta
  (`first_response_at`) nem como atividade recente do chamado (`last_message_at`) — nota interna não é
  resposta ao cliente, então não pode mascarar um chamado sem atendimento de verdade pra SLA/varredura de
  "chamado sem resposta". Cobertura de teste: `atendimento/tests.py` (`NotaInternaTest`).

---

## [Não publicado] — 2026-08-19 (Atendimento: agente IA "Tomichinho" também lê nota interna)

### Adicionado

- **Gatilho "abrir tarefa" também funciona em nota interna** ([`atendimento/tasks.py`](atendimento/tasks.py) —
  `abrir_tarefa_ia`, [`atendimento/services.py`](atendimento/services.py)): além de mensagens recebidas do
  WhatsApp, uma nota interna contendo "abrir tarefa" agora também dispara a criação da `Tarefa` vinculada
  ao cliente do grupo. A confirmação ("✅ Tarefa aberta: ...") fica só no CRM como outra nota interna —
  nunca sai pro WhatsApp, já que a nota que originou o pedido também não saiu. "tomichinho" continua só
  valendo pra mensagem recebida do WhatsApp: resposta automática a partir de uma nota interna vazaria pro
  grupo do cliente, então não foi habilitado. Cobertura de teste: `atendimento/tests.py`
  (`AbrirTarefaIAInternaTest`, casos de nota interna em `NotaInternaTest`).

---

## [Não publicado] — 2026-08-19 (Atendimento: agente IA "Tomichinho" — resumo, resposta e abertura de tarefa)

### Adicionado

- **Agente IA do atendimento** ([`atendimento/ai.py`](atendimento/ai.py) — novo,
  [`atendimento/tasks.py`](atendimento/tasks.py), [`atendimento/services.py`](atendimento/services.py)),
  usando o provedor configurado em Configurações → Integração IA (Claude ou ChatGPT):
  - **Chamado parado ganha resumo por IA**: `notificar_chamados_abertos` (varredura a cada 10 min, já
    existente) agora inclui, por chamado sem resposta, um resumo de 1 linha do que o cliente pediu —
    gerado a partir das últimas mensagens dele. Sem IA configurada ou se a chamada falhar, a notificação
    sai igual a antes, só sem a linha de resumo (nunca depende da IA pra funcionar). Habilitado agora
    para o grupo **TOMICH TEC - NOC** (`notif_abertos_enabled`/`notif_abertos_group_id`).
  - **"tomichinho" na mensagem**: qualquer remetente do grupo (atendente ou cliente) escrevendo
    "tomichinho" dispara `responder_tomichinho` — a IA lê as últimas mensagens do chamado e responde
    direto no grupo do WhatsApp (mensagem salva com `sender_type='ai'`).
  - **"abrir tarefa" na mensagem**: dispara `abrir_tarefa_ia` — a IA extrai título/descrição do pedido e
    cria uma `Tarefa` (app `tarefas`) vinculada ao Cliente do grupo, sem responsável definido. Sem
    cliente vinculado ao grupo, a tarefa não é criada (não há onde colocá-la); sem IA configurada, usa o
    próprio texto da mensagem como título, pra não perder o pedido.
  - Os dois gatilhos são detectados no `process_webhook` e disparados como tasks Celery (`_disparar_agente_ia`),
    sem bloquear o webhook nem depender da IA responder a tempo.
  - Cobertura de teste: `atendimento/tests.py` (`AgenteIACallTest`, `GatilhoAgenteIATest`,
    `ResponderTomichinhoTaskTest`, `AbrirTarefaIATaskTest`).

---

## [Não publicado] — 2026-08-19 (Atendimento: ChatGPT como provedor de IA)

### Adicionado

- **Tela de Configurações → Integração IA** ([`atendimento/templates/atendimento/configuracoes.html`](atendimento/templates/atendimento/configuracoes.html),
  [`atendimento/views.py`](atendimento/views.py) — `configuracoes`/`api_settings`) ganhou um seletor de **Provedor**
  (Claude/Anthropic ou ChatGPT/OpenAI). Antes só existia um campo genérico de API key/modelo, implicitamente
  fixo em Claude — não dava para cadastrar credenciais OpenAI. Agora Claude e ChatGPT têm API key e modelo
  próprios, salvos em paralelo (`ai_openai_api_key`, `ai_openai_model`, além de `ai_provider`), e a tela mostra
  só os campos do provedor selecionado. O System Prompt continua único, compartilhado entre os dois provedores.

---

## [Não publicado] — 2026-08-19 (Atendimento: transferência para si mesmo)

### Corrigido

- **Não era possível transferir um chamado em andamento para o próprio usuário** ([`atendimento/views.py`](atendimento/views.py) — `api_agents_list`):
  o endpoint que alimenta o modal de transferência excluía sempre `request.user` da lista de
  atendentes (`.exclude(id=request.user.id)`). Isso impedia um cenário legítimo: o chamado está
  atribuído a um colega e o operador quer puxá-lo para si via "Transferir" — o próprio nome
  simplesmente não aparecia como opção. O `exclude` foi removido; o usuário logado agora aparece
  normalmente na lista quando faz parte da instância (via `colegas_de_instancia`).

---

## [Não publicado] — 2026-08-19 (2FA: tela de configuração travava no primeiro login)

### Corrigido

- **A tela de configuração do 2FA prendia o usuário atrás de um overlay** ([`usuario/templates/configurar_2fa.html`](usuario/templates/configurar_2fa.html)):
  no primeiro login o aviso "autenticação em duas etapas obrigatória" era um modal Bootstrap com
  `data-bs-backdrop="static"` e `data-bs-keyboard="false"` — clique fora não fecha, ESC não fecha.
  Como o `.modal-backdrop` tem `z-index: 1040 !important` e a `.top-bar` do sistema tem
  `z-index: 1000`, o backdrop cobria a barra inteira: Dashboard, menu do usuário e o próprio
  "Deslogar" ficavam atrás dele, e todo clique era engolido. Pior, o script reabria o modal a cada
  carregamento e o `Forcar2FAMiddleware` devolve o usuário para essa mesma página a cada tentativa
  de navegar — o resultado era tela escura e nada clicável, em loop.
- O aviso virou **inline**, no topo do card: mesma informação, sem overlay, sem backdrop e sem
  auto-abertura. A barra superior volta a responder, o formulário fica utilizável de imediato e o
  aviso traz um link direto para o logout, para quem preferir configurar depois.

A obrigatoriedade não mudou: o middleware continua devolvendo qualquer rota para `/auth/2fa/`
enquanto o dispositivo não estiver confirmado. Conferido com um login recém-criado (criado e
revertido em transação). Detalhes em [`docs/2FA_GOOGLE_AUTHENTICATOR.md`](docs/2FA_GOOGLE_AUTHENTICATOR.md).

---

## [Não publicado] — 2026-08-19 (Instâncias: limpeza do lixo de teste e criação da Principal)

### Corrigido

- **O cadastro de Operador listava seis instâncias onde deveriam existir duas.** Cinco delas
  eram lixo de um script de verificação rodado contra o banco de produção em 02/08/2026
  (`I_ea19cb`, `I_1ae493`, `Instancia1_466dee`, `Instancia2_466dee`, `Instancia1_6cb110`), junto
  com cinco logins (`c_ea19cb`, `c_1ae493`, `cons_466dee`, `op_466dee`, `cons_6cb110`) e dois
  clientes fake sem nenhum acesso. Removidos, com dump prévio em
  `backups/lixo_teste_instancias_20260819.json`. Nada no repositório recria esses registros.
- **A operação do Administrador não existia como instância**: cliente criado por ele sem escolher
  instância nascia com `instancia = NULL` — 47 clientes e 16 tarefas assim. Além de nunca aparecer
  no dropdown, isso tornava impossível ter Operador da operação principal:
  `pode_acessar_cliente` exige, para Consultor/Operador, instância não-nula batendo com a do
  cliente, então esse operador não enxergaria cliente nenhum. Criada a instância **Principal**,
  com os 47 clientes e as 16 tarefas migrados e as 18 ferramentas habilitadas.

Administradores seguem fora de qualquer instância (`get_role` trata `is_staff` sem
`PerfilUsuario` como admin legado) e continuam vendo tudo — 49 clientes visíveis antes e depois.
Conferido com um Operador simulado na Principal, criado e revertido em transação: 47 clientes
visíveis, ferramentas liberadas e acesso negado a cliente de outra instância. Detalhes em
[`docs/PERMISSOES_CONSULTOR.md`](docs/PERMISSOES_CONSULTOR.md).

---

## [Não publicado] — 2026-08-18 (Páginas de erro próprias no lugar da tela de debug do Django)

### Corrigido

- **O CRM rodava com `DEBUG = True` em produção** ([`crm/settings.py`](crm/settings.py)): qualquer
  página que falhasse devolvia a tela de debug do Django — o 404 listava todas as rotas do projeto
  e um 500 mostraria traceback, código-fonte, variáveis locais e as configurações (banco, chaves).
  Agora `DEBUG = os.environ.get('DJANGO_DEBUG', '0') == '1'`, ou seja, desligado por padrão e
  religável pontualmente pelo serviço sem editar código.

### Adicionado

- **Telas de erro no visual do CRM** (`templates/400.html`, `403.html`, `403_csrf.html`,
  `404.html`, `500.html`): mensagem em português, sem detalhe técnico, com botões de voltar e ir
  para o início. O 500 informa "Erro interno do sistema" e avisa que a falha foi registrada; o
  `403_csrf` explica sessão expirada e leva de volta ao login. São páginas autocontidas (CSS
  embutido, sem `extends` nem `{% static %}`), porque o handler de 500 renderiza sem contexto —
  um template de erro que depende de contexto vira outro erro.
- **`LOGGING` gravando em `logs/django-erros.log`** ([`crm/settings.py`](crm/settings.py)): com
  `DEBUG=False` o traceback deixaria de aparecer na tela **e** não iria para lugar nenhum (o
  handler de console padrão do Django é filtrado por `require_debug_true` e o `mail_admins` não
  tem e-mail configurado). Agora `django.request`, `clientes` e `atendimento` escrevem em arquivo
  rotativo (10 MB × 5) e no journal (`journalctl -u gunicorn`).

### Corrigido (robustez)

- **Context processors não quebram mais a própria página de erro**
  ([`financeiro/context_processors.py`](financeiro/context_processors.py),
  [`usuario/context_processors.py`](usuario/context_processors.py)): ambos liam `request.user`
  direto. Quando o Django renderiza 404/403 antes de o `AuthenticationMiddleware` ter posto o
  atributo, isso estoura `AttributeError` e o usuário recebe um 500 cru no lugar da tela amigável.
  Passaram a usar `getattr(request, 'user', None)`.

## [Não publicado] — 2026-08-18 (Proxy web: SPA do device não sequestra mais a barra de endereços)

### Corrigido

- **404 do Django ao recarregar a página web de um acesso** ([`clientes/proxy_engine.py`](clientes/proxy_engine.py)):
  o shim injetado no proxy só reescrevia `history.pushState`/`replaceState` quando a URL começava
  com `/`. O vue-router monta a URL **absoluta** (`location.protocol + '//' + location.host + base + path`),
  então nada era reescrito e a barra de endereços saía do proxy: na OLT do acesso 889 (base `/admin/`)
  virava `https://crm.tomich.com.br/admin/monitor/overview/device_information`. A página seguia
  funcionando — fetch/XHR continuavam reescritos —, mas um F5 pedia esse caminho ao CRM e caía no
  `catch_all_view` do admin do Django (*Page not found (404)*). Agora os dois interceptadores usam
  `_rw()`, que já normaliza string relativa, string absoluta do mesmo origin e objeto `URL`; a URL
  passa a ser `/clientes/acessos/889/web/443/https/admin/monitor/...` e o F5 volta pelo proxy
  (o device responde o `index.html` da SPA nessa rota). Mesmo tratamento em `location.assign/replace`,
  que é o fallback do vue-router quando o `pushState` falha.

## [Não publicado] — 2026-08-18 (BGP: downstream sem filtro de bogons)

### Corrigido

- **A sessão de cliente não leva mais a lista de bogons** ([`clientes/bgp_community_auto.py`](clientes/bgp_community_auto.py)):
  na policy de entrada de um downstream o node 10 casa a prefix-list **do próprio cliente** —
  os blocos informados no formulário, e só. Bogon nenhum chega até ali, então as 15 linhas de
  `BOGONS-V4-IN` mais o node que as usava eram config que nunca casa. A config de um cliente
  v4+v6 caiu de 63 para 47 comandos nas caixas que já tinham a lista pronta, e de 78 para 47
  nas que ainda precisavam criá-la.
- O filtro continua onde faz falta: upstream, IX e CDN aceitam a tabela cheia no node 10, e é o
  `deny node 5` que segura os bogons — com a lista em `permit`, única forma que casa
  (`if-match ip-prefix` só casa o que a lista permite).

---

## [Não publicado] — 2026-08-18 (BGP: grade só com circuito no ar, visão geral removida)

### Alterado

- **A grade de circuitos mostra só o que está no ar** ([`clientes/templates/bgp_automacao.html`](clientes/templates/bgp_automacao.html)):
  pedido do operador olhando o painel de uma das caixas — na linha de upstream só o `c-01` tem
  sessão, mas a grade exibia os 13 circuitos mapeados, 12 deles marcados "sem sessão BGP"; em
  IX eram 10 cards e nenhuma sessão. Agora fica na grade apenas circuito **com sessão BGP**.
  Circuito que tem os community-filters mas nenhum peer (config pela metade) e slot do template
  nunca usado são a mesma coisa para quem opera — "dá pra subir uma sessão aqui" — e ficam os
  dois atrás do card **＋** de cada família. Naquela caixa a grade caiu de 28 cards para 4.
- O seletor do formulário lista os dois casos distinguindo-os (`c-02 — 65084:502xx · config
  pronta, sem sessão` / `c-08 — 65084:508xx · slot livre`); escolher um circuito que já existe
  traz junto o nome, o ASN remoto e o ASN de prepend dele, e a geração continua emitindo só o
  que falta.

### Removido

- **Visão geral (matriz prefixo × circuito)**: com 25 circuitos não ficava legível nem como
  consulta só-leitura. O painel do destino, que já mostra o efeito real prefixo a prefixo,
  passa a ser o único caminho.

---

## [Não publicado] — 2026-08-18 (BGP: fake-AS na sessão e painel só com o que está configurado)

### Adicionado

- **fake-AS no formulário de subir sessão** ([`clientes/bgp_community_auto.py`](clientes/bgp_community_auto.py)):
  a opção "apresentar outro ASN nesta sessão" emite `peer <IP> fake-as N`. Com ela marcada, o
  campo de prepend vira espelho do fake-AS — e isso não é conveniência de tela, é correção:
  **prepend só conta se repetir o ASN que o peer enxerga**. Prepender o ASN real numa sessão
  com fake-as não alonga o caminho para aquele vizinho, a rota chega com o mesmo AS_PATH de
  sempre. A combinação divergente (`fake_as=52995` com `prepend_as=268080`) é recusada em vez
  de gerar config que parece certa e não faz nada.
- O fake-as é emitido **por peer**, não no peer-group, porque é assim que `parse_huawei` o lê
  de volta — no grupo, o painel perderia de vista qual ASN aquele vizinho enxerga. Sessões que
  já usam fake-as passaram a mostrá-lo no painel, e o mapa avisa quando a policy de saída
  prepende um ASN diferente do fake-as da sessão (vale para config feita à mão antes desta
  automação).

### Alterado

- **O painel voltou a mostrar só o que existe** ([`clientes/templates/bgp_automacao.html`](clientes/templates/bgp_automacao.html)):
  os slots livres do template saíram da grade. Cada família lista os circuitos configurados e
  termina num card "＋ adicionar", que abre o formulário já com os livres num seletor
  (`c-04 — community 65100:504xx`). Uma caixa com 6 upstreams e nenhum IX passa de 25 cards,
  19 deles buracos, para 6 cards e dois botões de adicionar.

52 testes em [`clientes/tests_bgp_community_auto.py`](clientes/tests_bgp_community_auto.py).

---

## [Não publicado] — 2026-08-18 (BGP: subir circuito e sessão do zero pelo painel)

### Adicionado

- **Slot vago virou ponto de partida** ([`clientes/bgp_community_auto.py`](clientes/bgp_community_auto.py)):
  o painel passou a mostrar também os circuitos que o template prevê e a caixa não tem — 119
  slots vagos nas 8 caixas Huawei. Clicar num deles (`c-02`, `ix-04`, `cdn-03`) abre o
  formulário que sobe o circuito **inteiro** em um `commit` só: community-filters,
  route-policy de entrada, route-policy de saída no layout do template e o bloco
  `bgp <ASN>` com a sessão. O grupo de community não é perguntado — é conta do próprio slot
  (§6/§7/§8: c-02 → 502, ix-07 → 607, cdn-03 → 613) —, e o ASN da community sai da maioria
  dos circuitos já configurados, não de um padrão fixo (as caixas usam 65100 e 65101, ASN
  privado diferente do ASN do `bgp <N>`).
- **IX sai no formato de IX**: `group EBGP-<NOME>-V4 external` com os route servers como
  membros, `public-as-only` e as route-policies **no grupo** — que é como o IX.br é
  configurado nas caixas em produção e, não por acaso, o que o parser consegue ler de volta.
  Operadora e CDN saem com peer individual e as policies no peer.
- **Sessão de downstream** ([`comandos_criar_downstream`](clientes/bgp_community_auto.py)):
  na saída o cliente recebe a tabela cheia; na entrada só passam os prefixos dele, pela
  prefix-list `PL-DOWNSTREAM-<NOME>` gerada a partir do formulário, com `deny node 999` no
  fim. E o detalhe que faz a sessão servir para alguma coisa: **as communities de reanúncio
  vão na policy de ENTRADA** — as policies de saída terminam em `deny node 999`, então sem
  carimbar as rotas do cliente na entrada elas ficariam presas no equipamento. O formulário
  traz a mesma lista de destinos do "originar prefixo".
- **Os clientes que já existem apareceram sozinhos**: `mapear_downstreams` descobre uma sessão
  de downstream sem depender de nome — sessão fora do catálogo de communities cuja policy de
  saída libera a tabela cheia, com iBGP excluído. Achou 11 clientes nas caixas atuais, cada um
  com o que pode mandar e para onde é reanunciado, agrupando IPv4 e IPv6 do mesmo cliente
  mesmo quando as policies seguem convenções diferentes (`-V4-IN`, `-IPv4_out`, `-IPV6-OUT`).

### Corrigido

- **"Subir desabilitada" não desabilitava nada**: a primeira versão apenas omitia o
  `peer … enable`, mas no VRP o peer nasce ativo — a sessão subiria junto com a config. Agora
  sai `peer … ignore`, exatamente o comando que o botão Ativar do painel desfaz.
- **Filtro de bogons que não filtra**: `if-match ip-prefix X` só casa quando **X permite** a
  rota, então a `BOGONS-V4` do template, escrita toda em `deny`, nunca casa — o `deny node 5`
  que a usa é config morta e os bogons passam pelo node seguinte, que aceita `0.0.0.0/0
  less-equal 24`. A geração reaproveita uma lista de bogons em `permit` (as caixas já têm a
  `BOGONS-V4-IN`) ou cria uma a partir do §2. E recusa a lista que permite a tabela inteira:
  a BOGONS de uma das caixas tem `permit 0.0.0.0/0 greater-equal 25 less-equal 32`, que num
  `deny node` derrubaria a sessão inteira — a mesma entrada enganava a detecção de full
  routing, agora resolvida exigindo `len_min == 0`.
- **Peer IPv6 na address-family errada**: todo peer/grupo v6 gerado leva `undo peer … enable`
  na `ipv4-family unicast` além do `enable` na v6 — no VRP ele nasce habilitado na v4 mesmo
  sendo IPv6, e é isso que as caixas em produção têm.

### Alterado

- Proteções contra o erro caro deste formulário: nome que colida com a route-policy ou o
  peer-group **de outro circuito** é recusado (subir `ix-05` chamando de "PTT-SP" quando
  `AS26162-PTT-SP-V4-OUT` já é do `ix-01` faria os nodes do circuito novo entrarem na policy
  do antigo, e no caso do peer-group trocaria as policies de uma sessão de IX no ar — nenhum
  dos dois apareceria como erro no equipamento). Também recusa peer já configurado, IP na
  família errada e prefix-list de cliente já existente.
- Circuito que já existe reaproveita a policy de saída que ele tem, mesmo com nome fora da
  convenção; o formulário passou a mostrar isso enquanto o operador preenche, em vez de deixar
  a descoberta para o preview.
- A atualização otimista do painel passou a registrar o circuito completo (filtros, nodes da
  policy de saída e sessões), e não só os community-filters: sem isso o slot recém-criado
  continuaria aparecendo como vago até o próximo backup, e o operador aplicaria tudo de novo.

26 gerações conferidas contra as 8 caixas Huawei reais (todos os tipos, com e sem
`habilitar`), 48 testes em [`clientes/tests_bgp_community_auto.py`](clientes/tests_bgp_community_auto.py).
Nenhum comando foi enviado a equipamento durante o desenvolvimento. Detalhamento em
[`docs/bgp_automacao.md`](docs/bgp_automacao.md).

---

## [Não publicado] — 2026-08-18 (BGP por community: IX, CDN, "anunciar para todos" e painel por destino)

### Adicionado

- **Circuitos de IX e CDN entraram no mapa** ([`clientes/bgp_community_auto.py`](clientes/bgp_community_auto.py)):
  a automação só reconhecia `c-NN`, mas as caixas que já seguem o template otimizado usam três
  famílias — `c-NN` (operadora/upstream), `ix-NN` e `cdn-NN`. No acesso 20 o sistema enxergava
  10 dos 25 circuitos configurados; no acesso 923, 9 de 28. Nas caixas antigas, em que até o IX
  se chama `c-NN` (c-81..c-83), o tipo real vem do `glob-all-*` que a própria policy de saída
  referencia — informação da config, não palpite pelo nome.
- **Communities globais viraram destino manipulável**: `glob-all-upstream`, `glob-all-ptts-ixbr`
  e `glob-all-cdns` ("anunciar para todos os upstreams/IX/CDNs" — §4/§15 da especificação) são
  descobertas com o **alcance real**, isto é, quais circuitos têm um node casando aquele filtro.
  Marcar um prefixo com uma community global sem alcance é recusado com essa explicação: nas
  caixas antigas o bloco `glob-*` inteiro foi colado e nunca referenciado (config morta, hoje
  reportada em um aviso consolidado).
- **Efeito real de cada prefixo, além da intenção declarada**: no VRP vale o primeiro node que
  casa, e a global fica no node 12 enquanto os prepends individuais ficam em 13-16 — um prefixo
  marcado com `glob-all-upstream` **e** `c-01-export-2p` é anunciado **sem prepend**, e o node
  individual nunca roda. O mapa resolve isso por ordem de node e o painel mostra o efeito em
  vigor, com quais filtros perderam a disputa.
- 22 testes novos em [`clientes/tests_bgp_community_auto.py`](clientes/tests_bgp_community_auto.py).

### Corrigido

- **"Anunciar com no-export" não anunciava nada**: a ação `export-ne` era gerada como node
  `deny` + `apply community no-export` — num node `deny` a rota não é anunciada e o `apply` nem
  chega a rodar, ou seja, o oposto do rótulo. Agora é `permit` + `apply` (§9 do template), e o
  `deny` que existe nas caixas antigas passou a ser reportado como inconsistência.
- **Sessões de IX apareciam como inexistentes** ([`clientes/backup_parser.py`](clientes/backup_parser.py)):
  IX é configurado em peer-group (`group EBGP-PTT-SP-V4 external` + N route servers), com as
  route-policies **no grupo**, não no peer. O parser lia só o peer, então todo circuito de IX
  ficava "sem sessão BGP" e a automação se recusava a agir sobre ele. Passou a herdar
  `route-policy … import/export` do grupo quando o peer não tem a sua — como o VRP se comporta.
  No acesso 20, circuitos com sessão vinculada foram de 3 para 7; em 33 backups conferidos,
  nenhuma sessão perdida e 80 `policy_out` preenchidas.
- **`enable`/`undo … enable` passaram a respeitar a address-family**: um grupo IPv6 é desligado
  na `ipv4-family unicast` e ligado na `ipv6-family unicast` — lendo o arquivo inteiro de uma
  vez, todos os peers de IX v6 apareciam desabilitados.

### Alterado

- **O painel deixou de despejar tudo de uma vez**
  ([`clientes/templates/bgp_automacao.html`](clientes/templates/bgp_automacao.html)): a matriz
  prefixo × todos-os-circuitos, com 25 circuitos, era uma parede de seletores. Agora são dois
  passos — cards de destino agrupados por tipo (operadoras, IX, CDNs, "anunciar para todos") e,
  ao clicar em um, o painel daquele destino com as sessões BGP, como a policy de saída traduz
  cada community (`node → filtro`) e os prefixos com busca, filtro de família, "só os que vão
  para cá", o efeito atual de cada um e o seletor de como anunciar. A matriz continua no botão
  **⊞ Visão geral**, agora só leitura, e clicar numa coluna abre o painel daquele circuito.
- **Config gerada saiu igual ao template padrão**: nodes na ordem do template (bloqueio 9,
  blackhole 10, anúncio 11, global 12, prepends 13-16, no-export 17, `deny node 999` no fim), o
  preview emitido em ordem de node, e um circuito novo já leva o `if-match community-filter
  glob-all-<tipo>` quando esse filtro existe na caixa — sem ele, "anunciar para todos" não
  alcança o circuito recém-criado.
- **`export-df` virou legado** (§20 do template): continua sendo lida e manipulável onde já
  existe, mas não entra em config nova nem conta como "faltando".
- O parâmetro da ação passou a se chamar `destino` (circuito ou grupo global); o antigo
  `circuito` continua aceito.

Validado contra os 8 Huawei reais que usam a convenção (acessos 20, 175, 324, 746, 826, 923,
990, 1216): 83 circuitos descobertos contra 67 antes, 160 prefixos mapeados e 79 avisos de
config pré-existente. Nenhum comando foi enviado a equipamento durante o desenvolvimento.
Detalhamento técnico em [`docs/bgp_automacao.md`](docs/bgp_automacao.md).

---

## [Não publicado] — 2026-08-14 (PON: porta inventada e "sucesso" mentiroso)

### Corrigido

- **O painel oferecia porta PON que não existe** ([`clientes/olt_pon.py`](clientes/olt_pon.py)):
  quando a placa não tem `board add` no backup (confirmada em campo, não entra
  no `[pre-config]`), o código assumia 16 portas e desenhava portas 8–15 numa
  placa de 8. Na primeira operação real isso virou `% Parameter error` na
  OLT-HU-LEAL. Agora, sem o tipo da placa, vale só o que o backup prova
  (`port 0..7` → 8 portas) e o painel avisa "portas vistas no backup". Das 61
  placas das 18 OLTs Huawei, 1 estava nessa situação.
- **Comando recusado pelo equipamento era gravado como sucesso**: o VRP responde
  a recusa no texto e segue no prompt, e o `executar` só olhava se a conexão
  estourou exceção. Numa ação destrutiva é o pior bug silencioso — o operador
  sai achando que desativou a porta. `detectar_erro_cli` agora varre a saída,
  o status vira `erro` e o painel mostra a linha exata do equipamento com um
  "nada foi alterado na porta". A migração `0110_corrige_status_acao_olt_pon`
  reavaliou o histórico: 2 registros passaram de `sucesso` para `erro`.

### Alterado

- Consulta de porta (`display port info/state`) não passa mais pelo preview de
  comandos — executa e mostra só o retorno. Preview editável e confirmação
  continuam valendo para as ações de escrita (laser).
- Cada porta da grade ganhou o próprio botão de desativar, e os rótulos das
  ações passaram a falar do efeito ("Desativar porta") em vez do comando.

---

## [Não publicado] — 2026-08-14 (Topologia: portas PON de OLT Huawei)

### Adicionado

- **Automação de portas PON para OLT Huawei MA5600T/MA5800**
  ([`clientes/olt_pon.py`](clientes/olt_pon.py), [`docs/olt_pon.md`](docs/olt_pon.md)):
  o painel de propriedades de um host OLT na topologia ganhou o botão
  **"Portas PON"**, que lê do backup mais recente as placas do chassi e a grade
  de portas de cada uma — com quantas ONTs estão em cada porta e quem são elas.
  Sobre esse inventário, o operador dispara no equipamento
  `display port info <porta>`, `display port state <porta>` e
  `port <porta> laser-switch on/off`, com preview editável antes de enviar
  (mesmo contrato das automações de BGP e L2VPN).
- **O impacto do laser aparece antes do clique**: `laser-switch off` derruba
  todas as ONTs da porta, então o número (e os nomes das primeiras ONTs) sai na
  grade, no aviso vermelho do preview e no registro de auditoria
  (`AcaoOltPon.onts_afetadas`, congelado no momento da ação). Laser é uma porta
  por vez e exige confirmação explícita; consulta executa direto.
- Endpoints `GET/POST /clientes/acessos/<id>/olt-pon/` com a mesma régua de
  permissão do clone de L2VPN (backoffice + ferramenta `topologia` + posse do
  cliente) e auditoria em `AcaoOltPon` (migração `0109_acao_olt_pon`).

Detecção validada nos backups reais: dos 69 acessos com `interface gpon`, os 18
Huawei entram e os 51 ZTE/Datacom/Parks ficam de fora com mensagem explicando —
0 falso positivo e 0 falso negativo.

---

## [Não publicado] — 2026-08-14 (Atendimento em tempo real e tráfego animado na topologia)

### Corrigido

- **Chamado novo só aparecia na lista depois de F5**
  ([`atendimento/templates/atendimento/base.html`](atendimento/templates/atendimento/base.html),
  [`inbox.html`](atendimento/templates/atendimento/inbox.html)): o WebSocket avisava (som, toast,
  pisca-pisca), mas os dois handlers só sabiam atualizar itens **já** renderizados. E o
  `__refreshConvPanel()`, que refaz a lista com HTML do servidor, buscava a URL da página atual —
  dentro de um chamado essa URL é o `conversation_detail`, que não renderiza o bloco `conv_panel`,
  então a resposta vinha vazia e a função saía sem fazer nada. Como o atendente fica o dia dentro
  de um chamado, o refresh nunca rodava. Agora a lista vem sempre do Inbox (`?tab=<aba ativa>`),
  preservando busca, scroll e o chamado destacado, com debounce de 700ms (teto de 3s).
- **Chamado assumido por outro atendente ficava na minha aba "Abertos"**: o `conversation_reassigned`
  só refazia a lista de quem ganhou ou perdeu o chamado. Agora refaz para todo mundo.
- **Badge da "Caixa de Entrada" contava mensagens, não chamados**: cada mensagem recebida somava
  +1, então um grupo que mandasse 5 mensagens virava "5 chamados sem atendente". Passou a ser
  recalculado a partir da aba "Abertos".
- **Contador de não lidas subia de 2 em 2** com o Inbox aberto — `base.html` e `inbox.html`
  chamavam `markConvUnread` para o mesmo evento de WebSocket.
- **Bolha flutuante de chamado recém-atribuído demorava até 60s**: a checagem de "já tem bolha?"
  varria o documento inteiro, e o item da lista lateral também tem `data-conv-id`.
- **Fluxo animado dos links da topologia era invisível**
  ([`clientes/templates/topologia_editor.html`](clientes/templates/topologia_editor.html)): o
  `.link-flow` herdava o `stroke` do próprio link, ou seja, tracinhos da mesma cor da linha sólida
  desenhada logo abaixo. A animação existia e nunca dava pra ver.

### Alterado

- **Auto atendimento não escreve mais nos grupos**
  ([`atendimento/services.py`](atendimento/services.py)): a saudação e a mensagem de conclusão do
  fluxo eram enviadas ao grupo do cliente a cada chamado aberto, poluindo a conversa. O chamado já
  abre na 1ª mensagem sem depender do bot. A tela de configuração continua (com aviso no topo), e a
  notificação de "novo chamado" segue indo pro grupo **interno** configurado.
- **Tráfego dos links da topologia ficou visível de verdade**: traço claro com `mix-blend-mode:
  screen`, halo desfocado na cor do enlace e "pacotes" com brilho mais forte. Com
  `prefers-reduced-motion` o fluxo some por completo (antes só a animação parava, o que deixaria um
  tracejado branco fixo por cima de todo link).

---

## [Não publicado] — 2026-08-13 (L2VPN: clone fiel à origem e sessão LDP junto)

### Corrigido

- **Clone do DmOS trocava a VLAN de acesso pela do pseudowire**
  ([`clientes/l2vpn_parser.py`](clientes/l2vpn_parser.py)): `pw-type vlan N` (a tag que trafega
  dentro do túnel) e o `dot1q` da `access-interface` (a VLAN do cliente) caíam no mesmo campo, e
  como o `access-interface` vem **antes** do `dot1q` dele, a interface herdava a VLAN do
  pseudowire e o dot1q real era ignorado. Caso real do ambiente: serviço com `pw-type vlan 2400`
  e `dot1q 86` era clonado com `dot1q 2400` — e sem o `2400` no `pw-type`, que saía pelado.
  Agora são campos separados (`vlan` = acesso, `pw_vlan` = pseudowire), a VLAN lida na própria
  interface sobrepõe a herdada, e o formulário mostra os dois.
- **VSI Huawei vinha sem VLAN** (238 VSIs distintos nos backups): o bloco `vsi` não tem VLAN — ela
  é a da interface do `l2 binding vsi` (`Vlanif200`). Como o clone do VSI é aplicado na `Vlanif`
  da VLAN, o formulário abria com o campo obrigatório em branco e o número só na linha da
  interface. O binding agora preenche a VLAN do serviço.
- **`qinq` e o vlan-id do `pw-type` sumiam no clone** ([`clientes/l2vpn_actions.py`](clientes/l2vpn_actions.py)):
  serviço qinq é regenerado com o `qinq` no `vpn` e o `dot1q` dentro do bloco `encapsulation`,
  como na config de origem.

### Adicionado

- **Fechar a sessão LDP targeted junto com o clone**: o pseudowire não sobe sem sessão LDP com o
  peer, e ela mora fora do bloco do serviço. O formulário ganhou a opção (marcada por padrão),
  mostrando peer a peer quem já tem sessão no backup e quem será criado. Gera
  `mpls ldp remote-peer` + `remote-ip` no Huawei e `mpls ldp` → `lsr-id` → `neighbor targeted` no
  DmOS — com o `lsr-id` **lido do backup** (qual loopback está em uso muda por equipamento) e o
  nome do `remote-peer` resolvido pelo host do CRM. MikroTik fica de fora (sintaxe não conferida
  em config real deste ambiente).

---

## [Não publicado] — 2026-08-13 (Topologia: repaginação visual e ícones de rede)

### Alterado

- **Set de ícones redesenhado** ([`static/js/topo_engine.js`](static/js/topo_engine.js)): todos os
  devices ganharam desenho novo numa linguagem visual única (mesma área ótica, mesma escala de
  opacidade, mesma espessura de traço), com vocabulário de rede — roteador como cilindro de
  fluxo contrário, switch como chassi 1U com portas e pill L2/L3, DWDM com prisma separando
  comprimentos de onda, firewall como parede de tijolos com escudo, OLT com leque PON. Critério
  de aceitação: continuar legível a 22px no tile da paleta.
- **Editor repaginado** ([`clientes/templates/topologia_editor.html`](clientes/templates/topologia_editor.html),
  [`static/js/topo_main.js`](static/js/topo_main.js)): toolbar em clusters segmentados, tooltip
  próprio no lugar do `title` nativo, busca na paleta, controle de zoom flutuante no canvas,
  node com chassi de vidro + LED de host do CRM, âncoras de conexão menores, pastilhas de rótulo
  de link unificadas e painel de propriedades com o ícone do device selecionado no cabeçalho.
  Nenhuma mudança no `dados_json` — topologias salvas abrem iguais, só com o desenho novo.

### Adicionado

- **Painéis laterais viraram cartões flutuantes e abrem sob demanda**: ao abrir a topologia o
  canvas ocupa a tela inteira — a paleta de dispositivos fica fechada e volta pelo botão
  "Dispositivos" no canto superior esquerdo, e o painel de propriedades aparece sozinho só
  quando um dispositivo ou conexão é selecionado (some ao desmarcar, no Esc ou no X). Legenda e
  controle de zoom se afastam sozinhos para não ficarem atrás dos painéis.
- **5 tipos de dispositivo de rede** na paleta: `internet` (WAN), `ix` (IX.br/PTT), `splitter`
  (splitter óptico), `ap` (access point) e os grupos **Wireless** e **Trânsito / Peering**. O
  mapeamento automático função→tipo da importação de hosts ([`clientes/views.py`](clientes/views.py))
  reconhece as palavras-chave dos novos tipos, com IX/trânsito avaliados antes de router/switch.
- Indicador de alteração não salva no próprio botão **Salvar** e suporte a
  `prefers-reduced-motion` (desliga fluxo dos links e pulso dos nodes).

### Corrigido

- **Campos do painel de propriedades apareciam centralizados**: o `text-align:center` do estado
  vazio vinha inline no `#props-body` e, como o JS só troca o `innerHTML`, continuava valendo
  para os formulários. O estilo passou para a classe `.prop-empty`.

---

## [Não publicado] — 2026-08-14 (Backup barrado em cliente que só tem túnel OpenVPN)

### Corrigido

- **"Este equipamento tem IP privado mas não há proxy SSH ativo" no backup manual**, mesmo com o
  túnel OpenVPN de pé e o equipamento alcançável. O backend nunca chegava a ser chamado: a
  pré-checagem no front-end (`executarBackup`, `clientes/templates/listar.html`) detectava IP
  privado por regex e perguntava a `/clientes/proxies/ativo/` só pela existência de um
  `ProxyServer` — conceito anterior ao túnel. `realizar_backup()` já cai em `vpn_cobre_ip()` e
  conecta direto pelo túnel desde sempre.
- **`proxy_ativo_cliente` passou a responder a pergunta certa**: com `acesso_id`, devolve
  `privado`, `tem_tunel` e `alcancavel` considerando as duas saídas (proxy SSH **ou** túnel
  OpenVPN, com conferência da rota real). Sem `acesso_id`, mantém a resposta antiga. O front-end
  parou de duplicar a regra em regex — que, de quebra, não cobria CGNAT (100.64.0.0/10) nem
  198.18.0.0/15, faixas que os túneis servem.
- **Mensagens de erro** de backup, proxy web, OLT PON e monitoramento diziam só "configure um túnel
  SSH"; agora citam as duas opções e apontam a aba "Túneis".

Validado com backup real da OLT ZTE da TOPNET (`198.18.10.2`, cliente sem nenhum ProxyServer):
conectou pelo túnel e salvou 49 KB de configuração.

---

## [Não publicado] — 2026-08-14 (WireGuard removido — OpenVPN é o único tipo de VPN)

### Removido

- **VPN WireGuard, por completo.** Dois tipos de VPN para o mesmo fim significavam duas
  implementações do mesmo roteamento, dois caminhos de fallback em cada consumer e duas fontes de
  rota disputando a mesma tabela do kernel. O que saiu:
  - **Modelos** `VPNWireGuard` e `VPNServidorConfig` (migração `0111_remover_wireguard`).
  - **Código**: `clientes/vpn_manager.py`, as views `vpn_wg_*` e as 7 rotas `/clientes/**/vpn-wg/**`,
    `_wg_peer_ativo()` e `_vpn_cobre_ip()` em `clientes/consumers.py`, incluindo o source-bind por
    interface isolada (`ssh -b`), que o OpenVPN não precisa — a rota do kernel já sai pela tun certa.
  - **Frontend**: seção "VPN WireGuard — MikroTik" da aba Túneis e todo o JS `wg*`.
  - **Servidor**: interfaces `wg0`–`wg4` (`wg-quick@` parado e desabilitado), `/etc/wireguard/` e
    `/etc/sudoers.d/crm-wireguard`. Backup em `/root/backup-wireguard-removido-20260814/`.
- **Impacto assumido**: DS TECH (peer ativo no `wg0`, 17 redes `/16`) e DIONES ficaram sem acesso
  até criarem o túnel OpenVPN e rodarem o bootstrap no MikroTik.

### Alterado

- **Ping e checagem de DNS pelo servidor** (`clientes/views.py`) usavam handshake de peer WireGuard
  para decidir se podiam rodar local; passaram a usar `openvpn_tunnel_manager.tunel_conectado()`.
- **`rota_dev_para()`** mudou de `vpn_manager` para `openvpn_tunnel_manager` (o módulo que sobrou).
- `sudoers` do OpenVPN ganhou `systemctl reset-failed openvpn-server@server-crm-*`, que o código já
  chamava desde 13/08 sem ter permissão.

---

## [Não publicado] — 2026-08-14 (Túnel OpenVPN: bootstrap falhava no RouterOS 7.6+)

### Corrigido

- **`cipher=aes256` recusado pelo RouterOS 7.6+** ([`clientes/openvpn_tunnel_manager.py`](clientes/openvpn_tunnel_manager.py)):
  na 7.6 a MikroTik renomeou os valores do ovpn-client ao acrescentar GCM (`aes256-cbc`,
  `aes256-gcm`) e `aes256` puro deixou de existir. O `/import` morria com
  `Script Error: syntax error (line 20 column 109)` — a coluna do cipher — sem sequer tentar
  conectar (reproduzido no túnel da Conecta ISP, RouterOS 7.21.4). `gerar_setup_rsc()` passou a ler
  major **e** minor da versão (`_parse_versao_ros`) e emitir `aes256` até a 7.5 e `aes256-cbc` da
  7.6 em diante; sem versão informada assume 7.6+.
- **Conflito de redes agora considera a tabela de rotas do kernel**, não só o banco: rotas de peers
  antigos do `wg0` compartilhado não têm registro em `VPNWireGuard` e escapavam da checagem. Rota
  órfã (prefixo que nenhum peer WireGuard reivindica) é ignorada de propósito — não entrega tráfego
  a ninguém e só travaria o operador por resto de configuração antiga.

---

## [Não publicado] — 2026-08-13 (Túnel OpenVPN MikroTik: tráfego interno não passava)

### Corrigido

- **`iroute` obrigatório no client-config-dir** ([`clientes/openvpn_tunnel_manager.py`](clientes/openvpn_tunnel_manager.py)):
  em modo `--server` o OpenVPN tem tabela de roteamento interna própria e a `route` do `.conf` só
  entrega o pacote na `tun` — sem `iroute` ele descartava tudo em silêncio. Sintoma: túnel
  `running`, handshake fechado, ping do `/29` respondendo e **nenhuma** rede interna alcançável.
  Afetava os dois túneis em produção. `atualizar_redes_instancia` passou a reescrever o CCD junto
  com o `.conf` (antes, editar as redes só mexia no lado kernel).
- **Colisão de redes entre túneis**: `redes_em_conflito()` recusa criar/editar túnel com rede
  idêntica à de outro túnel OpenVPN ou VPN WireGuard ativa, nomeando o cliente dono; o modal de
  criação sugere as `/24` dos acessos privados do cliente (`sugerir_redes`) no lugar das faixas
  CGNAT+RFC1918, que colidiam entre clientes e faziam o kernel usar as rotas de um só deles.
- **`vpn_cobre_ip` mandava o proxy para o túnel errado** ([`clientes/views.py`](clientes/views.py)):
  respondia "coberto" só pela declaração em `redes_privadas`. Agora confere o `dev` real da rota
  (`vpn_manager.rota_dev_para`, via `ip route get`) contra a interface daquele túnel — não batendo,
  cai no ProxyServer SSH. Mesmo guard (`_rota_confere`) nos consumers de Terminal/WinBox.
- **Unit systemd zumbi**: falha ao subir a instância não desfazia o `enable`, e
  `openvpn-server@server-crm-999` acumulou 558 mil reinícios apontando para um `.conf` inexistente.
  `criar_instancia_servidor` agora limpa (`disable --now` + `reset-failed`), `remover_instancia_servidor`
  também dá `reset-failed`, e `alocar_proxima_instancia` não reaproveita N com `.conf`/CCD em disco.

### Documentação

- Novo [`docs/tunel_openvpn_mikrotik.md`](docs/tunel_openvpn_mikrotik.md) — arquitetura da instância
  dedicada, `route` × `iroute`, escolha das redes e diagnóstico. Seção de VPN direta atualizada em
  [`docs/proxy_web_acessos.md`](docs/proxy_web_acessos.md).

---

## [Não publicado] — 2026-08-10 (Nova aba Vulnerabilidades: varredura de amplificação DDoS nos blocos RPKI/IRR)

### Adicionado

- **Aba "Vulnerabilidades" por cliente**, ao lado de RPKI/IRR — varre os blocos de IP já cadastrados
  (`BlocoIP`) em busca de 21 portas de amplificação DDoS mal configuradas (DNS, NTP, SNMP,
  Memcached, SSDP, CLDAP e outras), com botão "Escanear Agora" e tabela expansível das portas
  testadas. Varredura automática a cada 2 dias, em 3 grupos rotativos de clientes (cobertura
  completa em 6 dias, evita disparar sondas contra todos os clientes no mesmo dia). Baseado em
  [`tools/ampscan_runner/`](tools/ampscan_runner/), binário Rust fino sobre a lib
  [ampscan](https://github.com/gondimcodes/ampscan) (dependência git pinada por commit), trocando
  JSON por stdin/stdout com o Celery. Novos modelos `AmpScanResultado`/`AmpScanExecucaoLog`.
  Detalhes em
  [AMPSCAN_VARREDURA_AMPLIFICACAO.md](docs/AMPSCAN_VARREDURA_AMPLIFICACAO.md).

### Corrigido

- **Regressão introduzida no mesmo dia**: a inserção do bloco AmpScan no fim de `clientes/tasks.py`
  cortou o `return` final de `enviar_disparo_hotspot_lead` (função pré-existente), que passou a
  retornar `None` no caminho sem retry. Detalhes em
  [AMPSCAN_VARREDURA_AMPLIFICACAO.md](docs/AMPSCAN_VARREDURA_AMPLIFICACAO.md#correção--regressão-em-enviar_disparo_hotspot_lead-2026-08-10).
- **Horário da última varredura exibido em UTC, não no fuso local** — `listar_ampscan_resultados`/
  `execucoes` formatavam os datetimes sem `timezone.localtime()`, mostrando a última execução ~3h
  "no futuro". Detalhes em
  [AMPSCAN_VARREDURA_AMPLIFICACAO.md](docs/AMPSCAN_VARREDURA_AMPLIFICACAO.md#correção--horário-exibido-em-utc-não-no-fuso-local-2026-08-10).

---

## [Não publicado] — 2026-08-06 (Fix: `/homegeral` quebrava com tarefa/artigo sem responsável)

### Corrigido

- **`VariableDoesNotExist` em `/homegeral`** — o painel de tarefas do dashboard
  (`home.views.quadro_geral`) derrubava a página inteira quando existia uma tarefa sem
  responsável (`assigned_to=None`). A causa é uma armadilha do template do Django:
  `{{ t.assigned_to.get_full_name|default:t.assigned_to.username }}` avalia
  `t.assigned_to.username` como *argumento* do filtro `default`, e — diferente da
  variável principal — Django não silencia falha de lookup em argumento de filtro,
  então `None.username` sobe como exceção fatal em vez de cair no fallback. Corrigido
  em [`tarefas/_linha.html`](tarefas/templates/tarefas/_linha.html) com um guard
  `{% if t.assigned_to %}` explícito. Detalhes em
  [TAREFAS.md](docs/TAREFAS.md#correção--variabledoesnotexist-em-homegeral-com-tarefa-sem-responsável-2026-08-06).
- **Mesmo padrão latente em `wiki/visualizar_artigo.html`** — `artigo.criado_por` é
  `SET_NULL`/nullable, então um artigo com autor apagado quebraria a página do mesmo
  jeito. Corrigido preventivamente com o mesmo guard. Detalhes em
  [WIKI_ARTIGOS.md](docs/WIKI_ARTIGOS.md#correção--mesmo-crash-latente-em-criado_por-2026-08-06).

---

## [Não publicado] — 2026-08-05 (Atendimento: indicador de não lida, fix transferência, visual WhatsApp)

### Adicionado

- **Indicador de mensagem não lida em conversas assumidas** — quando um atendente está
  com uma conversa assumida e o cliente manda mensagem nova, o item da conversa ganha
  badge com a contagem e destaque visual (borda + negrito), atualizado em tempo real
  via WebSocket. Reaproveita o campo `Message.is_read` (já existia, não era usado pra
  exibir nada) como fonte de verdade — inclusive corrigindo `api_my_conversations`, que
  usava uma heurística de janela de 48h em vez de leitura real. Detalhes em
  [ATENDIMENTO.md](docs/ATENDIMENTO.md#indicador-de-mensagem-não-lida-em-conversas-assumidas-2026-08-05).
- **Item "Conversas em Tarefa" no menu principal**, substituindo a antiga 4ª aba
  "Tarefas" do Inbox (que deixava a barra de abas mais larga que o painel, forçando
  scroll horizontal permanente).

### Corrigido

- **Transferir/atribuir um chamado não avisava o atendente que ganhou o chamado em
  tempo real** — só aparecia em "Assumidos" depois de um F5 manual. Afetava os 4
  pontos que trocam `assigned_to`: transferência manual, "Assumir", auto-atribuição ao
  responder e reatribuição automática por SLA (Celery — o mais grave, sem navegador
  algum aberto pra se auto-atualizar). Corrigido com um evento WS
  `conversation_reassigned` centralizado em `services.notify_reassignment()`. Detalhes
  em [ATENDIMENTO.md](docs/ATENDIMENTO.md#correção--transferênciaatribuição-não-avisava-outros-atendentes-em-tempo-real-2026-08-05).
- **Barra de rolagem horizontal sempre visível** nas abas do Inbox (Assumidos/Abertos/
  Em Andamento/Tarefas) — corrigida junto com a remoção da aba Tarefas do painel.

### Alterado

- **Visual do chat e da lista de conversas** agora no estilo **WhatsApp Dark**: bolhas
  de mensagem com rabicho e cantos arredondados, ✓✓ cinza (não azul — não há
  confirmação real de entrega/leitura do WhatsApp nesse sistema) nas mensagens do
  atendente, campo de digitar em pílula com botão de enviar circular verde, e acentos
  verdes na lista de conversas. Escopo limitado a chat + lista — cores de status do
  chamado e botões utilitários do CRM não mudaram. Detalhes em
  [ATENDIMENTO.md](docs/ATENDIMENTO.md#visual-do-chat-e-da-lista-de-conversas--estilo-whatsapp-dark-2026-08-05).

---

## [Não publicado] — 2026-08-04 (Fix: Atendimento — card "piscando" ao resolver chamado + alerta NOC)

### Corrigido

- **Ao resolver/encerrar um chamado, o card não sumia na hora — aparecia e sumia,
  intercalando entre as abas Aberto/Em Andamento/Aguardando.** Três causas em cadeia:
  o broadcast do WebSocket que remove o card só disparava depois de uma chamada
  síncrona e bloqueante à Evolution API (mensagem de conclusão); o WebSocket do Inbox
  vazava uma conexão nova a cada navegação SPA sem fechar a anterior, acumulando
  instâncias órfãs brigando entre si; e o cache de prefetch (hover) reintroduzia HTML
  obsoleto com o card ainda listado. `atendimento/views.py` (broadcast agora imediato,
  envio ao WhatsApp em background), `atendimento/templates/atendimento/inbox.html`
  (fecha WebSocket anterior antes de abrir novo) e `atendimento/templates/atendimento/
  base.html` (invalida cache de prefetch no evento de status). Detalhes em
  [ATENDIMENTO.md](docs/ATENDIMENTO.md#correção--flicker-ao-resolverencerrar-chamado-2026-08-04).
- **Aba ativa do sidebar ficava travada em "Abertos"** independente do chamado exibido
  — `class="conv-tab active"` fixo no HTML em vez de usar `sidebar_active_tab`, que o
  backend já calculava corretamente. Corrigido em `atendimento/templates/atendimento/
  base.html`.
- **Alerta ao grupo NOC de chamado sem atendimento podia se perder silenciosamente**
  em caso de falha real de envio ao WhatsApp: `send_text()` retorna uma tupla
  `(sucesso, msg_id)`, mas o código checava a tupla inteira como `bool` — sempre
  truthy, então uma falha de envio era tratada como sucesso e o chamado ficava
  marcado como já notificado sem ninguém ter sido avisado. Corrigido em
  `atendimento/tasks.py` (`notificar_chamados_abertos`) e `atendimento/services.py`
  (`_notify_new_open_conversation`). O mecanismo de envio único + mensagem consolidada
  marcando todos os chamados em lote já estava correto (desde 16/07). Detalhes em
  [ATENDIMENTO.md](docs/ATENDIMENTO.md#correção--alerta-noc-perdia-aviso-silenciosamente-em-falha-de-envio-2026-08-04).

### Melhorado

- **Fluidez do módulo de Atendimento**: remoção de card ao resolver chamado agora usa
  transição suave (fade + slide) em vez de sumir abruptamente; polling do chat reduzido
  de dois `setInterval` sobrepostos + um terceiro de vigia para um único timer
  recursivo auto-ajustável.

---

## [Não publicado] — 2026-08-04 (Fix: Proxy Web — loop de login + WinBox Web pra clientes só-VPN)

### Corrigido

- **Proxy web de acessos: login funcionava mas a página recarregava de volta pra tela de login em
  loop** (reproduzido com AP Mimosa/Airspan C5c) — o firmware do equipamento reporta `"https":false`
  no JSON de login/status e o próprio JS dele tentava "corrigir" o scheme navegando pra `http://`,
  gerando reload completo (comprovado nos logs do Daphne) e apagando o login da SPA a cada ciclo.
  Fix em `clientes/proxy_engine.py`: guard contra `location.href`/`assign`/`replace` que só trocam
  o scheme, e reescrita do campo `"https":false→true` na resposta JSON quando o proxy fala HTTP com
  o equipamento — a condição que dispara a troca nunca mais fica verdadeira. Detalhes em
  [proxy_web_acessos.md](docs/proxy_web_acessos.md).
- **WinBox Web (VNC e nativo) falhava com "Nenhum proxy SSH ativo"** pra qualquer cliente que só
  tem VPN WireGuard/OpenVPN própria, sem `ProxyServer` SSH cadastrado (`clientes/consumers.py`
  não tinha o fallback de VPN que o proxy HTTP já usava). Corrigido em
  `WinboxVNCConsumer.conectar_vnc()`/`conectar_winbox()`. Mesmo bug pendente em Terminal SSH, OLT
  Parks e Telnet — sinalizado, não corrigido nesta rodada. Detalhes em
  [winbox_vnc.md](docs/winbox_vnc.md#winbox-web-não-abre-para-clientes-que-só-têm-vpn-sem-proxyserver-ssh--corrigido-em-04082026).
- Removido debug hardcoded (`DBG891`, de uma sessão anterior) que logava usuário/senha do
  equipamento em texto puro no log do Daphne.

---

## [Não publicado] — 2026-08-03 (Fix: Automação BGP — "sem_novidade" bloqueava refresh legítimo)

### Corrigido

- **Regressão do próprio fix de "sem_novidade" (02/08)**: a condição só olhava se o backup era o
  mesmo, sem checar se havia de fato um patch otimista pra proteger — bloqueando refresh legítimo de
  snapshots antigos pra sempre (backup em disco quase nunca muda de um dia pro outro). Reportado com
  caso real: sessões BGP de alguns clientes (G5, Green Telecom) apareciam com `interface: null` (sem
  botão "Ver tráfego") e poucos/nenhum prefixo simulado como anunciado — não por bug no parser/
  matcher, mas porque o snapshot deles foi gerado antes do campo `interface` existir no código e
  nunca mais foi reprocessado.
- `BgpSnapshot` ganhou `patch_local_pendente` (bool, migration `0099`) — `aplicar_efeito_localmente`
  marca `True` ao mutar `dados` sem backup novo; um reparse de verdade sempre volta pra `False`.
  `'sem_novidade'` agora exige backup igual **e** patch pendente — sem patch pra proteger,
  reprocessar o mesmo backup passa a ser sempre permitido (é assim que um snapshot antigo pega
  melhorias de parser/matcher sem esperar um backup novo do equipamento).
- Backfill único rodado contra os 55 `BgpSnapshot` reais: 53 reprocessados com sucesso, 2 com erro
  de simulação pré-existente já conhecido (não relacionado a esta mudança).

---

## [Não publicado] — 2026-08-02 (Feat: Dashboard da instância pra Consultor e Operador)

### Adicionado

- **Dashboard da instância** (`quadro_instancia`, `/homeinstancia`) — mesma visão do dashboard do
  Administrador (`quadro_geral`): stats de clientes/hosts, backups de hoje, gráfico dos últimos 14
  dias, últimos backups, top clientes por hosts, blocos RPKI/IRR inválidos — escopada aos clientes
  da própria instância via `Cliente.objects.visiveis_para(user)`. Consultor e todos os seus
  Operadores veem os mesmos números. Reaproveita o template `quadro_geral.html` (parametrizado)
  em vez de duplicar HTML. Login e o botão "Dashboard" do menu agora levam Consultor/Operador
  direto pra esse painel. Detalhes na
  [Sessão 17 do SISTEMA.md](SISTEMA.md#sessão-17--dashboard-da-instância-pra-consultor-e-operador).

---

## [Não publicado] — 2026-08-02 (Feat: Multi-tenant — papéis Consultor e Operador)

### Adicionado

- **Papéis Consultor e Operador**, além de Administrador e do portal do cliente final já existentes.
  Consultor cadastra e gerencia seus próprios clientes, isolados dos clientes de outros consultores;
  Operador é um funcionário do consultor (ou do admin) com acesso quase igual, exceto que não
  gerencia usuários nem escolhe ferramentas da instância. `is_staff` não mudou de significado —
  Consultor/Operador continuam `is_staff=False`, o que já os exclui automaticamente de
  Financeiro/Atendimento/Wiki/dashboards administrativos sem precisar tocar nesses apps.
- Modelos novos: `usuario.Instancia` (a "conta" de um Consultor), `usuario.PerfilUsuario` (papel:
  admin/consultor/operador), `usuario.InstanciaFerramenta` (quais ferramentas do núcleo — acessos,
  backups, vpn, topologia, túneis, documentos, rpki/irr, monitoramento, hotspot, ipam, scripts, bgp,
  testes de rede, pesquisa LG, geolocalização IP, firmware — o Administrador liberou pra cada
  instância, default desabilitado). `Cliente.instancia` (FK nullable) +
  `Cliente.objects.visiveis_para(user)`.
- `usuario/perms.py` — ponto único de verdade pra papel e escopo de instância, usado pelos
  decorators e views do núcleo (`clientes`, `monitoramento`, `ipam`, `hotspot`, `bgp`, `scripts`,
  LG/GeoIP em `home`).
- Tela de gestão de usuários (`cadastrar_usuario.html`) ganhou seletor de 4 papéis no lugar do
  checkbox único `is_staff`, com checkboxes de `InstanciaFerramenta` pro Administrador liberar ao
  criar/editar um Consultor.
- Ver detalhamento completo (modelos, decorators, integração com o `UsuarioModulo` existente do
  portal do cliente) na [Sessão 16 do SISTEMA.md](SISTEMA.md#sessão-16--multi-tenant-consultor-e-operador).

### Corrigido

- Busca de cliente do menu (`buscar_clientes_chamado`) listava clientes de outras instâncias nos
  resultados (o clique já era bloqueado, mas a lista não deveria nem mostrar o nome).
- Endpoints do IPAM identificados só por objeto (`vlan_id`/`prefixo_id`/`subrede_id`/`ip_id`/
  `vpn_id`) não validavam posse do cliente — um Consultor/Operador com IPAM liberado podia mutar
  registros de outra instância adivinhando o id.
- Aba/ferramenta não liberada pra instância (ex.: Hotspot) continuava aparecendo tanto pro
  Consultor quanto pro cliente final que ele cadastrou — o portal do cliente não tinha teto nenhum
  da instância do Consultor dono do cliente.
- Wiki não tinha nenhum controle de `is_staff` (reachable por qualquer usuário autenticado);
  adicionado `@admin_required` nas 12 views.

---

## [Não publicado] — 2026-08-02 (Feat: Automação BGP — execução em modo trial)

### Adicionado

- **Modo trial (commit temporário com rollback automático)**: todo modal de confirmação ganhou dois
  botões — "▶ Executar em modo trial" e "▶ Executar sem trial" — mais um campo numérico pra duração
  do trial (segundos, default 60). Trial troca o commit final pelo mecanismo nativo de cada
  fabricante: Huawei `commit trial N`, Juniper `commit confirmed N` (convertido pra minutos,
  arredondado pra cima) — a mudança reverte sozinha se ninguém confirmar depois, útil pra testar o
  efeito de uma mudança arriscada (ex: desativar sessão upstream) com rede de segurança.
- Cisco/Datacom e Mikrotik **não suportam trial** (`clientes/bgp_actions.py::
  validar_trial_suportado`, recusa antes de conectar no equipamento) — decidido com o usuário via
  pergunta explícita: IOS clássico não tem candidate-config, o único rollback temporizado possível
  seria agendar `reload in N` (reboot do equipamento INTEIRO), risco desproporcional; RouterOS só
  tem "safe mode" (reverte no disconnect da sessão, não por tempo), incompatível com o modelo
  conecta→executa→desconecta desta automação.
- Quando `trial=True`, a atualização otimista do painel (`aplicar_efeito_localmente`) é **pulada** —
  marcar como permanente uma mudança que reverte sozinha seria enganoso, já que a automação não sabe
  quando o rollback automático do equipamento efetivamente acontece.
- Validado com 89 combinações reais (sessão × prefixo, todos os 4 fabricantes) comparando
  `trial=True`/`trial=False` a partir do mesmo estado original — zero discrepâncias.

---

## [Não publicado] — 2026-08-02 (Simplificação: Ver tráfego mostra só o gráfico)

### Modificado

- **Removido o terminal xterm.js embutido do modal "Ver tráfego"** — pedido do usuário ("a tela do
  comando não precisa"). O gráfico já é a única saída exibida; a conexão WebSocket continua a mesma
  (`ws/ssh/`, `independente: true`), só que o texto recebido vai direto pro parser do gráfico em vez
  de também ser escrito num terminal visual. Removidos os assets de xterm.js
  (`xterm.min.js`/`.css`, `xterm-addon-fit`, `xterm-addon-canvas`) da página, já que não são mais
  usados em lugar nenhum dela — só `chart.umd.min.js` continua carregado.

---

## [Não publicado] — 2026-08-02 (Fix + Feat: Ver tráfego em tempo real — 2 bugs reais e gráfico ao vivo)

### Corrigido

- **Terminal de tráfego ficava em branco** — `xterm.css` base não define `width`/`height` em
  `.xterm`; sem essas regras (que `terminal.html` já tinha e eu esqueci de copiar) o terminal
  renderiza com 0px e some, mesmo recebendo dados.
- **Depois do fix acima, ficava travado em "Conectando…" pra sempre**, mesmo com o daphne
  confirmando SSH conectado nos logs — `consumers.py::send_output` manda a saída como frame
  **binário puro**; sem `socket.binaryType = 'arraybuffer'` (também esquecido), o navegador usa
  `'blob'` por padrão, `instanceof ArrayBuffer` dava falso pra toda saída, e caía num
  `JSON.parse(blob)` que estourava silenciosamente dentro do `onmessage`. `{type:'connected'}`
  (frame de texto) processava normal, mas nenhuma saída real (binária) jamais aparecia.

### Adicionado

- **Gráfico ao vivo no modal "Ver tráfego"**: pedido do usuário depois de confirmar que o texto
  bruto já funcionava. Reaproveita `chart.umd.min.js` (Chart.js, já vendorizado, mesma paleta/
  `_fmtBps` de `monitoramento/tab_monitoramento.html`). Capturei o formato real do
  `display counters rate interface X | refresh 1` direto do equipamento antes de escrever o parser
  — ao contrário do que a doc anterior presumia, o Huawei **não usa ANSI** pra redesenhar a tela,
  cada ciclo vem delimitado em texto puro (`---- (Refreshed at ...) ----` ... `---- (Finish) ----`).
  Uma regex extrai `Octets(bytes/s)` de Inbound/Outbound de cada ciclo completo (só processa depois
  do `(Finish)`, evitando cortar um frame de WS parcial no meio), multiplica por 8 e plota
  Entrada/Saída em Mbps, até 60 pontos (~1 min de histórico).

---

## [Não publicado] — 2026-08-01 (Feat: Automação BGP — ver tráfego em tempo real, Huawei)

### Adicionado

- **Identificação automática da interface de cada sessão BGP** (`clientes/bgp_matcher.py::
  identificar_interface`): acha a interface local cuja subnet contém o IP do peer (peers eBGP
  diretamente conectados ficam na mesma subnet do lado local) — vendor-agnóstica, mas só chamada
  hoje pra Huawei (`clientes/tasks.py::_atualizar_snapshot_bgp_de_acesso`), populando
  `sessao['interface']` no snapshot. Validado contra os 53 `BgpSnapshot` reais (229 sessões Huawei):
  114 identificadas, 115 sem match (peers iBGP via loopback/IGP ou IPv6, corretamente não
  adivinhados) — zero erros.
- **Botão "📶 Ver tráfego"** por sessão (quando a interface foi identificada): abre um modal com
  terminal embutido (xterm.js, mesmos assets já usados em `terminal.html`) conectado ao MESMO
  WebSocket do terminal SSH normal (`ws/ssh/`) — sem endpoint HTTP novo, sem mudança em
  `consumers.py`. Conecta com `independente: true` (não entra numa sessão compartilhada de outro
  operador) e roda `display counters rate interface {interface} | refresh 1`, que atualiza sozinho
  a cada segundo. Ctrl+C automático ao fechar o modal, antes de desconectar. Terminal
  somente-leitura, sem registro de auditoria (leitura pura, mesmo padrão do "Atualizar agora").

---

## [Não publicado] — 2026-08-01 (Fix: Automação BGP — modal de "anunciar prefixo novo" sem scroll)

### Corrigido

- **Modal "➕ Anunciar prefixo novo" não rolava com uma lista grande de prefix-lists** — em
  equipamentos com muitas cadastradas (ex: 20+), a lista de candidatas simplesmente esticava o modal
  pra fora da tela, sem barra de rolagem, cortando o conteúdo. `.modal` ganhou
  `max-height: calc(100vh - 32px)` + `overflow-y: auto` (afeta todos os modais da tela, sem risco —
  os outros são curtos o bastante pra nunca precisar rolar). O campo de busca (`#naBusca`) ficou
  `position: sticky` no topo, então continua visível enquanto a lista rola por baixo dele.

---

## [Não publicado] — 2026-08-01 (Fix: Automação BGP — painel não refletia ação recém-executada)

### Corrigido

- **Painel continuava mostrando um prefixo como anunciado depois de rodar "Parar de anunciar" nele**
  (reportado com screenshot real: `179.0.110.0/24` continuava na tabela mesmo depois da ação real ter
  sido executada com sucesso no equipamento). Causa: `BgpSnapshot.dados` só é reescrito pela rotina
  noturna ou pelo botão "Atualizar agora" (que relê o ÚLTIMO BACKUP salvo — que não muda só porque
  uma ação foi executada, precisa de um backup novo do equipamento). O painel ficava mostrando o
  estado de ANTES da ação até o próximo backup real.
- Adicionado `clientes/bgp_actions.py::aplicar_efeito_localmente(vendor, dados, tipo, nome_sessao,
  alvo, params)`: depois de qualquer ação real (`preview=false`) bem-sucedida, atualiza o mesmo dict
  `dados` (sessão habilitada/desabilitada, prepend do termo responsável, termo vira `reject` no
  "parar de anunciar", termo novo inserido no "anunciar prefixo novo") e recalcula
  `dados['anuncios'][sessao]` via `simular_anuncios` — grava de volta no `BgpSnapshot` antes de
  responder. É uma aproximação otimista (assume que o comando fez o que a mesma lógica que o gerou
  previu); o próximo backup real sempre corrige qualquer divergência. Nunca derruba a resposta de
  sucesso já obtida do equipamento se a atualização local falhar.
- Bug pego durante a implementação (não em produção): a primeira versão do "anunciar prefixo novo"
  local inseria o termo novo com `ordem = max(ordem existente) + 1` — quebrava quando o node/termo
  catch-all final já tinha a maior `ordem` (ex: Huawei `deny node 2000` tem `ordem=2000`), colocando
  o termo novo DEPOIS do catch-all na simulação e fazendo o prefixo nunca aparecer como anunciado.
  Corrigido pra sempre inserir com `ordem` menor que a de qualquer termo catch-all existente.

Validado com 9802 combinações (toggle/prepend/parar/novo_anuncio) contra os 53 `BgpSnapshot` reais —
zero erros inesperados. Testado também o fluxo HTTP completo (view real, execução do equipamento
mockada) confirmando que o prefixo some da tabela de anunciados no mesmo request.

- **Regressão pega em produção logo depois do fix acima**: "Atualizar agora" relê o backup mais
  recente já salvo em disco e reescreve `BgpSnapshot.dados` do zero — se nenhum backup NOVO foi
  tirado desde a ação real (backup ainda não capturou a mudança no equipamento), isso sobrescrevia a
  atualização otimista de volta pro estado de ANTES da ação, exatamente o problema que o fix acima
  deveria ter resolvido. Reproduzido com um caso real: ação `parar_anuncio` bem-sucedida em
  `179.0.110.0/24`, seguida de "Atualizar agora" 3 minutos depois — reverteu, porque o backup em
  disco (`BDR_20260801_022110.txt`) ainda era o mesmo de antes da ação.
- `clientes/tasks.py::_atualizar_snapshot_bgp_de_acesso` ganhou um resultado novo, `'sem_novidade'`:
  se o backup mais recente encontrado é o MESMO já usado pelo `BgpSnapshot` atual (mesmo
  `backup_log_id`) e o snapshot não está em erro, não reprocessa nada — preserva o `dados` atual
  (com qualquer atualização otimista já aplicada) em vez de sobrescrever. Vale tanto pro botão
  "Atualizar agora" quanto pra rotina noturna (mesma função, mesmo risco). `bgp_views.py::
  bgp_atualizar_snapshot` trata `sem_novidade` como sucesso (não erro); frontend mostra um tooltip
  discreto no badge em vez de alterar o comportamento.

---

## [Não publicado] — 2026-08-01 (Feat: Automação BGP — atualizar sob demanda, communities, anunciar prefixo novo)

### Adicionado

- **Botão "Atualizar agora"** (`clientes/tasks.py`, `clientes/bgp_views.py`): `atualizar_snapshots_bgp`
  refatorada — o trabalho de um Acesso virou `_atualizar_snapshot_bgp_de_acesso`, reutilizada pela
  rotina noturna (loop) e por um botão novo (`POST /clientes/bgp/<id>/atualizar/`) que refaz a
  extração+simulação de um host na hora, síncrono, sem esperar a próxima rodada das 02:45.
- **Communities cadastráveis por sessão** (`BgpCommunity`, migration `0097`;
  `clientes/bgp_actions.py::comandos_aplicar_community`): cadastro manual (rótulo + valor) por
  sessão/upstream, com botão "Usar community" que aplica num anúncio. Huawei
  (`apply community ... additive`) e Juniper (`policy-options community` nomeada, sempre por nome)
  confirmados em backup real; Mikrotik v6 confirmado (`append-bgp-communities=`); Mikrotik v7
  recusado (sem evidência de `set` de community no dialeto de script); Cisco/Datacom implementado
  como best-effort (`set community ... additive`, sintaxe IOS padrão-de-mercado, mas zero
  ocorrências reais em 38 backups Cisco deste ambiente).
- **Anunciar prefixo novo via varredura de prefix-lists** (`clientes/bgp_matcher.py::escanear_prefix_lists`,
  `clientes/bgp_actions.py::comandos_novo_anuncio`, endpoint `POST /clientes/bgp/<id>/escanear-prefixo/`):
  dado um prefixo ainda não anunciado, varre as prefix-lists já usadas pela export policy da sessão,
  diz se já bateria em alguma (nada a fazer) ou lista candidatas pra adicionar uma entrada nova — sem
  mexer na route-policy/term. Implementado pros 4 fabricantes; Mikrotik usa um mecanismo diferente
  (insere regra `accept` direto na chain de export, por não ter prefix-list nomeada separada);
  Juniper recusa se a candidata for um route-filter sintético embutido no term, não uma prefix-list
  de verdade. `parse_huawei` ganhou `index` nas entradas de `ip ip-prefix` (paridade com o `seq` que
  o Cisco já tinha) — necessário pra calcular o próximo índice livre.

Validado contra os 53 `BgpSnapshot` reais de produção existentes (todos os 4 fabricantes) nos 4
endpoints novos — ver [docs/bgp_automacao.md](docs/bgp_automacao.md).

### Corrigido

- **"Parar de anunciar" no Huawei usava `undo network` (global) mesmo quando o prefixo era
  controlado por route-policy** (`clientes/bgp_actions.py::comandos_parar_anuncio`): reportado com
  um caso real (`RP-UPSTREAM-MEGASNET-V4-OUT` node 10 → `if-match ip-prefix PL-179.0.110.0/24`) —
  o comando antigo (`undo network 179.0.110.0 255.255.255.0`) desliga a origem BGP daquela rede pra
  **todas** as sessões do equipamento, não só a sessão em questão. Agora a ação troca o modo do
  node responsável pelo match, de `permit` pra `deny`, dentro do route-policy de export DESSA
  sessão (`route-policy NOME deny node N`), mantendo o mesmo node/if-match/apply — escopado ao
  peer, sem editar a prefix-list (que pode ser um objeto compartilhado por outro node/policy).
  `undo network` (global) só entra como último recurso, quando o prefixo não é controlado por
  nenhuma route-policy.
- **Mesmo problema confirmado no Cisco/Datacom**: a ação inseria um `deny` direto na prefix-list
  (`ip prefix-list PL seq N deny PREFIXO`) — só que prefix-lists de prefixo próprio são reaproveitadas
  por vários route-maps/peers ao mesmo tempo (confirmado em backup real: `PL-ORIGIN-45.71.73.0_24`
  em `cliente_8/acesso_348` está referenciada em 3 route-maps OUT diferentes ao mesmo tempo — mesmo
  prefixo anunciado a 3 upstreams). Editar a lista pararia de anunciar nos três peers. Corrigido pro
  mesmo padrão do Huawei: insere um `deny` novo dentro do route-map de export DESSA sessão (mesma
  prefix-list como match, mas escopado a esse route-map), num seq menor que o `permit` existente —
  os outros route-maps que também usam a mesma lista continuam intocados.
- **"Anunciar prefixo novo" também editava uma prefix-list compartilhável, mesma classe de bug**
  (`clientes/bgp_actions.py::comandos_novo_anuncio`): a versão original adicionava uma entrada nova
  numa prefix-list já usada pela sessão (`ip ip-prefix LISTA index N permit ...`) — se essa lista
  também fosse referenciada por OUTRA sessão, o prefixo novo passaria a ser anunciado por ela também.
  Redesenhado: agora escolhe uma prefix-list **já existente** no equipamento (sem editá-la) e cria um
  **node/termo/entrada de route-map NOVO**, exclusivo da export policy dessa sessão, que só faz
  `if-match`/`match` nela (`route-policy NOME permit node N` + `if-match ip-prefix LISTA` no Huawei;
  `route-map NOME permit N` + `match ip address prefix-list LISTA` no Cisco/Datacom; novo `term` +
  `insert ... before` no Juniper, pra garantir a posição antes de um catch-all — Junos avalia terms
  pela ordem de definição, não pelo nome). `bgp_matcher.py::escanear_prefix_lists` virou
  `listar_prefix_lists`: agora lista TODAS as prefix-lists do equipamento (não só as já usadas pela
  sessão), sem pedir prefixo algum — o endpoint `POST /clientes/bgp/<id>/escanear-prefixo/` deixou de
  aceitar `prefixo`. UI ganhou um campo de busca no modal (útil com dezenas de prefix-lists por
  equipamento) e marca as já anunciadas nessa sessão como desabilitadas. Mikrotik é a única exceção,
  continua digitando o prefixo direto (não tem prefix-list nomeada separada).

Reverificado contra os 53 `BgpSnapshot` reais (todos os 4 fabricantes) — nenhum erro inesperado em
4716 combinações sessão×prefix-list testadas pro "anunciar prefixo novo".

---

## [Não publicado] — 2026-07-31 (Feat: Automação BGP)

### Adicionado

- **Automação BGP** (`clientes/backup_parser.py`, `clientes/bgp_matcher.py`, `clientes/bgp_actions.py`,
  `clientes/bgp_views.py`, `clientes/tasks.py` — `atualizar_snapshots_bgp`; nova página
  `/clientes/bgp/<acesso_id>/`, staff-only): a partir do backup mais recente de cada host, monta a
  estrutura de sessões BGP/prefix-lists/route-policies (Mikrotik RouterOS 6 e 7, Huawei, Cisco/
  Datacom, Juniper) e **simula de verdade** — não só lista — quais prefixos cada sessão está
  anunciando agora, com quantos prepends. Botões pra ativar/desativar uma sessão, adicionar prepend
  e parar de anunciar um prefixo, cada um com preview dos comandos reais antes de confirmar a
  execução no equipamento. Snapshot recalculado toda madrugada (02:45, depois do backup e do
  snapshot de conhecimento do Agent NOC) e persistido em `BgpSnapshot`; toda ação fica auditada em
  `AcaoBgp`. Reaproveita a conexão Netmiko já usada pelo Painel de Scripts
  (`script_views.py::_conectar_script`), só adicionando Juniper ao `DEVICE_TYPES` e tratamento de
  `commit()` explícito (nenhum outro fluxo do projeto chamava commit no driver Juniper antes).
  Validado ponta a ponta contra backups reais dos 4 fabricantes (não dados sintéticos) antes de
  entrar em produção — ver [docs/bgp_automacao.md](docs/bgp_automacao.md).

### Corrigido

- **Ações BGP no Huawei não eram aplicadas de verdade** (`clientes/bgp_actions.py`): reportado em
  produção — um `apply as-path ... additive` real rodou sem erro nenhum (prompt `[~...]` →
  `[*...]`, indicando mudança pendente), mas nunca foi commitado. O driver Netmiko `huawei_vrpv8`
  (usado por todo equipamento Huawei deste projeto) tem o mesmo modelo de config candidata/commit
  do Juniper — a versão inicial só tratava isso pro Juniper. Corrigido adicionando `'huawei'` a
  `_PRECISA_COMMIT`; `comandos_toggle_sessao`/`comandos_prepend`/`comandos_parar_anuncio` do Huawei
  agora incluem `'commit'` no preview/auditoria (filtrado antes do `send_config_set` pra não
  duplicar o commit — a execução real usa `conn.commit()`, não o texto literal).

### Adicionado (2)

- **Edição do comando antes de confirmar a ação BGP** (`clientes/bgp_views.py`,
  `clientes/templates/bgp_automacao.html`): o textarea do modal de confirmação passou a ser
  editável — dá pra ajustar o comando gerado automaticamente antes de enviar (ex: trocar o ASN
  usado no prepend por um diferente do AS local da sessão). `POST .../acao/` com `preview=false`
  agora aceita `comandos` (lista de strings) e usa exatamente esse texto em vez de gerar de novo;
  sem esse campo, cai de volta pra geração automática (comportamento anterior inalterado).

### Adicionado (3)

- **Stepper de quantidade no prepend** (`clientes/templates/bgp_automacao.html`): cada prefixo
  anunciado ganhou um contador `−`/`+` (1 a 20) ao lado do botão "Prepend" — dá pra adicionar mais
  de um prepend numa ação só, sem clicar repetidamente. O backend já aceitava `delta` arbitrário; só
  a UI estava fixa em `+1`.
- **Suporte a `fake-as` (Huawei) no prepend** (`clientes/backup_parser.py::parse_huawei`,
  `clientes/bgp_actions.py`): reportado em produção — quando um peer Huawei tem `peer IP fake-as N`
  configurado, o roteador se apresenta com o AS `N` só pra esse peer, e o AS_PATH que esse peer
  enxerga já usa `N`, não o AS real do `bgp <ASN>`. `parse_huawei` agora extrai `peer.fake_as` e
  calcula `peer.prepend_as = fake_as or as_local`; `comandos_prepend` prependa `prepend_as` em vez
  do AS real quando houver `fake-as` configurado (fallback automático pros outros fabricantes, que
  não têm esse campo). Validado contra backup real com `fake-as 271699` ≠ AS real `266550`.

---

## [Não publicado] — 2026-07-31 (Feat: Terminal Compartilhado + Link Externo)

### Adicionado

- **Terminal compartilhado (opt-in)** (`clientes/consumers.py` — `_SharedTerminalSession`,
  `_TerminalSessionRegistry`; `clientes/templates/terminal.html` — botão 🔗 Compartilhar): usuário
  conectado a um `Acesso` pode compartilhar sua sessão viva; outro usuário autorizado sobre o mesmo
  host, ao abrir o terminal, entra na mesma conexão física (mesmo shell) em vez de abrir a sua
  própria — vê o output em tempo real e digita junto. Se quem compartilhou sai, a conexão real com
  o equipamento continua viva para quem ainda está assistindo; só é fechada quando o último
  espectador sai. Ver [docs/terminal_ssh.md](docs/terminal_ssh.md#terminal-compartilhado-opt-in--adicionado-em-2026-07-31).
- **Link externo temporário para suporte** (`clientes/models.py` — `TerminalLinkExterno`;
  `clientes/consumers.py` — `TerminalLinkExternoConsumer`, rota `ws/ssh-link/`; nova página pública
  `/clientes/terminal/link/<uuid>/`, sem login): a partir de uma sessão compartilhada, gera um link
  com expiração configurável (15/30/60/120 min) para alguém de fora do CRM (ex: suporte de
  fabricante) acessar aquele terminal — leitura e escrita, como um espectador comum. Autorização
  100% pelo token (UUID); página isolada, sem sidebar de hosts nem qualquer outra parte do CRM;
  expira sozinho ou pode ser revogado manualmente antes da hora. `AcessoSessao` ganhou FK
  `link_externo` para auditoria (migration `0095`). Ver
  [docs/terminal_ssh.md](docs/terminal_ssh.md#link-externo--compartilhar-terminal-sem-login-adicionado-em-2026-07-31).

### Corrigido

- **Lacuna de autorização em `conectar_acesso()`** (`clientes/consumers.py`): não validava se o
  usuário autenticado tinha permissão sobre o `acesso_id` recebido do frontend — qualquer usuário
  autenticado podia abrir o terminal de qualquer host cadastrado, de qualquer cliente, bastando
  descobrir/adivinhar o ID. Adicionado `_usuario_pode_acessar()` (mesma regra de
  `listar_acessos_terminal`), chamado em toda conexão, compartilhada ou não.

---

## [Não publicado] — 2026-07-30 (Feat: Geofeed por Empresa — Fix LACNIC "prefixo não contido no bloco")

### Adicionado

- **Geofeed por empresa** (`clientes/models.py` — `GeofeedBloco.empresa`/`empresa_slug`; migration
  `0094_geofeed_bloco_empresa`; `home/views.py` — `geo_geofeed_csv_empresa`; nova rota
  `/homeferramentas/geo/geofeed/<empresa_slug>.csv`): o `geofeed.csv` global mistura blocos de
  empresas diferentes, e o LACNIC rejeita a URL cadastrada por uma empresa se qualquer linha do
  CSV pertencer a outro dono (`Prefixo IP do CSV de Geofeed não está contido no bloco original`).
  Cada empresa agora tem sua própria URL filtrada. UI em `geo_consulta.html`: coluna Empresa na
  tabela de blocos + seletor que troca a URL/preview exibidos. A rota antiga (`/geofeed.csv`, todos
  os blocos) continua existindo só para conferência interna — não deve mais ser cadastrada em RIR.

### Corrigido

- **Dados incorretos no Geofeed, achados via WHOIS**: dos 6 blocos cadastrados, 4
  (`186.65.76-79.0/24`) marcados como `empresa="INFORLIMA"` (dono real, AS272418); 1
  (`2804:57b0:efe0::/44`) marcado como `empresa="JMA Provedor"` (pertence ao `/32` da JMA, AS268080,
  não à INFORLIMA); 1 (`38.210.126.0/24`) desativado (`ativo=False`) por não estar alocado a
  ninguém no LACNIC. Ver `docs/GEOLOCALIZACAO_IP.md`.

---

## [Não publicado] — 2026-07-30 (Fix: LACNIC Rejeitando o Geofeed — Estado por Extenso)

### Corrigido

- **Geofeed rejeitado pela LACNIC com "CSV de Geofeed inválido (linha 6)"** (`home/views.py` —
  `_geo_regiao_iso`): blocos cadastrados com o estado por extenso (ex: "Bahia", "Rio de Janeiro")
  não eram convertidos para ISO 3166-2 (`BR-BA`, `BR-RJ`) — só siglas prontas eram reconhecidas.
  Adicionado mapa `_BR_UF_POR_NOME` (estado sem acento → sigla) como fallback na conversão. CSV
  também passou a usar quebra de linha CRLF conforme RFC 4180/8805. Esse fix já existia numa
  branch separada de uma sessão anterior e nunca tinha sido mesclado no `main` em produção — só
  aplicado agora (cherry-pick `007cee947`).
- **Bloco `186.65.78.0/24` com cidade inválida**: campo Cidade estava preenchido com o próprio
  prefixo IP (erro de digitação) — limpo diretamente no banco (`GeofeedBloco`), pois causaria
  rejeição na linha seguinte assim que a linha do Region fosse aceita. Ver `docs/GEOLOCALIZACAO_IP.md`.

---

## [Não publicado] — 2026-07-30 (Fix: Autofill do Chrome nos Campos de Pesquisa)

### Corrigido

- **Chrome preenchendo/sugerindo login automaticamente no campo de pesquisa** (`clientes/templates/listar.html`):
  os campos de busca da aba Acessos (`filtro-acessos-input`) e de Backups (`pesquisaBackup`) não
  tinham `autocomplete="off"` nem `name`, e o navegador os reconhecia como campo de login,
  exibindo sugestões de senhas salvas (ex: relatado em produção com a senha da "greentelecom").
  Adicionado `autocomplete="off"` e `name` dedicado nos dois campos.
- **Causa raiz do login salvo indevidamente pelo Chrome** (`clientes/templates/listar.html`,
  `templates/modal_acessos.html`): o formulário de cadastro/edição de Túnel Proxy tinha um par
  "Usuário" + "Senha" sem nenhum atributo de autocomplete — padrão que faz o navegador oferecer
  "salvar senha?" e gravar como login do site. Mesmo ajuste aplicado aos campos "Usuário" dos
  modais de Acesso/VPN (`autocomplete="off"` no usuário, `autocomplete="new-password"` na senha).
  Ver `docs/frontend_acessos.md`.

### Observado (não é bug)

- Widget do Cloudflare Turnstile no login passando sem exigir clique: comportamento esperado do
  modo "Managed" para sessões que não parecem suspeitas. A validação real continua no backend
  via `siteverify` (`usuario/views.py` — `_verificar_turnstile`).

---

## [Não publicado] — 2026-07-29 (Exportação de Senhas: TXT + fix de corte no PDF)

### Adicionado

- **Exportação de senhas em .txt** (`clientes/views.py` — `exportar_senhas_txt`, rota
  `/clientes/<id>/senhas/txt/`): mesma regra de permissão (`is_superuser`) e parâmetro `?root=`
  do PDF, gerando um arquivo de texto plano com um bloco por acesso. Novas opções no dropdown
  "Exportar Senhas" em `listar.html`. Ver `docs/frontend_acessos.md`.

### Corrigido

- **PDF de senhas cortando nas laterais / nomes não aparecendo** (`clientes/views.py` —
  `exportar_senhas_pdf`): o modo "Sem Senha Root" usava A4 retrato (18cm úteis) com colunas
  somando 22,5cm — a tabela ultrapassava a borda direita da página e o ReportLab cortava o
  conteúdo fora da área visível. Os dois modos (com/sem root) agora usam A4 paisagem (26,7cm
  úteis) com larguras de coluna recalculadas para caber com folga. Ver `docs/frontend_acessos.md`.

---

## [Não publicado] — 2026-07-27 (Correções: KEX SSH do Backup, WhatsApp Nono Dígito, Timeout RPKI)

### Corrigido

- **KEX SSH do backup restrito ao ZTE** (`clientes/views.py` — `realizar_backup`): o disable de
  `group-exchange-sha256/sha1`/`group16-sha512`/`group18-sha512` (pensado só pra CPU embarcada
  fraca de OLTs ZTE) era aplicado pra **todos** os fabricantes. Um Huawei NE8000 M8 só oferece
  `group-exchange-sha256` como KEX — desabilitar geral zerava o KEX em comum e o backup falhava
  com `Incompatible ssh peer (no acceptable kex algorithm)`. Restrito à flag `is_zte`. Ver
  `docs/backup_automatico.md`.
- **Cobrança WhatsApp com número BR sem o nono dígito** (`financeiro/whatsapp.py`,
  `atendimento/services.py`): números de celular BR podem existir no WhatsApp com ou sem o 9º
  dígito (contas antigas/portadas) e a Evolution API rejeitava com 400 `exists: false` sem nenhuma
  tentativa de variante. `_normalizar_telefone()` ainda rejeitava de propósito (`None`) o formato
  de 8 dígitos, bloqueando o número correto antes mesmo do envio. Agora o envio tenta
  automaticamente a variante alternada do 9º dígito. Ver `docs/FINANCEIRO.md`.
- **Timeout do RIPE Stat pulava o fallback RPKI** (`clientes/views.py` — `validar_rpki`): timeout
  na fonte primária (RIPE Stat) retornava erro na hora em vez de cair no fallback Cloudflare RPKI
  que já existe no código — um timeout pontual bastava pra marcar o bloco como erro sem tentar a
  segunda fonte. Ver `docs/RPKI_IRR.md` (novo).

---

## [Não publicado] — 2026-07-26 (Geolocalização de IP — Múltiplos Blocos/Localizações no Geofeed)

### Adicionado

- **Model `GeofeedBloco`** (`clientes/models.py`): fonte única de verdade do `geofeed.csv` público
  (RFC 8805) — antes o arquivo era montado deduplicando por prefixo dentro do histórico
  `CorrecaoGeoIP` (registro de solicitações de correção), o que era frágil e não permitia editar
  ou remover um bloco já publicado. Migrações `0092_geofeed_bloco` (cria a tabela) e
  `0093_geofeed_bloco_migrar_historico` (popula a partir do prefixo mais recente de cada
  `CorrecaoGeoIP`, sem perder o conteúdo já publicado no deploy).
- **Card "Blocos do Geofeed"** (`home/templates/geo_consulta.html`): tabela editável na tela de
  Geolocalização de IP com botão "+ Adicionar bloco" — cadastra quantos prefixos/localizações
  forem necessários (Prefixo, País, Região, Cidade, Postal Code), cada linha com salvar/remover
  independentes. Antes só era possível publicar 1 bloco por vez, repetindo manualmente todo o
  fluxo de busca + modal de correção para cada prefixo.
- **Endpoints** (`home/views.py`/`home/urls.py`): `geo_blocos_listar` (GET), `geo_blocos_salvar`
  (POST — aceita lista de blocos em uma única requisição) e `geo_blocos_excluir` (POST).
- **Coluna Postal-Code do RFC 8805** (`Prefix,Country,Region,City,Postal-Code`): antes sempre
  vazia — o formato agora inclui o campo quando informado no cadastro de blocos.
- `geo_atualizar` (fluxo de correção via busca de 1 IP, inalterado na UI) agora também grava em
  `GeofeedBloco`, mantendo as duas formas de cadastro na mesma fonte de verdade.

Ver `docs/GEOLOCALIZACAO_IP.md` para detalhes.

---

## [Não publicado] — 2026-07-24 (Hotspot — Cor do Painel/Texto e Tela de Sucesso)

### Adicionado

- **Cor do painel e cor do texto do formulário do hotspot** (`clientes/models.py`,
  `clientes/hotspot_views.py`, `clientes/templates/listar.html`): antes só a cor dos botões e
  do fundo da página eram customizáveis — o card de login em si tinha fundo escuro fixo e texto
  branco fixo, ficando ilegível em painéis claros. Dois campos novos em `HotspotConfig`
  (`cor_painel`, `cor_texto`) com seletor de cor na aba Hotspot, aplicados ao card de login e à
  tela de sucesso. Migrações `0089_merge_20260724_1552` (resolve conflito pré-existente no
  grafo de migrações do app `clientes`), `0090_hotspotconfig_cor_painel`,
  `0091_hotspotconfig_cor_texto`.
- **Tela de sucesso pós-conexão redesenhada** (`clientes/hotspot_views.py::_sucesso_page_html`):
  a tela exibida entre o envio do formulário e a liberação da internet — antes só um spinner
  sobre fundo liso — agora reaproveita a identidade visual do portal (logo, cores, painel),
  com ícone de check animado e saudação com o nome do lead. Mantém o redirect automático (agora
  em 2200ms) e o link de fallback para quando o redirect demora.

Ver `docs/HOTSPOT_CAPTIVE_PORTAL.md` para detalhes de cada item.

---

## [Não publicado] — 2026-07-20 (Editor de Topologia — Design e Efeitos Visuais)

### Adicionado

- **Passe de design completo no editor de Topologia** (`clientes/templates/topologia_editor.html`,
  `static/js/topo_main.js`, `static/js/topo_engine.js`): toolbar com sombra e botão "Salvar" em
  destaque, paleta de dispositivos agrupada por categoria (Rede/Core, Acesso/FTTH, Servidores,
  Outros, Anotações), grid de fundo "blueprint" (pontos + linhas a cada 100px), sheen sutil nos
  nodes, painel de propriedades com transições suaves e campos com anel de foco, nova legenda de
  interfaces (botão "Legenda" na toolbar) e dica de canvas vazio. Puramente visual/aditivo — não
  muda o `dados_json` salvo nem o comportamento de nenhuma ação existente.
- **Ícones de Roteador e Switch redesenhados** (`topo_engine.js`): roteador agora é um círculo
  com 4 setas retas apontando pra fora (estilo AWS "VPC Router"/Cisco "Router"); switch virou uma
  caixa de hardware física com porta uplink redonda + 4 portas RJ45, sem mais setas de
  encaminhamento (uma primeira tentativa com setas de "exchange" foi refeita a pedido, por não
  bater com a referência visual real).
- **Efeitos animados:** brilho nos ícones dos nodes (mais forte no hover/seleção), anel pulsante
  em nodes vinculados a um Acesso do CRM (indica "equipamento real monitorado"), tráfego
  simulado nos links — tracejado correndo + 2 "pacotes" (`<circle>` com `<animateMotion>`)
  viajando do Lado A pro Lado B na velocidade proporcional ao tamanho do link. Botão "Efeitos"
  na toolbar (ligado por padrão) desliga tudo de uma vez para topologias muito grandes.
- **IP de gerência em negrito** abaixo do nome de cada node, com o fundo do rótulo ligeiramente
  mais largo para não cortar IPs longos.

### Corrigido

- **Regressão no rótulo "Interface Lado A/B"**: a correção anterior (sessão passada) só afastava
  o *centro* do texto do node, sem considerar a própria largura — nomes de interface longos (ex.
  `ten-gigabit-ethernet 1/1/5`) ainda ficavam com metade do texto em cima do node em links
  horizontais. Corrigido somando `largura_do_rótulo/2` à distância mínima de afastamento.

Ver `docs/topologia.md` para detalhes de cada item.

---

## [Não publicado] — 2026-07-20 (Editor de Topologia, Backup)

### Adicionado

- **Sugestão de interface a partir do backup no editor de Topologia**
  (`clientes/views.py::interfaces_backup_acesso`, `static/js/topo_main.js`): os campos
  "Interface Lado A/B" do painel de propriedades do link agora são `<input list="...">` ligados
  a um `<datalist>` populado com os nomes de interface (+ descrição, quando o backup tiver) do
  backup mais recente do host em cada ponta do link. Sem backup do host, o campo continua texto
  livre normal, sem sugestões. Parser cobre MikroTik, Juniper e a sintaxe genérica
  Cisco/Huawei/Datacom/ZTE/HP/Dell/Extreme. Ver `docs/topologia.md`.
- **Troca manual do ícone do dispositivo** (`static/js/topo_main.js`): painel de propriedades do
  node ganhou seletor de Ícone/Tipo. Nodes importados do CRM ganham a flag `type_manual` ao ter
  o ícone trocado na mão, para a sincronização automática função→ícone não reverter a escolha do
  usuário na próxima reimportação/recarregamento — com botão para voltar ao modo automático. Ver
  `docs/topologia.md`.
- **Velocidades de interface 20/30/50 Gbps** no editor de Topologia (`static/js/topo_engine.js`).

### Corrigido

- **XSS armazenado no editor de Topologia** (`clientes/templates/topologia_editor.html`): o JSON
  da topologia era injetado no `<script>` de carregamento via `{{ dados_json|safe }}`, sem
  escape — texto livre salvo pelo usuário (ex. um nó "Texto/Legenda") podia fechar a tag
  `<script>` e executar JS arbitrário para quem abrisse aquela topologia depois. Corrigido para
  `JSON.parse("{{ dados_json|escapejs }}")`, mesmo padrão já usado em `topologia_drawio.html`.
- **Atalhos de teclado do editor de Topologia disparavam com foco em `<select>`**
  (`static/js/topo_main.js`): o guard só excluía `INPUT`/`TEXTAREA`; `Delete`/`Backspace` com um
  dropdown de propriedades focado apagava o nó/link selecionado sem intenção. Guard estendido
  para incluir `SELECT`.
- **Rótulo "Interface Lado A/B" escondido atrás do node em links curtos**
  (`static/js/topo_main.js`): posição calculada como % do comprimento do link caía dentro do
  raio visual do próprio node (desenhado por cima na camada SVG) em conexões curtas. Corrigido
  para distância fixa em pixels a partir da borda de cada node.
- **`FileNotFoundError` ao salvar backup de acesso com "/" no campo `tipo`**
  (`clientes/views.py::realizar_backup`): o nome do arquivo de backup só sanitizava espaços;
  `/` num `tipo` como `"BRAS/CGNAT/BORDA - JUNIPER"` virava separador de diretório inexistente
  no `os.path.join()`. Agora qualquer caractere fora de letras/números/`-`/`_` vira `_`. Afeta
  tanto o botão manual quanto o pipeline automático de backup. Ver `docs/backup_automatico.md`.

---

## [Não publicado] — 2026-07-20 (Auditoria de Acessos, Hotspot, Backup)

### Adicionado

- **Auditoria de Acessos** (`clientes/models.py`, `clientes/consumers.py`, `clientes/browser_vnc.py`,
  `clientes/winbox_vnc.py`, `clientes/views.py`, `clientes/admin.py`, `templates/modal_acessos.html`,
  migrações `0080`/`0081`): toda sessão SSH/Telnet/WinBox/WebFig passa a ser registrada —
  usuário do CRM, IP de origem, duração. Para SSH/Telnet grava comandos digitados
  (`AcessoComando`) e transcript completo da tela (ANSI removido). Para WinBox/WebFig via VNC
  grava a tela em `.mp4` via `ffmpeg`. Novo modal "Auditoria de Acessos" na aba de Acessos lista
  sessões, comandos e gravações. WebSocket dos consumers de terminal agora exige usuário
  autenticado (`code=4001` se anônimo). Ver `docs/AUDITORIA_ACESSOS.md`.

### Corrigido

- **Gravação de vídeo de sessões WinBox/WebFig às vezes ficava com 0 bytes**
  (`clientes/winbox_vnc.py`, `clientes/browser_vnc.py`): `stop()` podia ser chamado
  concorrentemente (thread de leitura do VNC + `disconnect()` do WebSocket), enviando dois
  `SIGTERM` ao `ffmpeg` em sequência — no segundo, o processo abortava sem finalizar o `.mp4`.
  Corrigido com trava (`threading.Lock`) tornando `stop()` idempotente. Ver `docs/winbox_vnc.md`.
- **Hotspot — `login.html` não aparecia em profiles recriados via SSH** (`clientes/hotspot_views.py`):
  o RouterOS resolve o `html-directory` do hotspot profile de forma inconsistente entre profiles
  (`<dir>` no profile `default`, `flash/<dir>` em profiles recriados via SSH). O CRM agora grava o
  `login.html` nos dois caminhos possíveis via SFTP e `/tool fetch`. Ver `docs/HOTSPOT_CAPTIVE_PORTAL.md`.
- **Hotspot — tela de status "Hi, guest!" aparecia em vez de liberar a navegação**
  (`clientes/hotspot_views.py`): quando `$(link-orig)` chegava vazio (caso comum, ver bug do
  `<meta refresh>` na sessão anterior), o `dst` do login ficava vazio e o RouterOS mostrava a
  tela de status. Corrigido com destino padrão por sistema operacional (detecção de captive
  portal nativa do Android/iOS/Windows), que fecha o mini-browser automaticamente. Ver
  `docs/HOTSPOT_CAPTIVE_PORTAL.md`.
- **Backup automático — detecção de fabricante falhava com modelo cadastrado errado**
  (`clientes/views.py::realizar_backup`): detecção usava só `modelo.nome`; passou a combinar
  `modelo.fabricante` + `modelo.nome` + `acesso.tipo`. Também adicionado
  `disabled_algorithms={'kex': [...]}` para evitar timeout de KEX em equipamentos ZTE durante o
  backup (mesmo problema já corrigido no terminal interativo). Ver `docs/backup_automatico.md`.

---

## [Não publicado] — 2026-06-16 (Agent NOC, Sala Virtual, Hotspot, Financeiro)

### Adicionado

- **API Key Claude individual por grupo WhatsApp** (`clientes/models.py`,
  `home/views.py`, `home/templates/agent_grupos.html`, `home/agent_engine.py`):
  cada grupo WhatsApp vinculado ao Agent NOC pode agora ter sua própria chave
  Anthropic, consumindo os créditos do próprio cliente em vez da chave global do
  sistema. Sem chave configurada, o agent fica em **silêncio total** naquele grupo
  (nenhuma mensagem de erro é enviada). Campo nunca exibe a chave real na UI — só o
  status configurada/não configurada — e o valor é mantido se o campo for deixado
  em branco ao salvar. Ver `docs/agent_noc.md`.

### Corrigido

- **Agent NOC não buscava sinal óptico em equipamentos Datacom (DmOS)**
  (`home/agent_engine.py`): o comando usado (`show interface <iface> transceiver`)
  não existe no DmOS; o correto é `show interface transceivers` (plural, sem
  interface). O agent agora executa esse comando automaticamente ao identificar uma
  interface física Datacom e filtra a saída para a interface relevante. Ver
  `docs/agent_noc.md`.
- **Sala Virtual de atendentes (WebRTC) — áudio cai sozinho após alguns minutos**
  (`atendimento/templates/atendimento/sala_virtual.html`): faltava o listener
  `onnegotiationneeded`, então a tentativa de recuperação via `restartIce()` nunca
  surtia efeito de fato. Implementado o padrão Perfect Negotiation (papéis
  polite/impolite determinísticos) e buffer de candidatos ICE recebidos antes da
  conexão estar pronta (corrige também o caso de "3 pessoas se ouvem, uma não" ao
  entrar várias pessoas ao mesmo tempo). Ver `docs/ATENDIMENTO.md`.
- **Hotspot — entrega do `login.html` ao MikroTik falhava** (`clientes/hotspot_views.py`):
  `/tool fetch` via HTTP falhava por DNS e depois por timeout de conexão em redes
  restritas; passou a usar SFTP pelo canal SSH já aberto, com fetch como fallback.
  Também corrigido `expected end of command` por falta de aspas em parâmetros
  RouterOS. Ver `docs/HOTSPOT_CAPTIVE_PORTAL.md`.
- **Alerta de cobrança via WhatsApp "não enviava"**: não era bug — a flag
  `ConfiguracaoFinanceira.wa_ativo` estava desativada (padrão de fábrica). A task
  agendada (`financeiro.tasks.enviar_alertas_whatsapp`, seg–sex 8:30) sempre rodava e
  sempre pulava silenciosamente.
- **Mensagem de cobrança de venda de equipamento não informava qual serviço**
  (`financeiro/models.py`, `financeiro/views.py`, `financeiro/whatsapp.py`): `Fatura`
  nunca teve de fato o campo M2M `vendas_equipamentos` que o código já tentava usar
  (`hasattr` sempre `False`), então a venda nunca era vinculada à fatura. Adicionado
  o campo (migração `0019_fatura_vendas_equipamentos`), corrigida a montagem da
  mensagem para incluir parcelas/data de início, e religadas retroativamente as 55
  faturas já existentes sem vínculo. Ver `docs/FINANCEIRO.md`.
- **Config do Agent NOC (API Key) não salvava — erro 500 silencioso**
  (`home/templates/agent_config.html`, `home/views.py`): localização pt-BR
  (`USE_L10N=True`) renderizava `0.2` como `0,2` no campo numérico de temperatura,
  invalidando o `<input type="number">` no navegador e quebrando o salvamento
  inteiro (incluindo a API Key) com `ValueError` no backend. Corrigido o
  template (`stringformat`) e tornado o backend resiliente a campos numéricos
  vazios. Ver `docs/agent_noc.md`.

---

## [Não publicado] — 2026-06-16 (VPN WireGuard — Isolamento por cliente)

### Corrigido

- **Conecta ISP perdeu acesso às redes internas após exclusão de outra VPN**
  (`clientes/vpn_manager.py`): `remover_peer()` apagava do kernel rotas
  (`ip route del <rede> dev wg0`) sem checar se **outro** cliente ainda
  dependia da mesma rota. Em 14/06, excluir a VPN do cliente 41 (Sartor
  Internet) apagou as rotas compartilhadas `10.0.0.0/8`, `172.16.0.0/12`,
  `192.168.0.0/16`, `198.18.0.0/15` em `wg0`, das quais Conecta ISP (e outros
  clientes legados) ainda dependiam — o túnel UDP continuava de pé, só o
  roteamento interno parou. `remover_peer()` agora verifica
  (`_outro_peer_usa_rede()`) se algum outro `VPNWireGuard` ativo ainda
  declara a mesma rede antes de remover a rota.
- Rotas compartilhadas de `wg0` restauradas manualmente e persistidas em
  `/etc/wireguard/wg0.conf`.

### Adicionado

- **Interfaces isoladas por cliente** (`clientes/vpn_manager.py`,
  `clientes/views.py`): toda VPN WireGuard criada a partir de agora ganha
  sua própria interface dedicada (`wg5`, `wg6`, ...; porta e `/30` próprios)
  em vez de compartilhar `wg0` — elimina por completo a classe de bug em que
  criar/excluir a VPN de um cliente afeta as rotas de outro. Novas funções:
  `alocar_proxima_interface()`, `criar_interface_isolada()`,
  `adicionar_peer_isolado()`, `remover_interface_isolada()`,
  `vpn_e_isolada()`. `gerar_script_mikrotik()` agora gera o script com a
  porta/sub-rede corretas conforme o tipo de interface do cliente.
  Clientes legados (ids 3, 7, 8, 9, todos em `wg0`) não foram migrados —
  migração requer reconfigurar o WireGuard em cada MikroTik remotamente,
  registrado como recomendação futura.
- **Documentação** (`docs/vpn_wireguard.md`): arquitetura, causa raiz do
  incidente, limitação conhecida de faixas amplas idênticas entre clientes,
  e guia de diagnóstico rápido de roteamento.

---

## [Não publicado] — 2026-06-13 (Monitor de Tráfego com Abas + Hotspot Captive Portal)

### Adicionado

- **Sistema de abas no Monitor de Tráfego**
  (`monitoramento/templates/monitoramento/tab_monitoramento.html`,
  `monitoramento/views.py`):
  A aba de monitoramento ganhou uma barra de abas independentes. Cada aba tem seu próprio
  conjunto de painéis de gráficos Zabbix. Funcionalidades:
  - Criar nova aba (botão "+ Nova aba") — abre automaticamente input de renomeação
  - Trocar de aba — destrói instâncias Chart.js anteriores para liberar memória/CPU
  - Renomear aba por duplo-clique no nome ou pelo menu de contexto (clique direito)
  - Fechar aba pelo botão × ou pelo menu de contexto; bloqueado quando há apenas 1 aba
  - Badge com contador de gráficos por aba
  - Persistência no banco no formato `{ "tabs": [...] }` com compatibilidade retroativa
    (formato antigo de lista plana é migrado automaticamente para aba "Geral")
  - Chave localStorage migrada de `grph_charts_v2_<id>` para `grph_tabs_v1_<id>`

- **Menu de contexto (clique direito) nas abas do Monitor de Tráfego**
  (`monitoramento/templates/monitoramento/tab_monitoramento.html`):
  Clique direito em qualquer aba exibe menu com "Renomear aba" e "Fechar aba".
  O menu é posicionado junto ao cursor, respeita os limites da janela e fecha ao clicar fora.

### Corrigido

- **Hotspot captive portal não redirecionava para login antes de liberar internet**
  (`clientes/hotspot_views.py`): Quatro causas raiz identificadas e corrigidas:

  1. **JS bloqueado em mini-browsers** — `_gerar_login_html` agora usa
     `<meta http-equiv="refresh">` como redirecionamento primário (funciona sem JS).
     O `window.location.replace()` é mantido como secundário e um link `<a>` como
     último recurso.

  2. **Injeção HTML via `&` em URLs** — `$(link-login)` e `$(link-orig)` do MikroTik
     contêm `&` que quebravam atributos `value="..."`. Corrigido com
     `html.escape(..., quote=True)` em todas as variáveis inseridas em HTML.

  3. **Mixed content bloqueava POST do formulário** — `scheme` estava hardcoded como
     `'http'`. Quando o portal era acessado via HTTPS, o browser bloqueava o POST.
     Corrigido com `scheme = 'https' if request.is_secure() else 'http'`.

  4. **`link` vazio quando meta-refresh era usado** — O redirect via `<meta>` não passa
     parâmetros na URL, deixando o campo `link` do POST vazio. Adicionado fallback:
     `raw_link = link if link else f'http://{h.gateway}/login'`.

### Documentação

- `docs/monitoramento.md` — Atualizado com sistema de abas, nova API, variáveis de estado
  e histórico de alterações
- `docs/HOTSPOT_CAPTIVE_PORTAL.md` — Criado: fluxo completo do captive portal, 4 bugs
  corrigidos, compatibilidade com mini-browsers, configuração nginx e walled garden
- `docs/INDEX.md` — Atualizado com sessão 3, novos arquivos e histórico

---

## [Não publicado] — 2026-06-03 (WinBox Web VNC — Correções)

### Corrigido

- **`WinboxVNCManager.__init__()` — parâmetros `width` e `height` faltando**
  (`clientes/winbox_vnc.py`): O consumer passava `width=` e `height=` ao construtor
  mas o `__init__` não declarava esses parâmetros, causando `NameError` e impedindo
  qualquer sessão WinBox de iniciar. Parâmetros adicionados com defaults `width=1366, height=768`.

- **WinBox abrindo minúsculo no browser** (`clientes/winbox_vnc.py`):
  Flag `-ncache 10` no x11vnc fazia o servidor reportar ao noVNC uma tela 10× mais alta
  que a real (ex: 1400×8000 em vez de 1400×800). O noVNC escalava todo o conteúdo para
  caber nessa altura virtual, fazendo o WinBox aparecer como um quadradinho minúsculo no
  topo da tela. Removidos os flags problemáticos: `-ncache`, `-noscr`, `-xrandr`, `-threads`,
  `-nowireframe`. x11vnc restaurado ao comando simples e estável.

- **`rfb.resizeSession = true` desmaximizando o WinBox** (`clientes/templates/winbox.html`):
  O noVNC com `resizeSession=true` enviava `SetDesktopSize` ao x11vnc após conectar,
  podendo causar resize do Xvfb e desmaximizar o WinBox. Definido como `false` pois
  o Xvfb já é criado com as dimensões exatas do viewport do usuário.

### Adicionado

- **Maximização via `xdotool`** (`clientes/winbox_vnc.py`):
  Após iniciar o WinBox, um processo background aguarda a janela aparecer
  (`xdotool search --sync --name 'WinBox'`) e a redimensiona para a resolução correta,
  servindo como fallback ao Openbox.

- **`xdotool` e `wmctrl`** instalados no servidor como dependências do WinBox VNC.

- **Documentação** (`docs/winbox_vnc.md`): Documentação técnica completa do módulo
  WinBox Web VNC, incluindo arquitetura, fluxo de inicialização, problemas conhecidos
  e como testar manualmente.

---

## [Não publicado] — 2026-06-02 (Notificações de Chamados em Aberto no CRM)

### Adicionado

- **Notificador global de chamados em aberto** (`templates/base.html`):
  Sistema de notificação em tempo real via WebSocket para usuários fora do módulo de
  atendimento (em páginas como Clientes, Financeiro, Monitoramento, etc.).
  Ao chegar um novo chamado em aberto (conversa sem atendente), aparece um toast vermelho
  no canto inferior direito com animação de pulso, nome do grupo e link direto para a conversa.
  Badge vermelho com contador aparece no botão "Atendimento" da barra de navegação global.
  Som de alerta duplo e notificação do navegador (se permissão concedida) também são emitidos.
  Apenas para `is_staff`. Reconecta automaticamente com backoff exponencial em caso de queda.
  Arquivos: `templates/base.html` (container `#globalTicketToasts`, estilos `.gtkt-*`,
  script com `connect()`, `showToast()`, `updateBadge()`, `dismissToast()`).

- **Toast visual diferenciado para chamados em aberto** (`atendimento/templates/atendimento/base.html`):
  Dentro do módulo de atendimento, toasts de *novo chamado em aberto* (conversa não assumida)
  agora têm estilo vermelho distinto do toast de mensagem normal (azul/cinza).
  Estilo `msg-toast-ticket`: borda vermelha, fundo vermelho translúcido, animação de pulso
  `ticketPulse`. Ícone de sino vermelho no lugar das iniciais do grupo.
  Label "NOVO CHAMADO EM ABERTO" em vermelho acima do nome do grupo.
  Toasts de mensagens da própria conversa assumida continuam com estilo original.
  Arquivos: `atendimento/templates/atendimento/base.html` (CSS `.msg-toast-ticket`,
  `.msg-toast-icon-ticket`, `.msg-toast-label`, `@keyframes ticketPulse`;
  função `showToast(groupName, msgText, convId, initials, isNewTicket)`).

### Alterado

- **`showToast()` na base do atendimento** (`atendimento/templates/atendimento/base.html`):
  Assinatura alterada de `showToast(groupName, msgText, convId, initials)` para
  `showToast(groupName, msgText, convId, initials, isNewTicket)`. Chamada atualizada
  para passar `isUnassigned` como quinto argumento, ativando o estilo vermelho apenas
  em chamados sem atendente.

- **Botão "Atendimento" na navegação global** (`templates/base.html`):
  Adicionados `id="globalAtendBtn"` e `style="position:relative;"` para permitir
  anexar o badge numérico vermelho via JavaScript sem alterar layout.

---

## [Não publicado] — 2026-06-01 (sessão 4 — Módulo Financeiro)

### Adicionado

- **Sistema de Recorrência de Despesas** (`financeiro/models.py`, `financeiro/views.py`,
  `financeiro/templates/`, migrations `0004-0005`): Novo sistema para despesas recorrentes
  com suporte a UNICA/MENSAL/BIMESTRAL/TRIMESTRAL/SEMESTRAL/ANUAL.
  Campos adicionados em `Despesa`: `recorrencia`, `meses_recorrencia`, `ocorrencia_atual`,
  `status` (PENDENTE/PAGO), `data_pagamento`.
  Endpoint `POST /financeiro/api/despesa/{id}/pagar/` marca como pago e auto-gera próxima
  ocorrência. Interface com checkbox "Recorrência" e campo "Total de meses (vazio=indefinido)".
  Exibição visual: "2/12 mensal" em cor roxa. (docs: `docs/FINANCEIRO.md`)

- **Sistema de Privacidade para Despesas** (`financeiro/models.py`, `financeiro/views.py`,
  migrations `0006`): Campo `privada` em Despesa. Despesas privadas visíveis apenas para
  criador, públicas para todos. Checkbox "🔒 Privada (apenas você vê)" nos modais.
  Indicador visual com ícone de cadeado roxo. Filtro automático em `api_listar_despesas`
  via `Q(privada=False) | Q(privada=True, criado_por=request.user)`.

- **Sistema de Privacidade para Faturas** (`financeiro/models.py`, `financeiro/views.py`,
  migrations `0007`): Campo `privada` em Fatura. Faturas privadas visíveis apenas para staff.
  Checkbox "🔒 Privada (apenas você vê)" no modal "Nova Fatura Manual".
  Indicador visual com ícone de cadeado roxo.
  Validação: `api_visualizar_fatura` retorna 403 para não-staff ao acessar privada.

- **Sistema de Privacidade para Consultorias, Aluguéis e Vendas**
  (`financeiro/models.py`, `financeiro/views.py`, migrations `0008-0010`):
  Mesmo padrão de privacidade aplicado a: `Consultoria`, `AluguelIPv4`, `VendaEquipamento`.
  Todos com campo `privada` (default=False), checkbox nos modais, indicador visual 🔒.
  Controle de acesso: staff vê privadas, usuários veem apenas públicas.

### Alterado

- **Layout de Listagem de Despesas** (`financeiro/templates/financeiro/dashboard.html`):
  CSS Grid ajustado para evitar sobreposição de nome na data de vencimento.
  Colunas finais: `2.5fr 80px 90px 180px 120px` (Nome | Recorrência | Valor | Vencimento | Status).
  Vencimento expandido de 120px para 180px.
- **Admin Panel** (`financeiro/admin.py`): Adicionado display e filtro de `privada`
  em DespesaAdmin, FaturaAdmin, ConsultoriaAdmin, AluguelIPv4Admin, VendaEquipamentoAdmin.

### Corrigido

- **Sobreposição de nome em vencimento**: Aumentado grid-column de vencimento
  de 120px → 140px → 180px em iterações sucessivas.
- **Nome incorreto em migração 0009**: `model_name='alugueipv4'` corrigido para
  `model_name='aluguelipv4'`.
- **Servidor 502 Bad Gateway**: Gunicorn reiniciado após migrações.

---

## [Não publicado] — 2026-05-27 (sessão 3)

### Adicionado

- **Dashboard de Monitoramento — persistência no banco** (`monitoramento/models.py`,
  `monitoramento/views.py`, `monitoramento/urls.py`, migration `0002`):
  Novo modelo `MonitorDashConfig` (OneToOne com Cliente, JSONField `dados`).
  Endpoints `GET /monitoramento/dash/carregar/` e `POST /monitoramento/dash/salvar/`.
  O frontend agora carrega do backend na inicialização e salva a cada alteração.
  Migração automática do localStorage para o banco na primeira abertura da aba.
  **Problema resolvido:** gráficos adicionados por um usuário agora aparecem para todos
  os usuários com acesso ao mesmo cliente. (docs: `docs/monitoramento.md`)

- **Senha Root — controle de visibilidade** (`clientes/templates/listar.html`,
  `templates/modal_acessos.html`, `clientes/views.py`): campo `senha_adm` (Senha Root)
  ocultado para usuários do tipo cliente em quatro locais: card de acesso, modal Novo
  Acesso, modal Editar Acesso, modal Duplicar Acesso. A API `buscar_acesso` também retorna
  `senha_adm=''` para não-staff. Visível apenas para `is_staff` ou `is_superuser`.

- **Gerador de senha aleatória** (`templates/modal_acessos.html`): botão 🎲 adicionado
  ao lado dos campos Senha e Senha Admin nos modais Novo Acesso, Editar Acesso e Duplicar
  Acesso. Gera 16 caracteres via `crypto.getRandomValues`, exibe em texto, copia para
  clipboard automaticamente e confirma com ✓ verde por 1,5s.

- **Exportação de credenciais em PDF** (`clientes/views.py`, `clientes/urls.py`,
  `clientes/templates/listar.html`): botão dropdown "Exportar Senhas" no cabeçalho da
  página do cliente (visível apenas para `is_superuser`). Duas opções:
  - *Sem Senha Root* — A4 retrato, 7 colunas, arquivo `*_sem_root.pdf`
  - *Com Senha Root* — A4 paisagem, 8 colunas, arquivo `*_com_root.pdf`
  Endpoint: `GET /clientes/<id>/senhas/pdf/?root=0|1`.
  PDF gerado via ReportLab. (docs: `docs/frontend_acessos.md`)

- **Envio periódico de PDF com credenciais** (`clientes/tasks.py`, `crm/celery.py`):
  task `enviar_pdf_credenciais` gera PDF A4 paisagem com todos os clientes e acessos
  e envia a cada 2 dias para `campelosuporte.ti@gmail.com`, `noc@tomich.com.br` e
  `danilo@tomich.com.br`. Usa a configuração SMTP do sistema (`ConfiguracaoSistema`).
  (docs: `docs/envio_credenciais_email.md`)

### Alterado

- **Habilitação automática de backup — exclusão de VM e Hipervisor**
  (`clientes/tasks.py`): `habilitar_backups_automaticos` agora exclui acessos com função
  contendo `vm`, `hipervisor` ou `hypervisor` (case-insensitive) ao habilitar backup e ao
  corrigir templates. Adicionada varredura de limpeza: a cada execução remove `backup_habilitado`,
  `backup_automatico` e `backup_template` de qualquer acesso com função VM/Hipervisor já
  marcado. Resultado da primeira varredura: 112 equipamentos removidos (511 → 399).
  (docs: `docs/backup_automatico.md`)

---

## [Não publicado] — 2026-05-26 (sessão 2)

### Adicionado

- **Ícones de topologia por função** (`static/js/topo_engine.js`): novos tipos de dispositivo
  `cgnat` (ícone NAT com setas many-to-one, laranja) e `vm` (caixas empilhadas, roxo).
  Mapeamento automático de função → tipo no endpoint `topologia/hosts/`:
  CGNAT/CG-NAT → `cgnat`; BRAS/BNG → `router`; VM/KVM/VMware/VPS → `vm`.
  Ícones existentes de Borda/Border/Core já mapeavam para `router`.

- **Atualização automática de ícones em topologias salvas** (`static/js/topo_main.js`):
  ao abrir uma topologia salva, o método `_refreshCrmNodeTypes()` consulta o backend e
  atualiza o tipo/ícone dos nós CRM sem mover posições, garantindo que mudanças de
  mapeamento reflitam em diagramas existentes.

- **Remoção de host da topologia**: já estava implementado (`_deleteSelected()`) —
  botão "Remover" no painel de propriedades e tecla `Delete`/`Backspace`.

- **Portfólio de modelos de equipamento** (`modelo_equipamento`): 225 modelos carrier-grade
  inseridos para Huawei (52), Cisco (38), Fiberhome (16), Datacom (20), Intelbras (18),
  Mikrotik (37). Modelos Juniper (46), TP-Link (8) e VSOL (16) adicionados posteriormente
  totalizando **287 modelos**. Fabricantes normalizados para grafia consistente.

- **Auto-detecção de modelo via backup** (`clientes/tasks.py`, `clientes/models.py`,
  migration `0064`): campo `modelo_auto_em` adicionado em `Acesso`. Task
  `detectar_modelos_via_backup` lê o arquivo de backup mais recente de cada host SSH,
  extrai o model string via regex (RouterOS, Cisco IOS/XE/XR, Huawei VRP, ZTE, Datacom,
  A10) e faz match contra `Modelo_equipamento`. Resultado: 91 modelos detectados
  automaticamente (99% de cobertura). Roda a cada 3 dias via Celery Beat.

- **Habilitação automática de backup** (`clientes/tasks.py`): task
  `habilitar_backups_automaticos` habilita `backup_habilitado`, `backup_automatico` e
  seleciona o template correto para todos os acessos SSH com modelo. Regras:
  ZTE/Parks → template Cisco; Huawei OLTs (MA5xxx) → template OLT Huawei;
  demais → match por fabricante. 511 equipamentos com backup ativo.

- **Rotina de backup completa** (`clientes/tasks.py`,
  `clientes/management/commands/rotina_backup.py`): task `rotina_backup_completa`
  encadeia detecção de modelo + habilitação de backup. Management command
  `python manage.py rotina_backup` executa o pipeline com saída formatada e suporta
  flags `--forcar-modelo` e `--apenas-templates`. Agendado diariamente às 01h.

### Alterado

- **Versão dos arquivos JS de topologia**: `topo_engine.js` e `topo_main.js`
  atualizados para `v=8` para invalidar cache do browser.

- **Normalização de fabricantes** no banco `modelo_equipamento`: registros com
  `HUAWEI`, `CISCO`, `MIKROTIK`, `DATACOM`, `INTELBRAS`, `FIBERHOME`, `ZTE Corporation`
  normalizados para grafia título (`Huawei`, `Cisco`, etc.).

---

## [Não publicado] — 2026-05-26

### Corrigido

- **Terminal SSH** (`clientes/consumers.py`): reordenação dos KexAlgorithms para colocar
  `diffie-hellman-group14-sha256` antes de `diffie-hellman-group16-sha512`, eliminando
  timeout em equipamentos ZTE com CPU lenta (DH 4096-bit causava atraso crítico no handshake).

- **Modais de Acesso** (`static/js/main.js`): modais (`modalAcesso`, `modalEditarAcesso`,
  `modalDuplicarAcesso`) agora são movidos para `document.body` no momento de abertura,
  corrigindo bug de posicionamento causado por containers ancestrais com `position: relative`
  ou `transform` interferindo no `position: fixed`.

### Adicionado

- **IPAM — Agrupamento /24** (`clientes/ipam_views.py`): a função `_get_or_create_prefixo_pai`
  passou a criar também um registro `IPAMSubRede` (status `reservado`) para o bloco /24 pai,
  além do `IPAMPrefixo` container já existente. Resultado: blocos /24 aparecem tanto na aba
  de Prefixos quanto na aba de Sub-redes do IPAM.

- **Filtro inline de Acessos** (`clientes/templates/listar.html`): campo de busca em tempo
  real por nome (tipo) e por endereço IP (host / host_ipv6), substituindo o antigo botão
  "Filtrar Acessos". Inclui contador de resultados e restauração da visão em abas ao limpar.

- **Monitor de Tokens — Agent NOC** (`home/views.py`, `home/urls.py`,
  `home/templates/agent_config.html`): nova view `agent_token_stats` com endpoint
  `GET /agent/config/token-stats/?periodo=<24h|7d|30d|all>` que devolve consumo de tokens,
  custo estimado em USD e BRL (cotação em tempo real via AwesomeAPI) e histórico diário dos
  últimos 14 dias. Interface exibida no painel de configuração do Agent NOC.

### Alterado

- **CSS Modal Overlay** (`static/css/style.css`): `.modal-overlay` usa `inset: 0` em vez de
  `top/left/width/height` individuais e `overflow-y: auto`; `.modal-acesso` utiliza
  `margin: 40px auto` para centralização correta independente do contêiner pai.

---

## Versões anteriores

| Commit     | Descrição                                         |
|------------|---------------------------------------------------|
| `314b907e` | Agent NOC melhorado, plataforma estável           |
| `8751731e` | Implementado Agent NOC inicial                    |
| `4c90ccc1` | Terminal melhorado e redesign geral               |
| `d248e753` | Pesquisa LG, gerenciador de firmware, UI temática |
| `4559c99e` | IRR automatizado pela plataforma                  |
