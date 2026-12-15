"""Provisionamento de ONU em OLT Parks: backup, pendentes (unconfigured +
blacklist), sugestão pela PON, comandos por serial e desfazer com `no onu`."""
from unittest import mock

from django.test import SimpleTestCase

from clientes import olt_parks as pk

# Recorte no formato do running-config real (Aliança da CALLFRAN e P.MATA-11
# da DS TECH, 15/12/2026).
BACKUP = """
Current configuration:
!
version 1.0
hostname OLT01_ALIANCA
vlan database
 vlan 1,100,201-208,390,500,2201-2202
 vlan 100 in-band-mgmt
 vlan 201 isolated
!
gpon profile bandwidth Internet
 traffic-type internet maximum-bandwidth 1024000
!
gpon profile flow bridge_vlan_201
 add flow # bridge_vlan_201-1
 bridge_vlan_201-1 encryption disable
 bridge_vlan_201-1 flow-type pbmp 1
 bridge_vlan_201-1 vlan 201 service Internet
!
gpon profile flow vlan201_router
 add flow # vlan201_router-1
 vlan201_router-1 encryption disable
 vlan201_router-1 flow-type iphost 1
 vlan201_router-1 vlan 201 service Internet
!
gpon profile flow VROUTER_208
 add flow # VROUTER_208-1
 VROUTER_208-1 encryption disable
 VROUTER_208-1 flow-type veip
 VROUTER_208-1 vlan 208 service Internet
!
gpon profile vlan-translation vlan_201
 add translation access 201
!
interface 10giga-ethernet0/0
 switchport mode trunk
 switchport trunk allowed vlan 201-208,500,2201-2202
 no shutdown
!
interface gpon1/1
 downstream-fec enabled
 switchport mode trunk
 switchport trunk allowed vlan 201,390,2201-2202
 onu add serial-number prks00d09d40
 onu add serial-number mkpgb4e4750a
 onu add serial-number prks00cb9560
 onu prks00d09d40 ethernet-profile auto-on uni-port 1
 onu prks00d09d40 iphost 1 pppoe nat enable
 onu prks00d09d40 iphost 1 pppoe contrigger alwayson idletimer 1200
 onu prks00d09d40 iphost 1 pppoe auth auto
 onu prks00d09d40 iphost 1 pppoe username eliana_al password 123
 onu prks00d09d40 upstream-fec disabled
 onu prks00d09d40 flow-profile vlan201_router
 onu prks00d09d40 alias eliana_al
 onu mkpgb4e4750a ethernet-profile auto-on uni-port 1
 onu mkpgb4e4750a vlan-translation-profile vlan_201 uni-port 1
 onu mkpgb4e4750a upstream-fec disabled
 onu mkpgb4e4750a flow-profile bridge_vlan_201
 onu mkpgb4e4750a alias cleiton_al
 onu prks00cb9560 ethernet-profile auto-on uni-port 1
 onu prks00cb9560 iphost 1 pppoe username socorro password x
 onu prks00cb9560 upstream-fec disabled
 onu prks00cb9560 flow-profile vlan201_router
 onu prks00cb9560 alias socorrofreitas_al
 no shutdown
!
interface gpon1/2
 switchport mode trunk
 switchport dot1q encapsulation 519 vlan-list 100-101,109
 switchport trunk allowed vlan 202
!
interface gpon1/3
 no shutdown
!
"""

UNCONFIGURED = """Interface       | Serial       | Model
--------------- + ------------ +------------------------------
gpon1/1         | prks00d09caa | FiberLink101
gpon1/1         | mkpgb4e4b26e | MP-G100Z
"""

BLACKLIST = """ONU blacklist:
Slot | Port | Serial       | Cause
   1 |    1 | prks00d09caa | UNKNOWN SERIAL
   1 |    2 | hwtc327fc055 | UNKNOWN SERIAL
   1 |    2 | @rks00d513b0 | UNKNOWN SERIAL
"""


