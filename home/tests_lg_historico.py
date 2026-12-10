"""Histórico BGP do Looking Glass (home/lg_historico.py) com o RIPEstat simulado.

Cenários: o do relatório do AS262784 (/24 mais específico pelo outro upstream,
sem vazamento), sequestro por outra origem e vazamento em "vale" entre Tier‑1.
"""
from datetime import datetime, timedelta, timezone
from unittest import mock

from django.test import SimpleTestCase

from home import lg_historico as h

INI = datetime(2026, 12, 9, 0, 0, tzinfo=timezone.utc)
FIM = INI + timedelta(hours=1)
ORIG = 262784
DINAMICA = 28173      # upstream do /23
OUTRO = 53180         # outro upstream (o do /24)


def _peers(n, rrc='15'):
    return [f'{rrc}-10.0.{i // 250}.{i % 250}' for i in range(n)]


def _ts(minuto, seg=0):
    return (INI + timedelta(minutes=minuto, seconds=seg)).strftime('%Y-%m-%dT%H:%M:%S')


class FakeRipe:
    """Responde as chamadas do RIPEstat a partir de um dicionário de cenário."""

    def __init__(self, estado, updates, rpki=None, hist=None):
        self.estado, self.updates = estado, updates
        self.rpki = rpki or {}
        self.hist = hist or []

    def __call__(self, call, timeout=60, **p):
        if call == 'bgp-state':
            return {'bgp_state': [{'target_prefix': p['resource'], 'source_id': s, 'path': path}
                                  for s, path in self.estado.get(p['resource'], {}).items()]}
        if call == 'bgp-updates':
            return {'updates': self.updates.get(p['resource'], [])}
        if call == 'routing-history':
            return {'by_origin': self.hist}
        if call == 'announced-prefixes':
            return {'prefixes': []}
        if call == 'rpki-validation':
            asn = int(p['resource'][2:])
            return {'status': self.rpki.get((asn, p['prefix']), 'valid'), 'validating_roas': []}
        raise AssertionError(call)


def _hist(*pares):
    return [{'origin': str(o), 'prefixes': [{'prefix': pfx, 'timelines': [
        {'starttime': '2026-12-01T00:00:00', 'endtime': '2026-12-10T00:00:00', 'full_peers_seeing': 300}]}]}
        for o, pfx in pares]


def _aparece(pfx_peers, path, de, ate):
    ups = [{'timestamp': _ts(de), 'seq': i, 'type': 'A',
            'attrs': {'source_id': s, 'target_prefix': '', 'path': path}} for i, s in enumerate(pfx_peers)]
    ups += [{'timestamp': _ts(ate), 'seq': 1000 + i, 'type': 'W',
             'attrs': {'source_id': s, 'target_prefix': ''}} for i, s in enumerate(pfx_peers)]
    return ups


class FuncoesTests(SimpleTestCase):
    def test_sem_prepend_e_vizinhos(self):
        p = [174, 3356, 53180, 53180, 262784, 262784]
        self.assertEqual(h.sem_prepend(p), [174, 3356, 53180, 262784])
        self.assertEqual(h.origem(p), 262784)
        self.assertEqual(h.upstream(p), 53180)

    def test_vale_tier1(self):
        self.assertEqual(h.vale_tier1([6939, 3356, 64500, 1299, 262784]), (3356, 64500, 1299))
        self.assertIsNone(h.vale_tier1([3356, 1299, 53180, 262784]))

    def test_intervalos_junta_buraco_curto(self):
        f = [0, 1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1]
        self.assertEqual(h._intervalos([bool(x) for x in f]), [(1, 5), (11, 11)])

    def test_subprefixos_ate_24_com_teto(self):
        import ipaddress
        self.assertEqual(h.subprefixos(ipaddress.ip_network('186.235.162.0/23')),
                         ['186.235.162.0/24', '186.235.163.0/24'])
        self.assertLessEqual(len(h.subprefixos(ipaddress.ip_network('10.0.0.0/16'))), h.MAX_SUBPREFIXOS)
        self.assertEqual(h.subprefixos(ipaddress.ip_network('2804:1e0::/32')), [])


