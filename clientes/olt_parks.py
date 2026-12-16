"""
Provisionamento de ONU em OLT Parks (Fiberlink 30024 / 30028 / 40016) — a
contraparte Parks de `olt_provisionamento.py` (Huawei) e `olt_datacom.py`.
Endpoints em `onu_prov_parks_views.py`, aba "ONU Parks" do painel ⚡ Scripts.

O que muda em relação aos outros dois:

- **A ONU é endereçada pelo serial, não por um ID.** `onu add serial-number
  prks00d09caa` dentro de `interface gpon1/4`, e daí em diante tudo é
  `onu prks00d09caa <atributo>`. O índice é a OLT que escolhe. Não há ID para
  conferir ao vivo (o risco do Datacom, de editar outro assinante, não
  existe): se o serial já estiver cadastrado a OLT responde
  `% Serial already exists.` e nada é tocado.
- **Os perfis são outros.** O serviço sai do `gpon profile flow` (VLAN +
  `flow-type pbmp 1` = bridge, `veip` = router OMCI, `iphost 1` = PPPoE
  discado pela própria ONU, com usuário/senha cadastrados pela OLT), da
  `gpon profile vlan-translation` (porta untagged → VLAN) e do
  `ethernet-profile auto-on uni-port 1-4`. Cada ONU do backup é uma
  "receita" com esses campos, e a sugestão é a receita mais comum da PON.
- **Não existe commit.** Cada linha vale na hora. Uma recusa depois do
  `onu add` desfaz com `no onu <sn>` (a ONU é a que acabamos de criar), e no
  fim do lote `copy running-config startup-config` grava na flash.
- **O SSH é frágil:** o `invoke_shell` do Paramiko derruba a CLI do firmware
  (ver `views._executar_comandos_pexpect`). A sessão aqui é o `ssh` do
  sistema via pexpect, pelo mesmo túnel/VPN do backup.

Formatos conferidos nos backups das Parks da CALLFRAN (Aliança, Bela Vista),
DS TECH (≈40 OLTs), Startnet e WOW, e nas sessões gravadas de operadores
(`show gpon onu unconfigured`, `show gpon blacklist`, `onu add serial-number`,
`% Serial already exists.`, `%SYS-5: Configuration saved.`).
"""
import re
import time
from collections import Counter

MAX_ONUS_LOTE = 64
MODOS = {
    'bridge': 'Bridge (pbmp — porta LAN na VLAN)',
    'veip': 'Router (veip — ONU roteadora/TR-069)',
    'iphost': 'Router PPPoE pela OLT (iphost)',
}
VT_ALVOS = ('uni-port 1', 'iphost 1', 'veip')
TRAFFIC_TIPOS = ('internet', 'management', 'voip', 'iptv')


class ProvisionamentoInvalido(Exception):
    """Pedido recusado antes de conectar: a mensagem vai para o operador."""


_PON_RE = re.compile(r'^gpon\d+/\d+$')
_SN_RE = re.compile(r'^[a-z0-9]{4}[0-9a-f]{8}$')
_NOME_RE = re.compile(r'^[A-Za-z0-9_.\-]{1,32}$')
_ALIAS_RE = re.compile(r'[^A-Za-z0-9_.\-@]+')
_PPPOE_RE = re.compile(r'^[A-Za-z0-9_.\-@:+]{1,64}$')
_PORTAS_RE = re.compile(r'^\d(-\d)?$')


# ─── Backup (show running-config) ────────────────────────────────────────────

_IF_GPON_RE = re.compile(r'^interface (gpon\d+/\d+)\s*$')
_IF_RE = re.compile(r'^interface (\S+)\s*$')
_BW_RE = re.compile(r'^gpon profile bandwidth (\S+)\s*$')
_FLOW_RE = re.compile(r'^gpon profile flow (\S+)\s*$')
_VT_RE = re.compile(r'^gpon profile vlan-translation (\S+)\s*$')
_ONU_ADD_RE = re.compile(r'^ onu add serial-number (\S+)\s*$')
_ONU_ATR_RE = re.compile(r'^ onu ([A-Za-z0-9@]{12}) (.+?)\s*$')


def eh_olt_parks(conteudo):
    """Running-config de OLT Parks: interface gponX/Y e gpon profile flow."""
    texto = conteudo or ''
    return bool(re.search(r'^interface gpon\d+/\d+\s*$', texto, re.M)
                and re.search(r'^gpon profile (flow|bandwidth) ', texto, re.M))


def expandir_vlans(lista):
    """'1,100,201-208' → {1, 100, 201, ..., 208}."""
    vlans = set()
    for parte in (lista or '').replace(' ', '').split(','):
        if not parte:
            continue
        if '-' in parte:
            a, _, b = parte.partition('-')
            if a.isdigit() and b.isdigit() and int(a) <= int(b) <= 4094:
                vlans.update(range(int(a), int(b) + 1))
        elif parte.isdigit():
            vlans.add(int(parte))
    return vlans


def _blocos(conteudo):
    """Quebra o running-config em blocos de nível 0: (cabeçalho, [linhas]).
    Ignora o cabeçalho do arquivo de backup do CRM e os `--More--`."""
    bloco = None
    for bruta in (conteudo or '').splitlines():
        linha = re.sub(r'^(--More--\s*)+', '', bruta.rstrip('\r').rstrip())
        if not linha:
            continue
        if not linha.startswith(' '):
            if bloco:
                yield bloco
            bloco = None if linha == '!' else (linha, [])
            continue
        if bloco:
            bloco[1].append(linha)
    if bloco:
        yield bloco


def _nova_onu(sn):
    return {'sn': sn, 'flow': '', 'vt': '', 'vt_alvo': '', 'eth_perfil': '', 'eth_portas': '',
            'fec_off': False, 'pppoe': False, 'alias': ''}


