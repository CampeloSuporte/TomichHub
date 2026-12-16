# Geolocalização de IP — Consulta, Correção e Geofeed Público (RFC 8805)

**Data de Implementação:** 2026-05-17 (base) · **2026-07-26** (múltiplos blocos/localizações) ·
**2026-08-31** (Geofeed por bloco alocado — Registro.br)
**Arquivo principal:** `home/views.py`, `home/templates/geo_consulta.html`
**Status:** ✅ Produção

---

## Visão Geral

Ferramenta em **Ferramentas → Geolocalização de IP** (`/homeferramentas/geo/`) que:

1. Consulta um IP/prefixo em 6 bancos de geolocalização em paralelo e mostra consenso/divergência.
2. Gera solicitações de correção de geolocalização (MaxMind, LACNIC, ARIN) a partir do resultado da consulta.
3. Publica um **Geofeed público RFC 8805** (`geofeed.csv`) — arquivo sem autenticação, referenciado no
   objeto `inetnum`/NET do RIR (campo `geofeed:`) e consumido automaticamente por bancos de geolocalização.
4. (Novo) Permite cadastrar **múltiplos blocos IP e localizações** diretamente, sem depender do fluxo de
   consulta + correção de um IP por vez.

---

## Arquitetura de Dados

Dois models no app `clientes`, com responsabilidades separadas:

### `CorrecaoGeoIP` — histórico de solicitações (auditoria)

Registra cada envio do formulário de correção: prefixo, país/região/cidade/org/lat/lon informados,
quais destinos (MaxMind Geo, MaxMind ISP/Org, LACNIC, ARIN) receberam a solicitação, resposta IMAP dos
RIRs e verificação posterior de aplicação. É **só histórico** — não é mais lido pelo `geofeed.csv`.

### `GeofeedBloco` — fonte única do Geofeed público (novo, 2026-07-26)

```python
class GeofeedBloco(models.Model):
    prefixo      = models.CharField(max_length=50, unique=True, db_index=True)
    pais         = models.CharField(max_length=5, blank=True)
    regiao       = models.CharField(max_length=100, blank=True)
    cidade       = models.CharField(max_length=100, blank=True)
    postal_code  = models.CharField(max_length=20, blank=True)
    ativo        = models.BooleanField(default=True)
    criado_em    = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    criado_por   = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
```

`geo_geofeed_csv` lê **só** `GeofeedBloco.objects.filter(ativo=True)`. Um prefixo = uma linha no CSV,
com `unique=True` garantindo que não há duplicata (antes o dedup era feito em Python pegando o registro
mais recente por prefixo dentro do histórico `CorrecaoGeoIP`, o que era frágil e não permitia edição/remoção
de um bloco já publicado).

Migração `0093_geofeed_bloco_migrar_historico` populou `GeofeedBloco` a partir do prefixo mais recente
de cada `CorrecaoGeoIP` já existente, para o conteúdo do `geofeed.csv` público não regredir no deploy.

---

## Por que existia só 1 bloco por vez (antes de 2026-07-26)

O fluxo original era: buscar 1 IP → abrir modal de correção pré-preenchido com o consenso → enviar.
`geo_atualizar` recebia um único conjunto de campos (`prefixo`, `pais`, `regiao`, `cidade`, ...) e criava
um único `CorrecaoGeoIP`. Não havia tela de gerenciamento — só era possível "acumular" prefixos no
geofeed repetindo manualmente o fluxo completo de busca + modal para cada bloco, um de cada vez, e não
havia como remover ou editar um bloco já publicado sem mexer direto no banco.

---

## Blocos do Geofeed — cadastro de múltiplos blocos/localizações

Nova seção na própria tela (`home/templates/geo_consulta.html`, card "Blocos do Geofeed"), entre o painel
"Geofeed Público" e o "Histórico de Correções": uma tabela editável, com botão **+ Adicionar bloco** que
insere uma nova linha em branco (Prefixo, País, Região, Cidade, Postal Code, Ativo). Cada linha tem botões
próprios de **Salvar** e **Remover** — não é um form único, cada bloco é independente.

