"""
Provisionamento de ONU em OLT Parks — endpoints da aba "ONU Parks" do painel
⚡ Scripts. A lógica está em `olt_parks.py`.

    GET  acessos/<id>/onu-pk/             perfis/PONs do backup (sem conectar)
    POST acessos/<id>/onu-pk/pendentes/   `show gpon onu unconfigured` + blacklist ao vivo
    POST acessos/<id>/onu-pk/executar/    preview (JSON) ou execução (SSE)
    POST acessos/<id>/onu-pk/perfis/      criar bandwidth/flow/vlan-translation + VLAN
    POST acessos/<id>/onu-pk/remover/     remove a ONU recém-provisionada
    POST acessos/<id>/onu-pk/sfp/         calibração (`sfp type`) e SFP de cada PON, ao vivo
    POST acessos/<id>/onu-pk/sfp/aplicar/ troca o `sfp type` das PONs (preview ou execução)

Como no Datacom, tudo roda pela conexão própria do servidor (o `ssh` do
sistema via pexpect — o Paramiko derruba a CLI da Parks).
"""
import json
import logging

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from usuario import perms as _perms
from . import olt_parks as pk
from .decorators import ferramenta_instancia_required
from .models import Acesso, AcaoOltPon

logger = logging.getLogger(__name__)

# Sobe junto com qualquer mudança em `pk.parse_backup`.
_CACHE_VERSAO = 1
_CACHE_TTL = 6 * 60 * 60
_LOCK_TTL = 15 * 60


def _pode(request, acesso):
    return (_perms.is_backoffice(request.user)
            and _perms.ferramenta_habilitada(request.user, 'scripts')
            and _perms.pode_acessar_acesso(request.user, acesso))


def _carregar(request, acesso_id):
    """(acesso, backup, log, resposta_de_erro)."""
    from .views import _backups_recentes, _ler_backup
    acesso = get_object_or_404(Acesso.objects.select_related('cliente'), id=acesso_id)
    if not _pode(request, acesso):
        return acesso, None, None, JsonResponse({'error': 'Sem permissão'}, status=403)
    recentes = _backups_recentes(acesso, limite=1)
    if not recentes:
        return acesso, None, None, JsonResponse({
            'error': 'Nenhum backup deste host — rode um backup antes de provisionar '
                     '(os perfis e as VLANs saem dele).'}, status=404)
    log, caminho = recentes[0]
    chave = f'onupk:bk:v{_CACHE_VERSAO}:{log.id}'
    backup = cache.get(chave)
    if backup is None:
        conteudo = _ler_backup(caminho)
        backup = pk.parse_backup(conteudo) if pk.eh_olt_parks(conteudo) else {}
        cache.set(chave, backup, _CACHE_TTL)
    if not backup:
        return acesso, None, None, JsonResponse({
            'error': 'O backup deste host não é de uma OLT Parks: falta interface gponX/Y / '
                     'gpon profile flow no running-config.'}, status=422)
    return acesso, backup, log, None


def _data(log):
    return log.data_backup.astimezone(timezone.get_current_timezone()).strftime('%d/%m/%Y %H:%M')


def _json(request):
    try:
        body = json.loads(request.body or b'{}')
        return body if isinstance(body, dict) else {}
    except Exception:
        return None


@login_required(login_url='login')
@require_http_methods(['GET'])
@ferramenta_instancia_required('scripts')
def onu_pk_inventario(request, acesso_id):
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    uso_flow, uso_vt = {}, {}
    for p in backup['pons'].values():
        for o in p['onus'].values():
            uso_flow[o['flow']] = uso_flow.get(o['flow'], 0) + 1
            if o['vt']:
                uso_vt[o['vt']] = uso_vt.get(o['vt'], 0) + 1
    return JsonResponse({
        'data_backup': _data(log),
        'hostname': backup['hostname'],
        'host': {'id': acesso.id, 'nome': acesso.tipo, 'ip': acesso.host, 'modelo': str(acesso.modelo or '')},
        'pons': pk.resumo_inventario(backup),
        'flows': [{'nome': n, 'modo': f['modo'], 'vlans': f['vlans'], 'texto': f['texto'],
                   'services': sorted({x['service'] for x in f['flows'] if x['service']}),
                   'onus': uso_flow.get(n, 0)} for n, f in sorted(backup['flows'].items())],
        'vts': [{'nome': n, 'regras': v['regras'], 'vlan': v['vlan'], 'texto': v['texto'],
                 'onus': uso_vt.get(n, 0)} for n, v in sorted(backup['vts'].items())],
        'bandwidths': [{'nome': n, 'traffic': b['traffic']} for n, b in sorted(backup['bandwidths'].items())],
        'vlans': sorted(backup['vlans']),
        'uplinks': pk.uplinks_do_backup(backup),
        'modos': [{'chave': k, 'label': v} for k, v in pk.MODOS.items()],
        'vt_alvos': list(pk.VT_ALVOS),
        'max_lote': pk.MAX_ONUS_LOTE,
    })


