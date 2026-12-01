"""Reescrita de HTML do proxy web (clientes/proxy_engine.py).

Cobre os dois pontos que quebravam Grafana/Zabbix abertos pelo proxy:
o sub-path do frontend do Grafana e URLs absolutas em porta não padrão.
"""
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from clientes.models import Acesso, Cliente
from clientes.proxy_engine import ProxyEngine
from usuario.models import TOTPDevice

BASE = '/clientes/acessos/1301/web/3000/http'


class RewriteGrafanaBootDataTest(SimpleTestCase):
    def _rewrite(self, html: str, base: str = BASE, host: str = '198.18.1.13',
                 porta: int = 3000) -> str:
        engine = ProxyEngine(None)
        return engine.rewrite_content(
            html.encode(), 'text/html', base, host, target_port=porta
        ).decode()

    def test_app_sub_url_vazio_recebe_o_caminho_do_proxy(self):
        # Grafana na raiz manda appSubUrl:"" — o router da SPA então não
        # reconhece o caminho do proxy e mostra o próprio "Page not found".
        html = '<html><head></head><body><script>window.grafanaBootData={settings:{"appSubUrl":"","appUrl":"http://localhost:3000/"}}</script></body></html>'
        out = self._rewrite(html)
        self.assertIn(f'"appSubUrl":"{BASE}"', out)

    def test_app_sub_url_ja_preenchido_e_substituido(self):
        # Grafana atrás de sub-path próprio (serve_from_sub_path) manda o
        # sub-path dele; quem vale dentro do proxy é o caminho do proxy.
        html = '<script>window.grafanaBootData={settings:{"appSubUrl":"/grafana"}}</script>'
        self.assertIn(f'"appSubUrl":"{BASE}"', self._rewrite(html))

    def test_pagina_sem_grafana_nao_e_tocada(self):
        html = '<html><head></head><body>{"appSubUrl":""}</body></html>'
        self.assertIn('{"appSubUrl":""}', self._rewrite(html))


class RewriteUrlAbsolutaComPortaTest(SimpleTestCase):
    def _rewrite(self, html: str, porta=None) -> str:
        engine = ProxyEngine(None)
        return engine.rewrite_content(
            html.encode(), 'text/html', BASE, '198.18.1.13', target_port=porta
        ).decode()

    def test_url_com_a_porta_real_vira_caminho_do_proxy(self):
        html = '<a href="http://198.18.1.13:3000/d/abc">painel</a>'
        self.assertIn(f'href="{BASE}/d/abc"', self._rewrite(html, porta=3000))

    def test_porta_deduzida_do_proxy_base_quando_nao_informada(self):
        # Sem target_port a porta sai do próprio proxy_base — antes dessa
        # dedução a porta ficava órfã no caminho (".../http:3000/d/abc").
        html = '<a href="http://198.18.1.13:3000/d/abc">painel</a>'
        out = self._rewrite(html)
        self.assertIn(f'href="{BASE}/d/abc"', out)
        self.assertNotIn('http:3000', out)

    def test_link_para_outra_porta_do_device_vai_pro_proxy_daquela_porta(self):
        # Zabbix linkando o Grafana do mesmo host, por exemplo: o link tem que
        # continuar dentro do proxy (o navegador do operador não alcança o IP
        # privado), só que na base da outra porta.
        html = '<a href="https://198.18.1.13:8006/console">proxmox</a>'
        self.assertIn('href="/clientes/acessos/1301/web/8006/https/console"',
                      self._rewrite(html, porta=3000))

    def test_url_sem_porta_explicita_fica_na_porta_ja_proxyada(self):
        # Firmware que imprime a própria URL canônica sem porta ("http://ip/")
        # mesmo servindo numa porta alta: seguir para a 80 quebraria o acesso,
        # então a URL sem porta continua caindo na porta que está funcionando.
        html = '<a href="http://198.18.1.13/c">c</a>'
        self.assertIn(f'href="{BASE}/c"', self._rewrite(html, porta=3000))

    def test_porta_explicita_diferente_vira_base_daquela_porta(self):
        html = ('<a href="http://198.18.1.13:80/a">a</a>'
                '<a href="https://198.18.1.13:443/b">b</a>')
        out = self._rewrite(html, porta=3000)
        self.assertIn('href="/clientes/acessos/1301/web/80/http/a"', out)
        self.assertIn('href="/clientes/acessos/1301/web/443/https/b"', out)


