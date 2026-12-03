# OpenVPN Server no MikroTik do cliente (aba VPN)

## O que é

Na aba **VPN** do cliente, **"OpenVPN — Configuração automatizada em MikroTik"** entra por SSH na
RB do cliente, monta nela um **servidor** OpenVPN (CA + certificados + usuário PPP) e devolve um
`.ovpn` para o técnico conectar o notebook direto na RB — o mesmo papel de um L2TP de acesso remoto.

Não confundir com o **Túnel OpenVPN (aba Túneis)** — `openvpn_tunnel_manager.py`,
[tunel_openvpn_mikrotik.md](tunel_openvpn_mikrotik.md) — em que a RB é **cliente** do servidor da CRM.

Código: `clientes/openvpn_manager.py` (`executar_config_openvpn`, `adicionar_usuario_openvpn`).
Modelos: `OpenVPNConfig`, `OpenVPNUsuario`. Testes: `clientes/tests_openvpn_manager.py`.

## Fluxo

1. Conecta por SSH (direto, pelo túnel OpenVPN da CRM ou pelo `ProxyServer` do cliente).
2. **Checagens prévias — só leitura.** Se alguma barrar, a execução para **antes do primeiro
   comando** e a RB fica exatamente como estava (status *Erro* com o motivo):
   - servidor OpenVPN do próprio cliente já em uso (ver abaixo);
   - escolha do profile PPP (ver abaixo);
   - no pool próprio, colisão do pool com rotas da RB.
3. Certificados (CA, `Servidor-OPEN`, cliente), secret PPP `service=ovpn`, regra de input da porta,
   `ovpn-server` (`set` no v6 e na maioria dos v7; `add` nos v7 com lista de instâncias).
4. Baixa CA/cert/chave (SFTP, com fallback por comando), gera o `.ovpn` (`redirect-gateway def1`).

O log da configuração (botão **Logs**) começa com linhas `#` dizendo qual profile foi usado e por quê.

## `.ovpn` pronto para importar (usuário/senha embutidos)

Desde 03/12/2026 o `.ovpn` já sai com o nome do perfil e as credenciais do PPP secret, sem
editar à mão:

```
setenv FRIENDLY_NAME "SICONECT"
...
<auth-user-pass>
<vpn_username>
<vpn_password>
</auth-user-pass>
```

- `FRIENDLY_NAME` = trecho depois do último ` - ` do nome do cliente ("Open Conect LTDA - SICONECT"
  → `SICONECT`). Porte/natureza jurídica (ME, EPP, LTDA, EIRELI…) não conta: "VTX FIBRA TELECOM
  LTDA - ME" → `VTX FIBRA TELECOM`. Sem ` - `, o nome inteiro. Usuário adicional: `<cliente> - <nome do usuário>`.
- O bloco `<auth-user-pass>` toma o lugar da linha solta `auth-user-pass` (que faria o cliente
  pedir a senha de novo).
- Tudo passa por `completar_ovpn` (idempotente) **também no download** — os `.ovpn` gerados antes
  disso já saem completos, sem reexecutar nada na RB.
- Usuários adicionais: cada linha da lista "Usuários adicionais" tem o botão **Baixar .ovpn**
  quando o status fica concluído (com as credenciais daquele usuário).
- Inline `<auth-user-pass>` exige OpenVPN Connect ou OpenVPN ≥ 2.6.
- O IP público passa por `limpar_ip_publico` ao criar e ao gerar: `"1.2.3.4:"`, `"1.2.3.4:61194"`,
  `"http://1.2.3.4/"` viram `1.2.3.4`. No download, a linha `remote` de arquivo antigo também é
  limpa. Achado real: VTX, 03/12/2026, `remote 168.181.144.0: 61194` não conectava.

## Nova VPN no servidor que já existe (modo `anexar`)

O fluxo acima **apaga e recria** a CA, o `Servidor-OPEN`, o pool, o profile, o NAT e a regra de
firewall, e reconfigura o `ovpn-server`. Numa RB com OpenVPN em produção isso derruba todo mundo:
a CA nova não reconhece os certificados que já estão nos `.ovpn` dos usuários.

No modal, **O que fazer na RB → "Nova VPN no servidor que já existe"** (`OpenVPNConfig.modo =
'anexar'`, `_anexar_ao_servidor_existente`) só **adiciona** coisas:

1. **Leitura (nada é alterado se alguma barrar):**
   - escolhe o servidor ativo da porta informada ou, se a RB tiver um só, esse (a porta da config
     passa a ser a dele). Sem servidor ativo, ou com vários e nenhum na porta informada, recusa;
   - pega a CA que assinou o certificado do servidor (`/certificate get ... ca`) e confere se ela tem
     a chave privada na RB. Servidor autoassinado ou CA importada sem chave não servem;
   - recusa se já existir certificado com o nome da VPN ou secret PPP com o usuário. **Nada é
     removido**, ao contrário do modo completo, que faz `remove` antes de `add`;
   - profile PPP: o mais usado pelos secrets `service=ovpn` que já existem. Sem nenhum, `default`,
     e aí vale o `default-profile` do servidor;
   - cifra, auth, protocolo (tcp/udp) e modo (ip/ethernet) do `.ovpn` vêm do próprio servidor
     (`_params_cliente_ovpn`). `remote-cert-tls server` só entra se o certificado do servidor tiver
     `tls-server`.