class ParseBackupTest(SimpleTestCase):
    def setUp(self):
        self.b = pk.parse_backup(BACKUP)

    def test_reconhece_parks(self):
        self.assertTrue(pk.eh_olt_parks(BACKUP))
        self.assertFalse(pk.eh_olt_parks('interface gpon 1/1/1\nprofile gpon line-profile X\n'))

    def test_onus_por_serial(self):
        onus = self.b['pons']['gpon1/1']['onus']
        self.assertEqual(len(onus), 3)
        o = onus['prks00d09d40']
        self.assertEqual((o['flow'], o['eth_portas'], o['fec_off'], o['pppoe'], o['alias']),
                         ('vlan201_router', '1', True, True, 'eliana_al'))
        b = onus['mkpgb4e4750a']
        self.assertEqual((b['vt'], b['vt_alvo'], b['pppoe']), ('vlan_201', 'uni-port 1', False))
        self.assertEqual(self.b['sns']['mkpgb4e4750a'], 'gpon1/1')
        self.assertIn('cleiton_al', self.b['aliases'])

    def test_flows_e_modo(self):
        self.assertEqual(self.b['flows']['bridge_vlan_201']['modo'], 'bridge')
        self.assertEqual(self.b['flows']['vlan201_router']['modo'], 'iphost')
        self.assertEqual(self.b['flows']['VROUTER_208']['modo'], 'veip')
        self.assertEqual(self.b['flows']['VROUTER_208']['vlans'], [208])
        self.assertEqual(self.b['flows']['bridge_vlan_201']['flows'][0]['service'], 'Internet')

    def test_vlans(self):
        self.assertIn(205, self.b['vlans'])
        self.assertEqual(pk.vlans_da_pon(self.b, 'gpon1/1'), {201, 390, 2201, 2202})
        # dot1q encapsulation (QinQ) também deixa passar
        self.assertEqual(pk.vlans_da_pon(self.b, 'gpon1/2'), {202, 100, 101, 109})
        self.assertIsNone(pk.vlans_da_pon(self.b, 'gpon1/3'))
        self.assertEqual(pk.uplinks_do_backup(self.b)[0]['interface'], '10giga-ethernet0/0')

    def test_vt(self):
        self.assertEqual(self.b['vts']['vlan_201']['vlan'], 201)


class PendentesTest(SimpleTestCase):
    def test_unconfigured_e_blacklist_sem_repetir(self):
        onus = pk.parse_pendentes(UNCONFIGURED, BLACKLIST)
        self.assertEqual([(o['pon'], o['sn']) for o in onus],
                         [('gpon1/1', 'prks00d09caa'), ('gpon1/1', 'mkpgb4e4b26e'), ('gpon1/2', 'hwtc327fc055')])
        self.assertEqual(onus[0]['modelo'], 'FiberLink101')
        self.assertTrue(onus[2]['origem'].startswith('blacklist'))

    def test_tabelas_vazias(self):
        self.assertEqual(pk.parse_pendentes('Interface | Serial | Model\nOLT#', 'ONU blacklist:\nSlot | Port'), [])


class SugestaoTest(SimpleTestCase):
    def setUp(self):
        self.b = pk.parse_backup(BACKUP)

    def test_mesmo_fabricante_na_pon(self):
        s = pk.sugerir(self.b, 'gpon1/1', 'prks00d09caa')
        self.assertEqual((s['flow'], s['modo'], s['pppoe'], s['eth_portas']), ('vlan201_router', 'iphost', True, '1'))
        s = pk.sugerir(self.b, 'gpon1/1', 'mkpgb4e4b26e')
        self.assertEqual((s['flow'], s['vt'], s['vt_alvo'], s['pppoe']), ('bridge_vlan_201', 'vlan_201', 'uni-port 1', False))

    def test_pon_vazia_usa_a_olt(self):
        s = pk.sugerir(self.b, 'gpon1/3', 'prks00aaaaaa')
        self.assertEqual(s['flow'], 'vlan201_router')
        self.assertIn('OLT', s['origem'])


