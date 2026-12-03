"""
Testes do openvpn_manager (OpenVPN Server configurado no MikroTik do cliente).

Rodar: python manage.py test clientes.tests_openvpn_manager

As saídas de RouterOS abaixo são recortes reais das RBs da CONECTONLINE
(45.180.36.1 e 192.140.66.160), onde o OpenVPN gerado não alcançava rotas
que o L2TP da mesma RB alcançava.
"""
from unittest import mock

from django.test import SimpleTestCase

from clientes import openvpn_manager as om


def _fake_exec(respostas):
    """_exec falso: devolve a resposta do primeiro prefixo que casar."""
    def _exec(client, cmd, timeout=60):
        for prefixo, saida in respostas.items():
            if cmd.startswith(prefixo):
                return saida, ''
        return '', ''
    return _exec


SECRETS_CONECTONLINE = '\n'.join([
    'l2tp|default',
    'l2tp|VPN-Profile',
    'l2tp|VPN-Profile',
    'l2tp|VPN-Profile',
    'ovpn|VPN-Profile',
    'ovpn|OPEN_VPN',
    'ovpn|OPEN_VPN',
    'ovpn|OPEN_VPN',
    'ovpn|OPEN_VPN',
])
PROFILES_CONECTONLINE = '\n'.join([
    'default|||',
    'VPN-Profile|10.190.180.1|Pool-VPN|',
    'OPEN_VPN|192.168.250.1|POOL_OpenVPN|50M/50M',
    'default-encryption|||',
])
POOLS_CONECTONLINE = 'pool1\nPool-cgnat\nPool-VPN\nPOOL_OpenVPN'


def _respostas_profile(secrets, profiles, pools, pppoe_default='', pppoe_count='0'):
    return {
        ':foreach i in=[/ppp secret': secrets,
        ':foreach i in=[/ppp profile': profiles,
        ':foreach i in=[/ip pool': pools,
        ':foreach i in=[/interface pppoe-server': pppoe_default,
        '/ppp secret print count-only': pppoe_count,
    }


def _cfg(**extra):
    base = {
        'nome_vpn': 'paulo', 'ip_publico': '45.180.36.1', 'porta': 61194,
        'vpn_pool': '192.168.250.128-192.168.250.254', 'vpn_local_ip': '192.168.250.1',
        'vpn_username': 'paulo', 'vpn_password': 'x', 'cert_passphrase': 'y',
        'rate_limit': '50M/50M', 'ppp_profile': 'VPN-Profile', 'criar_pool': False,
    }
    base.update(extra)
    return base


class PoolCidrTests(SimpleTestCase):
    def test_pool_padrao(self):
        self.assertEqual(om._pool_cidr('192.168.250.128-192.168.250.254'), '192.168.250.128/25')

    def test_pool_que_passa_do_meio_do_bloco(self):
        # Antes: '192.168.250.2/25' → só .0-.127 tinham NAT.
        self.assertEqual(om._pool_cidr('192.168.250.2-192.168.250.254'), '192.168.250.0/24')

    def test_pool_em_cidr_e_multiplas_faixas(self):
        self.assertEqual(om._pool_cidr('100.64.96.0/22'), '100.64.96.0/22')
        self.assertEqual(om._pool_cidr('10.0.0.10-10.0.0.20,10.0.1.5-10.0.1.9'), '10.0.0.0/23')


