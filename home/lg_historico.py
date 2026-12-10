"""Histórico BGP de um prefixo (RIPE RIS) — vazamento, sequestro e mais específicos.

Reproduz a análise feita à mão no relatório das quedas do AS262784: pega o estado
da tabela BGP mundial no início do período (bgp-state), reaplica minuto a minuto
todas as atualizações (bgp-updates) do prefixo e dos sub-blocos dele, e aponta:

* **Mais específico transitório** — um /24 que aparece e some (é o caso do
  relatório: o próprio dono anuncia o /24 pelo outro upstream e o tráfego desvia);
* **Sequestro (hijack)** — origem diferente da esperada, conferida no RPKI;
* **Possível vazamento (route leak)** — caminho com "vale" (Tier‑1 › AS menor ›
  Tier‑1) ou adjacência nova com a origem, que não existia no início do período;
* **Retirada** — o prefixo some da tabela de boa parte dos coletores.

Toda consulta sai em links que qualquer um confere no navegador (hora em UTC);
os horários mostrados ao usuário vão em hora de Brasília.

`bgp-updates` só devolve o prefixo EXATO (o /23 não traz os /24), por isso os
sub-blocos IPv4 até /24 são consultados um a um (até MAX_SUBPREFIXOS) e os mais
específicos que a própria origem anunciou no período entram pelo announced-prefixes.
"""
import ipaddress
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone as dt_tz
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import requests

RIPESTAT = 'https://stat.ripe.net/data'
HEADERS = {'User-Agent': 'CRM-LG/1.0'}
TZ_BR = ZoneInfo('America/Sao_Paulo')

MAX_DIAS = 7
MAX_SUBPREFIXOS = 14          # /21 → 2×/22 + 4×/23 + 8×/24
MAX_PREFIXOS = 18             # teto total de prefixos consultados no bgp-updates
JANELA_JUNTAR_MIN = 3         # buracos de até 3 min no mesmo evento viram um só
MIN_PEERS_ABS = 3             # abaixo disso é ruído de 1 ou 2 coletores

# Tier‑1 (DFZ sem trânsito). Um AS menor entre dois destes = vazamento clássico.
TIER1 = {
    174, 209, 286, 701, 702, 1239, 1299, 2828, 2914, 3257, 3320, 3356, 3491,
    5511, 6453, 6461, 6762, 6830, 7018, 12956,
}

RRC_LOCAL = {
    '00': 'Amsterdam', '01': 'London', '03': 'Amsterdam', '04': 'Geneva',
    '05': 'Vienna', '06': 'Otemachi', '07': 'Stockholm', '10': 'Milan',
    '11': 'New York', '12': 'Frankfurt', '13': 'Moscow', '14': 'Palo Alto',
    '15': 'São Paulo (IX.br)', '16': 'Miami', '18': 'Barcelona', '19': 'Johannesburg',
    '20': 'Zurich', '21': 'Paris', '22': 'Bucharest', '23': 'Singapore',
    '24': 'Montevideo (LACNIC)', '25': 'Amsterdam', '26': 'Dubai',
}


class HistoricoErro(Exception):
    pass


# ── utilidades ───────────────────────────────────────────────────────────────
def _utc(dt):
    return dt.astimezone(dt_tz.utc).replace(tzinfo=None)


def _iso_utc(dt):
    return _utc(dt).strftime('%Y-%m-%dT%H:%M')


def _parse_ts(ts):
    """'2026-12-09T00:12:04' (UTC, sem tz) → datetime aware."""
    return datetime.fromisoformat(ts[:19]).replace(tzinfo=dt_tz.utc)


def _br(dt, fmt='%d/%m %H:%M'):
    return dt.astimezone(TZ_BR).strftime(fmt)


def link(call, **params):
    return f'{RIPESTAT}/{call}/data.json?{urlencode(params, safe="/:")}'