@login_required(login_url='login')
@require_http_methods(['POST'])
@ferramenta_instancia_required('scripts')
def onu_pk_pendentes(request, acesso_id):
    """Leitura pura: ONUs sem cadastro na OLT, com a sugestão do backup."""
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    try:
        pendentes, saida = pk.ler_pendentes_acesso(acesso)
    except Exception as e:
        logger.warning(f'pendentes Parks em {acesso}: {e}')
        return JsonResponse({'error': f'Falha ao consultar a OLT: {e}'}, status=502)
    onus = []
    for o in pendentes:
        if o['pon'] not in backup['pons']:
            o['erro'] = f'a PON {o["pon"]} não aparece no backup'
        o['sugestao'] = pk.sugerir(backup, o['pon'], o['sn'])
        o['no_backup'] = backup['sns'].get(o['sn'], '')
        o['onus_na_pon'] = len(backup['pons'].get(o['pon'], {}).get('onus', {}))
        onus.append(o)
    return JsonResponse({'onus': onus, 'saida': saida, 'data_backup': _data(log)})


def _validar_lote(body, backup):
    itens = body.get('itens')
    if not isinstance(itens, list) or not itens:
        raise pk.ProvisionamentoInvalido('Selecione pelo menos uma ONU.')
    if len(itens) > pk.MAX_ONUS_LOTE:
        raise pk.ProvisionamentoInvalido(
            f'{len(itens)} ONUs num lote só — o máximo é {pk.MAX_ONUS_LOTE}. Divida em partes.')
    validos, avisos, vistos, aliases = [], [], set(), set()
    for item in itens:
        if not isinstance(item, dict):
            raise pk.ProvisionamentoInvalido('Item inválido no lote.')
        it, av = pk.validar_item(item, backup)
        if it['sn'] in vistos:
            raise pk.ProvisionamentoInvalido(f'{it["sn"]} aparece duas vezes no lote.')
        if it['alias'] and it['alias'].lower() in aliases:
            raise pk.ProvisionamentoInvalido(f'O alias {it["alias"]} aparece duas vezes no lote.')
        vistos.add(it['sn'])
        if it['alias']:
            aliases.add(it['alias'].lower())
        validos.append(it)
        avisos.extend(av)
    return validos, avisos


@login_required(login_url='login')
@require_http_methods(['POST'])
@ferramenta_instancia_required('scripts')
def onu_pk_executar(request, acesso_id):
    """body: {"itens": [{sn, pon, flow, vt, vt_alvo, eth_perfil, eth_portas, fec_off,
                         alias, pppoe, pppoe_user, pppoe_senha, reset}],
              "preview": bool}

    `preview=true` devolve os comandos; `preview=false` provisiona em SSE,
    uma ONU por evento, cada uma auditada em `AcaoOltPon` (senha PPPoE
    mascarada)."""
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    body = _json(request)
    if body is None:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    try:
        itens, avisos = _validar_lote(body, backup)
    except pk.ProvisionamentoInvalido as e:
        return JsonResponse({'error': str(e)}, status=422)

    if bool(body.get('preview', True)):
        return JsonResponse({
            'avisos': avisos,
            'salvar': pk.SALVAR,
            'onus': [{'sn': it['sn'], 'pon': it['pon'], 'comandos': pk.roteiro_onu(it)} for it in itens],
        })

    lock = f'onupk:lock:{acesso.id}'
    if not cache.add(lock, request.user.username, _LOCK_TTL):
        return JsonResponse({'error': f'{cache.get(lock) or "Outro usuário"} já está provisionando '
                                      'nesta OLT — aguarde terminar.'}, status=409)
    usuario = request.user
    por_sn = {it['sn']: it for it in itens}

    def _stream():
        def sse(tipo, payload):
            return f'data: {json.dumps({"tipo": tipo, **payload})}\n\n'

        contagem = {'sucesso': 0, 'erro': 0, 'ignorada': 0}
        try:
            yield sse('info', {'msg': f'{len(itens)} ONU(s) para provisionar em {acesso.tipo} ({acesso.host}).'})
            for tipo, payload in pk.provisionar(acesso, itens, backup):
                if tipo == 'onu':
                    contagem[payload['status']] = contagem.get(payload['status'], 0) + 1
                    it = por_sn[payload['sn']]
                    if payload['status'] != 'ignorada':
                        AcaoOltPon.objects.create(
                            acesso=acesso, usuario=usuario, acao='provisionar',
                            slot=it['pon'], portas=it['sn'],
                            onts_afetadas=len(backup['pons'].get(it['pon'], {}).get('onus', {})),
                            escrita=True, comandos='\n'.join(pk.roteiro_onu(it)),
                            output=payload.get('comandos', '')[:200_000], status=payload['status'])
                        logger.warning(f'ONU Parks {it["sn"]} em {acesso} {it["pon"]} por {usuario} — '
                                       f'{payload["status"]}: {payload["msg"]}')
                elif tipo == 'salvar':
                    logger.warning(f'Parks {acesso}: salvar após provisionar — {payload["msg"]}')
                yield sse(tipo, payload)
            yield sse('fim', contagem)
        finally:
            cache.delete(lock)

    response = StreamingHttpResponse(_stream(), content_type='text/event-stream')
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response