class RewriteReactRouterBasenameTest(SimpleTestCase):
    # Trecho real do bundle do TOMICH OBSERVER (acesso 1116): o componente
    # Router do react-router 6 minificado, e o BrowserRouter que o chama sem
    # basename.
    ROUTER = (b'function EG(e){let{basename:t="/",children:a=null,location:n,'
              b'navigationType:r=hl.Pop,navigator:o,static:i=!1,future:l}=e;')
    BROWSER_ROUTER = b'function DG(e){let{basename:t,children:a,future:n,window:r}=e,o=x.useRef();'

    def _js(self, js: bytes) -> bytes:
        return ProxyEngine(None).rewrite_content(js, 'application/javascript', BASE, '10.0.0.1')

    def test_default_do_basename_passa_pelo_helper_do_proxy(self):
        out = self._js(self.ROUTER)
        self.assertIn(
            b'basename:t=(window.__crmRouterBase?window.__crmRouterBase(e.location):"/"),children:a=null',
            out,
        )

    def test_basename_sem_default_nao_e_tocado(self):
        # BrowserRouter/HashRouter repassam o prop cru; o default que importa
        # é o do Router, que recebe undefined e aplica o dele.
        self.assertEqual(self._js(self.BROWSER_ROUTER), self.BROWSER_ROUTER)

    def test_js_sem_react_router_volta_identico(self):
        js = b'const a={basename:"x"};function f(){return "/"}'
        self.assertEqual(self._js(js), js)

    def test_html_injetado_define_o_helper(self):
        html = ProxyEngine(None).rewrite_content(
            b'<html><head></head><body></body></html>', 'text/html', BASE, '10.0.0.1'
        ).decode()
        self.assertIn('window.__crmRouterBase=function(l)', html)

    def test_location_href_com_caminho_absoluto_passa_pelo_helper(self):
        # EVE-NG: `location.href ='/legacy/'` depois do login saía do proxy (404).
        out = self._js(b"{location.href ='/legacy/'};")
        self.assertEqual(
            out, b"{location.href =(window.__crmUrl?window.__crmUrl('/legacy/'):'/legacy/')};")

    def test_location_href_comparacao_url_externa_e_variavel_nao_mudam(self):
        for js in (b"if(location.href=='/a')x()", b"location.href='//cdn/x'",
                   b"location.href='http://h/x'", b"location.href=u"):
            self.assertEqual(self._js(js), js)

    def test_html_injetado_define_o_helper_de_url(self):
        html = ProxyEngine(None).rewrite_content(
            b'<html><head></head><body></body></html>', 'text/html', BASE, '10.0.0.1'
        ).decode()
        self.assertIn('window.__crmUrl=function(u)', html)

    def test_html_injetado_repoe_status_text_vazio_do_http2(self):
        # HTTP/2 não tem reason phrase; o login do EVE-NG exige statusText == 'OK'.
        html = ProxyEngine(None).rewrite_content(
            b'<html><head></head><body></body></html>', 'text/html', BASE, '10.0.0.1'
        ).decode()
        self.assertIn("_st(XMLHttpRequest.prototype)", html)
        self.assertIn("200:'OK'", html)

    def test_html_injetado_corrige_href_de_link_no_clique(self):
        # nav-inject.js do Observer cria o menu WhatsApp com setAttribute('href','/whatsapp/')
        html = ProxyEngine(None).rewrite_content(
            b'<html><head></head><body></body></html>', 'text/html', BASE, '10.0.0.1'
        ).decode()
        self.assertIn("closest('a[href]')", html)
        self.assertIn("'mousedown','click','auxclick','contextmenu','keydown'", html)


