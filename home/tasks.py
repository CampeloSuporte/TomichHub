from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


@shared_task
def geo_conferir_ip2location():
    """Confere na caixa IMAP se a IP2Location acusou o recebimento dos geofeeds enviados.

    Uma conexão IMAP para todas as correções pendentes dos últimos 30 dias.
    """
    from clientes.models import ConfiguracaoSistema
    from home import geo_ip2location as g

    pendentes = g.correcoes_aguardando()
    if not pendentes:
        return 'nada pendente'
    cfg = ConfiguracaoSistema.get()
    try:
        mail = g._abrir_imap(cfg)
    except Exception as e:
        logger.warning('geo_conferir_ip2location: IMAP indisponivel: %s', e)
        return f'IMAP: {e}'
    confirmados = 0
    try:
        for c in pendentes:
            try:
                if g.conferir_recebimento(c, cfg, mail=mail).get('recebido'):
                    confirmados += 1
            except Exception as e:
                logger.warning('geo_conferir_ip2location: correcao %s: %s', c.id, e)
    finally:
        try:
            mail.logout()
        except Exception:
            pass
    return f'{confirmados}/{len(pendentes)} confirmados'
