from django.urls import path
from . import views
from clientes.firmware_views import firmware_download



urlpatterns = [
    path('geral', views.quadro_geral, name='quadro_geral'),
    path('instancia', views.quadro_instancia, name='quadro_instancia'),
    path('relatorio/backups/', views.relatorio_backups, name='relatorio_backups'),
    path('chamados/<str:status>/', views.listar_chamados_por_status, name='listar_chamados_status'),
    path('configuracoes/', views.configuracoes_sistema, name='configuracoes_sistema'),
    path('configuracoes/smtp-testar/', views.smtp_testar, name='smtp_testar'),
    path('configuracoes/backup/', views.backup_config, name='backup_config'),
    path('configuracoes/backup/template/salvar/', views.backup_template_salvar, name='backup_template_salvar'),
    path('configuracoes/backup/template/<int:template_id>/deletar/', views.backup_template_deletar, name='backup_template_deletar'),
    path('configuracoes/backup/acesso/<int:acesso_id>/', views.backup_acesso_config, name='backup_acesso_config'),
    path('ferramentas/lg/', views.lg_pesquisa, name='lg_pesquisa'),
    path('ferramentas/lg/buscar/', views.lg_pesquisa_buscar, name='lg_pesquisa_buscar'),
    path('ferramentas/lg/asn/', views.lg_asn_info, name='lg_asn_info'),
    path('ferramentas/lg/irr/', views.lg_irr_filtro, name='lg_irr_filtro'),
    path('ferramentas/lg/as-set/', views.lg_as_set, name='lg_as_set'),
    path('ferramentas/lg/historico/', views.lg_historico, name='lg_historico'),
    path('ferramentas/geo/', views.geo_consulta, name='geo_consulta'),
    path('ferramentas/geo/buscar/', views.geo_consulta_buscar, name='geo_consulta_buscar'),
    path('ferramentas/geo/atualizar/', views.geo_atualizar, name='geo_atualizar'),
    path('ferramentas/geo/historico/', views.geo_historico, name='geo_historico'),
    path('ferramentas/geo/blocos/', views.geo_blocos_listar, name='geo_blocos_listar'),
    path('ferramentas/geo/blocos/salvar/', views.geo_blocos_salvar, name='geo_blocos_salvar'),
    path('ferramentas/geo/blocos/<int:bloco_id>/excluir/', views.geo_blocos_excluir, name='geo_blocos_excluir'),
    path('ferramentas/geo/<int:correcao_id>/resposta/', views.geo_verificar_resposta, name='geo_verificar_resposta'),
    path('ferramentas/geo/<int:correcao_id>/aplicacao/', views.geo_verificar_aplicacao, name='geo_verificar_aplicacao'),
    path('ferramentas/geo/<int:correcao_id>/confirmar-maxmind/', views.geo_confirmar_maxmind, name='geo_confirmar_maxmind'),
    path('ferramentas/geo/<int:correcao_id>/confirmar-ip2location/', views.geo_confirmar_ip2location, name='geo_confirmar_ip2location'),
    path('ferramentas/geo/ip2location/verificar/', views.geo_ip2location_verificar, name='geo_ip2location_verificar'),
    # Arquivo público Geofeed RFC 8805 (sem login — referenciado no WHOIS/Registro.br)
    path('ferramentas/geo/geofeed.csv', views.geo_geofeed_csv, name='geo_geofeed_csv'),
    # Geofeed por bloco alocado (é esta URL que o Registro.br aceita — só o bloco e sub-blocos dele)
    path('ferramentas/geo/geofeed/bloco/<str:bloco_slug>.csv', views.geo_geofeed_csv_bloco, name='geo_geofeed_csv_bloco'),
    # Geofeed por empresa (só os prefixos daquela empresa — serve quando a empresa tem um bloco só)
    path('ferramentas/geo/geofeed/<str:empresa_slug>.csv', views.geo_geofeed_csv_empresa, name='geo_geofeed_csv_empresa'),
    # Download público de firmware via token (sem login)
    path('ferramentas/firmware/dl/<str:token>/<path:nome_arquivo>', firmware_download, name='firmware_download'),

    # ── Agent NOC Tomich ──────────────────────────────────────────────────────
    path('agent/config/',                               views.agent_config,                  name='agent_config'),
    path('agent/config/token-stats/',                   views.agent_token_stats,              name='agent_token_stats'),
    path('agent/config/testar-claude/',                 views.agent_testar_claude,            name='agent_testar_claude'),
    path('agent/config/testar-openai/',                 views.agent_testar_openai,            name='agent_testar_openai'),
    path('agent/config/testar-hermes/',                 views.agent_testar_hermes,            name='agent_testar_hermes'),
    path('agent/config/testar-evolution/',              views.agent_testar_evolution,         name='agent_testar_evolution'),
    path('agent/grupos/',                               views.agent_grupos,                   name='agent_grupos'),
    path('agent/grupos/sync/',                          views.agent_sync_grupos,              name='agent_sync_grupos'),
    path('agent/grupos/hosts/',                         views.agent_grupo_hosts_por_cliente,  name='agent_grupo_hosts_por_cliente'),
    path('agent/grupos/<int:grupo_id>/salvar/',         views.agent_grupo_salvar,             name='agent_grupo_salvar'),
    path('agent/grupos/<int:grupo_id>/hosts/',          views.agent_grupo_hosts,              name='agent_grupo_hosts'),
    path('agent/grupos/<int:grupo_id>/toggle/',         views.agent_grupo_toggle,             name='agent_grupo_toggle'),
    path('agent/knowledge/',                            views.agent_knowledge,                name='agent_knowledge'),
    path('agent/knowledge/salvar/',                     views.agent_knowledge_salvar,         name='agent_knowledge_salvar'),
    path('agent/knowledge/<int:artigo_id>/salvar/',     views.agent_knowledge_salvar,         name='agent_knowledge_editar'),
    path('agent/knowledge/<int:artigo_id>/deletar/',    views.agent_knowledge_deletar,        name='agent_knowledge_deletar'),
    path('agent/knowledge/<int:artigo_id>/dados/',      views.agent_knowledge_dados,          name='agent_knowledge_dados'),
    path('agent/knowledge/docs/upload/',                views.agent_knowledge_doc_upload,     name='agent_knowledge_doc_upload'),
    path('agent/knowledge/docs/<int:doc_id>/deletar/',  views.agent_knowledge_doc_deletar,    name='agent_knowledge_doc_deletar'),
    # Webhook WhatsApp (Evolution API)
    path('agent/wa/webhook/',                           views.agent_wa_webhook,               name='agent_wa_webhook'),
]