class VersionarAssetsTest(SimpleTestCase):
    """Bundle antigo em cache (max-age de 30 dias do device) segurava o bug do
    basename mesmo depois do deploy — o F5 comum nem pedia o JS."""

    def _html(self, html: str) -> str:
        return ProxyEngine(None).rewrite_content(html.encode(), 'text/html', BASE, '10.0.0.1').decode()

    def test_script_de_modulo_e_modulepreload_ganham_versao_e_import_map(self):
        out = self._html(
            '<html><head>'
            '<script type="module" crossorigin src="/assets/index-A.js"></script>'
            '<link rel="modulepreload" crossorigin href="/assets/vendor-B.js">'
            '</head><body></body></html>'
        )
        v = ProxyEngine.VERSAO_ASSETS
        self.assertIn(f'src="{BASE}/assets/index-A.js?crmv={v}"', out)
        self.assertIn(f'href="{BASE}/assets/vendor-B.js?crmv={v}"', out)
        # chunk que importa "./index-A.js" cai na mesma URL versionada: uma
        # instância só do módulo
        self.assertIn(f'"{BASE}/assets/index-A.js": "{BASE}/assets/index-A.js?crmv={v}"', out)
        self.assertIn(f'"{BASE}/assets/vendor-B.js": "{BASE}/assets/vendor-B.js?crmv={v}"', out)
        # import map tem que vir antes do primeiro módulo
        self.assertLess(out.index('type="importmap"'), out.index('rel="modulepreload"'))
        self.assertLess(out.index('type="importmap"'), out.index('type="module"'))

    def test_script_classico_ganha_versao_sem_import_map(self):
        out = self._html('<head><script src="/static/js/main.1.js?x=1"></script></head>')
        self.assertIn(f'src="{BASE}/static/js/main.1.js?x=1&crmv={ProxyEngine.VERSAO_ASSETS}"', out)
        self.assertNotIn('importmap', out)

    def test_pagina_com_import_map_proprio_nao_e_tocada(self):
        out = self._html('<head><script type="importmap">{"imports":{}}</script>'
                         '<script type="module" src="/a.js"></script></head>')
        self.assertIn(f'src="{BASE}/a.js"', out)
        self.assertNotIn('crmv=', out)

    def test_script_externo_e_css_nao_sao_tocados(self):
        out = self._html('<head><script src="https://cdn.example.com/x.js"></script>'
                         '<link rel="stylesheet" href="/a.css"></head>')
        self.assertIn('src="https://cdn.example.com/x.js"', out)
        self.assertIn(f'href="{BASE}/a.css"', out)
        self.assertNotIn('crmv=', out)


class RewriteImportInlineTest(SimpleTestCase):
    """noVNC do Proxmox carrega o app por `import UI from "/novnc/app.js"` num
    módulo inline; sem reescrita o navegador pedia /novnc/app.js na raiz do
    CRM (404) e o console da VM não renderizava."""

    def _html(self, html: str) -> str:
        return ProxyEngine(None).rewrite_content(html.encode(), 'text/html', BASE, '10.0.0.1').decode()

    def test_import_do_novnc_do_proxmox_vai_pro_proxy(self):
        out = self._html(
            '<head><script type="module">\n'
            '    import UI from "/novnc/app.js?ver=1.7.0-2";\n'
            '    UI.start({ settings: { defaults: {}, mandatory: {} } });\n'
            '</script></head>'
        )
        self.assertIn(f'import UI from "{BASE}/novnc/app.js?ver=1.7.0-2"', out)

    def test_import_lateral_e_dinamico(self):
        out = self._html("<script type=\"module\">import '/a.js'; import('/b.js');"
                         "import {x} from './c.js';</script>")
        self.assertIn(f"import '{BASE}/a.js'", out)
        self.assertIn(f"import('{BASE}/b.js')", out)
        self.assertIn("from './c.js'", out)

    def test_ja_prefixado_url_de_protocolo_e_script_externo_ficam(self):
        out = self._html(
            f'<script type="module">import a from "{BASE}/a.js";'
            'import b from "//cdn.x/b.js";</script>'
            '<p>import from "/texto"</p>'
        )
        self.assertIn(f'from "{BASE}/a.js"', out)
        self.assertIn('from "//cdn.x/b.js"', out)
        self.assertIn('<p>import from "/texto"</p>', out)