@login_required(login_url='login')
@require_http_methods(['POST'])
@ferramenta_instancia_required('scripts')
def onu_pk_perfis(request, acesso_id):
    """Cria bandwidth (opcional), flow-profile, vlan-translation (opcional) e
    a VLAN (vlan database + uplinks + PONs). body: {acao, spec}."""
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    body = _json(request)
    if body is None:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    try:
        norm = pk.validar_perfis(body.get('spec') or {}, backup)
    except pk.ProvisionamentoInvalido as e:
        return JsonResponse({'error': str(e)}, status=422)
    comandos = pk.comandos_perfis(norm)
    if body.get('acao') != 'executar':
        return JsonResponse({'avisos': norm['avisos'], 'comandos': comandos})
    lock = f'onupk:lock:{acesso.id}'
    if not cache.add(lock, request.user.username, _LOCK_TTL):
        return JsonResponse({'error': f'{cache.get(lock) or "Outro usuário"} já está mexendo nesta OLT.'},
                            status=409)
    try:
        status, saida, msg = pk.criar_perfis(acesso, norm)
    except Exception as e:
        status, saida, msg = 'erro', '', f'Falha ao conectar: {e}'
    finally:
        cache.delete(lock)
    AcaoOltPon.objects.create(
        acesso=acesso, usuario=request.user, acao='perfil', slot='-', portas='',
        escrita=True, comandos='\n'.join(comandos), output=saida[:200_000], status=status)
    logger.warning(f'Perfis Parks em {acesso} por {request.user} — {status}: {msg}')
    backup_agendado = False
    if status == 'sucesso':
        from .onu_prov_views import _agendar_backup
        backup_agendado = _agendar_backup(acesso, request.user)
    return JsonResponse({'status': status, 'saida': saida, 'msg': msg, 'comandos': comandos,
                         'backup': 'agendado' if backup_agendado else ''})


@login_required(login_url='login')
@require_http_methods(['POST'])
@ferramenta_instancia_required('scripts')
def onu_pk_remover(request, acesso_id):
    """Desfaz a ONU recém-provisionada. body: {acao, sn, pon}."""
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    body = _json(request)
    if body is None:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    sn = str(body.get('sn') or '').strip().lower()
    pon = str(body.get('pon') or '').strip()
    if not pk._SN_RE.match(sn) or pon not in backup['pons']:
        return JsonResponse({'error': 'SN ou PON inválidos.'}, status=422)
    comandos = pk.comandos_remover(pon, sn)
    if body.get('acao') != 'executar':
        return JsonResponse({'comandos': comandos})
    try:
        status, saida, msg = pk.remover_onu(acesso, sn, pon)
    except Exception as e:
        status, saida, msg = 'erro', '', f'Falha ao conectar: {e}'
    AcaoOltPon.objects.create(
        acesso=acesso, usuario=request.user, acao='remover', slot=pon, portas=sn,
        escrita=True, comandos='\n'.join(comandos), output=saida[:200_000], status=status)
    logger.warning(f'Remover ONU Parks {sn} em {acesso} {pon} por {request.user} — {status}: {msg}')
    return JsonResponse({'status': status, 'saida': saida, 'msg': msg})