class ValidacaoComandosTest(SimpleTestCase):
    def setUp(self):
        self.b = pk.parse_backup(BACKUP)

    def item(self, **kw):
        base = {'sn': 'PRKS00D09CAA', 'pon': 'gpon1/1', 'flow': 'vlan201_router', 'eth_perfil': 'auto-on',
                'eth_portas': '1', 'fec_off': True, 'alias': 'maria al', 'pppoe': True,
                'pppoe_user': 'maria_al', 'pppoe_senha': 's3nha', 'reset': True}
        base.update(kw)
        return base

    def test_comandos_iphost_pppoe(self):
        it, avisos = pk.validar_item(self.item(), self.b)
        self.assertEqual(avisos, [])
        self.assertEqual(it['sn'], 'prks00d09caa')
        self.assertEqual(it['alias'], 'maria_al')
        self.assertEqual(pk.comandos_onu(it), [
            'onu add serial-number prks00d09caa',
            'onu prks00d09caa flow-profile vlan201_router',
            'onu prks00d09caa ethernet-profile auto-on uni-port 1',
            'onu prks00d09caa iphost 1 pppoe nat enable',
            'onu prks00d09caa iphost 1 pppoe contrigger alwayson idletimer 1200',
            'onu prks00d09caa iphost 1 pppoe auth auto',
            'onu prks00d09caa iphost 1 pppoe username maria_al password s3nha',
            'onu prks00d09caa upstream-fec disabled',
            'onu prks00d09caa alias maria_al',
            'onu reset prks00d09caa',
        ])
        roteiro = pk.roteiro_onu(it)
        self.assertEqual(roteiro[:2], ['configure terminal', 'interface gpon1/1'])
        self.assertIn('onu prks00d09caa iphost 1 pppoe username maria_al password ******', roteiro)

    def test_bridge_com_vlan_translation(self):
        it, _ = pk.validar_item(self.item(flow='bridge_vlan_201', vt='vlan_201', vt_alvo='uni-port 1',
                                          pppoe=True, alias='', reset=False), self.b)
        self.assertFalse(it['pppoe'])          # flow bridge não leva PPPoE
        cmds = pk.comandos_onu(it)
        self.assertIn('onu prks00d09caa vlan-translation-profile vlan_201 uni-port 1', cmds)
        self.assertFalse(any('pppoe' in c or 'alias' in c or 'reset' in c for c in cmds))

    def test_pppoe_exige_credenciais(self):
        with self.assertRaises(pk.ProvisionamentoInvalido):
            pk.validar_item(self.item(pppoe_user=''), self.b)
        with self.assertRaises(pk.ProvisionamentoInvalido):
            pk.validar_item(self.item(pppoe_senha='com espaco'), self.b)

    def test_recusas(self):
        for kw in ({'pon': 'gpon1/9'}, {'sn': 'prks00zz'}, {'flow': 'nome com espaço'},
                   {'eth_portas': '1,2'}, {'vt': 'vlan_201', 'vt_alvo': 'uni-port 9'}):
            with self.assertRaises(pk.ProvisionamentoInvalido, msg=kw):
                pk.validar_item(self.item(**kw), self.b)

    def test_avisos(self):
        _, avisos = pk.validar_item(self.item(sn='mkpgb4e4750a', alias='eliana_al', flow='VROUTER_208',
                                              pppoe=False), self.b)
        texto = ' '.join(avisos)
        self.assertIn('já consta no backup', texto)
        self.assertIn('alias eliana_al', texto)
        self.assertIn('208 do flow VROUTER_208 não passa na gpon1/1', texto)


class PerfisTest(SimpleTestCase):
    def setUp(self):
        self.b = pk.parse_backup(BACKUP)

    def test_flow_bridge_novo(self):
        n = pk.validar_perfis({'tipo': 'bridge', 'vlan': 209, 'bandwidth': {'nome': 'Internet'},
                               'flow': 'bridge_vlan_209', 'vt': '_209', 'vt_prio': 4,
                               'uplinks': ['10giga-ethernet0/0'], 'pons': ['gpon1/1', 'gpon1/3']}, self.b)
        self.assertEqual(n['pons'], ['gpon1/1'])          # a gpon1/3 não tem lista: passa tudo
        self.assertEqual(pk.comandos_perfis(n), [
            'configure terminal',
            'vlan database', 'vlan 209', 'exit',
            'gpon profile flow bridge_vlan_209', 'add flow',
            'bridge_vlan_209-1 encryption disable',
            'bridge_vlan_209-1 flow-type pbmp 1',
            'bridge_vlan_209-1 vlan 209 service Internet', 'exit',
            'gpon profile vlan-translation _209', 'add translation access 209 prio 4', 'exit',
            'interface 10giga-ethernet0/0', 'switchport trunk allowed vlan add 209', 'exit',
            'interface gpon1/1', 'switchport trunk allowed vlan add 209', 'exit',
            'end', 'copy running-config startup-config',
        ])

    def test_vlan_existente_e_bandwidth_novo(self):
        n = pk.validar_perfis({'tipo': 'iphost', 'vlan': 201,
                               'bandwidth': {'novo': True, 'nome': 'PPPOE', 'traffic': 'internet', 'kbps': 512000},
                               'flow': 'pppoe_201', 'uplinks': ['10giga-ethernet0/0']}, self.b)
        cmds = pk.comandos_perfis(n)
        self.assertNotIn('vlan database', cmds)
        self.assertNotIn('interface 10giga-ethernet0/0', cmds)  # já leva a 201
        self.assertIn('traffic-type internet maximum-bandwidth 512000', cmds)
        self.assertIn('pppoe_201-1 flow-type iphost 1', cmds)

    def test_recusas(self):
        base = {'tipo': 'bridge', 'vlan': 209, 'bandwidth': {'nome': 'Internet'}, 'flow': 'novo'}
        for kw in ({'flow': 'bridge_vlan_201'}, {'vt': 'vlan_201'}, {'uplinks': ['eth0']},
                   {'bandwidth': {'novo': True, 'nome': 'Internet', 'kbps': 1024}},
                   {'bandwidth': {'novo': True, 'nome': 'X', 'kbps': 1000}},
                   {'bandwidth': {'novo': True, 'nome': 'X', 'kbps': 2_000_000}}):
            with self.assertRaises(pk.ProvisionamentoInvalido, msg=kw):
                pk.validar_perfis({**base, **kw}, self.b)