def _parse_pon(linhas):
    pon = {'onus': {}, 'vlans': set(), 'encap': {}, 'shutdown': False, 'descricao': ''}
    for l in linhas:
        m = _ONU_ADD_RE.match(l)
        if m:
            sn = m.group(1).lower()
            pon['onus'][sn] = _nova_onu(sn)
            continue
        m = _ONU_ATR_RE.match(l)
        if m:
            sn, resto = m.group(1).lower(), m.group(2)
            o = pon['onus'].setdefault(sn, _nova_onu(sn))
            p = resto.split()
            if p[0] == 'flow-profile' and len(p) > 1:
                o['flow'] = p[1]
            elif p[0] == 'vlan-translation-profile' and len(p) > 2:
                o['vt'], o['vt_alvo'] = p[1], ' '.join(p[2:])
            elif p[0] == 'ethernet-profile' and len(p) > 3:
                o['eth_perfil'], o['eth_portas'] = p[1], p[3]
            elif resto.startswith('upstream-fec disabled'):
                o['fec_off'] = True
            elif resto.startswith('iphost') and ' pppoe ' in resto:
                o['pppoe'] = True
            elif p[0] == 'alias' and len(p) > 1:
                o['alias'] = ' '.join(p[1:])
            continue
        s = l.strip()
        if s == 'shutdown':
            pon['shutdown'] = True
        elif s.startswith('description '):
            pon['descricao'] = s[12:].strip()
        elif s.startswith('switchport trunk allowed vlan '):
            pon['vlans'] |= expandir_vlans(s.split()[-1])
        else:
            m = re.match(r'switchport dot1q encapsulation (\d+) vlan-list (\S+)', s)
            if m:
                pon['encap'][int(m.group(1))] = sorted(expandir_vlans(m.group(2)))
    return pon


def _parse_flow(nome, linhas):
    """`add flow # NOME-1` abre um flow; `NOME-1 flow-type pbmp 1`,
    `NOME-1 vlan 201 service Internet` o descrevem."""
    flows = {}
    for l in linhas:
        s = l.strip()
        m = re.match(r'add flow # (\S+)', s)
        if m:
            flows.setdefault(m.group(1), {'nome': m.group(1), 'tipo': '', 'vlan': None, 'service': ''})
            continue
        p = s.split()
        if len(p) < 2 or p[0] not in flows:
            continue
        f = flows[p[0]]
        if p[1] == 'flow-type':
            f['tipo'] = ' '.join(p[2:])
        elif p[1] == 'vlan' and len(p) > 2 and p[2].isdigit():
            f['vlan'] = int(p[2])
            if len(p) > 4 and p[3] == 'service':
                f['service'] = p[4]
    lista = list(flows.values())
    tipos = [f['tipo'] for f in lista]
    if any(t.startswith('iphost') for t in tipos):
        modo = 'iphost'
    elif any(t.startswith('veip') for t in tipos):
        modo = 'veip'
    else:
        modo = 'bridge'
    return {'nome': nome, 'flows': lista, 'modo': modo,
            'vlans': sorted({f['vlan'] for f in lista if f['vlan']}),
            'texto': [f'gpon profile flow {nome}'] + linhas}


def parse_backup(conteudo):
    """Tudo que o provisionamento precisa, lido do `show running-config`."""
    r = {'hostname': '', 'pons': {}, 'bandwidths': {}, 'flows': {}, 'vts': {},
         'vlans': set(), 'uplinks': {}, 'sns': {}, 'aliases': {}}
    for cab, linhas in _blocos(conteudo):
        if cab.startswith('hostname '):
            r['hostname'] = cab.split(None, 1)[1].strip()
            continue
        m = _IF_GPON_RE.match(cab)
        if m:
            r['pons'][m.group(1)] = _parse_pon(linhas)
            continue
        m = _IF_RE.match(cab)
        if m:
            vl = set()
            for l in linhas:
                s = l.strip()
                if s.startswith('switchport trunk allowed vlan '):
                    vl |= expandir_vlans(s.split()[-1])
            if vl:
                r['uplinks'][m.group(1)] = vl
            continue
        m = _BW_RE.match(cab)
        if m:
            r['bandwidths'][m.group(1)] = {'nome': m.group(1), 'texto': [cab] + linhas,
                                          'traffic': ' '.join(l.strip() for l in linhas)}
            continue
        m = _FLOW_RE.match(cab)
        if m:
            r['flows'][m.group(1)] = _parse_flow(m.group(1), linhas)
            continue
        m = _VT_RE.match(cab)
        if m:
            regras = [l.strip()[len('add translation '):] for l in linhas
                      if l.strip().startswith('add translation ')]
            vlan = next((int(x.split()[1]) for x in regras
                         if x.startswith('access ') and x.split()[1].isdigit()), None)
            r['vts'][m.group(1)] = {'nome': m.group(1), 'regras': regras, 'vlan': vlan,
                                   'texto': [cab] + linhas}
            continue
        if cab == 'vlan database':
            for l in linhas:
                mv = re.match(r'^ vlan ([\d,\-]+)\s*$', l)
                if mv:
                    r['vlans'] |= expandir_vlans(mv.group(1))
    for pon, dados in r['pons'].items():
        for o in dados['onus'].values():
            r['sns'][o['sn']] = pon
            if o['alias']:
                r['aliases'][o['alias'].lower()] = f'{pon} {o["sn"]}'
    return r


def vlans_da_pon(backup, pon):
    """VLANs que passam na PON: allowed vlan + as de dentro do dot1q
    encapsulation (QinQ). None quando a PON não tem lista (passa tudo)."""
    p = backup['pons'].get(pon)
    if not p:
        return None
    if not p['vlans'] and not p['encap']:
        return None
    return set(p['vlans']) | {v for vs in p['encap'].values() for v in vs}


def uplinks_do_backup(backup):
    """Interfaces não-GPON com trunk, da que leva mais VLANs para a que leva menos."""
    return [{'interface': i, 'vlans': len(v)}
            for i, v in sorted(backup['uplinks'].items(), key=lambda x: -len(x[1]))]


def _chave_pon(p):
    return [int(n) for n in re.findall(r'\d+', p)]


def resumo_inventario(backup):
    return [{'pon': p, 'onus': len(d['onus']), 'descricao': d['descricao'],
             'vlans': sorted(vlans_da_pon(backup, p) or [])}
            for p, d in sorted(backup['pons'].items(), key=lambda x: _chave_pon(x[0]))]


# ─── ONUs pendentes ──────────────────────────────────────────────────────────

_UNCONF_RE = re.compile(r'^\s*(gpon\d+/\d+)\s*\|\s*([A-Za-z0-9@]{12})\s*\|\s*(.*?)\s*$')
_BLACK_RE = re.compile(r'^\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([A-Za-z0-9@]{12})\s*\|\s*(.*?)\s*$')


def parse_pendentes(unconfigured, blacklist=''):
    """`show gpon onu unconfigured` (firmware novo, traz o modelo):

        Interface       | Serial       | Model
        gpon1/4         | prks00d09caa | FiberLink101

    e `show gpon blacklist` (todo firmware; "UNKNOWN SERIAL" = sem cadastro):

        Slot | Port | Serial       | Cause
           1 |    8 | prks00d59310 | UNKNOWN SERIAL

    Serial corrompido pela fibra (`@rks00d513b0`) fica de fora."""
    vistos, onus = set(), []
    for linha in (unconfigured or '').splitlines():
        m = _UNCONF_RE.match(linha)
        if not m:
            continue
        sn = m.group(2).lower()
        if sn in vistos or not _SN_RE.match(sn):
            continue
        vistos.add(sn)
        onus.append({'pon': m.group(1), 'sn': sn, 'modelo': m.group(3), 'origem': 'unconfigured'})
    for linha in (blacklist or '').splitlines():
        m = _BLACK_RE.match(linha)
        if not m:
            continue
        sn = m.group(3).lower()
        if sn in vistos or not _SN_RE.match(sn):
            continue
        vistos.add(sn)
        onus.append({'pon': f'gpon{m.group(1)}/{m.group(2)}', 'sn': sn, 'modelo': '',
                     'origem': f'blacklist ({m.group(4).strip().lower()})'})
    return onus


