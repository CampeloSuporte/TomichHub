# Looking Glass → Histórico / Vazamento

Aba da **Pesquisa Looking Glass** (`/homeferramentas/lg/?aba=hist&prefixo=...`) que
reconstrói, **minuto a minuto**, como a internet enxergou um prefixo num período (até
7 dias) e diz se houve **vazamento de rota**, **sequestro de prefixo** ou só anúncio de
**mais específico**. Fazia-se isso à mão no relatório das quedas do AS262784 (DSTECH,
12/2026); a aba automatiza essa análise.

Código: `home/lg_historico.py` (análise), `home/views.py::lg_historico` (endpoint
`/homeferramentas/lg/historico/`), aba em `home/templates/lg_pesquisa.html`. Testes:
`home/tests_lg_historico.py` (RIPEstat simulado).

## O que consulta (RIPEstat / RIPE RIS)

| Chamada | Para quê |
|---|---|
| `routing-history` | Origens do prefixo e dos blocos que o cobrem (janelas de 8 h). A origem mais vista vira a **origem esperada** se o usuário não informar. |
| `announced-prefixes` (da origem) | Mais específicos que a própria origem anunciou no período. |
| `bgp-state` no início | Tabela de cada coletor (peer) no começo do período. |
| `bgp-updates` do período | Todos os anúncios/retiradas, reaplicados sobre o estado inicial. |
| `rpki-validation` | Cada par origem × prefixo visto. |

**`bgp-updates` só devolve o prefixo exato** — o /23 não traz os /24. Por isso, em IPv4,
os sub-blocos até /24 são consultados um a um (até 14: um /21 inteiro), junto com os
blocos que cobrem o pedido (contexto: o /20 seguia no ar?). Em IPv6 entram só os mais
específicos do `announced-prefixes`. Teto: 18 prefixos por análise, 6 em paralelo.

## Como classifica

- **Evento** = janela em que a visibilidade foge do estado inicial. Prefixo ausente no
  início → minutos com ≥ 5 % dos peers (mín. 3) vendo; presente → minutos com menos da
  metade dos peers do início. Buracos de até 3 min juntam no mesmo evento. Eventos do
  mesmo horário em vários /24 viram uma linha só na tabela "Eventos".
- **Mais específico transitório** (`aparicao`): aparece e some. É o caso do AS262784: o
  /24 pelo outro upstream (AS53180) puxava o tráfego que entrava pelo /23 da Dinâmica.
- **Passou a ser anunciado** (`novo`): entrou e seguia no ar no fim do período.
- **Sequestro**: origem ≠ esperada com ≥ 3 coletores; o RPKI daquele par vai junto.
- **Possível vazamento — vale**: caminho Tier‑1 › AS não Tier‑1 › Tier‑1 (lista `TIER1`).
- **Upstream novo**: AS vizinho da origem que não aparecia no início do período nem no
  campo "Upstreams legítimos". Se for um backup legítimo, informe-o lá e o alerta some.
- **RPKI inválido** com a origem certa (ex.: /24 fora do maxLength do ROA).

Todos os horários na tela são de **Brasília**; os links de evidência abrem o JSON bruto
do RIPEstat (hora em **UTC**) — iguais aos do relatório, para mandar ao cliente. O botão
"Copiar resumo em texto" monta o texto com conclusão, eventos e links.

## Relatório em PDF

Botão **"Baixar relatório em PDF"** no topo do resultado (ao lado de "Copiar resumo").
Abre `/homeferramentas/lg/historico/?<mesmos parâmetros>&formato=pdf` numa aba nova; usa a
mesma chave de cache da tela, então sai na hora (~0,4 s) depois da análise. Gerado com
reportlab em `home/lg_historico_pdf.py`, no formato do relatório do AS262784:

1. Conclusão (veredito + achados, coloridos por nível) e upstreams do início do período;
2. Tabela de eventos;
3. Gráfico minuto a minuto de cada evento (até 10; evento igual em dois /24 sai uma vez);
4. Prefixos analisados (coletores, anúncios/retiradas, origem/RPKI, upstreams) e AS paths;
5. Evidências públicas: trechos do RRC15 e links do RIPEstat (UTC), RPKI de cada par;
6. Histórico de origem (routing-history).

Fonte DejaVu (acentos, →, ‑); sem ela cai em Helvetica.

## Limites e desempenho

- Máx. **7 dias** por consulta (um /24 instável dá ~23 mil updates e ~6 MB em 7 dias).
- Caso real (`186.235.162.0/23`, 03–09/12/2026, 4 prefixos): ~17 s. Resultado fica 10 min
  no cache (Redis), chave = prefixo + período + opções.
- Os contadores por upstream/origem são incrementais; recontar a tabela a cada update
  levava ~77 s no mesmo caso.
- "Coletores RIPE" filtra os RRC (ex.: só o RRC15, IX.br São Paulo); vazio = todos.

## Validação ao vivo (10/12/2026)

`186.235.162.0/23`, 03/12 00:00 → 09/12 12:00: veredito "sem vazamento nem sequestro —
anúncio de mais específico", origem AS262784 (RPKI valid), os 5 eventos do relatório
(03/12 22:14, 05/12 14:04, 06/12 22:55, 08/12 09:56 e 10:11, 08/12 21:12) nos dois /24 via
AS53180, mais dois que o relatório não listou (08/12 10:57 e 17:48), e o /23 entrando via
AS28173 em 03/12 08:48.