### Endpoints

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/homeferramentas/geo/blocos/` | GET | Lista todos os `GeofeedBloco` (JSON) |
| `/homeferramentas/geo/blocos/salvar/` | POST | Cria/atualiza um ou mais blocos em uma única requisição — body `{"blocos": [{...}, {...}]}` |
| `/homeferramentas/geo/blocos/<id>/excluir/` | POST | Remove um bloco |

Todos exigem login + `is_staff` (`@admin_required`), assim como o resto da ferramenta.

`geo_blocos_salvar` aceita uma **lista** de blocos por requisição (suporte real a múltiplos blocos de uma
vez, não só um por request) e retorna `salvos`/`erros` por item — cada linha da UI chama o endpoint com
uma lista de 1 item, mas a API já está pronta para lotes maiores se algum outro fluxo precisar.

Validação: cada `prefixo` passa por `ipaddress.ip_network(prefixo, strict=False)` — prefixo/IP inválido
vira erro por item, sem derrubar os outros blocos do mesmo lote.

### Fluxo de correção continua alimentando o Geofeed

`geo_atualizar` (o fluxo de busca + modal de correção, inalterado na experiência do usuário) agora também
faz `GeofeedBloco.objects.update_or_create(prefixo=..., defaults={...})` além de criar o `CorrecaoGeoIP`
de auditoria — ou seja, tanto o cadastro manual em lote quanto o fluxo de correção de 1 IP escrevem na
mesma fonte de verdade.

### Coluna Postal-Code (RFC 8805)

O formato RFC 8805 tem 5 colunas — `Prefix,Country,Region,City,Postal-Code` — mas a 5ª sempre saía vazia
(não existia campo para isso). `GeofeedBloco.postal_code` preenche essa lacuna; o campo aparece na UI
de cadastro de blocos (o modal de correção via consulta automática não pede Postal Code, já que os
bancos de geolocalização consultados não retornam esse dado).

### Helper de conversão ISO 3166-2

A lógica de converter `regiao` livre (ex: `"SP"`) para o formato ISO 3166-2 exigido pelo RFC 8805
(`"BR-SP"`) estava duplicada em `geo_atualizar` e `geo_geofeed_csv`. Extraída para
`home/views.py::_geo_regiao_iso(pais, regiao)`, reaproveitada nos dois lugares e também no cálculo do CSV
gerado a partir dos blocos.

### Fix — LACNIC rejeitando o Geofeed com nome de estado por extenso (2026-07-30)

`_geo_regiao_iso` só convertia siglas (`"SP"` → `"BR-SP"`); blocos cadastrados com o estado por
extenso (ex: `"Bahia"`, `"Rio de Janeiro"`) ficavam sem conversão e o CSV publicado saía com
`BR,Bahia,...` em vez de `BR,BR-BA,...`. A LACNIC valida o campo Region contra a lista ISO 3166-2 e
rejeitava o arquivo já na primeira linha de dados (`CSV de Geofeed inválido (linha 6)`).

Adicionado `_BR_UF_POR_NOME` (mapa nome do estado, sem acento → sigla) em `home/views.py`; quando a
sigla direta não bate, `_geo_regiao_iso` tenta esse mapa antes de desistir e devolver o texto cru.
O CSV também passou a usar `\r\n` (CRLF) entre linhas, conforme RFC 4180/8805.

Nessa mesma checagem foi encontrado um bloco (`186.65.78.0/24`) com o campo Cidade preenchido com o
próprio prefixo IP por engano — corrigido (limpo) diretamente na tabela `GeofeedBloco`, já que causaria
o mesmo tipo de rejeição na linha seguinte assim que a linha do Region fosse aceita.

### Fix — LACNIC rejeitando o Geofeed com prefixo de outra empresa (2026-07-30)

Corrigido o erro de Region, a LACNIC passou a rejeitar com
`Prefixo IP do CSV de Geofeed não está contido no bloco original`. Causa: `geo_geofeed_csv` publica
**todos** os `GeofeedBloco` ativos num único arquivo, mas o RIR valida se cada prefixo do CSV
pertence ao recurso da conta que está cadastrando a URL — um arquivo compartilhado entre empresas
diferentes é sempre rejeitado na primeira linha que não pertence ao dono da conta.

Conferido via WHOIS: dos 6 blocos cadastrados, 4 (`186.65.76-79.0/24`) pertencem à
**INFORLIMA TELECOMUNICAÇÃO EIRELI** (AS272418), 1 (`2804:57b0:efe0::/44`) está dentro do `/32` da
**JMA Provedor de Internet** (AS268080, outra empresa) e 1 (`38.210.126.0/24`) **não está alocado a
ninguém** no LACNIC (`whois -h whois.lacnic.net`) — provavelmente dado de teste.

**Solução — Geofeed por empresa:**
- Novo campo `GeofeedBloco.empresa` (texto livre) + `empresa_slug` (`SlugField`, calculado
  automaticamente em `save()` via `slugify(empresa)`) — migration `0094_geofeed_bloco_empresa`.
- Nova rota pública `home/urls.py` → `/homeferramentas/geo/geofeed/<empresa_slug>.csv`
  (`views.geo_geofeed_csv_empresa`), servindo só os blocos daquela empresa. A rota antiga
  `/geofeed.csv` continua existindo com todos os blocos, mas passa a ser só para conferência
  interna — **não deve mais ser cadastrada em nenhum RIR**, já que sempre vai misturar empresas.
  Lógica de montagem do CSV extraída para `_geo_geofeed_csv_response(request, blocos_qs)`,
  reaproveitada pelas duas views.
- UI (`geo_consulta.html`): coluna "Empresa" na tabela de Blocos do Geofeed, e um seletor de
  empresa acima da URL pública que troca a URL/preview mostrados (usa `slugifyJs`, réplica em JS
  do `django.utils.text.slugify`, pra montar o dropdown otimisticamente antes do round-trip ao
  servidor confirmar o slug oficial).
- Dados existentes corrigidos: os 4 blocos da INFORLIMA marcados com `empresa="INFORLIMA"`, o bloco
  da JMA com `empresa="JMA Provedor"` (preservado, caso a JMA vire cliente com Geofeed próprio no
  futuro) e o bloco não alocado (`38.210.126.0/24`) desativado (`ativo=False`, não apagado) até
  alguém confirmar o prefixo correto.

### Fix — Registro.br rejeitando o Geofeed por empresa: é **uma URL por bloco alocado** (2026-08-31)

Mesmo com o arquivo por empresa, o Registro.br continuou recusando com
`Prefixo IP do CSV de Geofeed não está contido no bloco original (linha 10)`. Motivo: no portal do
Registro.br o geofeed é cadastrado **em cada bloco alocado** (Numeração → bloco → *Configurar
Geofeed*), e o validador exige que **todas** as linhas do CSV estejam dentro **daquele** bloco —
"um arquivo por bloco cadastrado, contendo apenas o próprio bloco ou sub-blocos dele". A linha 10 do
`geofeed.csv` global era o `187.84.126.0/24` (outra empresa), a primeira fora do `186.65.76.0/22`.

Ou seja: agrupar por empresa só resolve quando a empresa tem **um único** bloco alocado. Empresa com
dois blocos (ou blocos de famílias diferentes, IPv4 + IPv6) precisa de um arquivo para cada.

**Solução — Geofeed por bloco alocado:**
- Novo campo `GeofeedBloco.bloco_rir` (migration `0113_geofeedbloco_bloco_rir`): o bloco alocado no
  RIR que contém o prefixo (ex.: `186.65.76.0/22` para o prefixo `186.65.78.0/24`). Em branco, vale
  o próprio prefixo (`bloco_rir_efetivo`), caso do bloco alocado direto sem sub-blocos.
- Nova rota pública `/homeferramentas/geo/geofeed/bloco/<bloco_slug>.csv`
  (`views.geo_geofeed_csv_bloco`), com `bloco_slug` = prefixo com `_` no lugar da barra
  (`186.65.76.0/22` → `186.65.76.0_22`; IPv6: `2804:57b0::/32` → `2804:57b0::_32`).
  **É esta a URL a cadastrar no Registro.br.**
- O filtro do arquivo é por **contenção real** (`ipaddress.ip_network(...).subnet_of(rede)`), não pelo
  campo `bloco_rir`: mesmo que alguém agrupe errado no cadastro, nunca escapa linha de fora do bloco
  pedido na URL. `bloco_rir` só serve para a UI saber quais URLs existem. Bloco inválido na URL → 404.
- `geo_blocos_salvar` recusa salvar prefixo que não esteja contido no `bloco_rir` informado
  (`Prefixo X nao esta contido no bloco original Y`) — a mesma checagem do Registro.br, antes do RIR.
- CSV: cidade sai sem acento e sem vírgula (`_sem_acentos`, exigência do validador para a coluna
  City), e a linha em branco entre os comentários e os dados foi removida.
- UI (`geo_consulta.html`): coluna **Bloco original (RIR)** na tabela de blocos; o seletor do painel
  virou "Arquivo", com os grupos *Por bloco alocado (use no Registro.br)* e *Por empresa*; e uma
  lista **URLs por bloco alocado** (empresa · bloco · URL · copiar/abrir) que é o que se leva para o
  portal — uma URL por bloco cadastrado lá.
- Dados existentes preenchidos a partir do WHOIS LACNIC (`whois -h whois.lacnic.net <ip>`):
  `186.65.76-79.0/24` → `186.65.76.0/22` (CONECTA ISP TELECOMUNICACOES), `2804:57b0:efe0::/44` →
  `2804:57b0::/32` (JMA Provedor) e `187.84.126.0/24` → `187.84.124.0/22`, este último ainda sem
  empresa no cadastro e marcado como **FLAY NET TELECOM** (dono no WHOIS). `38.210.126.0/24` segue
  desativado.

### Como cadastrar no Registro.br (por bloco)

1. Cadastre os prefixos em **Blocos do Geofeed** preenchendo **Bloco original (RIR)** com o bloco que
   aparece na sua conta do Registro.br (o `inetnum` do WHOIS) — vários prefixos podem apontar para o
   mesmo bloco.
2. No painel **Geofeed Público**, copie a URL da linha daquele bloco em *URLs por bloco alocado*.
3. Portal Registro.br → **Numeração** → selecione o bloco → **Configurar Geofeed** → cole a URL.
4. Repita para cada bloco alocado (IPv4 e IPv6 são blocos separados, cada um com a sua URL).
5. Confira depois no WHOIS/RDAP do bloco que o atributo `geofeed:` aparece com a URL.

---

### IP2Location — envio do geofeed por e-mail e confirmação de recebimento (2026-12-16)

O geofeed certo e ligado ao bloco no Registro.br não garante que a IP2Location o leia (o MaxMind lia,
a IP2Location seguia mostrando Amsterdã/"ripe.net" para `186.65.76.0/22`). A IP2Location **não tem
formulário de correção nem API**: o canal é o e-mail `support@ip2location.com`, e ela só aceita
geofeed **hospedado no domínio do operador** — vai o link, nunca o CSV anexado. A base dela é
atualizada uma vez por mês.

**Envio** (`home/geo_ip2location.py`):
- Botão **IP2Location** em cada linha de *URLs por bloco alocado* → modal com e-mail de contato
  (Reply-To), ASN, organização e observação → `POST /homeferramentas/geo/ip2location/enviar/`
  (`geo_ip2location_enviar`, `@admin_required` como o resto do cadastro de blocos).
- Destino **IP2Location** no modal de correção (`geo_atualizar`, `destinos: ['ip2location']`): acha o
  bloco alocado que contém o prefixo (`bloco_alocado_de`, pelo `bloco_rir` dos `GeofeedBloco`) e
  manda o link `/geofeed/bloco/<slug>.csv` dele. O `GeofeedBloco` do prefixo é gravado **antes** do
  envio, para o link já trazer a linha corrigida.
- O e-mail (em inglês) traz bloco, ASN, organização, URL do geofeed, o pedido de tipo de uso
  **ISP (Fixed Line)**, não DCH, e a lista **de cada prefixo do bloco com o local dele**
  (`186.65.78.0/24 -> Rio de Janeiro, BR-RJ, BR`), seguida do conteúdo RFC 8805 do arquivo. Vai **um
  e-mail por bloco alocado**, não um por /24: o arquivo é o mesmo, e pedidos repetidos ao suporte
  tendem a ser tratados como duplicados. Usa o SMTP de Configurações.
- Cada envio grava um `CorrecaoGeoIP` com o destino `{'label': 'IP2Location', 'message_id': ...,
  'geofeed_url': ..., 'recebido': False}` no `destinos_email` (só ASCII — banco SQL_ASCII).

**Confirmação de recebimento:**
- `conferir_recebimento` abre a caixa IMAP (mesma conta do SMTP, `readonly`) e procura, desde a data
  do envio, mensagem com o nosso Message-ID em `In-Reply-To`/`References`, ou vinda de
  `ip2location.com`/`ip2location.io` que cite o prefixo ou o bloco. Achou → `recebido: True`,
  `recebido_em`, `recebido_assunto`, `recebido_de`, e preenche `resposta_*` da correção.
- Automático: task `home.tasks.geo_conferir_ip2location` no beat (`crm/celery.py`, minuto 40 a cada
  2 h), uma conexão IMAP para todas as pendentes dos últimos 30 dias.
- Manual: selo **Conferir recebimento IP2Location** no Histórico →
  `GET /homeferramentas/geo/<id>/confirmar-ip2location/`.
- Se o e-mail de contato não for a conta do SMTP, a resposta vai para outra caixa e a confirmação
  automática não a enxerga — o envio avisa.

**Primeiro envio real (16/12/2026):** `186.65.76.0/22` (CONECTA ISP, AS272418), de
`noc@tomich.com.br`, link `https://crm.tomich.com.br/homeferramentas/geo/geofeed/bloco/186.65.76.0_22.csv`
(o mesmo do atributo `geofeed:` no WHOIS do Registro.br) — `CorrecaoGeoIP` nº 20. Um minuto depois:
sem devolução e ainda sem resposta da IP2Location; a task acompanha. Antes do envio, o `186.65.78.0/24`
teve a cidade corrigida de "Realengo" (bairro) para "Rio de Janeiro".