def vendor_do_sn(sn):
    return (sn or '')[:4].lower()


# ─── Sugestão (maioria da PON) ───────────────────────────────────────────────

_RECEITA = ('flow', 'vt', 'vt_alvo', 'eth_perfil', 'eth_portas', 'fec_off', 'pppoe')


def _receita(o):
    return tuple(o[k] for k in _RECEITA)


def sugerir(backup, pon, sn=''):
    """Flow, vlan-translation, ethernet-profile e FEC mais usados pelas ONUs
    já cadastradas: primeiro do mesmo fabricante na PON, depois a PON toda,
    depois a OLT (mesmo fabricante, e por fim todas)."""
    onus_pon = list(backup['pons'].get(pon, {}).get('onus', {}).values())
    todas = [o for d in backup['pons'].values() for o in d['onus'].values()]
    vend = vendor_do_sn(sn)
    escolha, origem = None, ''
    for grupo, nome in (([o for o in onus_pon if vendor_do_sn(o['sn']) == vend], 'PON, mesmo fabricante'),
                        (onus_pon, 'PON'),
                        ([o for o in todas if vendor_do_sn(o['sn']) == vend], 'OLT, mesmo fabricante'),
                        (todas, 'OLT')):
        receitas = [_receita(o) for o in grupo if o['flow']]
        if receitas:
            escolha, n = Counter(receitas).most_common(1)[0]
            origem = f'{n} de {len(receitas)} ONUs ({nome})'
            break
    sug = {'flow': '', 'vt': '', 'vt_alvo': '', 'eth_perfil': 'auto-on', 'eth_portas': '1',
           'fec_off': True, 'pppoe': False, 'origem': origem or 'backup sem ONUs'}
    if escolha:
        sug.update(zip(_RECEITA, escolha))
    fl = backup['flows'].get(sug['flow'])
    sug['modo'] = fl['modo'] if fl else 'bridge'
    sug['vlan'] = (fl['vlans'] or [None])[0] if fl else None
    sug['pppoe'] = bool(sug['pppoe']) and sug['modo'] == 'iphost'
    return sug


# ─── Validação e comandos ────────────────────────────────────────────────────

def _inteiro(valor, nome, minimo, maximo, obrigatorio=True):
    if valor in (None, '') and not obrigatorio:
        return None
    try:
        v = int(valor)
    except (TypeError, ValueError):
        raise ProvisionamentoInvalido(f'{nome} inválido: {valor!r}')
    if not minimo <= v <= maximo:
        raise ProvisionamentoInvalido(f'{nome} fora da faixa {minimo}–{maximo}: {v}')
    return v


def _perfil(nome, rotulo, obrigatorio=True):
    nome = str(nome or '').strip()
    if not nome and not obrigatorio:
        return ''
    if not _NOME_RE.match(nome):
        raise ProvisionamentoInvalido(f'{rotulo} inválido: {nome!r} (letras, números, _ . -; até 32)')
    return nome


def alias_onu(texto):
    """O alias vai sem espaço (os backups usam _ e -), até 40 caracteres."""
    return _ALIAS_RE.sub('_', str(texto or '').strip()).strip('_')[:40]


def validar_item(item, backup):
    """Normaliza um cartão; devolve (item, avisos)."""
    pon = str(item.get('pon') or '').strip()
    if not _PON_RE.match(pon) or pon not in backup['pons']:
        raise ProvisionamentoInvalido(f'PON {pon!r} não existe no backup desta OLT.')
    sn = str(item.get('sn') or '').strip().lower()
    if not _SN_RE.match(sn):
        raise ProvisionamentoInvalido(f'Serial {sn!r} inválido (4 letras/números + 8 hex, ex.: prks00d09caa).')
    it = {
        'pon': pon, 'sn': sn,
        'flow': _perfil(item.get('flow'), 'Flow-profile'),
        'vt': _perfil(item.get('vt'), 'Vlan-translation-profile', obrigatorio=False),
        'vt_alvo': str(item.get('vt_alvo') or '').strip(),
        'eth_perfil': _perfil(item.get('eth_perfil') or 'auto-on', 'Ethernet-profile'),
        'eth_portas': str(item.get('eth_portas') or '').strip(),
        'fec_off': bool(item.get('fec_off', True)),
        'alias': alias_onu(item.get('alias')),
        'reset': bool(item.get('reset', True)),
        'pppoe_user': str(item.get('pppoe_user') or '').strip(),
        'pppoe_senha': str(item.get('pppoe_senha') or '').strip(),
    }
    if it['eth_portas'] and not _PORTAS_RE.match(it['eth_portas']):
        raise ProvisionamentoInvalido(f'{sn}: portas LAN inválidas: {it["eth_portas"]!r} (ex.: 1 ou 1-4).')
    if it['vt']:
        if it['vt_alvo'] not in VT_ALVOS:
            raise ProvisionamentoInvalido(f'{sn}: destino da vlan-translation inválido: {it["vt_alvo"]!r}.')
    else:
        it['vt_alvo'] = ''
    fl = backup['flows'].get(it['flow'])
    it['modo'] = fl['modo'] if fl else str(item.get('modo') or 'bridge')
    if it['modo'] not in MODOS:
        it['modo'] = 'bridge'
    # PPPoE discado pela ONU com usuário/senha gravados pela OLT: só faz
    # sentido com flow iphost (sem PPPoE, a iphost pega IP por DHCP/TR-069).
    it['pppoe'] = bool(item.get('pppoe')) and it['modo'] == 'iphost'
    if it['pppoe']:
        if not _PPPOE_RE.match(it['pppoe_user']):
            raise ProvisionamentoInvalido(f'{sn}: informe o usuário PPPoE (sem espaço).')
        if not _PPPOE_RE.match(it['pppoe_senha']):
            raise ProvisionamentoInvalido(f'{sn}: informe a senha PPPoE (sem espaço nem aspas).')
    else:
        it['pppoe_user'] = it['pppoe_senha'] = ''

    avisos = []
    if not fl:
        avisos.append(f'{sn}: flow-profile {it["flow"]} não está no backup.')
    else:
        vl_pon = vlans_da_pon(backup, pon)
        fora = [v for v in fl['vlans'] if vl_pon is not None and v not in vl_pon]
        if fora:
            avisos.append(f'{sn}: a VLAN {", ".join(map(str, fora))} do flow {it["flow"]} '
                          f'não passa na {pon} (allowed vlan da PON).')
        if backup['vlans'] and any(v not in backup['vlans'] for v in fl['vlans']):
            avisos.append(f'{sn}: a VLAN do flow {it["flow"]} não está no vlan database.')
    if it['vt'] and it['vt'] not in backup['vts']:
        avisos.append(f'{sn}: vlan-translation-profile {it["vt"]} não está no backup.')
    if sn in backup['sns']:
        avisos.append(f'{sn}: o serial já consta no backup em {backup["sns"][sn]} '
                      '(a OLT vai recusar com "Serial already exists" se ainda estiver lá).')
    if it['alias'] and it['alias'].lower() in backup['aliases']:
        avisos.append(f'{sn}: o alias {it["alias"]} já é usado por {backup["aliases"][it["alias"].lower()]}.')
    return it, avisos