class ProxyWebCacheJsTest(TestCase):

    def setUp(self):
        cliente = Cliente.objects.create(
            nome_empresa='Cliente Observer', cnpj='55.555.555/0001-55',
            endereco='Rua O, 1', email='observer@example.com',
        )
        self.acesso = Acesso.objects.create(
            cliente=cliente, tipo='OBSERVER', host='45.228.195.10',
            porta=80, protocolo='HTTP', usuario='u', senha='s',
        )
        admin = User.objects.create_user('admin_obs', password='x', is_staff=True, is_superuser=True)
        TOTPDevice.objects.create(usuario=admin, secret='JBSWY3DPEHPK3PXP', confirmado=True)
        self.client.force_login(admin)
        self.url = f'/clientes/acessos/{self.acesso.id}/web/80/http/'

    def _resp(self, content_type, content, headers=None):
        return SimpleNamespace(
            status_code=200, content=content, cookies_raw=[],
            headers={'Content-Type': content_type, **(headers or {})},
        )

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_html_do_proxy_sai_com_script_versionado(self, do_request):
        do_request.return_value = self._resp(
            'text/html', b'<html><head><script type="module" src="/assets/index-A.js"></script></head></html>')
        r = self.client.get(self.url)
        self.assertIn(f'/assets/index-A.js?crmv={ProxyEngine.VERSAO_ASSETS}', r.content.decode())

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_js_reescrito_sai_sem_cache_longo(self, do_request):
        do_request.return_value = self._resp(
            'application/javascript', RewriteReactRouterBasenameTest.ROUTER,
            {'Cache-Control': 'public, max-age=2592000', 'ETag': '"abc"',
             'Last-Modified': 'Mon, 14 Sep 2026 23:59:06 GMT'},
        )
        r = self.client.get(self.url + 'assets/index-X.js')
        self.assertIn(b'window.__crmRouterBase', r.content)
        self.assertEqual(r['Cache-Control'], 'no-cache')
        self.assertNotIn('ETag', r)
        self.assertNotIn('Last-Modified', r)

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_js_sem_react_router_mantem_cache_do_device(self, do_request):
        do_request.return_value = self._resp(
            'application/javascript', b'console.log(1)',
            {'Cache-Control': 'public, max-age=2592000', 'ETag': '"abc"'},
        )
        r = self.client.get(self.url + 'assets/outro.js')
        self.assertEqual(r['Cache-Control'], 'public, max-age=2592000')
        self.assertEqual(r['ETag'], '"abc"')


class ProxyWebJsonRotuladoHtmlTest(ProxyWebCacheJsTest):
    """OLT C-DATA (lighttpd, cgi-bin/h.cgi) responde JSON com
    Content-Type text/html: o proxy injetava o <script> dele antes do JSON e
    o login da SPA falhava sempre com erro genérico (acesso 9563)."""

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_json_com_content_type_html_sai_intacto(self, do_request):
        corpo = b'{"code":0,"description":"success.","data":{"token":"abc"}}\n'
        do_request.return_value = self._resp('text/html;charset=UTF-8', corpo)
        r = self.client.post(self.url + 'cgi-bin/h.cgi?module=sys_login',
                             data=b'{"Usrname":"admin"}', content_type='application/json')
        self.assertEqual(r.content, corpo)

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_html_de_verdade_continua_recebendo_o_script(self, do_request):
        do_request.return_value = self._resp('text/html', b'<html><head></head><body>{x}</body></html>')
        r = self.client.get(self.url)
        self.assertIn(b'__crmRouterBase', r.content)

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_texto_que_comeca_com_chave_mas_nao_e_json_continua_html(self, do_request):
        do_request.return_value = self._resp('text/html', b'{nao e json} <p>oi</p>')
        r = self.client.get(self.url)
        self.assertIn(b'__crmRouterBase', r.content)

    @mock.patch('clientes.views.ProxyEngine.do_request')
    def test_header_token_da_spa_chega_ao_equipamento(self, do_request):
        do_request.return_value = self._resp('text/html', b'{"code":0}')
        self.client.get(self.url + 'cgi-bin/h.cgi?module=public_info', HTTP_TOKEN='abc123')
        enviados = [c for c in do_request.call_args.args + tuple(do_request.call_args.kwargs.values())
                    if isinstance(c, dict) and 'token' in c]
        self.assertTrue(enviados and enviados[0]['token'] == 'abc123', do_request.call_args)


class VersaoAssetsAcompanhaRewriteJsTest(SimpleTestCase):
    """Mudou _rewrite_js? Suba ProxyEngine.VERSAO_ASSETS e atualize o par
    abaixo. Sem a versão nova, o navegador segue com o JS antigo em cache
    (`?crmv=` igual) e a correção não chega — EVE-NG /legacy/, 20/11/2026."""
    VERSAO, HASH = '2', 'efb307b7f37b'

    def test_versao_sobe_junto_com_a_reescrita_de_js(self):
        import hashlib
        import inspect
        src = (inspect.getsource(ProxyEngine._rewrite_js)
               + ProxyEngine._RX_ROUTER_BASENAME.pattern.decode()
               + ProxyEngine._RX_LOCATION_HREF.pattern.decode())
        atual = hashlib.sha256(src.encode()).hexdigest()[:12]
        self.assertEqual(
            (ProxyEngine.VERSAO_ASSETS, atual), (self.VERSAO, self.HASH),
            'A reescrita de JS mudou: suba VERSAO_ASSETS e atualize VERSAO/HASH deste teste.')