**Cidade sem acento:** o CSV continua saindo sem acento (`_sem_acentos`), porque foi o formato que o
validador do Registro.br aceitou em 31/08/2026. Bairro no campo City (ex.: "Realengo") deve virar a
cidade ("Rio de Janeiro") direto no cadastro do bloco.

## Endpoints (visão completa da ferramenta)

| Endpoint | Método | Login | Descrição |
|----------|--------|-------|-----------|
| `/homeferramentas/geo/` | GET | ✅ | Página principal |
| `/homeferramentas/geo/buscar/` | GET | ✅ | Consulta 6 fontes (ip-api, ipinfo, MaxMind/RIPE, DB-IP, ipwhois, LACNIC RDAP) |
| `/homeferramentas/geo/atualizar/` | POST | ✅ | Gera CSV de 1 linha, envia correção (MaxMind/RIRs), grava `CorrecaoGeoIP` + `GeofeedBloco` |
| `/homeferramentas/geo/historico/` | GET | ✅ | Últimos 50 `CorrecaoGeoIP` |
| `/homeferramentas/geo/blocos/` | GET | ✅ | Lista `GeofeedBloco` |
| `/homeferramentas/geo/blocos/salvar/` | POST | ✅ | Cria/atualiza blocos em lote |
| `/homeferramentas/geo/blocos/<id>/excluir/` | POST | ✅ | Remove um bloco |
| `/homeferramentas/geo/<id>/resposta/` | GET | ✅ | Resposta IMAP do RIR |
| `/homeferramentas/geo/<id>/aplicacao/` | GET | ✅ | Re-verifica se a correção foi aplicada |
| `/homeferramentas/geo/<id>/confirmar-maxmind/` | GET | ✅ | Confirma e-mail MaxMind via IMAP |
| `/homeferramentas/geo/<id>/confirmar-ip2location/` | GET | ✅ | Procura na caixa IMAP o retorno da IP2Location |
| `/homeferramentas/geo/ip2location/enviar/` | POST | ✅ admin | Envia à IP2Location o link do geofeed de um bloco alocado |
| `/homeferramentas/geo/geofeed.csv` | GET | 🌐 público | Todos os blocos ativos — só para conferência interna, não cadastrar em RIR |
| `/homeferramentas/geo/geofeed/<empresa_slug>.csv` | GET | 🌐 público | Só os blocos daquela empresa — serve quando a empresa tem um único bloco alocado |
| `/homeferramentas/geo/geofeed/bloco/<bloco_slug>.csv` | GET | 🌐 público | Só o bloco alocado e seus sub-blocos — **URL a cadastrar no Registro.br** |