def _get(call, timeout=60, **params):
    try:
        r = requests.get(f'{RIPESTAT}/{call}/data.json', params=params,
                         headers=HEADERS, timeout=timeout)
        d = r.json()
    except requests.Timeout:
        raise HistoricoErro(f'RIPEstat demorou demais para responder ({call}).')
    except Exception as e:
        raise HistoricoErro(f'Falha ao consultar o RIPEstat ({call}): {e}')
    if d.get('status') != 'ok':
        msgs = '; '.join(m[1] for m in d.get('messages', []) if len(m) > 1)
        raise HistoricoErro(f'RIPEstat recusou a consulta {call}: {msgs or d.get("status")}')
    return d.get('data') or {}


def sem_prepend(path):
    out = []
    for a in path or []:
        try:
            a = int(a)
        except (TypeError, ValueError):
            continue          # AS_SET {…} — ignora
        if not out or out[-1] != a:
            out.append(a)
    return out


def origem(path):
    p = sem_prepend(path)
    return p[-1] if p else None


def upstream(path):
    """AS vizinho da origem (quem entrega o prefixo para a internet)."""
    p = sem_prepend(path)
    return p[-2] if len(p) >= 2 else None


def vale_tier1(path):
    """Tier‑1 › X (não Tier‑1) › Tier‑1 em qualquer ponto do caminho."""
    p = sem_prepend(path)
    for i in range(len(p) - 2):
        if p[i] in TIER1 and p[i + 2] in TIER1 and p[i + 1] not in TIER1:
            return (p[i], p[i + 1], p[i + 2])
    return None


def rrc_de(source_id):
    return (source_id or '').split('-', 1)[0]


# ── candidatos ───────────────────────────────────────────────────────────────
def subprefixos(rede):
    """Sub-blocos IPv4 até /24 (o que a internet aceita), com teto."""
    if rede.version != 4 or rede.prefixlen >= 24:
        return []
    out = []
    for plen in range(rede.prefixlen + 1, 25):
        subs = list(rede.subnets(new_prefix=plen))
        if len(out) + len(subs) > MAX_SUBPREFIXOS:
            break
        out.extend(subs)
    return [str(s) for s in out]


def montar_candidatos(rede, origens, inicio, fim):
    """Prefixo pedido + sub-blocos + mais específicos anunciados pela origem."""
    cands = [str(rede)]
    cands += subprefixos(rede)
    for asn in sorted(origens)[:3]:
        try:
            d = _get('announced-prefixes', timeout=30, resource=f'AS{asn}',
                     starttime=_iso_utc(inicio), endtime=_iso_utc(fim), min_peers_seeing=1)
        except HistoricoErro:
            continue
        for p in d.get('prefixes', []):
            try:
                n = ipaddress.ip_network(p['prefix'])
            except ValueError:
                continue
            if n.version == rede.version and n != rede and n.subnet_of(rede):
                cands.append(str(n))
    vistos, out = set(), []
    for c in cands:
        if c not in vistos:
            vistos.add(c)
            out.append(c)
    return out[:MAX_PREFIXOS]


def historico_origens(prefixo, inicio, fim):
    """routing-history: origens do prefixo e dos blocos que o cobrem (granularidade 8 h)."""
    d = _get('routing-history', timeout=30, resource=prefixo,
             starttime=_iso_utc(inicio), endtime=_iso_utc(fim))
    out = []
    for o in d.get('by_origin', []):
        for p in o.get('prefixes', []):
            tl = p.get('timelines') or []
            out.append({
                'origem': int(o['origin']) if str(o.get('origin', '')).isdigit() else o.get('origin'),
                'prefixo': p.get('prefix'),
                'peers': max((t.get('full_peers_seeing') or 0) for t in tl) if tl else 0,
                'inicio': _br(_parse_ts(tl[0]['starttime']), '%d/%m %H:%M') if tl else '',
                'fim': _br(_parse_ts(tl[-1]['endtime']), '%d/%m %H:%M') if tl else '',
            })
    return out


