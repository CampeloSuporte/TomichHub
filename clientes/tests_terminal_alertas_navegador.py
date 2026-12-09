"""Alertas do Terminal SSH (copiado / conexão perdida), num Chrome headless real."""
import os
import unittest

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import Client

from projeto_rede.tests import _BaseViews
from projeto_rede.tests_navegador import CDP, CHROME


@unittest.skipUnless(os.path.exists(CHROME), 'sem Chrome')
class AlertasTerminalNavegadorTest(StaticLiveServerTestCase):
    def setUp(self):
        _BaseViews.setUp(self)
        c = Client()
        c.force_login(self.admin)
        self.b = CDP()
        self.addCleanup(self.b.fechar)
        self.b.servir(self.live_server_url)
        self.b.cookie_fixo = f'{settings.SESSION_COOKIE_NAME}={c.cookies[settings.SESSION_COOKIE_NAME].value}'
        self.b.ir(f'{self.live_server_url}/clientes/terminal/')
        self.b.esperar("typeof alertaTerminal === 'function' && !!window.terminalManager")

    def alertas(self):
        return self.b.js("[...document.querySelectorAll('#termAlertas .term-alerta')]"
                         ".map(e => e.dataset.id + '|' + e.textContent.replace(/\\s+/g, ' ').trim())")

    def test_copiar_avisa(self):
        b = self.b
        b.js("copiarSelecao({terminal: {hasSelection: () => true, getSelection: () => 'display ip\\nrouting-table', focus(){}}}, true)")
        b.esperar("document.querySelectorAll('#termAlertas .term-alerta.visivel').length === 1")
        a = self.alertas()[0]
        self.assertTrue(a.startswith('copiado|'))
        self.assertIn('Copiado para a área de transferência', a)
        self.assertIn('display ip routing-table', a)
        self.assertIn('2 linhas', a)
        # copiar de novo troca o alerta, não empilha; some sozinho
        b.js("copiarSelecao({terminal: {hasSelection: () => true, getSelection: () => 'x', focus(){}}}, true)")
        self.assertEqual(len(self.alertas()), 1)
        b.esperar("document.querySelectorAll('#termAlertas .term-alerta').length === 0", timeout=6)
        self.assertEqual(b.erros, [])

    def _terminal_falso(self):
        # WebSocket de mentira: o live server não fala WS; disparamos os eventos na mão
        self.b.js("""
            window.FakeWS = class { constructor(){ this.readyState = 0; window.ultimoWS = this; }
                send(){} close(){ this.readyState = 3; } };
            FakeWS.CONNECTING = 0; FakeWS.OPEN = 1; window.WebSocket = FakeWS;
            const tab = document.createElement('div'); tab.id = 'tab-tx'; tab.className = 'terminal-tab';
            tab.innerHTML = '<div class="terminal-tab-status"></div>';
            document.getElementById('terminalTabs').appendChild(tab);
            terminalManager.terminals.set('tx', {acesso: {id: 1, tipo: 'BRAS CUIABA', host: '10.0.0.1'},
                wsRetries: 0, hadSshError: false, connected: false, pane: document.createElement('div'),
                terminal: {writeln(){}, cols: 80, rows: 24, focus(){}}, fitAddon: {fit(){}}});
            terminalManager.conectarWebSocket('tx');
            ultimoWS.readyState = 1;
            ultimoWS.onmessage({data: JSON.stringify({type: 'connected'})});
        """)

    def test_queda_do_websocket_avisa_e_limpa_ao_reconectar(self):
        b = self.b
        self._terminal_falso()
        self.assertEqual(self.alertas(), [])
        b.js("terminalManager.maxRetries = 0; const w = ultimoWS; w.readyState = 3; w.onclose({target: w})")
        a = self.alertas()
        self.assertEqual(len(a), 1)
        self.assertTrue(a[0].startswith('desc-tx|'))
        self.assertIn('Conexão perdida com o host', a[0])
        self.assertIn('BRAS CUIABA — 10.0.0.1', a[0])
        self.assertIn('Reconectar', a[0])
        self.assertTrue(b.js("document.getElementById('tab-tx').classList.contains('conexao-perdida')"))
        # volta a conectar: alerta some e a aba desmarca
        b.js("terminalManager.conectarWebSocket('tx'); ultimoWS.readyState = 1;"
             "ultimoWS.onmessage({data: JSON.stringify({type: 'connected'})})")
        b.esperar("document.querySelectorAll('#termAlertas .term-alerta').length === 0")
        self.assertFalse(b.js("document.getElementById('tab-tx').classList.contains('conexao-perdida')"))
        self.assertEqual(b.erros, [])

    def test_sessao_encerrada_no_host_avisa(self):
        b = self.b
        self._terminal_falso()
        b.js("ultimoWS.onmessage({data: JSON.stringify({type: 'error', sessao_encerrada: true,"
             " message: 'A conexão com o equipamento foi encerrada.'})})")
        a = self.alertas()
        self.assertEqual(len(a), 1)
        self.assertIn('A conexão com o equipamento foi encerrada.', a[0])
        # o socket fecha em seguida: não duplica o alerta
        b.js("const w = ultimoWS; w.readyState = 3; w.onclose({target: w})")
        self.assertEqual(len(self.alertas()), 1)
        self.assertEqual(b.erros, [])

    def test_fechar_a_aba_nao_avisa(self):
        b = self.b
        self._terminal_falso()
        b.js("const w = ultimoWS; terminalManager.terminals.get('tx').terminal.dispose = () => {};"
             "terminalManager.fecharTerminal('tx'); w.onclose({target: w})")
        self.assertEqual(self.alertas(), [])
        self.assertEqual(b.erros, [])