---

## Migrations

- `0092_geofeed_bloco` — cria a tabela `GeofeedBloco`.
- `0093_geofeed_bloco_migrar_historico` — `RunPython` que popula `GeofeedBloco` a partir do prefixo mais
  recente de cada `CorrecaoGeoIP`, preservando o conteúdo do `geofeed.csv` público no deploy.
- `0094_geofeed_bloco_empresa` — adiciona `empresa` e `empresa_slug` em `GeofeedBloco`, base do Geofeed
  por empresa (ver seção "Fix — LACNIC rejeitando o Geofeed com prefixo de outra empresa").
- `0113_geofeedbloco_bloco_rir` — adiciona `bloco_rir` em `GeofeedBloco`, base do Geofeed por bloco
  alocado (ver seção "Fix — Registro.br rejeitando o Geofeed por empresa").

---

## Como usar (cadastro de múltiplos blocos)

1. Acesse **Ferramentas → Geolocalização de IP**.
2. No card **Blocos do Geofeed**, clique em **+ Adicionar bloco** para cada prefixo que quiser publicar.
3. Preencha Prefixo (obrigatório, ex: `200.100.50.0/24` ou `2801:80:1234::/48`), País (ISO 2 letras),
   Região, Cidade e Postal Code.
4. Clique no ícone de salvar (💾) da linha — cada bloco é salvo individualmente.
5. O `geofeed.csv` público (card acima) já reflete o novo bloco imediatamente — use **Preview** para
   conferir sem precisar abrir a URL em outra aba.
