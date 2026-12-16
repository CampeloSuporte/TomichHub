from django.urls import path, re_path
from . import views
from .views import proxy_ativo_cliente
from . import ipam_views as ipam
from . import firmware_views as fw
from . import script_views as sv
from . import cgnat_views as cgv
from . import hotspot_views as hv
from . import bgp_views as bgpv
from . import onu_prov_views as onuv
from . import onu_prov_datacom_views as onudm
from . import onu_prov_parks_views as onupk

urlpatterns = [
    path('dashboard/', views.cliente_dashboard, name='cliente_dashboard'),
    path('ferramentas-rede/', views.ferramenta_rede_cliente, name='ferramenta_rede_cliente'),
    path('ferramentas-rede/roteador/', views.roteador_web_sondar, name='roteador_web_sondar'),
    path('listar/', views.listar_clientes, name='listar_clientes'),
    path('cadastrar/', views.cadastrar_cliente, name='cadastrar_cliente'),
    path('cadastrar_acesso/', views.cadastrar_acesso, name='cadastrar_acesso'),
    path('acessos/importar-crt/<int:cliente_id>/', views.importar_acessos_crt, name='importar_acessos_crt'),
    path('acessos/template-excel/<int:cliente_id>/', views.template_excel_acessos, name='template_excel_acessos'),
    path('acessos/importar-excel/<int:cliente_id>/', views.importar_acessos_excel, name='importar_acessos_excel'),
    path('editar-cliente/', views.editar_cliente, name='editar_cliente'),
    path('deletar-cliente/', views.deletar_cliente, name='deletar_cliente'),
    path('alternar-status-cliente/', views.alternar_status_cliente, name='alternar_status_cliente'),
    path('acessos/buscar/<int:acesso_id>/', views.buscar_acesso, name='buscar_acesso'),
    path('acessos/editar/<int:acesso_id>/', views.editar_acesso, name='editar_acesso'),
    path('acessos/ativo/<int:acesso_id>/', views.alternar_ativo_acesso, name='alternar_ativo_acesso'),
    path('acessos/deletar/<int:acesso_id>/', views.deletar_acesso, name='deletar_acesso'),
    path('acessos/<int:acesso_id>/protocolos/adicionar/', views.adicionar_protocolo_acesso, name='adicionar_protocolo_acesso'),
    path('acessos/protocolos/<int:protocolo_id>/remover/', views.remover_protocolo_acesso, name='remover_protocolo_acesso'),
    path('upload_documento/', views.upload_documento, name='upload_documento'),
    path('deletar_documento/<int:documento_id>/', views.deletar_documento, name='deletar_documento'),
    path('documento/<int:documento_id>/preview/', views.preview_documento, name='preview_documento'),

    # URLs VPN
    path('vpn/upload/', views.upload_vpn, name='upload_vpn'),
    path('vpn/deletar/<int:vpn_id>/', views.deletar_vpn, name='deletar_vpn'),
    path('vpn/buscar/<int:vpn_id>/', views.buscar_vpn, name='buscar_vpn'),
    path('vpn/editar/<int:vpn_id>/', views.editar_vpn, name='editar_vpn'),

    # URLs Topologia
    path('topologia/upload/', views.upload_topologia, name='upload_topologia'),
    path('topologia/deletar/<int:topologia_id>/', views.deletar_topologia, name='deletar_topologia'),
    path('topologias/editar-imagem/<int:topologia_id>/', views.editar_imagem_topologia, name='editar_imagem_topologia'),

    # Categorias
    path('categorias/cadastrar/', views.cadastrar_categoria, name='cadastrar_categoria'),
    path('categorias/buscar/', views.buscar_categorias, name='buscar_categorias'),

    # Chamados
    path('chamados/listar/', views.listar_chamados_cliente, name='listar_chamados_cliente'),
    path('chamados/cadastrar/', views.cadastrar_chamado, name='cadastrar_chamado'),
    path('chamados/buscar/<int:chamado_id>/', views.buscar_chamado, name='buscar_chamado'),
    path('chamados/editar/<int:chamado_id>/', views.editar_chamado, name='editar_chamado'),
    path('chamados/deletar/<int:chamado_id>/', views.deletar_chamado, name='deletar_chamado'),
    path('chamados/<int:chamado_id>/comentario/', views.adicionar_comentario, name='adicionar_comentario'),

    # Buscas
    path('usuarios/buscar/', views.buscar_usuarios, name='buscar_usuarios'),
    path('clientes/buscar-chamado/', views.buscar_clientes_chamado, name='buscar_clientes_chamado'),

    # Túneis SSH (Proxies)
    path('proxies/cadastrar/', views.cadastrar_proxy, name='cadastrar_proxy'),
    path('proxies/buscar/<int:proxy_id>/', views.buscar_proxy, name='buscar_proxy'),
    path('proxies/editar/<int:proxy_id>/', views.editar_proxy, name='editar_proxy'),
    path('proxies/deletar/<int:proxy_id>/', views.deletar_proxy, name='deletar_proxy'),
    path('proxies/testar/<int:proxy_id>/', views.testar_proxy, name='testar_proxy'),
    path('proxies/toggle/<int:proxy_id>/', views.toggle_proxy_status, name='toggle_proxy_status'),
    path('proxies/ativo/', proxy_ativo_cliente, name='proxy_ativo_cliente'),

    # Backups
    path('backups/executar/<int:acesso_id>/', views.executar_backup_acesso, name='executar_backup'),
    path('backups/listar/', views.listar_backups_cliente, name='listar_backups'),
    path('backups/conteudo/<int:backup_id>/', views.backup_conteudo, name='backup_conteudo'),
    path('backups/download/<int:backup_id>/', views.download_backup, name='download_backup'),
    path('backups/deletar/<int:backup_id>/', views.deletar_backup, name='deletar_backup'),
    path('backups/templates/', views.buscar_templates_backup, name='buscar_templates_backup'),
    path('acessos/listar/', views.listar_acessos_backup_habilitado, name='listar_acessos_backup_habilitado'),
    path('acessos/sem-backup/', views.listar_acessos_sem_backup, name='listar_acessos_sem_backup'),
    path('backups/configurar-massa/', views.configurar_backup_massa, name='configurar_backup_massa'),

    # Terminal e Winbox
    path('terminal/', views.terminal_page, name='terminal_page'),
    path('terminal/acessos/', views.listar_acessos_terminal, name='listar_acessos_terminal'),
    # Link externo de terminal compartilhado — página pública, SEM login
    path('terminal/link/<uuid:token>/', views.terminal_link_externo, name='terminal_link_externo'),
    path('winbox/<int:acesso_id>/', views.winbox_page, name='winbox_page'),
    path('winbox/<int:acesso_id>/arquivo/', views.winbox_enviar_arquivo, name='winbox_enviar_arquivo'),
    path('winbox/<int:acesso_id>/arquivo/<str:envio_id>/', views.winbox_envio_status, name='winbox_envio_status'),
    path('rdp/<int:acesso_id>/', views.rdp_page, name='rdp_page'),
    path('unm/<int:acesso_id>/', views.unm_page, name='unm_page'),
    path('webfig-vnc/<int:acesso_id>/', views.webfig_vnc_page, name='webfig_vnc_page'),


    # Ping / Traceroute
    path('acessos/ping/<int:acesso_id>/', views.ping_acesso, name='ping_acesso'),
    path('acessos/status/<int:acesso_id>/', views.status_acesso, name='status_acesso'),
    path('acessos/traceroute/<int:acesso_id>/', views.traceroute_acesso, name='traceroute_acesso'),
    path('<int:cliente_id>/testes/rede/', views.teste_rede_cliente, name='teste_rede_cliente'),
    path('<int:cliente_id>/testes/dns/', views.teste_dns_cliente, name='teste_dns_cliente'),

    # RPKI/IRR
    path('blocos/cadastrar/', views.cadastrar_bloco_ip, name='cadastrar_bloco_ip'),
    path('blocos/buscar/<int:bloco_id>/', views.buscar_bloco_ip, name='buscar_bloco_ip'),
    path('blocos/editar/<int:bloco_id>/', views.editar_bloco_ip, name='editar_bloco_ip'),
    path('blocos/deletar/<int:bloco_id>/', views.deletar_bloco_ip, name='deletar_bloco_ip'),
    path('blocos/validar/<int:bloco_id>/', views.validar_bloco_rpki_irr, name='validar_bloco_rpki_irr'),
    path('blocos/listar/', views.listar_blocos_cliente, name='listar_blocos_cliente'),

    # AmpScan — Varredura de amplificação DDoS
    path('ampscan/resultados/', views.listar_ampscan_resultados, name='listar_ampscan_resultados'),
    path('ampscan/execucoes/', views.listar_ampscan_execucoes, name='listar_ampscan_execucoes'),
    path('ampscan/escanear/', views.ampscan_escanear_agora, name='ampscan_escanear_agora'),

    # RotaLoop — Detecção de loop de roteamento
    path('rotaloop/resultados/', views.listar_rotaloop_resultados, name='listar_rotaloop_resultados'),
    path('rotaloop/execucoes/', views.listar_rotaloop_execucoes, name='listar_rotaloop_execucoes'),
    path('rotaloop/testar/', views.rotaloop_testar_agora, name='rotaloop_testar_agora'),

    # Comentários de Acesso
    path('acessos/<int:acesso_id>/comentarios/listar/', views.listar_comentarios_acesso, name='listar_comentarios_acesso'),
    path('acessos/<int:acesso_id>/comentarios/adicionar/', views.adicionar_comentario_acesso, name='adicionar_comentario_acesso'),
    path('comentarios/<int:comentario_id>/deletar/', views.deletar_comentario_acesso, name='deletar_comentario_acesso'),
    path('comentarios/<int:comentario_id>/editar/', views.editar_comentario_acesso, name='editar_comentario_acesso'),

    # Auditoria de Acessos (sessões SSH/WinBox + comandos digitados)
    path('acessos/<int:acesso_id>/auditoria/', views.listar_sessoes_auditoria, name='listar_sessoes_auditoria'),
    path('auditoria/sessao/<int:sessao_id>/comandos/', views.listar_comandos_sessao, name='listar_comandos_sessao'),
    path('auditoria/sessao/<int:sessao_id>/transcript/', views.ver_transcript_sessao, name='ver_transcript_sessao'),

    # Auditoria de Acessos — visão consolidada por cliente (todos os hosts)
    path('<int:cliente_id>/auditoria/', views.auditoria_cliente_view, name='auditoria_cliente_view'),
    path('<int:cliente_id>/auditoria/hosts/', views.auditoria_cliente_hosts, name='auditoria_cliente_hosts'),
    path('<int:cliente_id>/auditoria/credenciais/', views.auditoria_cliente_credenciais, name='auditoria_cliente_credenciais'),

    # Interfaces sugeridas a partir do backup (editor de Topologia)
    path('acessos/<int:acesso_id>/interfaces-backup/', views.interfaces_backup_acesso, name='interfaces_backup_acesso'),
    path('acessos/<int:acesso_id>/comandos-uteis/', views.comandos_uteis_acesso, name='comandos_uteis_acesso'),
    path('acessos/<int:acesso_id>/l2vpn-backup/', views.l2vpn_backup_acesso, name='l2vpn_backup_acesso'),
    path('acessos/<int:acesso_id>/l2vpn-peers/', views.l2vpn_peers_acesso, name='l2vpn_peers_acesso'),
    path('acessos/<int:acesso_id>/l2vpn-clonar/', views.l2vpn_clonar_acesso, name='l2vpn_clonar_acesso'),
    path('<int:cliente_id>/ipam/l2vpn/switches/', views.l2vpn_switches_cliente, name='l2vpn_switches_cliente'),
    path('<int:cliente_id>/ipam/l2vpn/empresas/', views.l2vpn_empresas_cliente, name='l2vpn_empresas_cliente'),
    path('<int:cliente_id>/ipam/l2vpn/empresas/salvar/', views.l2vpn_empresa_salvar, name='l2vpn_empresa_salvar'),
    path('ipam/l2vpn/empresas/<int:empresa_id>/', views.l2vpn_empresa_detalhe, name='l2vpn_empresa_detalhe'),
    path('ipam/l2vpn/empresas/<int:empresa_id>/deletar/', views.l2vpn_empresa_deletar, name='l2vpn_empresa_deletar'),
    re_path(r'^ipam/l2vpn/empresas/(?P<empresa_id>\d+)/diagrama\.(?P<formato>png|pdf)$', views.l2vpn_empresa_diagrama, name='l2vpn_empresa_diagrama'),
    path('acessos/<int:acesso_id>/l2vpn-transporte/', views.l2vpn_transporte_marcar, name='l2vpn_transporte_marcar'),
    path('<int:cliente_id>/ipam/transportes/', views.transportes_cliente, name='transportes_cliente'),
    path('<int:cliente_id>/ipam/transportes/salvar/', views.transporte_enlace_salvar, name='transporte_enlace_salvar'),
    path('<int:cliente_id>/ipam/vlans-switch/switches/', views.vlans_switches_cliente, name='vlans_switches_cliente'),
    path('acessos/<int:acesso_id>/vlans-backup/', views.vlans_backup_acesso, name='vlans_backup_acesso'),
    # Portas PON de OLT Huawei (inventário do backup + display/laser ao vivo)
    path('acessos/<int:acesso_id>/olt-pon/', views.olt_pon_acesso, name='olt_pon_acesso'),
    path('acessos/<int:acesso_id>/olt-pon/executar/', views.olt_pon_executar, name='olt_pon_executar'),
    # Provisionamento de ONU/ONT em OLT Huawei (aba ONU do painel ⚡ Scripts)
    path('acessos/<int:acesso_id>/onu-prov/', onuv.onu_prov_inventario, name='onu_prov_inventario'),
    path('acessos/<int:acesso_id>/onu-prov/autofind/', onuv.onu_prov_autofind, name='onu_prov_autofind'),
    path('acessos/<int:acesso_id>/onu-prov/executar/', onuv.onu_prov_executar, name='onu_prov_executar'),
    path('acessos/<int:acesso_id>/onu-prov/registrar/', onuv.onu_prov_registrar, name='onu_prov_registrar'),
    path('acessos/<int:acesso_id>/onu-prov/perfis/', onuv.onu_prov_perfis, name='onu_prov_perfis'),
    path('acessos/<int:acesso_id>/onu-prov/backup/', onuv.onu_prov_backup, name='onu_prov_backup'),
    path('acessos/<int:acesso_id>/onu-prov/mac/', onuv.onu_prov_mac, name='onu_prov_mac'),
    path('acessos/<int:acesso_id>/onu-prov/remover/', onuv.onu_prov_remover, name='onu_prov_remover'),
    # Provisionamento de ONU em OLT Datacom DmOS (aba ONU Datacom do ⚡ Scripts)
    path('acessos/<int:acesso_id>/onu-dm/', onudm.onu_dm_inventario, name='onu_dm_inventario'),
    path('acessos/<int:acesso_id>/onu-dm/discovered/', onudm.onu_dm_discovered, name='onu_dm_discovered'),
    path('acessos/<int:acesso_id>/onu-dm/executar/', onudm.onu_dm_executar, name='onu_dm_executar'),
    path('acessos/<int:acesso_id>/onu-dm/perfis/', onudm.onu_dm_perfis, name='onu_dm_perfis'),
    path('acessos/<int:acesso_id>/onu-dm/remover/', onudm.onu_dm_remover, name='onu_dm_remover'),
    # Provisionamento de ONU — OLT Parks (clientes/olt_parks.py)
    path('acessos/<int:acesso_id>/onu-pk/', onupk.onu_pk_inventario, name='onu_pk_inventario'),
    path('acessos/<int:acesso_id>/onu-pk/pendentes/', onupk.onu_pk_pendentes, name='onu_pk_pendentes'),
    path('acessos/<int:acesso_id>/onu-pk/executar/', onupk.onu_pk_executar, name='onu_pk_executar'),
    path('acessos/<int:acesso_id>/onu-pk/perfis/', onupk.onu_pk_perfis, name='onu_pk_perfis'),
    path('acessos/<int:acesso_id>/onu-pk/remover/', onupk.onu_pk_remover, name='onu_pk_remover'),
    path('acessos/<int:acesso_id>/onu-pk/sfp/', onupk.onu_pk_sfp, name='onu_pk_sfp'),
    path('acessos/<int:acesso_id>/onu-pk/sfp/aplicar/', onupk.onu_pk_sfp_aplicar, name='onu_pk_sfp_aplicar'),

    path('acessos/<int:acesso_id>/web-rota/', views.acesso_web_rota, name='acesso_web_rota'),
    re_path(r'^acessos/(?P<acesso_id>[0-9]+)/web/(?P<porta>[0-9]+)/(?P<scheme>https?)(?P<path>/.*)?$', views.proxy_web_acesso, name='proxy_web_acesso'),
    re_path(r'^acessos/(?P<acesso_id>[0-9]+)/web/?$', views.proxy_web_acesso, name='proxy_web_acesso_legacy'),
    # Acessar roteador (aba Ferramentas): alvo = r<cliente_id>-<ip>, sem cadastro
    re_path(r'^acessos/(?P<alvo>r[0-9]+-[0-9.]+)/web/(?P<porta>[0-9]+)/(?P<scheme>https?)(?P<path>/.*)?$', views.proxy_web_roteador, name='proxy_web_roteador'),


    # ── Túnel OpenVPN (aba Túneis) ───────────────────────────────────────
    path('<int:cliente_id>/vpn-ovpn/listar/',        views.vpn_ovpn_listar,          name='vpn_ovpn_listar'),
    path('<int:cliente_id>/vpn-ovpn/criar/',         views.vpn_ovpn_criar,           name='vpn_ovpn_criar'),
    path('vpn-ovpn/<int:vpn_id>/editar/',            views.vpn_ovpn_editar,          name='vpn_ovpn_editar'),
    path('vpn-ovpn/<int:vpn_id>/deletar/',           views.vpn_ovpn_deletar,         name='vpn_ovpn_deletar'),
    path('vpn-ovpn/<int:vpn_id>/reativar/',          views.vpn_ovpn_reativar,        name='vpn_ovpn_reativar'),
    path('vpn-ovpn/<int:vpn_id>/bootstrap/',         views.vpn_ovpn_bootstrap,       name='vpn_ovpn_bootstrap'),
    path('vpn-ovpn/<int:vpn_id>/token/regenerar/',   views.vpn_ovpn_regenerar_token, name='vpn_ovpn_regenerar_token'),

    # Endpoints públicos (sem login) — o Mikrotik do cliente busca via /tool fetch
    path('tunel-ovpn/setup/<str:token>/get_setup.rsc',        views.vpn_ovpn_setup_rsc,     name='vpn_ovpn_setup_rsc'),
    path('tunel-ovpn/setup/<str:token>/<str:nome_arquivo>',   views.vpn_ovpn_setup_arquivo, name='vpn_ovpn_setup_arquivo'),

    # ── IPAM Nativo ──────────────────────────────────────────────────────
    path('<int:cliente_id>/ipam/vlans/',                 ipam.ipam_vlans_listar,    name='ipam_vlans_listar'),
    path('<int:cliente_id>/ipam/vlans/salvar/',          ipam.ipam_vlan_salvar,     name='ipam_vlan_salvar'),
    path('ipam/vlans/<int:vlan_id>/deletar/',            ipam.ipam_vlan_deletar,    name='ipam_vlan_deletar'),
    path('<int:cliente_id>/ipam/prefixos/',              ipam.ipam_prefixos_listar, name='ipam_prefixos_listar'),
    path('<int:cliente_id>/ipam/prefixos/salvar/',       ipam.ipam_prefixo_salvar,  name='ipam_prefixo_salvar'),
    path('ipam/prefixos/<int:prefixo_id>/deletar/',      ipam.ipam_prefixo_deletar,    name='ipam_prefixo_deletar'),
    path('ipam/prefixos/<int:prefixo_id>/breakdown/',    ipam.ipam_prefixo_breakdown,  name='ipam_prefixo_breakdown'),
    path('ipam/prefixos/<int:prefixo_id>/dividir/',        ipam.ipam_prefixo_dividir,       name='ipam_prefixo_dividir'),
    path('ipam/prefixos/<int:prefixo_id>/subdivisoes/',    ipam.ipam_prefixo_subdivisoes,   name='ipam_prefixo_subdivisoes'),
    path('ipam/prefixos/<int:prefixo_id>/disponiveis/',    ipam.ipam_prefixo_disponiveis,   name='ipam_prefixo_disponiveis'),
    path('ipam/prefixos/<int:prefixo_id>/marcar-em-uso/', ipam.ipam_prefixo_marcar_em_uso,  name='ipam_prefixo_marcar_em_uso'),
    path('ipam/prefixos/<int:prefixo_id>/pool-cheia/',   ipam.ipam_prefixo_pool_cheia,      name='ipam_prefixo_pool_cheia'),
    path('ipam/subredes/<int:subrede_id>/dividir/',        ipam.ipam_subrede_dividir,        name='ipam_subrede_dividir'),
    path('ipam/subredes/<int:subrede_id>/subdivisoes/',    ipam.ipam_subrede_subdivisoes,    name='ipam_subrede_subdivisoes'),
    path('<int:cliente_id>/ipam/subredes/',              ipam.ipam_subredes_listar, name='ipam_subredes_listar'),
    path('<int:cliente_id>/ipam/subredes/salvar/',       ipam.ipam_subrede_salvar,  name='ipam_subrede_salvar'),
    path('ipam/subredes/<int:subrede_id>/deletar/',      ipam.ipam_subrede_deletar,   name='ipam_subrede_deletar'),
    path('ipam/subredes/<int:subrede_id>/pool-cheia/',   ipam.ipam_subrede_pool_cheia, name='ipam_subrede_pool_cheia'),
    path('ipam/subredes/<int:subrede_id>/ips/',          ipam.ipam_subrede_ips,     name='ipam_subrede_ips'),
    path('ipam/subredes/<int:subrede_id>/grade/',         ipam.ipam_subrede_grade,   name='ipam_subrede_grade'),
    path('ipam/subredes/<int:subrede_id>/scan/',          ipam.ipam_subrede_scan,    name='ipam_subrede_scan'),
    path('ipam/subredes/<int:subrede_id>/scan-toggle/',   ipam.ipam_subrede_scan_toggle, name='ipam_subrede_scan_toggle'),
    path('<int:cliente_id>/ipam/ips/',                   ipam.ipam_ips_listar,      name='ipam_ips_listar'),
    path('<int:cliente_id>/ipam/ips/salvar/',            ipam.ipam_ip_salvar,       name='ipam_ip_salvar'),
    path('ipam/ips/<int:ip_id>/deletar/',                ipam.ipam_ip_deletar,      name='ipam_ip_deletar'),
    path('<int:cliente_id>/ipam/vpns/',                  ipam.ipam_vpns_listar,     name='ipam_vpns_listar'),
    path('<int:cliente_id>/ipam/vpns/salvar/',           ipam.ipam_vpn_salvar,      name='ipam_vpn_salvar'),
    path('ipam/vpns/<int:vpn_id>/deletar/',              ipam.ipam_vpn_deletar,     name='ipam_vpn_deletar'),
    path('<int:cliente_id>/ipam/importar/',              ipam.ipam_importar,        name='ipam_importar'),
    path('<int:cliente_id>/ipam/historico/',             ipam.ipam_historico_listar, name='ipam_historico_listar'),
    path('<int:cliente_id>/ipam/analisar-backups/',      ipam.ipam_analisar_backups, name='ipam_analisar_backups'),

    # ── OpenVPN ──────────────────────────────────────────────────────────
    path('<int:cliente_id>/openvpn/listar/',          views.openvpn_listar,      name='openvpn_listar'),
    path('<int:cliente_id>/openvpn/criar/',           views.openvpn_criar,       name='openvpn_criar'),
    path('openvpn/<int:config_id>/status/',           views.openvpn_status,      name='openvpn_status'),
    path('openvpn/<int:config_id>/download/',         views.openvpn_download,    name='openvpn_download'),
    path('openvpn/<int:config_id>/deletar/',          views.openvpn_deletar,     name='openvpn_deletar'),
    path('openvpn/<int:config_id>/logs/',             views.openvpn_logs,        name='openvpn_logs'),
    path('openvpn/<int:config_id>/reexecutar/',       views.openvpn_reexecutar,      name='openvpn_reexecutar'),
    path('openvpn/<int:config_id>/usuario/criar/',    views.openvpn_usuario_criar,    name='openvpn_usuario_criar'),
    path('openvpn/usuario/<int:usuario_id>/status/',  views.openvpn_usuario_status,   name='openvpn_usuario_status'),
    path('openvpn/usuario/<int:usuario_id>/download/',views.openvpn_usuario_download, name='openvpn_usuario_download'),
    path('openvpn/usuario/<int:usuario_id>/deletar/', views.openvpn_usuario_deletar,  name='openvpn_usuario_deletar'),

    # ── IRR Config ───────────────────────────────────────────────────────
    path('<int:cliente_id>/irr/config/',       views.irr_config_get,       name='irr_config_get'),
    path('<int:cliente_id>/irr/salvar/',       views.irr_config_salvar,    name='irr_config_salvar'),
    path('<int:cliente_id>/irr/preview/',      views.irr_preview,          name='irr_preview'),
    path('<int:cliente_id>/irr/enviar/',       views.irr_enviar,           name='irr_enviar'),
    path('<int:cliente_id>/irr/consultar/',    views.irr_consultar_whois,   name='irr_consultar_whois'),

    # ── Firmware / Gerenciador de Arquivos ───────────────────────────────
    path('firmware/',                                       fw.firmware_index,            name='firmware_index'),
    path('firmware/listar/',                                fw.firmware_listar,           name='firmware_listar'),
    path('firmware/pasta/criar/',                           fw.firmware_criar_pasta,      name='firmware_criar_pasta'),
    path('firmware/upload/',                                fw.firmware_upload,           name='firmware_upload'),
    path('firmware/upload-url/',                            fw.firmware_upload_url,             name='firmware_upload_url'),
    path('firmware/upload-url/progresso/<str:task_id>/',    fw.firmware_upload_url_progresso,   name='firmware_upload_url_progresso'),
    path('firmware/arquivo/<int:arquivo_id>/deletar/',      fw.firmware_deletar_arquivo,  name='firmware_deletar_arquivo'),
    path('firmware/pasta/<int:pasta_id>/deletar/',          fw.firmware_deletar_pasta,    name='firmware_deletar_pasta'),
    path('firmware/pasta/<int:pasta_id>/renomear/',         fw.firmware_renomear_pasta,   name='firmware_renomear_pasta'),
    path('firmware/arquivo/<int:arquivo_id>/compartilhar/', fw.firmware_compartilhar,     name='firmware_compartilhar'),
    path('firmware/arquivo/<int:arquivo_id>/links/',        fw.firmware_links_ativos,     name='firmware_links_ativos'),
    path('firmware/link/<int:comp_id>/revogar/',            fw.firmware_revogar_link,     name='firmware_revogar_link'),

    # ── Editor de Topologia de Rede ──────────────────────────────────────
    path('<int:cliente_id>/senhas/pdf/',        views.exportar_senhas_pdf, name='exportar_senhas_pdf'),
    path('<int:cliente_id>/senhas/txt/',        views.exportar_senhas_txt, name='exportar_senhas_txt'),
    path('<int:cliente_id>/topologia/editor/', views.topologia_editor, name='topologia_editor'),
    path('<int:cliente_id>/topologia/drawio/', views.topologia_drawio, name='topologia_drawio'),
    path('<int:cliente_id>/topologia/dados/', views.topologia_dados, name='topologia_dados'),
    path('<int:cliente_id>/topologia/salvar/', views.topologia_salvar, name='topologia_salvar'),
    path('<int:cliente_id>/topologia/hosts/', views.topologia_hosts, name='topologia_hosts'),
    path('<int:cliente_id>/topologia/<int:diagrama_id>/submapa/', views.topologia_criar_submapa, name='topologia_criar_submapa'),
    path('<int:cliente_id>/topologia/<int:diagrama_id>/submapa/excluir/', views.topologia_excluir_submapa, name='topologia_excluir_submapa'),

    # ── Trocar Senhas em Massa ───────────────────────────────────────────────
    path('trocar-senhas/hosts/', views.trocar_senha_massa_listar_hosts, name='trocar_senha_massa_listar_hosts'),
    path('trocar-senhas/',                              views.trocar_senha_massa,           name='trocar_senha_massa'),
    path('trocar-senhas/iniciar/',                      views.trocar_senha_massa_iniciar,   name='trocar_senha_massa_iniciar'),
    path('trocar-senhas/<int:job_id>/status/',          views.trocar_senha_massa_status,    name='trocar_senha_massa_status'),
    path('trocar-senhas/<int:job_id>/remover-antigos/', views.trocar_senha_remover_antigos, name='trocar_senha_remover_antigos'),

    # ── Scripts de Automação ─────────────────────────────────────────────────
    path('scripts/',                                sv.listar_scripts,      name='listar_scripts'),
    path('scripts/gerenciar/',                      sv.gerenciar_scripts,   name='gerenciar_scripts'),
    path('scripts/salvar/',                         sv.salvar_script,       name='salvar_script'),
    path('scripts/salvar/<int:script_id>/',         sv.salvar_script,       name='salvar_script_edit'),
    path('scripts/deletar/<int:script_id>/',        sv.deletar_script,      name='deletar_script'),
    path('scripts/executar/',                       sv.executar_script,     name='executar_script'),
    path('scripts/historico/<int:acesso_id>/',      sv.historico_execucoes, name='historico_scripts'),
    path('scripts/<int:script_id>/',                sv.detalhe_script,      name='detalhe_script'),

    # ── Gerador de CGNAT MikroTik (v6/v7) ─────────────────────────────────────
    path('cgnat/',                                  cgv.gerador_cgnat,      name='gerador_cgnat'),
    path('cgnat/gerar/',                            cgv.gerar_cgnat,        name='gerar_cgnat'),
    path('cgnat/baixar/',                           cgv.baixar_cgnat,       name='baixar_cgnat'),

    # ── Automação BGP ─────────────────────────────────────────────────────────
    path('bgp/<int:acesso_id>/',                    bgpv.bgp_page,               name='bgp_page'),
    path('bgp/<int:acesso_id>/dados/',               bgpv.bgp_dados,              name='bgp_dados'),
    path('bgp/<int:acesso_id>/acao/',                bgpv.bgp_executar_acao,      name='bgp_executar_acao'),
    path('bgp/<int:acesso_id>/acao-unificada/',      bgpv.bgp_executar_acao_unificada, name='bgp_executar_acao_unificada'),
    path('bgp/<int:acesso_id>/atualizar/',           bgpv.bgp_atualizar_snapshot, name='bgp_atualizar_snapshot'),
    path('bgp/<int:acesso_id>/communities/',         bgpv.bgp_communities_listar, name='bgp_communities_listar'),
    path('bgp/<int:acesso_id>/communities/criar/',   bgpv.bgp_communities_criar,  name='bgp_communities_criar'),
    path('bgp/<int:acesso_id>/communities/<int:community_id>/deletar/', bgpv.bgp_communities_deletar, name='bgp_communities_deletar'),
    path('bgp/<int:acesso_id>/community-mapa/',  bgpv.bgp_community_mapa,     name='bgp_community_mapa'),
    path('bgp/<int:acesso_id>/community-mapa/pdf/', bgpv.bgp_community_pdf, name='bgp_community_pdf'),
    path('bgp/<int:acesso_id>/escanear-prefixo/', bgpv.bgp_escanear_prefixo, name='bgp_escanear_prefixo'),
    path('bgp/<int:acesso_id>/validar-anuncios/', bgpv.bgp_validar_anuncios, name='bgp_validar_anuncios'),

    # ── Hotspot (módulo removido; só o captive portal público continua) ─────
    # Public — pixel for lead capture from MikroTik's login.html (no auth)
    path('hotspot/pixel/<uuid:hotspot_uuid>/',                                    hv.hotspot_lead_pixel,           name='hotspot_lead_pixel'),
    path('hotspot/portal/<uuid:hotspot_uuid>/',                                   hv.hotspot_portal,               name='hotspot_portal'),
    path('hotspot/portal/<uuid:hotspot_uuid>/conectar/',                          hv.hotspot_portal_conectar,      name='hotspot_portal_conectar'),
    # Public — MikroTik downloads this via /tool fetch (no auth)
    path('hotspot/login-html/<uuid:hotspot_uuid>/',                               hv.hotspot_login_html_publico,   name='hotspot_login_html_publico'),
]