2. **Escrita:** `/certificate add` + `sign ca=<CA existente>`, export para arquivos com nome
   próprio (`crm-ovpn-<id>*.crt/.key`, apagados depois do download) e `/ppp secret add`.

Usuários adicionais de uma config `anexar` seguem a mesma regra (CA gravada em `ca_nome`, nome
repetido é recusa). Validado ao vivo, só a parte de leitura, em 02/12/2026: RB4011 7.24.1, que tem
lista de instâncias, e CCR1016 6.49.23, que tem servidor único. Nas duas a CA `CA` tem chave
privada e nomes repetidos (`mmarinho`, `vpn.tomich`) foram barrados.

## Profile PPP: o usuário cai na faixa que a rede já conhece

**Padrão (recomendado):** o usuário OpenVPN entra no **profile de VPN que a RB já usa** — o dos
secrets L2TP/PPTP/SSTP/OVPN do próprio cliente. `_detectar_profile_vpn` pega o mais usado entre os
que têm `local-address` e `remote-address` apontando para um pool. Ficam de fora os secrets
`pppoe`/`any` e o próprio `OPEN_VPN`. **Plano de assinante nunca serve**, mesmo que algum secret de
VPN aponte para ele: são descartados o `default-profile` dos pppoe-servers, profiles usados por
secrets pppoe e profiles com `rate-limit`. Achado real: na ALTA RADIO, um secret pptp usava o profile
`pppoe` (IP público local, pool `CGNAT_01`), que é o default dos 12 pppoe-servers. Na dúvida, a
plataforma cai no pool próprio.

Nesse modo a plataforma **não cria** pool, profile nem NAT: o usuário herda o roteamento e o NAT que
já funcionam para o L2TP. O rate-limit do cadastro não se aplica.

**Pool próprio** (`OPEN_VPN` + `POOL_OpenVPN` + regra `NAT_OpenVPN`): só quando a RB não tem nenhum
profile de VPN reaproveitável, ou quando o operador escolhe em *Configurações avançadas → Profile
PPP dos usuários*. Antes de criar, `_rotas_no_pool` confere se o pool (ou o IP local) se sobrepõe a
alguma rota da RB — se sim, aborta pedindo outro pool.

`OpenVPNConfig.ppp_profile` guarda o profile usado, que aparece no card da configuração. Usuários
adicionais (`adicionar_usuario_openvpn`) entram no mesmo profile.

### Por que (achado real, CONECTONLINE, 10/09/2026)

Na mesma RB, o L2TP acessava tudo e o OpenVPN gerado não alcançava algumas redes. O túnel subia
normalmente (log `paulo logged in, 192.168.250.254`); a diferença era **onde o usuário caía**:

| | L2TP (feito pelo cliente) | OpenVPN (como era gerado) |
|---|---|---|
| Profile | `VPN-Profile` | `OPEN_VPN` |
| IP do usuário | `10.190.180.x` (Pool-VPN) | `192.168.250.x` — pool fixo |
| NAT | com exceções (`dst-address-list=!LOOPBACKVPNS`) | `NAT_OpenVPN`: tudo para o IP público |

- **192.140.66.160:** as loopbacks dos sites Starlink ligados por L2TP (`LOOPBACKVPNS`,
  172.25.255.0/24) são isentas de NAT para o pool do L2TP. O usuário OpenVPN chegava lá com origem
  pública, e o site respondia pela própria internet — a resposta nunca voltava.
- **45.180.36.1:** o tráfego que sai pela `Procyon-VPN` (10.201.116.0/24) não passa por NAT, e a
  outra ponta não sabe voltar para 192.168.250.x.

A varredura das demais RBs mostrou o mesmo padrão: o NAT do próprio cliente sempre tem exceção para
destino interno (`!SEM-NAT-IPS-PUBLICOS`, `!PRIVADO`…), e o `NAT_OpenVPN` nunca teve. O 192.168.250.x
também já aparecia na rede de alguns clientes (rotas OSPF, uma "VPN LOJA" com o mesmo /25).

## Conecta mas não acessa a rede interna: route-gateway fora da faixa

O ovpn-server do RouterOS manda ao cliente `topology subnet`, `ifconfig <IP do pool> <netmask do
servidor>` e `route-gateway <local-address do profile PPP>`. Quando o local-address não cai na
sub-rede do IP do cliente, o cliente recusa o gateway (Linux: `Nexthop has invalid gateway`;
Windows: "route gateway is not reachable"). Aí as rotas do `redirect-gateway def1` não entram:
o túnel sobe, mas o tráfego para a rede interna sai pela internet local do técnico. Da RB o
ping funciona, pelo túnel não.