class ProxyWebSoltaConexaoBancoTest(ProxyWebCacheJsTest):
    """Painel SPA disparou ~90 chamadas paralelas pelo proxy web contra um
    equipamento mudo; cada thread do Daphne segurava a conexão do banco
    durante a espera de rede e as 100 conexões do Postgres acabaram — CRM
    inteiro em 500 (01/12/2026). A conexão tem que ser solta antes da rede."""

    def test_conexao_e_solta_antes_da_requisicao_ao_equipamento(self):
        ordem = []
        with mock.patch('clientes.views._soltar_conexao_banco',
                        side_effect=lambda: ordem.append('soltou')), \
                mock.patch('clientes.views.ProxyEngine.do_request',
                           side_effect=lambda **kw: ordem.append('rede') or self._resp('text/plain', b'ok')):
            self.client.get(self.url + 'api/traffic/1')
        self.assertEqual(ordem, ['soltou', 'rede'])


class SoltarConexaoBancoTest(SimpleTestCase):

    def test_fecha_fora_de_transacao(self):
        from clientes import views
        conn = mock.Mock(in_atomic_block=False)
        with mock.patch('django.db.connection', conn):
            views._soltar_conexao_banco()
        conn.close.assert_called_once_with()

    def test_nao_fecha_dentro_de_transacao(self):
        from clientes import views
        conn = mock.Mock(in_atomic_block=True)
        with mock.patch('django.db.connection', conn):
            views._soltar_conexao_banco()
        conn.close.assert_not_called()


class DisjuntorCanalTest(SimpleTestCase):
    """Equipamento que não abre canal pelo proxy: depois de 3 falhas o destino
    responde na hora, sem esperar os 10 s de cada tentativa (01/12/2026)."""

    def setUp(self):
        from clientes.proxy_engine import DisjuntorCanal
        self.D = DisjuntorCanal
        self.D.limpar()
        self.addCleanup(self.D.limpar)
        self.k = (7, '10.0.100.200', 80)

    def test_abre_na_terceira_falha_dentro_da_janela(self):
        self.D.falhou(self.k, agora=100)
        self.D.falhou(self.k, agora=101)
        self.assertFalse(self.D.aberto(self.k, agora=101))
        self.D.falhou(self.k, agora=102)
        self.assertTrue(self.D.aberto(self.k, agora=102))
        self.assertFalse(self.D.aberto((7, '10.0.100.201', 80), agora=102))

    def test_falhas_espalhadas_nao_abrem(self):
        for t in (100, 140, 180):
            self.D.falhou(self.k, agora=t)
        self.assertFalse(self.D.aberto(self.k, agora=180))

    def test_fecha_sozinho_depois_do_tempo(self):
        for t in (100, 101, 102):
            self.D.falhou(self.k, agora=t)
        self.assertTrue(self.D.aberto(self.k, agora=121))
        self.assertFalse(self.D.aberto(self.k, agora=123))

    def test_canal_aberto_rearma(self):
        for t in (100, 101, 102):
            self.D.falhou(self.k, agora=t)
        self.D.ok(self.k)
        self.assertFalse(self.D.aberto(self.k, agora=103))

    def test_via_tunnel_com_disjuntor_aberto_nao_toca_no_proxy(self):
        for t in (1, 2, 3):
            self.D.falhou(self.k)
        engine = ProxyEngine(SimpleNamespace(id=7, host='p', porta=22, nome='p'))
        with mock.patch('clientes.proxy_engine.TunnelPortCache.get_port') as get_port:
            r = engine.do_request('GET', 'http://10.0.100.200:80/api/x')
        self.assertIsNone(r)
        get_port.assert_not_called()

    def test_falha_de_canal_no_tunel_local_conta_no_disjuntor(self):
        from clientes.proxy_engine import LocalTunnelServer
        transporte = mock.Mock()
        transporte.open_channel.side_effect = Exception('Timeout opening channel.')
        srv = LocalTunnelServer(lambda: transporte, '10.0.100.200', 80, chave_disjuntor=self.k)
        for _ in range(3):
            srv._handle(mock.Mock())
        self.assertTrue(self.D.aberto(self.k))
