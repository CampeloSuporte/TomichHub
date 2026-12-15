# Provisionamento de ONU — OLT Parks (Fiberlink 30024 / 30028 / 40016)

Adicionado em 2026-12-15. Aba **ONU Parks** do painel **⚡ Scripts** do terminal
(`/clientes/terminal/`). É a contraparte Parks do provisionamento Huawei
(`docs/olt_provisionamento_onu.md`) e Datacom (`docs/olt_provisionamento_datacom.md`).

Código: `clientes/olt_parks.py` (lógica), `clientes/onu_prov_parks_views.py`
(endpoints), aba e JS `pk*` em `clientes/templates/terminal.html`, testes em
`clientes/tests_olt_parks.py`.

Base: os backups (`show running-config`) das 89 OLTs Parks com backup — CALLFRAN
(Aliança, Bela Vista), DS TECH (≈70), Startnet, WOW, Opções Net e Diones — e as sessões
gravadas de operadores no terminal (auditoria `AcessoComando`/transcript). As sintaxes
de criação de perfis foram conferidas pela ajuda `?` da CLI na OLT-P.MATA-11 (DS TECH)
sem gravar nada.

## Menu SCRIPT

Com uma OLT Parks selecionada (fabricante `parks`: "parks" no fabricante ou nome do
Modelo, ou no tipo do acesso), o menu mostra e a aba **ONU Parks** aparece:

| Entrada | O que abre |
|---|---|
| `[Parks OLT] Provisionar ONU (único)` | busca as pendentes e deixa só a 1ª marcada |
| `[Parks OLT] Provisionar ONUs em massa` | busca as pendentes, todas marcadas (até 64) |
| `[Parks OLT] Criar perfis ONU Bridge` | criação de perfis, flow `pbmp 1` |
| `[Parks OLT] Criar perfis ONU Router` | criação de perfis, flow `veip` |
| `[Parks OLT] Criar perfis PPPoE pela OLT` | criação de perfis, flow `iphost 1` |

Se o backup não tiver `interface gponX/Y` + `gpon profile flow|bandwidth`, o endpoint
recusa com 422.

## Diferenças em relação ao Huawei e ao Datacom

- **A ONU é endereçada pelo serial.** `onu add serial-number prks00d09caa` dentro de
  `interface gpon1/4`; daí em diante tudo é `onu prks00d09caa <atributo>`. O índice é
  a OLT que escolhe. Não há ID para conferir ao vivo: se o serial já existe a OLT
  responde `% Serial already exists.` e o CRM para aquela ONU **sem desfazer nada** (o
  serial pode ser de outro assinante).
- **Não existe commit.** Cada linha vale na hora. Se uma linha depois do `onu add` for
  recusada (`% Unknown command.`, `% Incomplete command.`...), o CRM roda `no onu <sn>`
  (a ONU é a que ele acabou de criar) e segue para a próxima. No fim do lote, uma vez:
  `copy running-config startup-config` (espera `%SYS-5: Configuration saved.`).
- **SSH pelo binário do sistema.** O `invoke_shell` do Paramiko derruba a CLI da Parks
  ("Aiee, segfault!"). A sessão é o `ssh` do sistema via pexpect, pelo mesmo túnel
  (proxy SSH do cliente) ou relay da VPN que o backup usa, com `group14` na frente do
  KEX.
- **ONUs pendentes:** `show gpon onu unconfigured` (firmware novo, traz o modelo) **e**
  `show gpon blacklist` (todo firmware; causa `UNKNOWN SERIAL`), sem repetir serial.
  Serial corrompido pela fibra (`@rks00d513b0`) fica de fora. Antes do lote o CRM relê
  as duas; uma ONU que não está mais pendente naquela PON fica `ignorada`.

## O que vem do backup (a "receita" de cada ONU)

| Campo | Linha no running-config |
|---|---|
| flow-profile | `onu SN flow-profile vlan201_router` |
| vlan-translation + destino | `onu SN vlan-translation-profile _109 uni-port 1` (ou `iphost 1`, `veip`) |
| ethernet-profile + portas LAN | `onu SN ethernet-profile auto-on uni-port 1-4` |
| FEC desligado | `onu SN upstream-fec disabled` |
| PPPoE pela OLT | `onu SN iphost 1 pppoe ...` |
| alias | `onu SN alias maria_al` |

O modo sai do flow: `flow-type pbmp 1` = **bridge**, `veip` = **router** (OMCI/TR-069),
`iphost 1` = **iphost** (a ONU disca PPPoE com usuário/senha gravados pela OLT, ou pega
IP por DHCP/TR-069 quando não há PPPoE — ≈470 ONUs iphost dos backups não têm).

A sugestão é a receita mais comum entre as ONUs do **mesmo fabricante na PON** (4
primeiras letras do serial), depois a PON toda, depois a OLT (mesmo fabricante e
todas). Cada cartão mostra a origem ("5 de 5 ONUs (PON, mesmo fabricante)").

## Comandos de uma ONU

