"""IP público que não abre direto do servidor do CRM → repete pelo proxy SSH."""
from unittest import mock

import requests
import urllib3
from django.test import SimpleTestCase

from clientes import proxy_engine as pe
from clientes.proxy_engine import ProxyEngine


def _conexao_recusada():
    motivo = urllib3.exceptions.NewConnectionError(None, 'Connection refused')
    return requests.exceptions.ConnectionError(urllib3.exceptions.MaxRetryError(None, '/', motivo))


class NaoConectouTests(SimpleTestCase):
    def test_timeout_de_conexao_e_recusa_contam(self):
        self.assertTrue(pe._nao_conectou(requests.exceptions.ConnectTimeout()))
        self.assertTrue(pe._nao_conectou(_conexao_recusada()))

    def test_quem_conectou_e_respondeu_mal_nao_conta(self):
        self.assertFalse(pe._nao_conectou(requests.exceptions.ReadTimeout()))
        self.assertFalse(pe._nao_conectou(requests.exceptions.ConnectionError(
            'Remote end closed connection without response')))


class FallbackTunelTests(SimpleTestCase):
    def setUp(self):
        ProxyEngine._direto_inacessivel_ate.clear()
        self.proxy = mock.Mock(nome='px', id=1)

    def _engine(self, **kw):
        return ProxyEngine(self.proxy, tunel_se_direto_falhar=True, **kw)

    def test_direto_nao_conecta_vai_pelo_tunel_e_lembra(self):
        e = self._engine()
        with mock.patch.object(ProxyEngine, '_sessao_direta') as sess, \
             mock.patch.object(ProxyEngine, '_via_tunnel', return_value='T') as tun:
            sess.return_value.request.side_effect = requests.exceptions.ConnectTimeout()
            self.assertEqual(e.do_request('GET', 'https://1.2.3.5:3000/'), 'T')
            self.assertEqual(e.caminho, 'direto+tunel')
            self.assertTrue(ProxyEngine.direto_inacessivel('1.2.3.5', 3000))
            # 2ª requisição nem tenta o direto
            sess.return_value.request.reset_mock()
            self.assertEqual(e.do_request('GET', 'https://1.2.3.5:3000/a.js'), 'T')
            sess.return_value.request.assert_not_called()
            self.assertEqual(tun.call_count, 2)

    def test_resposta_ruim_do_direto_nao_vai_pelo_tunel(self):
        e = self._engine()
        with mock.patch.object(ProxyEngine, '_sessao_direta') as sess, \
             mock.patch.object(ProxyEngine, '_via_tunnel') as tun:
            sess.return_value.request.side_effect = requests.exceptions.ReadTimeout()
            self.assertIsNone(e.do_request('GET', 'https://1.2.3.6/'))
            tun.assert_not_called()
            self.assertFalse(ProxyEngine.direto_inacessivel('1.2.3.6', 443))

    def test_sem_flag_ip_publico_nunca_vai_pelo_tunel(self):
        e = ProxyEngine(self.proxy)
        with mock.patch.object(ProxyEngine, '_sessao_direta') as sess, \
             mock.patch.object(ProxyEngine, '_via_tunnel') as tun:
            sess.return_value.request.side_effect = requests.exceptions.ConnectTimeout()
            self.assertIsNone(e.do_request('GET', 'https://1.2.3.7/'))
            tun.assert_not_called()