class DetectarProfileTests(SimpleTestCase):
    def test_escolhe_o_profile_do_l2tp_e_ignora_o_da_plataforma(self):
        fake = _fake_exec(_respostas_profile(SECRETS_CONECTONLINE, PROFILES_CONECTONLINE,
                                             POOLS_CONECTONLINE))
        with mock.patch.object(om, '_exec', fake):
            perfil = om._detectar_profile_vpn(None)
        self.assertEqual(perfil['nome'], 'VPN-Profile')
        self.assertEqual(perfil['secrets'], 4)
        self.assertEqual(perfil['pool'], 'Pool-VPN')

    def test_profile_sem_pool_nao_serve(self):
        fake = _fake_exec(_respostas_profile('l2tp|default\nl2tp|default', 'default|10.0.0.1||',
                                             'algum'))
        with mock.patch.object(om, '_exec', fake):
            self.assertIsNone(om._detectar_profile_vpn(None))

    def test_plano_de_assinante_nunca_serve(self):
        # ALTA RADIO: pptp apontando para o default-profile dos pppoe-servers
        # e para um plano com rate-limit; sobra o profile de VPN de verdade.
        fake = _fake_exec(_respostas_profile(
            'pptp|pppoe\npptp|50 Megas\npptp|VPN',
            'pppoe|170.80.59.122|CGNAT_01|\n50 Megas|170.80.59.122|CGNAT_01|50M/50M\n'
            'VPN|10.8.0.1|pool-vpn|',
            'CGNAT_01\npool-vpn',
            pppoe_default='pppoe\npppoe'))
        with mock.patch.object(om, '_exec', fake):
            self.assertEqual(om._detectar_profile_vpn(None)['nome'], 'VPN')

    def test_profile_usado_por_secret_pppoe_nao_serve(self):
        fake = _fake_exec(_respostas_profile(SECRETS_CONECTONLINE, PROFILES_CONECTONLINE,
                                             POOLS_CONECTONLINE, pppoe_count='12'))
        with mock.patch.object(om, '_exec', fake):
            self.assertIsNone(om._detectar_profile_vpn(None))

    def test_rb_sem_vpn(self):
        with mock.patch.object(om, '_exec', _fake_exec({})):
            self.assertIsNone(om._detectar_profile_vpn(None))


class ServidorExistenteTests(SimpleTestCase):
    PRINT_V6 = (
        '                     enabled: yes\n'
        '                        port: 51194\n'
        '                 certificate: ovpn-server\n'
    )

    def test_v6_com_servidor_do_cliente_aborta(self):
        with mock.patch.object(om, '_exec', _fake_exec({'/interface ovpn-server server print': self.PRINT_V6})):
            instancias = om._ler_ovpn_server(None, usa_lista=False)
        erro, _ = om._checar_servidor_existente(instancias, 61194, usa_lista=False)
        self.assertIn('servidor OpenVPN próprio', erro)
        self.assertIn('51194', erro)

    def test_v6_com_servidor_da_plataforma_segue(self):
        saida = self.PRINT_V6.replace('ovpn-server', om.CERT_SERVIDOR)
        with mock.patch.object(om, '_exec', _fake_exec({'/interface ovpn-server server print': saida})):
            instancias = om._ler_ovpn_server(None, usa_lista=False)
        self.assertEqual(om._checar_servidor_existente(instancias, 61194, usa_lista=False), ('', []))

    def test_v6_desabilitado_segue(self):
        saida = self.PRINT_V6.replace('enabled: yes', 'enabled: no')
        with mock.patch.object(om, '_exec', _fake_exec({'/interface ovpn-server server print': saida})):
            instancias = om._ler_ovpn_server(None, usa_lista=False)
        self.assertEqual(om._checar_servidor_existente(instancias, 61194, usa_lista=False)[0], '')

    def test_lista_so_remove_as_da_plataforma(self):
        terse = (
            ' 0    name=cliente port=1194 certificate=cert-cliente\n'
            ' 1    name=paulo port=61194 certificate=Servidor-OPEN\n'
            ' 2 X  name=velho port=61194 certificate=outro\n'
        )
        with mock.patch.object(om, '_exec', _fake_exec({'/interface ovpn-server server print terse': terse})):
            instancias = om._ler_ovpn_server(None, usa_lista=True)
        erro, remover = om._checar_servidor_existente(instancias, 61194, usa_lista=True)
        self.assertEqual(erro, '')
        self.assertEqual(remover, ['paulo'])
        cmds = om._cmd_ovpn_server_lista(_cfg(nome_vpn='novo'), remover)
        self.assertNotIn('/interface ovpn-server server remove [find]', cmds)
        self.assertIn('/interface ovpn-server server remove [find name="paulo"]', cmds)

    def test_lista_porta_ocupada_por_instancia_do_cliente_aborta(self):
        instancias = [{'nome': 'cliente', 'ativo': True, 'certificado': 'cert-cliente', 'porta': '61194'}]
        erro, _ = om._checar_servidor_existente(instancias, 61194, usa_lista=True)
        self.assertIn('já usa a porta 61194', erro)