def comandos_onu(it, senha_visivel=True):
    """Linhas dentro de `interface gponX/Y`, na ordem em que um operador
    digita: primeiro o flow (é ele que cria a iphost/veip que os outros
    atributos referenciam)."""
    sn = it['sn']
    cmds = [f'onu add serial-number {sn}', f'onu {sn} flow-profile {it["flow"]}']
    if it['eth_portas']:
        cmds.append(f'onu {sn} ethernet-profile {it["eth_perfil"]} uni-port {it["eth_portas"]}')
    if it['vt']:
        cmds.append(f'onu {sn} vlan-translation-profile {it["vt"]} {it["vt_alvo"]}')
    if it['pppoe']:
        senha = it['pppoe_senha'] if senha_visivel else '******'
        cmds += [f'onu {sn} iphost 1 pppoe nat enable',
                 f'onu {sn} iphost 1 pppoe contrigger alwayson idletimer 1200',
                 f'onu {sn} iphost 1 pppoe auth auto',
                 f'onu {sn} iphost 1 pppoe username {it["pppoe_user"]} password {senha}']
    if it['fec_off']:
        cmds.append(f'onu {sn} upstream-fec disabled')
    if it['alias']:
        cmds.append(f'onu {sn} alias {it["alias"]}')
    if it.get('reset'):
        cmds.append(f'onu reset {sn}')
    return cmds


def roteiro_onu(it, senha_visivel=False):
    return (['configure terminal', f'interface {it["pon"]}'] + comandos_onu(it, senha_visivel)
            + ['end'])


SALVAR = 'copy running-config startup-config'


# ─── Remoção da ONU recém-provisionada ───────────────────────────────────────

def comandos_remover(pon, sn):
    return ['configure terminal', f'interface {pon}', f'no onu {sn}', 'end', SALVAR]


# ─── Perfis (bandwidth / flow / vlan-translation) e VLAN ─────────────────────

def validar_perfis(spec, backup):
    """Normaliza o pedido de criação de perfis. Nome que já existe no backup
    é recusado: entrar num perfil existente edita o perfil de todas as ONUs
    que o usam."""
    tipo = spec.get('tipo') or 'bridge'
    if tipo not in MODOS:
        raise ProvisionamentoInvalido('Tipo inválido.')
    vlan = _inteiro(spec.get('vlan'), 'VLAN', 2, 4094)
    norm = {'tipo': tipo, 'vlan': vlan, 'avisos': []}

    bw = spec.get('bandwidth') or {}
    if bw.get('novo'):
        norm['bw_novo'] = True
        norm['bw'] = _perfil(bw.get('nome'), 'Nome do bandwidth')
        if norm['bw'] in backup['bandwidths']:
            raise ProvisionamentoInvalido(f'O gpon profile bandwidth {norm["bw"]} já existe — escolha-o na lista.')
        tt = bw.get('traffic') or 'internet'
        if tt not in TRAFFIC_TIPOS:
            raise ProvisionamentoInvalido('Traffic-type inválido.')
        norm['bw_traffic'] = tt
        # Faixa e passo da ajuda da CLI: <256-1244160> "in steps of 64Kbps".
        norm['bw_kbps'] = _inteiro(bw.get('kbps'), 'Banda máxima (kbps)', 256, 1_244_160)
        if norm['bw_kbps'] % 64:
            raise ProvisionamentoInvalido(f'A banda vai em passos de 64 kbps ({norm["bw_kbps"]} não é múltiplo de 64).')
    else:
        norm['bw_novo'] = False
        norm['bw'] = _perfil(bw.get('nome'), 'Bandwidth')
        if norm['bw'] not in backup['bandwidths']:
            norm['avisos'].append(f'O gpon profile bandwidth {norm["bw"]} não está no backup.')

    norm['flow'] = _perfil(spec.get('flow'), 'Nome do flow-profile')
    if norm['flow'] in backup['flows']:
        raise ProvisionamentoInvalido(f'O flow-profile {norm["flow"]} já existe na OLT (backup). '
                                      'Entrar nele editaria o perfil de todas as ONUs que o usam.')
    norm['flow_tipo'] = {'bridge': 'pbmp 1', 'veip': 'veip', 'iphost': 'iphost 1'}[tipo]
    norm['encryption'] = bool(spec.get('encryption'))

    norm['vt'] = _perfil(spec.get('vt'), 'Nome da vlan-translation', obrigatorio=False)
    if norm['vt']:
        if norm['vt'] in backup['vts']:
            raise ProvisionamentoInvalido(f'A vlan-translation {norm["vt"]} já existe — use-a no provisionamento.')
        norm['vt_prio'] = _inteiro(spec.get('vt_prio'), 'Prioridade (prio)', 0, 7, obrigatorio=False)

    # VLAN na OLT: vlan database, uplinks e PONs, só o que falta.
    norm['vlan_nova'] = bool(backup['vlans']) and vlan not in backup['vlans']
    uplinks = [str(i).strip() for i in (spec.get('uplinks') or []) if str(i).strip()]
    for i in uplinks:
        if not re.match(r'^(10giga|giga|25giga|40giga|100giga)-ethernet\d+/\d+$|^port-channel\d+$', i):
            raise ProvisionamentoInvalido(f'Interface de uplink inválida: {i!r} (ex.: 10giga-ethernet0/0)')
    norm['uplinks'] = [i for i in uplinks if vlan not in backup['uplinks'].get(i, set())]
    pons = [str(p).strip() for p in (spec.get('pons') or []) if str(p).strip()]
    for p in pons:
        if p not in backup['pons']:
            raise ProvisionamentoInvalido(f'PON {p!r} não existe no backup.')
    norm['pons'] = [p for p in pons if (vlans_da_pon(backup, p) is not None
                                        and vlan not in vlans_da_pon(backup, p))]
    if norm['vlan_nova'] and not norm['uplinks']:
        norm['avisos'].append(f'A VLAN {vlan} vai ser criada sem nenhuma uplink: o tráfego não sai da OLT.')
    sem = [p for p in backup['pons'] if vlans_da_pon(backup, p) is not None
           and vlan not in vlans_da_pon(backup, p) and p not in norm['pons']]
    if sem and len(sem) == len([p for p in backup['pons'] if vlans_da_pon(backup, p) is not None]):
        norm['avisos'].append(f'A VLAN {vlan} não passa em nenhuma PON — marque as PONs que vão usá-la.')
    return norm