**Achado real (VTX, 03/12/2026):** profile `PROFILE-VPN` com local `10.255.255.255` e pool `VPN`
`10.35.2.10-15` (netmask 24). PUSH_REPLY: `route-gateway 10.255.255.255, ifconfig 10.35.2.14
255.255.255.0`. Com a rota entrando pelo túnel, `172.16.200.132` respondeu 4/4.

**Correção (na RB, não no .ovpn):** `calcular_route_gateway` escolhe um IP da sub-rede do cliente
fora do pool (o `.1`, ou o penúltimo se o `.1` estiver no pool). `_profile_na_faixa` cria o profile
`<profile>-OVPN`, uma cópia do profile de VPN com esse `local-address`, e só os usuários OpenVPN da
plataforma entram nele. O profile original, usado por L2TP/PPTP, não muda. Isso roda sozinho
na geração (modo completo). No pool próprio, um IP local fora da /24 do pool barra a execução
antes de mexer na RB.

> A primeira tentativa (03/12/2026) punha `pull-filter ignore "route-gateway"` + `route-gateway`
> no `.ovpn`. Funciona no OpenVPN 2.x, mas o **OpenVPN Connect recusa o arquivo** ("Connection
> failed"), porque para ele `route-gateway` só pode vir do servidor. O download tira essas linhas
> dos arquivos que saíram com elas. Não reintroduza.

Para VPNs já geradas: `python manage.py openvpn_route_gateway` só confere.
`--id N --aplicar` corrige na RB: cria o profile e troca o profile dos secrets da plataforma.
O `.ovpn` não muda, então não precisa baixar de novo.

Para reproduzir: `openvpn --config x.ovpn --ifconfig-noexec --route-noexec --pull-filter ignore
redirect-gateway` mostra o PUSH_REPLY sem mexer nas rotas do servidor. `/ip route check` na
RB é interativo e prende a sessão SSH, então não use.

## Servidor OpenVPN que já existe na RB

No RouterOS v6 (e na maioria dos v7) só existe **um** `ovpn-server`, e o `set` da plataforma trocava
porta, certificado e profile do servidor que o cliente já usava. Achado real: na 45.180.36.1 o
servidor próprio do cliente (porta 51194, certificados `ovpn-server`/`ovpn-ca`) virou o da
plataforma na 61194.

Agora `_checar_servidor_existente` aborta se o servidor estiver ativo com um certificado que não é
o `Servidor-OPEN` da plataforma. Nos v7 com lista de instâncias, a plataforma remove **só as
instâncias dela** (antes era `remove [find]`, que apagava todas) e só barra se uma instância do
cliente já usa a mesma porta.

O dono é decidido pelo **certificado**, não pelo nome. No PROMOFI, a instância tem o nome da
configuração (`VPN-PROMOFI`), mas alguém trocou o certificado para `SRV-PROMOFI`, e ela atende 60
usuários. Reexecutar ali é barrado de propósito: recriar com `Servidor-OPEN` derrubaria todos eles.

Na checagem de colisão do pool, rotas desabilitadas e as dinâmicas de sessões OpenVPN não contam.

## NAT do pool próprio

`_pool_cidr` passou a devolver o menor prefixo que cobre o pool inteiro. Antes era sempre "IP
inicial + /25", que só acertava o pool padrão `.128-.254`: num pool `.2-.254` o NAT cobria só
`.0/25`, e quem recebia IP de `.128` para cima ficava sem internet.

## Configurações antigas

As configurações criadas antes desta mudança ficam como estão na RB (`ppp_profile = OPEN_VPN`). A
plataforma não reconfigura nada sozinha: o comportamento novo só vale ao criar uma configuração ou
ao reexecutar uma (**Tentar Novamente**, que aparece em configurações com erro). Para corrigir uma
RB já gerada sem reexecutar, mova os secrets para o profile de VPN do cliente:

```
/ppp secret set [find profile=OPEN_VPN] profile=VPN-Profile
```

(troque `VPN-Profile` pelo profile que os secrets L2TP da RB usam) e reconecte. A regra
`NAT_OpenVPN` fica sem uso e pode ser removida.

## Diagnóstico rápido

| Sintoma | Onde olhar |
|---|---|
| Conecta, mas nada da rede interna responde (da RB pinga) | PUSH_REPLY: `route-gateway` fora da faixa do `ifconfig`, ver seção acima |
| Conecta, mas algumas redes não respondem | `/ppp active print where service=ovpn`: o endereço está na mesma faixa do L2TP? Se estiver em `192.168.250.x`, é o caso acima |
| Erro "servidor OpenVPN próprio ativo" | a RB já tem OpenVPN do cliente; combine com ele antes (o v6 só tem um servidor) |
| Erro "pool se sobrepõe a rotas" | a faixa já existe na rede do cliente — escolha outro pool nas Configurações avançadas |
| Se ainda sobrar destino inacessível | MTU: `ovpn-server` com `max-mtu` 1500 × L2TP com 1450 |