class ComandosTests(SimpleTestCase):
    def test_profile_existente_nao_cria_pool_profile_nem_nat(self):
        cmds = om.comandos_ros6(_cfg())
        texto = '\n'.join(cmds)
        self.assertNotIn('NAT_OpenVPN', texto)
        self.assertNotIn('POOL_OpenVPN', texto)
        self.assertNotIn('/ppp profile', texto)
        self.assertIn('service=ovpn profile="VPN-Profile"', texto)
        self.assertIn('default-profile="VPN-Profile"', cmds[-1])

    def test_pool_proprio_mantem_nat_com_cidr_certo(self):
        cmds = om.comandos_ros6(_cfg(ppp_profile='OPEN_VPN', criar_pool=True,
                                     vpn_pool='192.168.250.2-192.168.250.254'))
        texto = '\n'.join(cmds)
        self.assertIn('src-address=192.168.250.0/24 to-addresses=45.180.36.1', texto)
        self.assertIn('/ppp profile add name=OPEN_VPN', texto)


class RotasNoPoolTests(SimpleTestCase):
    def test_rotas_vizinhas_nao_colidem(self):
        # 192.140.66.160: OSPF tem .4/30 e .8/30 — fora de .1 e .128/25.
        saida = (
            ' 6 ADo  dst-address=192.168.250.4/30 gateway=172.18.100.33 distance=110\n'
            ' 7 ADo  dst-address=192.168.250.8/30 gateway=172.18.100.33 distance=110\n'
            ' 8 ADC  dst-address=192.168.250.254/32 pref-src=192.168.250.1 gateway=<ovpn-paulo>\n'
        )
        with mock.patch.object(om, '_exec', _fake_exec({'/ip route print terse': saida})):
            self.assertEqual(om._rotas_no_pool(None, '192.168.250.128-192.168.250.254', '192.168.250.1'), [])

    def test_rota_dentro_do_pool_colide(self):
        saida = ' 0 ADo  dst-address=192.168.250.128/26 gateway=10.0.0.1 distance=110\n'
        with mock.patch.object(om, '_exec', _fake_exec({'/ip route print terse': saida})):
            self.assertEqual(om._rotas_no_pool(None, '192.168.250.128-192.168.250.254', '192.168.250.1'),
                             ['192.168.250.128/26 via 10.0.0.1'])

    def test_rota_desabilitada_nao_conta(self):
        # PROMOFI (v7): estática desabilitada + sessão OpenVPN conectada.
        saida = (
            ' 0  Xs   dst-address=192.168.250.0/24 routing-table=main gateway=192.168.250.1\n'
            '    DAc   dst-address=192.168.250.10/32 routing-table=main gateway=<ovpn-vpn.promofi.10>\n'
        )
        with mock.patch.object(om, '_exec', _fake_exec({'/ip route print terse': saida})):
            self.assertEqual(om._rotas_no_pool(None, '192.168.250.128-192.168.250.254', '192.168.250.1'), [])

    def test_comando_recusado_vira_nao_verificado(self):
        with mock.patch.object(om, '_exec', _fake_exec({'/ip route print terse': 'syntax error (line 1 column 30)'})):
            self.assertIsNone(om._rotas_no_pool(None, '192.168.250.128-192.168.250.254', '192.168.250.1'))


# ── Modo 'anexar': nova VPN no servidor que já existe na RB ──────────────────
# Recortes reais: RB4011 7.24.1 (lista de instâncias) e CCR1016 6.49.23.