def comandos_perfis(n):
    """Mesma forma do running-config. O `add flow` não leva nome: a CLI cria
    o flow `<perfil>-1` sozinha, e o `add flow # NOME-1` do running-config é
    só o comentário com esse nome (conferido pela ajuda `?` da P.MATA-11 em
    15/12/2026)."""
    cmds = ['configure terminal']
    if n['vlan_nova']:
        cmds += ['vlan database', f'vlan {n["vlan"]}', 'exit']
    if n['bw_novo']:
        cmds += [f'gpon profile bandwidth {n["bw"]}',
                 f'traffic-type {n["bw_traffic"]} maximum-bandwidth {n["bw_kbps"]}', 'exit']
    f1 = f'{n["flow"]}-1'
    cmds += [f'gpon profile flow {n["flow"]}', 'add flow',
             f'{f1} encryption {"enable" if n["encryption"] else "disable"}',
             f'{f1} flow-type {n["flow_tipo"]}',
             f'{f1} vlan {n["vlan"]} service {n["bw"]}', 'exit']
    if n['vt']:
        prio = f' prio {n["vt_prio"]}' if n.get('vt_prio') is not None else ''
        cmds += [f'gpon profile vlan-translation {n["vt"]}', f'add translation access {n["vlan"]}{prio}', 'exit']
    for i in n['uplinks'] + n['pons']:
        cmds += [f'interface {i}', f'switchport trunk allowed vlan add {n["vlan"]}', 'exit']
    cmds += ['end', SALVAR]
    return cmds


# ─── Respostas da CLI ────────────────────────────────────────────────────────

_ERRO_RE = re.compile(r'^\s*%\s+\S.*$|^\s*%(?!SYS)[A-Za-z].*$', re.M)
_SALVO_RE = re.compile(r'Configuration saved', re.IGNORECASE)


def erro_cli(saida):
    """`% Unknown command.`, `% Serial already exists.`, `% Incomplete
    command.`… — mas não `%SYS-5: Configuration saved.`"""
    for m in _ERRO_RE.finditer(saida or ''):
        linha = m.group(0).strip()
        if not linha.startswith('%SYS'):
            return linha
    return ''


# ─── Sessão (ssh do sistema via pexpect) ─────────────────────────────────────

_PROMPT_RE = re.compile(r'(?:^|\n)[^\n]*?[A-Za-z0-9_.\-]+(?:\([^)\n]*\))?[#>]\s*$')
_MORE_RE = re.compile(r'--\s*More\s*--', re.IGNORECASE)
_PERGUNTA_RE = re.compile(r'\[(?:y/n|yes/no)\]\s*:?\s*$|\(y/n\)\s*:?\s*$', re.IGNORECASE)

_SSH_OPCOES = (
    '-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o IdentitiesOnly=yes '
    '-o PubkeyAuthentication=no -o PreferredAuthentications=password,keyboard-interactive '
    '-o ConnectTimeout=15 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 -o LogLevel=ERROR '
    '-o NumberOfPasswordPrompts=1 '
    # group14 na frente: KEX pesado estoura o timeout do firmware embarcado.
    '-o KexAlgorithms=diffie-hellman-group14-sha256,diffie-hellman-group14-sha1,curve25519-sha256,'
    'ecdh-sha2-nistp256,diffie-hellman-group-exchange-sha256,diffie-hellman-group-exchange-sha1,'
    'diffie-hellman-group16-sha512,diffie-hellman-group1-sha1 '
    '-o HostKeyAlgorithms=+ssh-rsa,ssh-dss -o PubkeyAcceptedAlgorithms=+ssh-rsa '
    '-o Ciphers=+aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc -o MACs=+hmac-sha1,hmac-sha2-256,hmac-sha2-512'
)


def _endpoint(acesso):
    """(host, porta, tunel) para chegar na OLT: túnel do proxy SSH ou relay da
    VPN quando o IP é privado, igual ao backup e a `olt_pon.conectar`."""
    from .views import is_private_ip, criar_ssh_tunnel, vpn_cobre_ip
    from . import tunel_host
    host = acesso.host
    porta = acesso.porta_ssh() or int(acesso.porta or 22)
    tunel = None
    if is_private_ip(host):
        proxy = tunel_host.proxy_para(acesso.cliente, acesso.host, acesso)
        if proxy:
            tunel = criar_ssh_tunnel({'host': proxy.host, 'porta': proxy.porta,
                                      'usuario': proxy.usuario, 'senha': proxy.senha}, host, porta)
            host, porta = tunel['local_host'], tunel['local_port']
        else:
            tunel_vpn = vpn_cobre_ip(acesso.cliente, acesso.host, acesso)
            if not tunel_vpn:
                raise ConnectionError('IP privado sem proxy SSH ativo e sem túnel OpenVPN cobrindo o host — '
                                      'configure um dos dois na aba "Túneis".')
            from . import vpn_rota
            host, porta = vpn_rota.endpoint_local(tunel_vpn, acesso.host, porta)
    return host, porta, tunel