# ── reconstrução da tabela minuto a minuto ───────────────────────────────────
def reconstruir(prefixo, inicio, fim, rrcs=None):
    """Estado inicial + updates → série por minuto e caminhos vistos."""
    extra = {'rrcs': rrcs} if rrcs else {}
    est = _get('bgp-state', timeout=60, resource=prefixo, timestamp=_iso_utc(inicio), **extra)
    upd = _get('bgp-updates', timeout=90, resource=prefixo,
               starttime=_iso_utc(inicio), endtime=_iso_utc(fim), **extra)

    tabela = {}                                  # peer → path
    for r in est.get('bgp_state', []):
        if r.get('target_prefix') == prefixo:
            tabela[r['source_id']] = r.get('path') or []
    inicial = dict(tabela)

    updates = sorted(upd.get('updates', []), key=lambda u: (u.get('timestamp', ''), u.get('seq', 0)))

    minutos = int((_utc(fim) - _utc(inicio)).total_seconds() // 60) + 1
    base = _utc(inicio).replace(second=0, microsecond=0)

    # por minuto: máximo de peers vendo + por upstream/origem no fim do minuto
    serie_max = [0] * minutos
    por_up = defaultdict(lambda: [0] * minutos)
    por_orig = defaultdict(lambda: [0] * minutos)

    # contadores mantidos a cada update (refazer a contagem da tabela inteira a
    # cada update levava ~1 min num /24 instável de 7 dias)
    cu, co = Counter(), Counter()
    for p in tabela.values():
        cu[upstream(p)] += 1
        co[origem(p)] += 1

    def foto(i):
        if 0 <= i < minutos:
            n = len(tabela)
            if n > serie_max[i]:
                serie_max[i] = n
            for k, v in cu.items():
                if v and v > por_up[k][i]:
                    por_up[k][i] = v
            for k, v in co.items():
                if v and v > por_orig[k][i]:
                    por_orig[k][i] = v

    def tirar(peer):
        old = tabela.pop(peer, None)
        if old is not None:
            cu[upstream(old)] -= 1
            co[origem(old)] -= 1

    caminho_peers = defaultdict(set)   # path sem prepend → peers que o anunciaram
    amostras = []                      # (ts, tipo, peer, path) para evidência
    anuncios = retiradas = 0

    i_atual = 0
    foto(0)
    for u in updates:
        ts = _parse_ts(u['timestamp'])
        i = int((ts.replace(tzinfo=None) - base).total_seconds() // 60)
        if i != i_atual:
            # minutos sem update herdam o estado anterior
            for j in range(i_atual + 1, min(i, minutos)):
                foto(j)
            i_atual = i
        a = u.get('attrs') or {}
        peer = a.get('source_id')
        path = a.get('path') or []
        tirar(peer)
        if u.get('type') == 'A':
            anuncios += 1
            tabela[peer] = path
            cu[upstream(path)] += 1
            co[origem(path)] += 1
            caminho_peers[tuple(sem_prepend(path))].add(peer)
        else:
            retiradas += 1
        amostras.append((ts, u.get('type'), peer, path))
        foto(i)
    for j in range(i_atual + 1, minutos):
        foto(j)

    return {
        'prefixo': prefixo,
        'inicial': inicial,
        'final': tabela,
        'serie': serie_max,
        'por_upstream': dict(por_up),
        'por_origem': dict(por_orig),
        'caminho_peers': caminho_peers,
        'amostras': amostras,
        'anuncios': anuncios,
        'retiradas': retiradas,
        'base': base.replace(tzinfo=dt_tz.utc),
    }


def _intervalos(flags, juntar=JANELA_JUNTAR_MIN):
    """Lista de (ini, fim) de minutos True, juntando buracos curtos."""
    out = []
    ini = ult = None
    for i, f in enumerate(flags):
        if not f:
            continue
        if ini is None:
            ini = ult = i
        elif i - ult <= juntar + 1:
            ult = i
        else:
            out.append((ini, ult))
            ini = ult = i
    if ini is not None:
        out.append((ini, ult))
    return out


def detectar_eventos(rec, total_peers):
    """Janelas em que a visibilidade do prefixo foge do estado inicial."""
    serie = rec['serie']
    n0 = len(rec['inicial'])
    limiar = max(MIN_PEERS_ABS, int(total_peers * 0.05))
    eventos = []

    if n0 < limiar:
        # não estava na tabela no início → aparições
        flags = [v >= limiar for v in serie]
        tipo = 'aparicao'
    else:
        # estava → quedas fortes de visibilidade (menos da metade)
        flags = [v < n0 * 0.5 for v in serie]
        tipo = 'retirada'

    base = rec['base']
    for a, b in _intervalos(flags):
        tipo_ev = tipo
        pico = max(serie[a:b + 1]) if tipo_ev == 'aparicao' else min(serie[a:b + 1])
        ups = Counter()
        origs = Counter()
        for k, s in rec['por_upstream'].items():
            v = max(s[a:b + 1]) if s else 0
            if v and k is not None:
                ups[k] = v
        for k, s in rec['por_origem'].items():
            v = max(s[a:b + 1]) if s else 0
            if v and k is not None:
                origs[k] = v
        t_ini = base + timedelta(minutes=a)
        t_fim = base + timedelta(minutes=b + 1)
        aberto = b >= len(serie) - 1 - JANELA_JUNTAR_MIN
        if tipo_ev == 'aparicao' and aberto:
            tipo_ev = 'novo'          # passou a ser anunciado e seguiu no ar
        eventos.append({
            'tipo': tipo_ev,
            'aberto': aberto,
            'ini_dt': t_ini,
            'fim_dt': t_fim,
            'inicio': _br(t_ini),
            'fim': _br(t_fim, '%H:%M') if _br(t_ini, '%d/%m') == _br(t_fim, '%d/%m') else _br(t_fim),
            'duracao_min': b - a + 1,
            'pico_peers': pico,
            'upstreams': [{'asn': k, 'peers': v} for k, v in ups.most_common(5)],
            'origens': [{'asn': k, 'peers': v} for k, v in origs.most_common(5)],
            'serie_ini': max(0, a - 15),
            'serie_fim': min(len(serie) - 1, b + 15),
        })
    return eventos


# ── análise completa ─────────────────────────────────────────────────────────
def rpki(asn, prefixo):
    try:
        d = _get('rpki-validation', timeout=20, resource=f'AS{asn}', prefix=prefixo)
    except HistoricoErro as e:
        return {'status': 'erro', 'erro': str(e), 'roas': []}
    return {
        'status': d.get('status', 'unknown'),
        'roas': [{'origem': r.get('origin'), 'prefixo': r.get('prefix'),
                  'max_length': r.get('max_length'), 'validity': r.get('validity')}
                 for r in d.get('validating_roas', [])],
        'link': link('rpki-validation', resource=f'AS{asn}', prefix=prefixo),
    }


MAX_BARRAS = 120


def _grafico(rec, ini, fim_i, ev_ini, ev_fim):
    """Série do evento ±15 min; evento longo é agrupado (máximo do bloco) em até 120 barras."""
    vals = rec['serie'][ini:fim_i + 1]
    passo = max(1, -(-len(vals) // MAX_BARRAS))
    base = rec['base'] + timedelta(minutes=ini)
    a = int((ev_ini - base).total_seconds() // 60)
    b = int((ev_fim - base).total_seconds() // 60) - 1
    barras = []
    for k in range(0, len(vals), passo):
        t = base + timedelta(minutes=k)
        barras.append({'v': max(vals[k:k + passo]), 'h': _br(t, '%d/%m %H:%M' if passo > 1 else '%H:%M'),
                       'on': k + passo - 1 >= a and k <= b})
    return {'passo_min': passo, 'barras': barras,
            'de': _br(base), 'ate': _br(base + timedelta(minutes=len(vals) - 1))}


def _evidencias(rec, ev):
    """Trechos das atualizações (como no relatório): 3 primeiros anúncios + última retirada."""
    janela_ini = ev['ini_dt'] - timedelta(minutes=2)
    janela_fim = ev['fim_dt'] + timedelta(minutes=10)
    dentro = [a for a in rec['amostras'] if janela_ini <= a[0] <= janela_fim]
    rrc15 = [a for a in dentro if rrc_de(a[2]) == '15'] or dentro
    an = [a for a in rrc15 if a[1] == 'A'][:3]
    wd = [a for a in rrc15 if a[1] == 'W'][-1:]
    linhas = [{'tipo': 'ANÚNCIO' if t == 'A' else 'RETIRADA', 'hora': _br(ts, '%d/%m %H:%M:%S'),
               'peer': p, 'path': ' '.join(str(x) for x in path)} for ts, t, p, path in an + wd]
    meio = ev['ini_dt'] + (ev['fim_dt'] - ev['ini_dt']) / 2
    return {
        'n_anuncios': sum(1 for a in rrc15 if a[1] == 'A'),
        'n_retiradas': sum(1 for a in rrc15 if a[1] == 'W'),
        'coletor': 'RRC15 (São Paulo, IX.br)' if rrc15 is not dentro else 'todos os coletores',
        'linhas': linhas,
        'link_updates': link('bgp-updates', resource=rec['prefixo'],
                             **({'rrcs': 15} if rrc15 is not dentro else {}),
                             starttime=_iso_utc(janela_ini), endtime=_iso_utc(janela_fim)),
        'link_antes': link('bgp-state', resource=rec['prefixo'],
                           timestamp=_iso_utc(ev['ini_dt'] - timedelta(minutes=5))),
        'link_durante': link('bgp-state', resource=rec['prefixo'], timestamp=_iso_utc(meio)),
    }


def analisar(prefixo, inicio, fim, origem_esperada=None, upstreams_esperados=(), rrcs=None):
    try:
        rede = ipaddress.ip_network(prefixo, strict=False)
    except ValueError:
        raise HistoricoErro(f'Prefixo inválido: {prefixo}')
    prefixo = str(rede)
    if fim <= inicio:
        raise HistoricoErro('O fim do período precisa ser depois do início.')
    if (fim - inicio) > timedelta(days=MAX_DIAS, minutes=1):
        raise HistoricoErro(f'Período máximo: {MAX_DIAS} dias (o RIPE devolve dezenas de milhares de atualizações).')
    agora = datetime.now(dt_tz.utc)
    if fim > agora:
        fim = agora

    # 1) quem origina (routing-history cobre o prefixo e os blocos acima dele)
    hist = historico_origens(prefixo, inicio, fim)
    origens_hist = Counter()
    for h in hist:
        if isinstance(h['origem'], int):
            origens_hist[h['origem']] = max(origens_hist[h['origem']], h['peers'])
    if origem_esperada:
        esperadas = {int(origem_esperada)}
    else:
        esperadas = {origens_hist.most_common(1)[0][0]} if origens_hist else set()

    # 2) prefixos a reconstruir
    cands = montar_candidatos(rede, esperadas, inicio, fim)

    # blocos que cobrem o pedido (contexto: o /20 ou /23 seguia no ar?)
    cobrem = sorted({h['prefixo'] for h in hist if h['prefixo'] and h['prefixo'] != prefixo
                     and ipaddress.ip_network(h['prefixo']).supernet_of(rede)},
                    key=lambda p: ipaddress.ip_network(p).prefixlen, reverse=True)[:2]

    recs, erros = {}, []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(reconstruir, p, inicio, fim, rrcs): p for p in cands + cobrem}
        for f, p in futs.items():
            try:
                recs[p] = f.result(timeout=110)
            except Exception as e:
                erros.append(f'{p}: {e}')
    if not recs:
        raise HistoricoErro('Nenhuma consulta ao RIPE deu certo: ' + '; '.join(erros[:3]))

    total_peers = max([len(r['inicial']) for r in recs.values()] +
                      [max(r['serie']) if r['serie'] else 0 for r in recs.values()] + [1])

    # 3) upstreams de referência: o que entregava o pedido e os blocos que o cobrem no início
    ups_base = Counter()
    for p in [prefixo] + cobrem:
        r = recs.get(p)
        if r:
            for path in r['inicial'].values():
                u = upstream(path)
                if u is not None:
                    ups_base[u] += 1
    ups_ok = set(ups_base) | {int(u) for u in upstreams_esperados}

    adj_base = set()
    for p in [prefixo] + cobrem:
        r = recs.get(p)
        if r:
            for path in r['inicial'].values():
                sp = sem_prepend(path)
                adj_base.update(zip(sp, sp[1:]))

    prefixos_out, achados, rpki_cache = [], [], {}

    def _rpki(asn, pfx):
        k = (asn, pfx)
        if k not in rpki_cache:
            rpki_cache[k] = rpki(asn, pfx)
        return rpki_cache[k]

    for p in cands + cobrem:
        r = recs.get(p)
        if not r:
            continue
        ativo = r['anuncios'] or r['inicial'] or r['final']
        if not ativo:
            continue
        eventos = detectar_eventos(r, total_peers) if p not in cobrem else []

        # origens vistas (máximo de coletores ao mesmo tempo)
        origs = Counter({o: max(sr) for o, sr in r['por_origem'].items() if o is not None and max(sr)})
        origens_out = []
        for o, n in origs.most_common(6):
            rv = _rpki(o, p)
            esperado = (o in esperadas) if esperadas else True
            origens_out.append({'asn': o, 'peers': n, 'esperada': esperado, 'rpki': rv})
            if not esperado and n >= MIN_PEERS_ABS:
                achados.append({
                    'nivel': 'critico', 'tipo': 'sequestro', 'prefixo': p,
                    'titulo': f'Origem diferente: AS{o} anunciando {p}',
                    'texto': f'{n} coletores viram {p} originado por AS{o}, mas a origem esperada é '
                             f'{", ".join("AS%d" % e for e in sorted(esperadas))}. RPKI: {rv["status"]}.',
                })
            elif rv['status'] in ('invalid', 'invalid_asn', 'invalid_length') and n >= MIN_PEERS_ABS:
                achados.append({
                    'nivel': 'alerta', 'tipo': 'rpki', 'prefixo': p,
                    'titulo': f'RPKI inválido para AS{o} {p}',
                    'texto': f'A origem é a esperada, mas o ROA não cobre esse tamanho ({rv["status"]}): '
                             f'redes com ROV descartam o anúncio.',
                })

        # upstreams e caminhos com cara de vazamento
        vales, adj_novas = Counter(), Counter()
        exemplos_vale, exemplos_adj = {}, {}
        todos = Counter()
        for path in r['inicial'].values():
            todos[tuple(sem_prepend(path))] += 0
        for chave, peers in r['caminho_peers'].items():
            todos[chave] = len(peers)
        for path in r['inicial'].values():
            ch = tuple(sem_prepend(path))
            todos[ch] = max(todos[ch], 1)
        ups = Counter({u: max(sr) for u, sr in r['por_upstream'].items() if u is not None and max(sr)})
        for chave, n in todos.items():
            v = vale_tier1(chave)
            if v:
                vales[v] += n
                exemplos_vale.setdefault(v, ' '.join(map(str, chave)))
            for par in zip(chave, chave[1:]):
                if par not in adj_base and par[1] in esperadas and par[0] not in ups_ok:
                    adj_novas[par] += n
                    exemplos_adj.setdefault(par, ' '.join(map(str, chave)))

        for v, n in vales.most_common(3):
            if n >= MIN_PEERS_ABS:
                achados.append({
                    'nivel': 'critico', 'tipo': 'vazamento', 'prefixo': p,
                    'titulo': f'Possível vazamento: AS{v[1]} entre dois Tier‑1 (AS{v[0]} › AS{v[1]} › AS{v[2]})',
                    'texto': f'{n} coletores receberam {p} por um caminho em "vale": um AS que não é '
                             f'Tier‑1 repassou a rota de um Tier‑1 para outro. Exemplo: {exemplos_vale[v]}',
                })
        for par, n in adj_novas.most_common(3):
            if n >= MIN_PEERS_ABS:
                achados.append({
                    'nivel': 'alerta', 'tipo': 'vazamento', 'prefixo': p,
                    'titulo': f'Upstream novo: AS{par[0]} entregando {p}',
                    'texto': f'{n} coletores viram AS{par[0]} como vizinho direto da origem, o que não '
                             f'acontecia no início do período. Se AS{par[0]} não é seu trânsito/peer, '
                             f'é vazamento. Exemplo: {exemplos_adj[par]}',
                })

        ev_out = []
        for ev in eventos:
            ev['evidencia'] = _evidencias(r, ev)
            ini, fim_i = ev.pop('serie_ini'), ev.pop('serie_fim')
            ev['grafico'] = _grafico(r, ini, fim_i, ev['ini_dt'], ev['fim_dt'])
            ups_ev = [u['asn'] for u in ev['upstreams']]
            ev['upstreams_novos'] = [u for u in ups_ev if u not in ups_ok]
            ev['_ini'] = ev.pop('ini_dt')
            ev['_fim'] = ev.pop('fim_dt')
            ev_out.append(ev)

        transit = [e for e in ev_out if e['tipo'] == 'aparicao']
        novos = [e for e in ev_out if e['tipo'] == 'novo']
        quedas = [e for e in ev_out if e['tipo'] == 'retirada']
        origem_ok = all(o['esperada'] for o in origens_out)
        if transit:
            ups_txt = ', '.join(f'AS{u}' for u in sorted({u['asn'] for e in transit for u in e['upstreams'][:2]}))
            maior = prefixo if p != prefixo else (cobrem[0] if cobrem else None)
            desvio = (f'Por ser mais específico que {maior}, enquanto está no ar a internet entrega '
                      f'o tráfego por esse caminho — é a assinatura de "queda" de tráfego no outro link.'
                      if maior else 'Veja os horários nos eventos.')
            achados.append({
                'nivel': 'info' if origem_ok else 'alerta',
                'tipo': 'mais_especifico', 'prefixo': p,
                'titulo': f'{p} apareceu e sumiu {len(transit)}× no período',
                'texto': f'O {p} não estava na tabela no início, mas foi anunciado em {len(transit)} '
                         f'janela(s) curtas via {ups_txt or "?"}. {desvio}',
            })
        for e in novos:
            ups_txt = ', '.join(f'AS{u["asn"]}' for u in e['upstreams'][:2]) or '?'
            achados.append({
                'nivel': 'info' if origem_ok else 'alerta',
                'tipo': 'novo_anuncio', 'prefixo': p,
                'titulo': f'{p} passou a ser anunciado em {e["inicio"]}',
                'texto': f'Não estava na tabela no início do período; entrou em {e["inicio"]} via '
                         f'{ups_txt} e seguia no ar no fim (até {e["pico_peers"]} coletores).',
            })
        if quedas:
            achados.append({
                'nivel': 'alerta', 'tipo': 'retirada', 'prefixo': p,
                'titulo': f'{p} perdeu visibilidade {len(quedas)}× no período',
                'texto': 'O prefixo sumiu da tabela de mais da metade dos coletores nessas janelas '
                         '(retirada do anúncio, queda de sessão ou filtro no upstream).',
            })

        caminhos_top = sorted(todos.items(), key=lambda x: -x[1])[:8]
        prefixos_out.append({
            'prefixo': p,
            'papel': 'pedido' if p == prefixo else ('cobre' if p in cobrem else 'sub'),
            'peers_inicio': len(r['inicial']),
            'peers_fim': len(r['final']),
            'pico': max(r['serie']) if r['serie'] else 0,
            'anuncios': r['anuncios'],
            'retiradas': r['retiradas'],
            'origens': origens_out,
            'upstreams': [{'asn': u, 'peers': n, 'conhecido': u in ups_ok} for u, n in ups.most_common(6)],
            'caminhos': [{'path': ' '.join(map(str, c)), 'peers': n} for c, n in caminhos_top if c],
            'eventos': ev_out,
            'links': {
                'estado_inicio': link('bgp-state', resource=p, timestamp=_iso_utc(inicio)),
                'updates': link('bgp-updates', resource=p, starttime=_iso_utc(inicio), endtime=_iso_utc(fim)),
            },
        })

    # veredito
    tipos = {a['tipo'] for a in achados}
    if 'sequestro' in tipos:
        veredito = ('critico', 'Sequestro de prefixo (hijack) detectado',
                    'Outro AS originou o prefixo (ou um mais específico) no período.')
    elif any(a['tipo'] == 'vazamento' and a['nivel'] == 'critico' for a in achados):
        veredito = ('critico', 'Possível vazamento de rota (route leak)',
                    'Há caminhos em "vale" passando por um AS que não deveria dar trânsito entre Tier‑1.')
    elif 'vazamento' in tipos:
        veredito = ('alerta', 'Caminho novo para o prefixo — conferir se é vazamento',
                    'Apareceu um vizinho da origem que não existia no início do período.')
    elif 'rpki' in tipos:
        veredito = ('alerta', 'Anúncio com RPKI inválido',
                    'A origem é a esperada, mas o ROA não cobre o que foi anunciado.')
    elif 'mais_especifico' in tipos:
        veredito = ('info', 'Sem vazamento nem sequestro — houve anúncio de mais específico',
                    'A origem é a esperada e o RPKI confere; o mais específico apareceu por um '
                    'upstream do próprio AS e desviou o tráfego enquanto esteve no ar.')
    elif 'retirada' in tipos:
        veredito = ('alerta', 'Instabilidade no anúncio', 'Veja os eventos abaixo.')
    elif 'novo_anuncio' in tipos:
        veredito = ('info', 'Sem vazamento nem sequestro — houve mudança de anúncio',
                    'Um prefixo passou a ser anunciado no período pela origem esperada.')
    else:
        veredito = ('ok', 'Nenhuma anomalia no período',
                    'Mesma origem, mesmos upstreams e visibilidade estável em todos os coletores.')

    # linha do tempo única: o mesmo evento costuma pegar todos os /24 juntos
    soltos = sorted(((e['_ini'], e['_fim'], px['prefixo'], e) for px in prefixos_out
                     for e in px['eventos'] if e['tipo'] != 'novo'), key=lambda x: x[0])
    linha = []
    for ini, fim_e, pfx, e in soltos:
        if linha and ini <= linha[-1]['_fim'] + timedelta(minutes=JANELA_JUNTAR_MIN):
            g = linha[-1]
            g['_fim'] = max(g['_fim'], fim_e)
            if pfx not in g['prefixos']:
                g['prefixos'].append(pfx)
            g['pico_peers'] = max(g['pico_peers'], e['pico_peers'])
            for u in e['upstreams']:
                if u['asn'] not in g['upstreams']:
                    g['upstreams'].append(u['asn'])
        else:
            linha.append({'_ini': ini, '_fim': fim_e, 'tipo': e['tipo'], 'prefixos': [pfx],
                          'pico_peers': e['pico_peers'],
                          'upstreams': [u['asn'] for u in e['upstreams']]})
    for g in linha:
        ini, fim_e = g.pop('_ini'), g.pop('_fim')
        g['inicio'] = _br(ini)
        g['fim'] = _br(fim_e, '%H:%M') if _br(ini, '%d/%m') == _br(fim_e, '%d/%m') else _br(fim_e)
        g['duracao_min'] = int((fim_e - ini).total_seconds() // 60)
        g['upstreams'] = g['upstreams'][:4]
    for px in prefixos_out:
        for e in px['eventos']:
            e.pop('_ini', None); e.pop('_fim', None)

    ordem = {'critico': 0, 'alerta': 1, 'info': 2}
    achados.sort(key=lambda a: ordem.get(a['nivel'], 3))

    return {
        'prefixo': prefixo,
        'inicio': _br(inicio, '%d/%m/%Y %H:%M'),
        'fim': _br(fim, '%d/%m/%Y %H:%M'),
        'inicio_utc': _iso_utc(inicio),
        'fim_utc': _iso_utc(fim),
        'rrcs': rrcs or 'todos',
        'origens_esperadas': sorted(esperadas),
        'upstreams_referencia': [{'asn': u, 'peers': n} for u, n in ups_base.most_common(8)],
        'total_peers': total_peers,
        'historico_origens': hist,
        'prefixos': sorted(prefixos_out, key=lambda x: (
            {'pedido': 0, 'sub': 1, 'cobre': 2}[x['papel']],
            ipaddress.ip_network(x['prefixo']).prefixlen, x['prefixo'])),
        'consultados': cands + cobrem,
        'achados': achados,
        'linha_do_tempo': linha,
        'veredito': {'nivel': veredito[0], 'titulo': veredito[1], 'texto': veredito[2]},
        'erros': erros,
    }