def _pons_pedidas(body, backup):
    pons = body.get('pons')
    if not pons:
        return sorted(backup['pons'], key=pk._chave_pon)
    if not isinstance(pons, list):
        raise pk.ProvisionamentoInvalido('Lista de PONs inválida.')
    pons = [str(p).strip() for p in pons]
    fora = [p for p in pons if p not in backup['pons']]
    if fora:
        raise pk.ProvisionamentoInvalido(f'PON fora do backup: {", ".join(fora[:5])}.')
    if len(set(pons)) != len(pons):
        raise pk.ProvisionamentoInvalido('PON repetida na lista.')
    return sorted(pons, key=pk._chave_pon)


@login_required(login_url='login')
@require_http_methods(['POST'])
@ferramenta_instancia_required('scripts')
def onu_pk_sfp(request, acesso_id):
    """Leitura pura: `show interface gponX/Y` + `... sfp` de cada PON e a
    lista de calibrações da OLT (`sfp type ?`), com a recomendação do
    tutorial da Parks para cada porta."""
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    body = _json(request)
    if body is None:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    try:
        pons = _pons_pedidas(body, backup)
    except pk.ProvisionamentoInvalido as e:
        return JsonResponse({'error': str(e)}, status=422)
    modelo = str(acesso.modelo or '')
    familia = pk.familia_parks(modelo) or pk.familia_parks(acesso.tipo)
    try:
        portas, tipos, saida = pk.ler_calibracoes_acesso(acesso, pons)
    except Exception as e:
        logger.warning(f'calibração SFP Parks em {acesso}: {e}')
        return JsonResponse({'error': f'Falha ao consultar a OLT: {e}'}, status=502)
    for p in portas:
        p['recomendado'], p['motivo'] = pk.recomendar_calibracao(familia, p['sfp'], tipos)
        p['onus'] = len(backup['pons'].get(p['pon'], {}).get('onus', {}))
    return JsonResponse({'familia': familia, 'modelo': modelo, 'portas': portas, 'tipos': tipos,
                         'saida': saida, 'calibracao_any': pk.CALIBRACAO_ANY})


@login_required(login_url='login')
@require_http_methods(['POST'])
@ferramenta_instancia_required('scripts')
def onu_pk_sfp_aplicar(request, acesso_id):
    """body: {"pons": [...], "tipo": "any-reset-preamble", "acao": "preview"|"executar"}.
    Derruba o link de todas as ONUs das PONs até reativarem."""
    acesso, backup, log, erro = _carregar(request, acesso_id)
    if erro:
        return erro
    body = _json(request)
    if body is None:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    tipo = str(body.get('tipo') or '').strip()
    if not pk._TIPO_SFP_RE.match(tipo):
        return JsonResponse({'error': 'Escolha a calibração (sfp type).'}, status=422)
    if not body.get('pons'):
        return JsonResponse({'error': 'Selecione pelo menos uma PON.'}, status=422)
    try:
        pons = _pons_pedidas(body, backup)
    except pk.ProvisionamentoInvalido as e:
        return JsonResponse({'error': str(e)}, status=422)
    if len(pons) > pk.MAX_PONS_CALIBRACAO:
        return JsonResponse({'error': f'No máximo {pk.MAX_PONS_CALIBRACAO} PONs por vez.'}, status=422)
    onus = sum(len(backup['pons'][p]['onus']) for p in pons)
    comandos = pk.comandos_calibracao(pons, tipo)
    if body.get('acao') != 'executar':
        return JsonResponse({'comandos': comandos, 'onus': onus})
    lock = f'onupk:lock:{acesso.id}'
    if not cache.add(lock, request.user.username, _LOCK_TTL):
        return JsonResponse({'error': f'{cache.get(lock) or "Outro usuário"} já está mexendo nesta OLT.'},
                            status=409)
    try:
        status, saida, msg, portas = pk.calibrar(acesso, pons, tipo)
    except Exception as e:
        status, saida, msg, portas = 'erro', '', f'Falha ao conectar: {e}', []
    finally:
        cache.delete(lock)
    AcaoOltPon.objects.create(
        acesso=acesso, usuario=request.user, acao='calibrar_sfp', slot=pons[0] if len(pons) == 1 else f'{len(pons)} PONs',
        portas=','.join(pons)[:64], onts_afetadas=onus, escrita=True,
        comandos='\n'.join(comandos), output=saida[:200_000], status=status)
    logger.warning(f'Calibração SFP Parks {tipo} em {acesso} {pons} por {request.user} — {status}: {msg}')
    backup_agendado = False
    if status != 'erro':
        from .onu_prov_views import _agendar_backup
        backup_agendado = _agendar_backup(acesso, request.user)
    return JsonResponse({'status': status, 'saida': saida, 'msg': msg, 'portas': portas,
                         'backup': 'agendado' if backup_agendado else ''})