class ShellParks:
    """CLI da Parks pelo `ssh` do sistema; lê até o prompt
    (`OLT01_ALIANCA#`, `OLT01_ALIANCA(config-if)#`) voltar."""

    def __init__(self, acesso):
        import pexpect
        from .views import limpar_ansi
        self._limpar = limpar_ansi
        self._pexpect = pexpect
        self.proc = None
        self.tunel = None
        self.ultimo_prompt = ''
        host, porta, self.tunel = _endpoint(acesso)
        try:
            cmd = f'ssh {_SSH_OPCOES} -p {int(porta)} {acesso.usuario}@{host}'
            self.proc = pexpect.spawn(cmd, timeout=30, encoding=None, maxread=262144)
            self.proc.setwinsize(50, 200)
            idx = self.proc.expect([rb'[Pp]assword:', rb'[#>]\s*$', pexpect.TIMEOUT, pexpect.EOF], timeout=25)
            if idx == 0:
                self.proc.sendline(acesso.senha.encode() if isinstance(acesso.senha, str) else acesso.senha)
                idx = self.proc.expect([rb'[Pp]assword:', rb'[#>]\s*$', pexpect.TIMEOUT, pexpect.EOF],
                                       timeout=25)
                if idx == 0:
                    raise ConnectionError('Senha recusada pela OLT.')
            if idx in (2, 3):
                raise ConnectionError('A OLT não respondeu ao login SSH (timeout/conexão fechada).')
            self._drenar(1.0)
            if self.prompt().endswith('>'):
                self.enviar('enable')
            self.enviar('terminal length 0')
        except Exception:
            self.fechar()
            raise

    def _drenar(self, silencio):
        bruto, ultimo = b'', time.time()
        while time.time() - ultimo < silencio:
            try:
                chunk = self.proc.read_nonblocking(65536, timeout=0.1)
                if chunk:
                    bruto += chunk
                    ultimo = time.time()
            except self._pexpect.TIMEOUT:
                pass
            except (self._pexpect.EOF, OSError):
                break
        return bruto.decode('utf-8', errors='replace')

    def enviar(self, comando, max_wait=60, esperar=None):
        """Manda a linha e lê até o prompt. `esperar`: regex que precisa
        aparecer antes de aceitar o prompt (o `copy` responde depois).

        Na Parks o filtro `| include`/`| begin` roda dentro do paginador: com
        `terminal length 0` ele é ignorado e volta a config inteira (visto na
        P.MATA-11 em 15/12/2026). Comando com `|` liga o paginador só para ele."""
        if '|' in comando and not getattr(self, '_paginando', False):
            self._paginando = True
            try:
                self.enviar('terminal length 50', max_wait=10)
                return self.enviar(comando, max_wait, esperar)
            finally:
                self.enviar('terminal length 0', max_wait=10)
                self._paginando = False
        self.proc.send(comando.encode() + b'\r')
        bruto, inicio = '', time.time()
        while time.time() - inicio < max_wait:
            try:
                chunk = self.proc.read_nonblocking(65536, timeout=0.1)
            except self._pexpect.TIMEOUT:
                chunk = b''
            except (self._pexpect.EOF, OSError):
                break
            if chunk:
                bruto += chunk.decode('utf-8', errors='replace')
                cauda = bruto[-300:]
                if _MORE_RE.search(cauda[-40:]):
                    self.proc.send(b' ')
                    continue
                if _PERGUNTA_RE.search(cauda[-80:]):
                    self.proc.send(b'y\r')
                    continue
                continue
            limpo = self._limpar(bruto)
            if _PROMPT_RE.search(limpo[-300:]) and (esperar is None or re.search(esperar, limpo)):
                break
        linhas = self._limpar(bruto).split('\n')
        if linhas and comando.strip() and comando.strip() in linhas[0]:
            linhas = linhas[1:]
        while linhas and (not linhas[-1].strip() or _PROMPT_RE.fullmatch('\n' + linhas[-1].rstrip())):
            if linhas[-1].strip():
                self.ultimo_prompt = linhas[-1].strip()
            linhas.pop()
        return '\n'.join(re.sub(r'^(--More--\s*)+', '', l) for l in linhas).strip('\n')

    def prompt(self):
        self.ultimo_prompt = ''
        self.enviar('', max_wait=10)
        return self.ultimo_prompt

    def salvar(self):
        saida = self.enviar(SALVAR, max_wait=90, esperar=_SALVO_RE)
        return bool(_SALVO_RE.search(saida)), saida

    def fechar(self):
        if self.proc is not None:
            try:
                self.proc.send(b'end\r')
                self.proc.send(b'exit\r')
                time.sleep(0.4)
            except Exception:
                pass
            try:
                self.proc.close(force=True)
            except Exception:
                pass
            self.proc = None
        if self.tunel:
            for chave in ('ssh_client', 'server_socket'):
                try:
                    if chave in self.tunel:
                        self.tunel[chave].close()
                except Exception:
                    pass
            self.tunel = None


def ler_pendentes(shell):
    """(onus, saída bruta) — `show gpon onu unconfigured` + `show gpon blacklist`."""
    unconf = shell.enviar('show gpon onu unconfigured', max_wait=60)
    if erro_cli(unconf):
        unconf_ok, unconf = False, unconf
    else:
        unconf_ok = True
    black = shell.enviar('show gpon blacklist', max_wait=60)
    if erro_cli(black):
        black = ''
    saida = (f'# show gpon onu unconfigured\n{unconf}\n\n' if unconf_ok else '') + \
            (f'# show gpon blacklist\n{black}' if black else '')
    return parse_pendentes(unconf if unconf_ok else '', black), saida


def aplicar(shell, comandos, log, desfazer=None):
    """Manda as linhas, na primeira recusa roda `desfazer` (lista de linhas).
    Devolve (ok, erro)."""
    for cmd in comandos:
        saida = shell.enviar(cmd)
        log.append(f'{cmd}\n{saida}' if saida.strip() else cmd)
        err = erro_cli(saida)
        if err:
            for d in (desfazer or []):
                s = shell.enviar(d)
                log.append(f'{d}\n{s}  (desfazendo)' if s.strip() else f'{d}  (desfazendo)')
            return False, f'{cmd} → {err}'
    return True, ''


def _mascarar(texto, it):
    if it.get('pppoe_senha'):
        texto = texto.replace(f'password {it["pppoe_senha"]}', 'password ******')
    return texto