TERSE_V7 = ('0 name=ovpn-server1 port=61194 mode=ip protocol=tcp netmask=24 '
            'default-profile=OPEN_VPN certificate=Servidor-OPEN '
            'require-client-certificate=yes tls-version=any auth=sha1 cipher=aes256-cbc\n')
PRINT_V6_PLATAFORMA = (
    '                     enabled: yes\n'
    '                        port: 61194\n'
    '                        mode: ip\n'
    '             default-profile: OPEN_VPN\n'
    '                 certificate: Servidor-OPEN\n'
    '  require-client-certificate: yes\n'
    '                        auth: sha1\n'
    '                      cipher: aes256\n'
)


class _RBFalsa:
    """_exec falso que registra os comandos e responde as leituras do anexo."""
    def __init__(self, certs, secrets_ovpn='', secret_count='0'):
        self.certs, self.cmds = certs, []
        self.secrets_ovpn, self.secret_count = secrets_ovpn, secret_count

    def __call__(self, client, cmd, timeout=60):
        self.cmds.append(cmd)
        if cmd.startswith(':local c [/certificate find'):
            nome = cmd.split('name="', 1)[1].split('"', 1)[0]
            return self.certs.get(nome, 'AUSENTE'), ''
        if cmd.startswith('/ppp secret print count-only'):
            return self.secret_count, ''
        if cmd.startswith(':foreach i in=[/ppp secret find where service=ovpn]'):
            return self.secrets_ovpn, ''
        if cmd.startswith('/interface ovpn-server server print terse'):
            return TERSE_V7, ''
        return '', ''


CERTS_PLATAFORMA = {
    'Servidor-OPEN': 'CA|true|digital-signature;key-encipherment;tls-server',
    'CA': '|true|key-cert-sign;crl-sign',
}