class ErroCliTest(SimpleTestCase):
    def test_erros(self):
        self.assertEqual(pk.erro_cli('% Serial already exists.\nOLT#'), '% Serial already exists.')
        self.assertEqual(pk.erro_cli('% Unknown command.'), '% Unknown command.')
        self.assertEqual(pk.erro_cli('%SYS-6: System configuration is being saved, please wait.\n'
                                     '%SYS-5: Configuration saved.'), '')
        self.assertEqual(pk.erro_cli('Onu Index : 20'), '')


class ShellFalso:
    """Responde como a CLI da Parks; `respostas` mapeia comando → saída."""

    def __init__(self, respostas=None, pendentes=UNCONFIGURED):
        self.enviados = []
        self.respostas = respostas or {}
        self.pendentes = pendentes

    def enviar(self, cmd, max_wait=60, esperar=None):
        self.enviados.append(cmd)
        if cmd == 'show gpon onu unconfigured':
            return self.pendentes
        if cmd == 'show gpon blacklist':
            return 'ONU blacklist:\nSlot | Port | Serial       | Cause'
        return self.respostas.get(cmd, '')

    def salvar(self):
        self.enviados.append(pk.SALVAR)
        return True, '%SYS-5: Configuration saved.'

    def fechar(self):
        pass


class ProvisionarTest(SimpleTestCase):
    def setUp(self):
        self.b = pk.parse_backup(BACKUP)
        it, _ = pk.validar_item({'sn': 'prks00d09caa', 'pon': 'gpon1/1', 'flow': 'bridge_vlan_201',
                                 'vt': 'vlan_201', 'vt_alvo': 'uni-port 1', 'eth_portas': '1',
                                 'alias': 'maria_al', 'reset': False}, self.b)
        self.it = it

    def rodar(self, shell, itens):
        with mock.patch.object(pk, 'ShellParks', return_value=shell):
            return list(pk.provisionar(mock.Mock(), itens, self.b))

    def test_sucesso_salva_no_fim(self):
        sh = ShellFalso()
        evs = self.rodar(sh, [self.it])
        onu = [p for t, p in evs if t == 'onu'][0]
        self.assertEqual(onu['status'], 'sucesso')
        self.assertIn('onu add serial-number prks00d09caa', sh.enviados)
        self.assertEqual(sh.enviados[-1], pk.SALVAR)
        self.assertTrue([p for t, p in evs if t == 'salvar'][0]['ok'])

    def test_serial_existente_nao_desfaz(self):
        sh = ShellFalso({'onu add serial-number prks00d09caa': '% Serial already exists.'})
        evs = self.rodar(sh, [self.it])
        onu = [p for t, p in evs if t == 'onu'][0]
        self.assertEqual(onu['status'], 'erro')
        self.assertIn('Serial already exists', onu['msg'])
        self.assertNotIn('no onu prks00d09caa', sh.enviados)
        self.assertNotIn(pk.SALVAR, sh.enviados)

    def test_recusa_depois_do_add_desfaz(self):
        sh = ShellFalso({'onu prks00d09caa vlan-translation-profile vlan_201 uni-port 1': '% Unknown command.'})
        evs = self.rodar(sh, [self.it])
        onu = [p for t, p in evs if t == 'onu'][0]
        self.assertEqual(onu['status'], 'erro')
        self.assertIn('no onu prks00d09caa', sh.enviados)
        self.assertNotIn('onu prks00d09caa alias maria_al', sh.enviados)

    def test_nao_pendente_e_ignorada(self):
        sh = ShellFalso(pendentes='')
        evs = self.rodar(sh, [self.it])
        self.assertEqual([p for t, p in evs if t == 'onu'][0]['status'], 'ignorada')
        self.assertNotIn('configure terminal', sh.enviados)

    def test_senha_pppoe_mascarada_no_log(self):
        it, _ = pk.validar_item({'sn': 'prks00d09caa', 'pon': 'gpon1/1', 'flow': 'vlan201_router',
                                 'pppoe': True, 'pppoe_user': 'maria', 'pppoe_senha': 'segredo1',
                                 'eth_portas': '1'}, self.b)
        sh = ShellFalso()
        evs = self.rodar(sh, [it])
        onu = [p for t, p in evs if t == 'onu'][0]
        self.assertIn('onu prks00d09caa iphost 1 pppoe username maria password segredo1', sh.enviados)
        self.assertNotIn('segredo1', onu['comandos'])