def provisionar(acesso, itens, backup):
    """Gera ('info'|'onu'|'salvar', payload). Cada ONU: confere que segue
    pendente na mesma PON e grava; uma recusa depois do `onu add` desfaz
    com `no onu`. No fim, `copy running-config startup-config` uma vez."""
    shell = None
    try:
        try:
            shell = ShellParks(acesso)
        except Exception as e:
            for it in itens:
                yield 'onu', {'sn': it['sn'], 'status': 'erro', 'msg': f'Falha ao conectar: {e}'}
            return
        pend, _ = ler_pendentes(shell)
        pendentes = {o['sn']: o['pon'] for o in pend}
        yield 'info', {'msg': f'{len(pendentes)} ONU(s) pendente(s) agora na OLT.'}
        gravou = False
        for it in itens:
            if pendentes.get(it['sn']) != it['pon']:
                onde = pendentes.get(it['sn'])
                yield 'onu', {'sn': it['sn'], 'status': 'ignorada',
                              'msg': 'não está mais pendente' + (f' (agora em {onde})' if onde else '')}
                continue
            log = []
            ok, err = aplicar(shell, ['configure terminal', f'interface {it["pon"]}'], log)
            if ok:
                cmds = comandos_onu(it)
                # A 1ª linha é o `onu add`: se ela falhar não há o que desfazer
                # (pode ser o serial de outro assinante).
                ok, err = aplicar(shell, cmds[:1], log)
                if ok:
                    ok, err = aplicar(shell, cmds[1:], log, desfazer=[f'no onu {it["sn"]}'])
                    gravou = True
            shell.enviar('end')
            log.append('end')
            yield 'onu', {'sn': it['sn'], 'status': 'sucesso' if ok else 'erro', 'pon': it['pon'],
                          'comandos': _mascarar('\n'.join(log), it),
                          'msg': f'{it["sn"]} cadastrada em {it["pon"]}' + (f' ({it["alias"]})' if it['alias'] else '')
                                 if ok else err}
        if gravou:
            ok, saida = shell.salvar()
            yield 'salvar', {'ok': ok, 'saida': saida,
                             'msg': 'Configuração salva (copy running-config startup-config).' if ok
                             else 'A OLT não confirmou o "Configuration saved" — salve manualmente.'}
    finally:
        if shell:
            shell.fechar()


def ler_pendentes_acesso(acesso):
    shell = ShellParks(acesso)
    try:
        return ler_pendentes(shell)
    finally:
        shell.fechar()


def criar_perfis(acesso, norm):
    """Confere o nome do flow ao vivo e grava; uma recusa no meio para tudo
    (o que entrou fica, e o log mostra o quê — Parks não tem commit)."""
    shell = None
    log = []
    try:
        shell = ShellParks(acesso)
        cmd = f'show running-config | include gpon profile flow {norm["flow"]}'
        saida = shell.enviar(cmd, max_wait=120)
        log.append(f'{cmd}\n{saida}')
        if re.search(rf'^gpon profile flow {re.escape(norm["flow"])}\s*$', saida, re.M):
            return 'erro', '\n'.join(log), f'O flow-profile {norm["flow"]} já existe na OLT — nada foi criado.'
        cmds = comandos_perfis(norm)
        ok, err = aplicar(shell, cmds[:-1], log)
        if not ok:
            shell.enviar('end')
            return 'erro', '\n'.join(log), err + ' — o que veio antes desta linha já entrou (sem salvar na flash).'
        salvo, saida = shell.salvar()
        log.append(f'{SALVAR}\n{saida}')
        return ('sucesso', '\n'.join(log),
                'Perfis criados e salvos.' if salvo else 'Perfis criados, mas a OLT não confirmou o salvamento.')
    finally:
        if shell:
            shell.fechar()


def remover_onu(acesso, sn, pon):
    """Tira a ONU recém-provisionada, conferindo antes que o serial está
    mesmo naquela PON."""
    shell = None
    log = []
    try:
        shell = ShellParks(acesso)
        cmd = f'show gpon onu {sn} summary'
        saida = shell.enviar(cmd)
        log.append(f'{cmd}\n{saida}')
        m = re.search(r'Interface\s*:\s*(gpon\d+/\d+)', saida)
        if not m or m.group(1) != pon:
            return 'erro', '\n'.join(log), f'{sn} não está cadastrada em {pon} — nada removido.'
        cmds = comandos_remover(pon, sn)
        ok, err = aplicar(shell, cmds[:-1], log)
        if not ok:
            shell.enviar('end')
            return 'erro', '\n'.join(log), err
        salvo, saida = shell.salvar()
        log.append(f'{SALVAR}\n{saida}')
        return 'sucesso', '\n'.join(log), f'{sn} removida de {pon}.'
    finally:
        if shell:
            shell.fechar()


# ─── Calibração do SFP da PON (`sfp type`) ───────────────────────────────────
#
# Tutorial da Parks: nas OLTs 300xx/400xx a calibração correta é
# `any-reset-preamble` qualquer que seja o SFP; nas 100xx/200xx depende do
# fabricante/part-number (ex.: HISENSE LTE3680P-BC+ → hisense_ligent_c).
# Trocar o `sfp type` derruba o link de todas as ONUs da PON até reativarem.
#
# A lista de tipos é a da própria OLT (`sfp type ?` em config-if), porque muda
# entre famílias: na 30028 (P.MATA-11, 16/12/2026) é `hisense-ligent_e`, com
# hífen, onde o tutorial da 100xx escreve `hisense_ligent_c`.

CALIBRACAO_ANY = 'any-reset-preamble'
# Part-number → calibração recomendada nas 100xx/200xx (tabela do tutorial),
# usada só quando o tipo existe na lista que a OLT devolveu.
CALIBRACAO_POR_PN = {'LTE3680PBC': 'hisense_ligent_c'}
MAX_PONS_CALIBRACAO = 16

_TIPO_SFP_RE = re.compile(r'^[a-z0-9][a-z0-9_\-]{0,40}$')
_TRANSCEIVER_RE = re.compile(r'Transceiver type\s+([A-Za-z0-9_\-]+)\s*(?:\(([^)]*)\))?')
_LINE_RE = re.compile(r'^Interface (\S+) is ([\w ]+?), line protocol is (\w+)', re.M)
_AJUDA_TIPO_RE = re.compile(r'^\s{1,4}([a-z0-9][a-z0-9_\-]*)\s{2,}(\S.*?)\s*$', re.M)


def familia_parks(modelo):
    """'300xx/400xx', '100xx/200xx' ou '' pelo número do modelo
    (`OLT PARKS FIBERLINK 30028`, `Fiberlink 40016`, `30024`…)."""
    m = re.search(r'(?<!\d)([1-4])\d{4}(?!\d)', str(modelo or ''))
    if not m:
        return ''
    return '300xx/400xx' if m.group(1) in '34' else '100xx/200xx'


def parse_interface_gpon(saida):
    """`show interface gponX/Y` → tipo de transceiver configurado e estado."""
    r = {'tipo': '', 'modo': '', 'estado': '', 'protocolo': ''}
    m = _TRANSCEIVER_RE.search(saida or '')
    if m:
        r['tipo'], r['modo'] = m.group(1), (m.group(2) or '').strip()
    m = _LINE_RE.search(saida or '')
    if m:
        r['estado'], r['protocolo'] = m.group(2).strip(), m.group(3)
    return r