class AnexarTests(SimpleTestCase):
    def test_le_campos_do_servidor_v6_e_v7(self):
        with mock.patch.object(om, '_exec', _fake_exec({'/interface ovpn-server server print': PRINT_V6_PLATAFORMA})):
            v6 = om._ler_ovpn_server(None, usa_lista=False)[0]
        self.assertEqual((v6['cipher'], v6['auth'], v6['protocolo'], v6['profile']),
                         ('aes256', 'sha1', 'tcp', 'OPEN_VPN'))
        with mock.patch.object(om, '_exec', _fake_exec({'/interface ovpn-server server print terse': TERSE_V7})):
            v7 = om._ler_ovpn_server(None, usa_lista=True)[0]
        self.assertTrue(v7['ativo'])
        self.assertEqual(om._params_cliente_ovpn(v7)[0],
                         {'cipher': 'AES-256-CBC', 'auth': 'SHA1', 'proto': 'tcp', 'dev': 'tun'})

    def test_params_seguem_o_servidor(self):
        p, erro = om._params_cliente_ovpn({'cipher': 'aes128-gcm,aes256-gcm', 'auth': 'sha256,sha512',
                                           'protocolo': 'udp', 'modo': 'ethernet'})
        self.assertEqual(erro, '')
        self.assertEqual(p, {'cipher': 'AES-256-GCM', 'auth': 'SHA256', 'proto': 'udp', 'dev': 'tap'})
        self.assertIn('não sabe reproduzir', om._params_cliente_ovpn({'cipher': 'xpto', 'auth': 'sha1'})[1])

    def test_escolhe_servidor(self):
        a = {'ativo': True, 'porta': '1194'}
        b = {'ativo': True, 'porta': '61194'}
        self.assertIs(om._escolher_servidor([a], 61194)[0], a)          # único ativo: usa ele
        self.assertIs(om._escolher_servidor([a, b], 61194)[0], b)       # o da porta
        self.assertIn('2 servidores', om._escolher_servidor([a, b], 5000)[1])
        self.assertIn('não tem servidor OpenVPN ativo',
                      om._escolher_servidor([{'ativo': False, 'porta': '1'}], 1)[1])

    def test_recusa_nome_que_ja_existe_sem_tocar_em_nada(self):
        rb = _RBFalsa({**CERTS_PLATAFORMA, 'joao': 'CA|true|tls-client'})
        with mock.patch.object(om, '_exec', rb):
            _, _, erro = om._preparar_anexo(None, {'certificado': 'Servidor-OPEN'}, 'joao', 'joao')
        self.assertIn('Já existe um certificado "joao"', erro)
        rb = _RBFalsa(CERTS_PLATAFORMA, secret_count='1')
        with mock.patch.object(om, '_exec', rb):
            _, _, erro = om._preparar_anexo(None, {'certificado': 'Servidor-OPEN'}, 'joao', 'joao')
        self.assertIn('usuário PPP "joao"', erro)

    def test_recusa_ca_sem_chave_ou_servidor_autoassinado(self):
        rb = _RBFalsa({'Servidor-OPEN': 'CA|true|tls-server', 'CA': '|false|key-cert-sign'})
        with mock.patch.object(om, '_exec', rb):
            self.assertIn('chave privada', om._preparar_anexo(None, {'certificado': 'Servidor-OPEN'}, 'n', 'n')[2])
        rb = _RBFalsa({'srv': '|true|tls-server'})
        with mock.patch.object(om, '_exec', rb):
            self.assertIn('autoassinado', om._preparar_anexo(None, {'certificado': 'srv'}, 'n', 'n')[2])

    def test_anexo_so_adiciona(self):
        """Nenhum comando remove/altera CA, servidor, pool, profile, NAT,
        firewall ou secret — só /file remove dos arquivos próprios."""
        rb = _RBFalsa(CERTS_PLATAFORMA, secrets_ovpn='OPEN_VPN\nOPEN_VPN\nVPN-X')
        config = mock.Mock(id=7, porta=61194, nome_vpn='novo', vpn_username='novo',
                           vpn_password='s3nh$', cert_passphrase='pp', cliente_id=1,
                           ip_publico='1.2.3.4', modo='anexar')
        with mock.patch.object(om, '_exec', rb), \
             mock.patch.object(om, 'baixar_certificados', return_value=('CA', 'CERT', 'KEY')), \
             mock.patch.object(om, '_gravar_ovpn', return_value='openvpn/x.ovpn') as gravar, \
             mock.patch.object(om.time, 'sleep'):
            om._anexar_ao_servidor_existente(None, config, usa_lista=True)
        self.assertEqual(config.status, 'concluido')
        self.assertEqual((config.ca_nome, config.ppp_profile), ('CA', 'OPEN_VPN'))
        for cmd in rb.cmds:
            self.assertFalse(' set ' in cmd or (' remove ' in cmd and not cmd.startswith('/file remove')), cmd)
            if cmd.startswith('/file remove'):
                self.assertIn('crm-ovpn-7', cmd)
        self.assertIn('/certificate sign "novo" ca="CA"', rb.cmds)
        self.assertIn('/ppp secret add name="novo" password="s3nh\\$" service=ovpn profile="OPEN_VPN"', rb.cmds)
        self.assertFalse(any(c.startswith(('/ip ', '/interface ovpn-server server add')) for c in rb.cmds))
        ovpn = gravar.call_args[0][2]
        self.assertIn('remote 1.2.3.4 61194', ovpn)
        self.assertIn('remote-cert-tls server', ovpn)

    def test_completar_ovpn_embute_credenciais_e_nome(self):
        base = om.gerar_ovpn('1.2.3.4', 61194, 'A', 'B', 'C')
        ovpn = om.completar_ovpn(base, 'vpn.teste', 'senhaTeste123', 'EMPRESA')
        self.assertTrue(ovpn.startswith('setenv FRIENDLY_NAME "EMPRESA"\n'))
        self.assertIn('<auth-user-pass>\nvpn.teste\nsenhaTeste123\n</auth-user-pass>\n', ovpn)
        # a diretiva solta (que pede senha) sai; o bloco inline fica no lugar
        self.assertNotIn('\nauth-user-pass\n', ovpn)
        self.assertEqual(ovpn.count('auth-user-pass>'), 2)
        # idempotente: download de arquivo já completo não duplica nada
        self.assertEqual(om.completar_ovpn(ovpn, 'outro', 'x', 'OUTRO'), ovpn)

    def test_limpar_ip_publico(self):
        for sujo, limpo in [('168.181.144.0:', '168.181.144.0'), (' 1.2.3.4:61194 ', '1.2.3.4'),
                            ('http://1.2.3.4/', '1.2.3.4'), ('vpn.exemplo.com', 'vpn.exemplo.com'),
                            ('[2001:db8::1]:443', '2001:db8::1'), ('2001:db8::1', '2001:db8::1')]:
            self.assertEqual(om.limpar_ip_publico(sujo), limpo)
        self.assertIn('remote 168.181.144.0 61194\n', om.gerar_ovpn('168.181.144.0:', 61194, 'A', 'B', 'C'))

    def test_download_corrige_remote_de_arquivo_antigo(self):
        antigo = 'client\nremote 168.181.144.0: 61194\nauth-user-pass\n'
        self.assertIn('remote 168.181.144.0 61194\n', om.completar_ovpn(antigo, 'u', 'p', 'X'))

    def test_route_gateway_local_fora_da_faixa(self):
        # VTX: PROFILE-VPN local 10.255.255.255, pool 10.35.2.10-15, netmask 24
        self.assertEqual(om.calcular_route_gateway('10.255.255.255', '10.35.2.10-10.35.2.15', '24'),
                         '10.35.2.1')
        # local dentro da faixa: o gateway da RB serve
        self.assertEqual(om.calcular_route_gateway('192.168.250.1', '192.168.250.128-192.168.250.254', '24'), '')
        # .1 ocupado pelo pool: usa o penúltimo
        self.assertEqual(om.calcular_route_gateway('10.0.0.1', '10.9.9.1-10.9.9.100', '24'), '10.9.9.254')
        self.assertEqual(om.calcular_route_gateway('', '', '24'), '')

    def test_completar_ovpn_tira_route_gateway_antigo(self):
        # .ovpn que saiu com route-gateway (OpenVPN Connect recusava) volta limpo no download
        base = om.gerar_ovpn('1.2.3.4', 61194, 'A', 'B', 'C').replace(
            'pull\n', 'pull\n# gateway dentro da faixa do cliente (o da RB fica fora dela)\n'
                      'pull-filter ignore "route-gateway"\nroute-gateway 10.35.2.1\n')
        ovpn = om.completar_ovpn(base, 'u', 'p', 'X')
        self.assertNotIn('route-gateway', ovpn)
        self.assertIn('pull\n<auth-user-pass>', ovpn)

    def test_nome_amigavel_cliente(self):
        class C:
            nome_empresa = 'Provedor Exemplo LTDA - EXEMPLONET'
        self.assertEqual(om.nome_amigavel_cliente(C), 'EXEMPLONET')
        C.nome_empresa = 'Friends Telecom'
        self.assertEqual(om.nome_amigavel_cliente(C), 'Friends Telecom')
        C.nome_empresa = 'VTX FIBRA TELECOM LTDA - ME'
        self.assertEqual(om.nome_amigavel_cliente(C), 'VTX FIBRA TELECOM')
        C.nome_empresa = 'Avant Net Eireli'
        self.assertEqual(om.nome_amigavel_cliente(C), 'Avant Net')

    def test_gerar_ovpn_padrao_nao_mudou(self):
        ovpn = om.gerar_ovpn('1.2.3.4', 61194, 'A', 'B', 'C')
        for linha in ('dev tun\n', 'proto tcp\n', 'cipher AES-256-CBC\n', 'auth SHA1\n', 'remote-cert-tls server\n'):
            self.assertIn(linha, ovpn)