```
configure terminal
interface gpon1/4
onu add serial-number prks00d09caa
onu prks00d09caa flow-profile vlan204_router            ← primeiro: cria a iphost/veip
onu prks00d09caa ethernet-profile auto-on uni-port 1    ← se "LAN" preenchido
onu prks00d09caa vlan-translation-profile vlan_204 uni-port 1   ← se escolhida
onu prks00d09caa iphost 1 pppoe nat enable              ┐
onu prks00d09caa iphost 1 pppoe contrigger alwayson idletimer 1200
onu prks00d09caa iphost 1 pppoe auth auto               │ só com "PPPoE na OLT"
onu prks00d09caa iphost 1 pppoe username maria_al password ******  ┘
onu prks00d09caa upstream-fec disabled                  ← "FEC off"
onu prks00d09caa alias maria_al                         ← opcional; espaço vira _
onu reset prks00d09caa                                  ← "reset" (padrão ligado)
end
...
copy running-config startup-config                      ← uma vez, no fim do lote
```

O serial vai em minúsculas (como a OLT grava). A senha PPPoE vai para a OLT, mas sai
mascarada (`******`) no preview, no log da tela e na auditoria `AcaoOltPon`.

### Avisos (não bloqueiam)

- VLAN do flow fora da lista da PON (`switchport trunk allowed vlan` + as de
  `switchport dot1q encapsulation N vlan-list`). PON sem lista deixa passar tudo.
- VLAN do flow fora do `vlan database`.
- flow/vlan-translation fora do backup; serial já no backup; alias já usado (o alias
  também serve para endereçar a ONU na CLI, então precisa ser único).

## Criar perfis

```
configure terminal
vlan database / vlan 209 / exit                         ← só se a VLAN não existe
gpon profile bandwidth Internet                         ← só se "Criar novo bandwidth"
traffic-type internet maximum-bandwidth 1024000         ← 256–1244160 kbps, passos de 64
exit
gpon profile flow bridge_vlan_209
add flow                                                ← sem nome: a OLT cria bridge_vlan_209-1
bridge_vlan_209-1 encryption disable
bridge_vlan_209-1 flow-type pbmp 1                      ← veip / iphost 1 conforme o tipo
bridge_vlan_209-1 vlan 209 service Internet             ← "service" = bandwidth
exit
gpon profile vlan-translation _209                      ← opcional
add translation access 209 prio 4
exit
interface 10giga-ethernet0/0                            ← uplinks marcadas que não têm a VLAN
switchport trunk allowed vlan add 209
exit
interface gpon1/8                                       ← PONs marcadas (só as que têm lista)
switchport trunk allowed vlan add 209
exit
end
copy running-config startup-config
```

O `add flow # bridge_vlan_209-1` do running-config é só o comentário com o nome que a
OLT gerou: o comando é `add flow`, sem argumento (ajuda `?` da P.MATA-11). Nome de
flow, bandwidth ou vlan-translation que já existe no backup é recusado — entrar num
perfil existente edita o perfil de todas as ONUs dele. Antes de gravar, o CRM confere ao
vivo (`show running-config | include gpon profile flow NOME`) que o flow não existe.
Na Parks o `| include` só filtra com a paginação ligada: o `ShellParks.enviar` troca para
`terminal length 50` durante comandos com `|` e volta para `terminal length 0` depois.
Como não há commit, uma recusa no meio para a criação: o que veio antes já entrou (sem
salvar na flash), e o log mostra onde parou. Com sucesso, o CRM dispara um backup da OLT
para os perfis novos entrarem nos selects.

O isolamento de VLAN (`vlan N isolated` / `uplink isolated vlan`) não é configurado.

## Remover a ONU recém-provisionada

Cada ONU que entrou ganha o botão **🗑 Remover ONU**. O CRM confere com
`show gpon onu SN summary` que o serial está na mesma PON e grava `no onu SN` +
`copy running-config startup-config`.

## Endpoints

| Método | URL | |
|---|---|---|
| GET | `acessos/<id>/onu-pk/` | perfis/PONs/VLANs do backup (sem conectar) |
| POST | `acessos/<id>/onu-pk/pendentes/` | unconfigured + blacklist ao vivo, com sugestão |
| POST | `acessos/<id>/onu-pk/executar/` | `preview: true` (JSON) ou execução (SSE) |
| POST | `acessos/<id>/onu-pk/perfis/` | `acao: preview|executar` |
| POST | `acessos/<id>/onu-pk/remover/` | `acao: preview|executar` |

Permissão igual às outras abas: backoffice + ferramenta `scripts` + acesso ao host.
Um lock por OLT (`onupk:lock:<id>`, 15 min) impede dois provisionamentos ao mesmo tempo.

## Validação

- Leitura ao vivo em 15/12/2026: OLT01_ALIANCA (CALLFRAN, acesso 60, login 4,8 s pelo
  proxy, sem pendentes) e OLT-P.MATA-11 (DS TECH, acesso 558: `hwtc327fc055` na
  gpon1/8 via blacklist, sugestão `VROUTER_100` veip, LAN 1-4, "5 de 5 ONUs").
- A escrita (`onu add` + atributos + `copy`) segue a forma vista nas sessões gravadas dos
  operadores, mas **ainda não foi executada pelo CRM** numa OLT. A primeira ONU real
  deve ser acompanhada pelo log da aba.