class AnaliseTests(SimpleTestCase):
    def _rodar(self, fake, **kw):
        with mock.patch.object(h, '_get', fake), \
             mock.patch.object(h, 'datetime', wraps=datetime) as dt:
            dt.now.return_value = FIM + timedelta(days=1)
            return h.analisar('186.235.162.0/23', INI, FIM, **kw)

    def test_caso_do_relatorio_mais_especifico_sem_vazamento(self):
        p23 = _peers(60)
        p24 = _peers(300, rrc='00')
        cobre = {s: [3356, OUTRO, ORIG] for s in p24}
        fake = FakeRipe(
            estado={'186.235.162.0/23': {s: [37721, DINAMICA, ORIG] for s in p23},
                    '186.235.160.0/20': cobre},
            updates={'186.235.162.0/24': _aparece(p24, [263152, OUTRO, ORIG, ORIG], 12, 21),
                     '186.235.163.0/24': _aparece(p24, [263152, OUTRO, ORIG, ORIG], 12, 21)},
            hist=_hist((ORIG, '186.235.160.0/20'), (ORIG, '186.235.162.0/23')),
        )
        r = self._rodar(fake)
        self.assertEqual(r['origens_esperadas'], [ORIG])
        self.assertEqual(r['veredito']['nivel'], 'info')
        tipos = {a['tipo'] for a in r['achados']}
        self.assertIn('mais_especifico', tipos)
        self.assertNotIn('vazamento', tipos)
        self.assertNotIn('sequestro', tipos)
        self.assertEqual(len(r['linha_do_tempo']), 1)
        ev = r['linha_do_tempo'][0]
        self.assertEqual(ev['prefixos'], ['186.235.162.0/24', '186.235.163.0/24'])
        self.assertEqual(ev['upstreams'], [OUTRO])
        self.assertEqual(ev['inicio'], '08/12 21:12')     # hora de Brasília
        self.assertEqual(ev['duracao_min'], 10)   # minutos 12..21 com o /24 visível
        p24r = next(p for p in r['prefixos'] if p['prefixo'] == '186.235.162.0/24')
        self.assertEqual(p24r['eventos'][0]['pico_peers'], 300)
        self.assertEqual(p24r['origens'][0]['peers'], 300)
        self.assertIn('ANÚNCIO', [l['tipo'] for l in p24r['eventos'][0]['evidencia']['linhas']])

    def test_sequestro_por_outra_origem(self):
        p23 = _peers(200)
        fake = FakeRipe(
            estado={'186.235.162.0/23': {s: [3356, DINAMICA, ORIG] for s in p23}},
            updates={'186.235.162.0/24': _aparece(_peers(150, '00'), [1299, 64999], 10, 40)},
            rpki={(64999, '186.235.162.0/24'): 'invalid_asn'},
            hist=_hist((ORIG, '186.235.162.0/23')),
        )
        r = self._rodar(fake)
        self.assertEqual(r['veredito']['nivel'], 'critico')
        seq = [a for a in r['achados'] if a['tipo'] == 'sequestro']
        self.assertTrue(seq)
        self.assertIn('AS64999', seq[0]['titulo'])
        self.assertIn('invalid_asn', seq[0]['texto'])

    def test_vazamento_em_vale(self):
        p23 = _peers(200)
        leak = [{'timestamp': _ts(5), 'seq': i, 'type': 'A',
                 'attrs': {'source_id': s, 'target_prefix': '', 'path': [174, 64600, 3356, DINAMICA, ORIG]}}
                for i, s in enumerate(p23[:80])]
        fake = FakeRipe(
            estado={'186.235.162.0/23': {s: [3356, DINAMICA, ORIG] for s in p23}},
            updates={'186.235.162.0/23': leak},
            hist=_hist((ORIG, '186.235.162.0/23')),
        )
        r = self._rodar(fake)
        self.assertEqual(r['veredito']['titulo'], 'Possível vazamento de rota (route leak)')
        self.assertTrue(any('AS64600' in a['titulo'] for a in r['achados']))

    def test_upstream_novo_vira_alerta(self):
        p23 = _peers(200)
        upd = [{'timestamp': _ts(5), 'seq': i, 'type': 'A',
                'attrs': {'source_id': s, 'target_prefix': '', 'path': [6939, 64700, ORIG]}}
               for i, s in enumerate(p23[:50])]
        fake = FakeRipe(
            estado={'186.235.162.0/23': {s: [3356, DINAMICA, ORIG] for s in p23}},
            updates={'186.235.162.0/23': upd},
            hist=_hist((ORIG, '186.235.162.0/23')),
        )
        r = self._rodar(fake)
        self.assertEqual(r['veredito']['nivel'], 'alerta')
        self.assertTrue(any('AS64700' in a['titulo'] for a in r['achados']))
        # informado como upstream esperado → some o alerta
        r2 = self._rodar(fake, upstreams_esperados=[64700])
        self.assertFalse(any(a['tipo'] == 'vazamento' for a in r2['achados']))
        self.assertEqual(r2['veredito']['nivel'], 'ok')

    def test_periodo_maior_que_o_limite(self):
        with self.assertRaises(h.HistoricoErro):
            h.analisar('186.235.162.0/23', INI, INI + timedelta(days=8))


class PdfTests(SimpleTestCase):
    _rodar = AnaliseTests._rodar

    def test_pdf_do_caso_do_relatorio(self):
        from home.lg_historico_pdf import gerar_pdf
        p23 = _peers(60)
        p24 = _peers(300, rrc='00')
        fake = FakeRipe(
            estado={'186.235.162.0/23': {s: [37721, DINAMICA, ORIG] for s in p23}},
            updates={'186.235.162.0/24': _aparece(p24, [263152, OUTRO, ORIG], 12, 21),
                     '186.235.163.0/24': _aparece(p24, [263152, OUTRO, ORIG], 12, 21)},
            hist=_hist((ORIG, '186.235.162.0/23')),
        )
        r = self._rodar(fake)
        pdf = gerar_pdf(r, datetime(2026, 12, 10, 11, 0))
        self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertGreater(len(pdf), 5000)