def parse_sfp(saida):
    """`show interface gponX/Y sfp` → fabricante, PN, SN e o DDM."""
    texto = saida or ''

    def campo(rotulo, bloco=texto):
        m = re.search(rf'^\s*{rotulo}:\s*(.*?)\s*$', bloco, re.M)
        return m.group(1) if m else ''

    vendor = texto.split('Vendor', 1)[1] if '\nVendor' in texto else ''
    r = {'vendor': campo('Name', vendor) if vendor else '',
         'pn': campo('PN', vendor) if vendor else '',
         'sn': campo('SN', vendor) if vendor else '',
         'temperatura': campo('Temperature'), 'tx': campo('TX Output Power'),
         'rx': campo('RX Input Power'), 'comprimento': campo('Laser Wavelength')}
    r['presente'] = bool(r['vendor'] or r['pn'])
    return r


def parse_tipos_sfp(ajuda):
    """Saída do `sfp type ?` → [{'tipo', 'descricao'}] na ordem da OLT."""
    vistos, tipos = set(), []
    for m in _AJUDA_TIPO_RE.finditer(ajuda or ''):
        tipo = m.group(1)
        if tipo in vistos or tipo in ('sfp', 'type') or not _TIPO_SFP_RE.match(tipo):
            continue
        vistos.add(tipo)
        tipos.append({'tipo': tipo, 'descricao': m.group(2)})
    return tipos


def _norm_pn(texto):
    return re.sub(r'[^A-Z0-9]', '', str(texto or '').upper())


def recomendar_calibracao(familia, sfp, tipos):
    """(tipo, motivo) — '' quando não há como recomendar com segurança."""
    nomes = {t['tipo'] for t in tipos}
    if familia == '300xx/400xx':
        if not tipos or CALIBRACAO_ANY in nomes:
            return CALIBRACAO_ANY, 'OLT 300xx/400xx: any-reset-preamble para qualquer SFP (tutorial Parks).'
        return '', 'OLT 300xx/400xx, mas a OLT não lista any-reset-preamble.'
    pn = _norm_pn((sfp or {}).get('pn'))
    if not pn:
        return '', 'Sem SFP/part-number lido — escolha a calibração manualmente.'
    for chave, tipo in CALIBRACAO_POR_PN.items():
        if pn.startswith(chave) and tipo in nomes:
            return tipo, f'Tabela do tutorial Parks: {sfp["pn"]} → {tipo}.'
    # Descrição da ajuda traz o PN de referência: "Hisense-Ligent LTE3680P-BC".
    melhor, tam = '', 0
    for t in tipos:
        partes = t['descricao'].split(None, 1)
        ref = _norm_pn(partes[1] if len(partes) > 1 else '')
        if len(ref) >= 6 and (pn.startswith(ref) or ref.startswith(pn)) and len(ref) > tam:
            melhor, tam = t['tipo'], len(ref)
    if melhor:
        return melhor, f'A OLT descreve {melhor} com o part-number deste SFP ({sfp["pn"]}).'
    return '', f'Nenhuma calibração da OLT cita o PN {sfp["pn"]} — consulte a tabela da Parks.'


def comandos_calibracao(pons, tipo):
    cmds = ['configure terminal']
    for pon in pons:
        cmds += [f'interface {pon}', f'sfp type {tipo}', 'exit']
    return cmds + ['end', SALVAR]


def _ajuda_sfp(shell, pon):
    """`sfp type ?` dentro da PON (só lê). O `?` responde sem Enter; os
    backspaces apagam a linha que a CLI redesenha, e `end` sai sem gravar."""
    shell.enviar('configure terminal')
    shell.enviar(f'interface {pon}')
    prefixo = 'sfp type '
    shell.proc.send((prefixo + '?').encode())
    time.sleep(1.5)
    ajuda = shell._drenar(1.5)
    shell.proc.send(b'\x08' * (len(prefixo) + 2))
    shell._drenar(0.6)
    shell.enviar('end')
    return ajuda


def ler_calibracao(shell, pon):
    sh_if = shell.enviar(f'show interface {pon}')
    sh_sfp = shell.enviar(f'show interface {pon} sfp')
    r = {'pon': pon, **parse_interface_gpon(sh_if), 'sfp': parse_sfp(sh_sfp)}
    r['erro'] = erro_cli(sh_if)
    return r, f'# show interface {pon}\n{sh_if}\n\n# show interface {pon} sfp\n{sh_sfp}'


def ler_calibracoes_acesso(acesso, pons):
    """(portas, tipos, saída) — leitura pura de cada PON + a lista de tipos."""
    shell = ShellParks(acesso)
    try:
        portas, saidas = [], []
        for pon in pons:
            r, s = ler_calibracao(shell, pon)
            portas.append(r)
            saidas.append(s)
        tipos = parse_tipos_sfp(_ajuda_sfp(shell, pons[0])) if pons else []
        return portas, tipos, '\n\n'.join(saidas)
    finally:
        shell.fechar()


def calibrar(acesso, pons, tipo):
    """Confere o tipo na ajuda da OLT, grava `sfp type` em cada PON, relê o
    `show interface` para confirmar e salva na flash. (status, log, msg, portas)."""
    shell = None
    log, portas = [], []
    try:
        shell = ShellParks(acesso)
        tipos = {t['tipo'] for t in parse_tipos_sfp(_ajuda_sfp(shell, pons[0]))}
        log.append(f'# sfp type ? ({pons[0]}): {", ".join(sorted(tipos)) or "nenhum tipo lido"}')
        if tipo not in tipos:
            return 'erro', '\n'.join(log), f'A OLT não aceita a calibração "{tipo}" — nada foi alterado.', []
        ok, err = aplicar(shell, ['configure terminal'], log)
        alterou = False
        for pon in pons:
            if not ok:
                break
            ok, err = aplicar(shell, [f'interface {pon}', f'sfp type {tipo}', 'exit'], log)
            alterou = alterou or ok
        shell.enviar('end')
        log.append('end')
        for pon in pons:
            r, s = ler_calibracao(shell, pon)
            r['confirmado'] = r['tipo'] == tipo
            portas.append(r)
            log.append(s.split('\n\n# show interface', 1)[0])
        if alterou:
            salvo, saida = shell.salvar()
            log.append(f'{SALVAR}\n{saida}')
        else:
            salvo = False
        confirmadas = sum(1 for p in portas if p['confirmado'])
        if ok and confirmadas == len(pons):
            msg = f'Calibração {tipo} aplicada em {confirmadas} PON(s)' + \
                  (' e salva.' if salvo else ', mas a OLT não confirmou o salvamento — salve manualmente.')
            return 'sucesso', '\n'.join(log), msg, portas
        status = 'parcial' if confirmadas else 'erro'
        msg = (err + ' — ' if err else '') + f'{confirmadas}/{len(pons)} PON(s) com {tipo} confirmado.'
        return status, '\n'.join(log), msg, portas
    finally:
        if shell:
            shell.fechar()