6. Para remover um bloco do geofeed, clique no ícone de lixeira (🗑) da linha.

---

## Testes realizados

Via Django test client (`manage.py shell`), em banco local:

- Criação de 2 blocos (1 IPv4 `/24`, 1 IPv6 `/32`) em uma única requisição a `/homeferramentas/geo/blocos/salvar/`.
- `geofeed.csv` público (sem login) refletindo os blocos migrados do histórico + os 2 novos, com Postal-Code
  preenchido no bloco que o informou.
- Prefixo inválido (`"not-a-prefix"`) retornando erro por item, sem afetar os demais do lote.
- Exclusão de um bloco via `/homeferramentas/geo/blocos/<id>/excluir/` e confirmação da contagem.

---

## Arquivos Modificados

- `clientes/models.py` — novo model `GeofeedBloco`.
- `clientes/migrations/0092_geofeed_bloco.py`, `0093_geofeed_bloco_migrar_historico.py`.
- `home/views.py` — helper `_geo_regiao_iso`, `geo_blocos_listar`/`geo_blocos_salvar`/`geo_blocos_excluir`,
  `geo_atualizar` grava também em `GeofeedBloco`, `geo_geofeed_csv` lê de `GeofeedBloco`.
- `home/urls.py` — 3 rotas novas (`geo_blocos_listar`, `geo_blocos_salvar`, `geo_blocos_excluir`).
- `home/templates/geo_consulta.html` — card "Blocos do Geofeed" (tabela editável, JS de carregar/salvar/excluir).
