"""Geofeed → IP2Location: envio por e-mail e conferência do recebimento.

A IP2Location não tem formulário de correção nem API: o canal é o e-mail
support@ip2location.com, e ela só aceita geofeed **hospedado** (o link do
arquivo, nunca o CSV anexado). Ela também pode achar o geofeed sozinha pelo
atributo `geofeed:` do WHOIS, mas não há garantia de que leia o do Registro.br
— por isso o envio direto.

Cada envio vira um `CorrecaoGeoIP` com um destino `IP2Location` no
`destinos_email`, guardando o Message-ID do e-mail. A conferência procura na
caixa IMAP (a mesma conta do SMTP) uma resposta que cite esse Message-ID
(In-Reply-To/References) ou que venha de ip2location.com — o auto-reply do
helpdesk ou a resposta de um analista contam como "recebido".

O JSON de `destinos_email` vai só em ASCII (crm_db é SQL_ASCII).
"""
import ipaddress
import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

IP2LOCATION_EMAIL = 'support@ip2location.com'
IP2LOCATION_LABEL = 'IP2Location'
# remetentes aceitos como resposta mesmo sem In-Reply-To (helpdesk muda o domínio)
IP2LOCATION_DOMINIOS = ('ip2location.com', 'ip2location.io')
# depois disso a conferência automática desiste (o envio continua no histórico)
DIAS_CONFERENCIA = 30


def _ascii(texto, limite=300):
    texto = unicodedata.normalize('NFKD', str(texto or ''))
    return texto.encode('ascii', 'ignore').decode('ascii')[:limite]


def bloco_alocado_de(prefixo):
    """Bloco alocado no RIR (GeofeedBloco.bloco_rir) que contém `prefixo`.

    O geofeed por bloco (/geofeed/bloco/<slug>.csv) é a URL cadastrada no
    Registro.br — é ela que vai para a IP2Location, não um arquivo de 1 linha.
    """
    from clientes.models import GeofeedBloco
    try:
        rede = ipaddress.ip_network(prefixo.strip(), strict=False)
    except ValueError:
        return prefixo.strip()
    candidatos = []
    for b in GeofeedBloco.objects.exclude(bloco_rir=''):
        try:
            rir = ipaddress.ip_network(b.bloco_rir.strip(), strict=False)
        except ValueError:
            continue
        if rir.version == rede.version and rede.subnet_of(rir):
            candidatos.append(rir)
    if candidatos:
        # o mais específico, caso haja blocos aninhados
        return str(max(candidatos, key=lambda r: r.prefixlen))
    return str(rede)


def linhas_do_bloco(bloco_rir):
    """GeofeedBloco ativos contidos no bloco alocado, como linhas do CSV publicado."""
    from clientes.models import GeofeedBloco
    from home.views import _geo_regiao_iso, _sem_acentos
    rede = ipaddress.ip_network(bloco_rir, strict=False)
    linhas, empresa = [], ''
    for b in GeofeedBloco.objects.filter(ativo=True).order_by('prefixo'):
        try:
            atual = ipaddress.ip_network(b.prefixo.strip(), strict=False)
        except ValueError:
            continue
        if atual.version != rede.version or not atual.subnet_of(rede):
            continue
        cidade = _sem_acentos(b.cidade or '').replace(',', ' ').strip()
        linhas.append(f'{b.prefixo},{b.pais},{_geo_regiao_iso(b.pais, b.regiao)},{cidade},{b.postal_code}')
        empresa = empresa or b.empresa
    return linhas, empresa


def montar_email(bloco_rir, url, linhas, org='', asn='', contato='', nome='', observacao=''):
    assunto = f'Geofeed / geolocation correction request: {bloco_rir}'
    corpo = [
        'Hello IP2Location team,',
        '',
        'We are the network operator of the IP block below and would like to ask you',
        'to update its geolocation data using our self-published geofeed (RFC 8805).',
        '',
        f'  IP block:        {bloco_rir}',
    ]
    if asn:
        corpo.append(f'  Origin ASN:      AS{str(asn).upper().removeprefix("AS")}')
    if org:
        corpo.append(f'  Organization:    {org}')
    corpo += [
        f'  Geofeed URL:     {url}',
        '  Usage type:      ISP (Fixed Line ISP) - residential/business broadband,',
        '                   not a data center / hosting (DCH) network.',
        '',
        'The geofeed is hosted on our own domain and is also referenced in the',
        'WHOIS of the block (geofeed: attribute at Registro.br / LACNIC).',
    ]
    if linhas:
        corpo += ['', 'Please update EACH prefix below to the location listed:', '']
        for l in linhas:
            pref, pais, reg, cid = (l.split(',') + ['', '', '', ''])[:4]
            local = ', '.join(x for x in (cid, reg, pais) if x)
            corpo.append(f'  {pref:<20} -> {local}')
        corpo += ['', 'Geofeed content (RFC 8805):', '']
        corpo += [f'  {l}' for l in linhas]
    if observacao:
        corpo += ['', observacao]
    corpo += [
        '',
        'Please confirm the receipt of this request.',
        '',
        'Thank you,',
        nome,
    ]
    if contato:
        corpo.append(f'Contact: {contato}')
    return assunto, '\n'.join(corpo)


def enviar_email(cfg, assunto, corpo, reply_to=''):
    """Envia para support@ip2location.com; devolve o Message-ID gerado."""
    import smtplib
    from email.mime.text import MIMEText
    from email.utils import formatdate, make_msgid

    if not cfg.smtp_host or not cfg.smtp_user:
        raise RuntimeError('SMTP nao configurado')
    remetente = cfg.smtp_from or cfg.smtp_user
    dominio = (cfg.smtp_user.split('@')[-1] if '@' in cfg.smtp_user else None)
    msg = MIMEText(corpo, 'plain', 'utf-8')
    msg['Subject'] = assunto
    msg['From'] = remetente
    msg['To'] = IP2LOCATION_EMAIL
    msg['Date'] = formatdate(localtime=True)
    msg['Message-ID'] = make_msgid(domain=dominio)
    if reply_to:
        msg['Reply-To'] = reply_to
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=30) as server:
        server.ehlo()
        if cfg.smtp_use_tls:
            server.starttls()
        server.login(cfg.smtp_user, cfg.smtp_pass)
        server.sendmail(cfg.smtp_user, [IP2LOCATION_EMAIL], msg.as_string())
    return msg['Message-ID']


def destino_log(url, message_id, reply_to):
    """Entrada do destinos_email (ASCII) de um envio à IP2Location."""
    return {
        'tipo': 'email', 'label': IP2LOCATION_LABEL, 'email': IP2LOCATION_EMAIL,
        'info': 'Aguardando confirmacao de recebimento',
        'geofeed_url': _ascii(url, 500), 'message_id': _ascii(message_id, 300),
        'reply_to': _ascii(reply_to, 200),
        'recebido': False,
    }


def enviar_bloco(cfg, bloco_rir, url, user, email_contato, org='', asn='', observacao=''):
    """Envia o geofeed do bloco alocado e grava o CorrecaoGeoIP do histórico."""
    from clientes.models import CorrecaoGeoIP, GeofeedBloco
    linhas, empresa = linhas_do_bloco(bloco_rir)
    if not linhas:
        raise ValueError(f'Nenhum bloco ativo do Geofeed dentro de {bloco_rir}')
    nome = (user.get_full_name() or user.username) if user else ''
    assunto, corpo = montar_email(bloco_rir, url, linhas, org=org or empresa, asn=asn,
                                  contato=email_contato, nome=nome, observacao=observacao)
    message_id = enviar_email(cfg, assunto, corpo, reply_to=email_contato)
    primeiro = GeofeedBloco.objects.filter(ativo=True, prefixo=linhas[0].split(',')[0]).first()
    correcao = CorrecaoGeoIP.objects.create(
        prefixo=bloco_rir,
        pais=primeiro.pais if primeiro else '',
        regiao=primeiro.regiao if primeiro else '',
        cidade=primeiro.cidade if primeiro else '',
        org=org or empresa,
        destinos_email=[
            {'tipo': 'geofeed', 'label': 'RFC 8805 Geofeed'},
            destino_log(url, message_id, email_contato),
        ],
        solicitante=user,
    )
    return correcao, message_id


# ── Conferência do recebimento ───────────────────────────────────────────────

def _decode(raw):
    from email.header import decode_header
    if not raw:
        return ''
    out = ''
    for parte, enc in decode_header(raw):
        out += parte.decode(enc or 'utf-8', errors='replace') if isinstance(parte, bytes) else str(parte)
    return out


def _corpo(msg):
    partes = []
    for part in (msg.walk() if msg.is_multipart() else [msg]):
        if part.get_content_type() in ('text/plain', 'text/html'):
            payload = part.get_payload(decode=True)
            if payload:
                partes.append(payload.decode(part.get_content_charset() or 'utf-8', errors='replace'))
    texto = '\n'.join(partes)
    return re.sub(r'<[^>]+>', ' ', texto)


def _abrir_imap(cfg):
    import imaplib
    if not cfg.imap_host or not cfg.smtp_user:
        raise RuntimeError('IMAP nao configurado. Acesse Configuracoes -> IMAP.')
    mail = (imaplib.IMAP4_SSL if cfg.imap_use_ssl else imaplib.IMAP4)(cfg.imap_host, cfg.imap_port)
    mail.login(cfg.smtp_user, cfg.smtp_pass)
    mail.select('INBOX', readonly=True)
    return mail


def conferir_recebimento(correcao, cfg, mail=None):
    """Procura a resposta da IP2Location e marca o destino como recebido.

    Devolve dict {'pendente': bool, 'recebido': bool, 'assunto', 'remetente', 'data'}.
    `pendente` False = não há destino IP2Location aguardando nessa correção.
    """
    import email as email_lib
    from email.utils import parsedate_to_datetime
    from django.utils import timezone

    dests = correcao.destinos_email or []
    alvos = [d for d in dests if d.get('label') == IP2LOCATION_LABEL and not d.get('recebido')]
    if not alvos:
        return {'pendente': False, 'recebido': any(d.get('recebido') for d in dests
                                                   if d.get('label') == IP2LOCATION_LABEL)}

    fechar = mail is None
    mail = mail or _abrir_imap(cfg)
    try:
        desde = correcao.data_envio.strftime('%d-%b-%Y')
        ids = []
        for d in alvos:
            mid = (d.get('message_id') or '').strip()
            if mid:
                for cab in ('In-Reply-To', 'References'):
                    _, r = mail.search(None, f'(SINCE {desde} HEADER {cab} "{mid}")')
                    ids += (r[0].split() if r and r[0] else [])
        for dom in IP2LOCATION_DOMINIOS:
            _, r = mail.search(None, f'(SINCE {desde} FROM "{dom}")')
            ids += (r[0].split() if r and r[0] else [])

        vistos, achado = set(), None
        # o prefixo corrigido e o bloco alocado do link (o assunto do e-mail cita o bloco)
        chaves = {correcao.prefixo.lower(), correcao.prefixo.lower().split('/')[0]}
        for d in alvos:
            m = re.search(r'/bloco/([^/]+)\.csv', d.get('geofeed_url') or '')
            if m:
                chaves.add(m.group(1).replace('_', '/').lower())
        mids = {(d.get('message_id') or '').strip() for d in alvos} - {''}
        for uid in ids:  # mais antigo primeiro: o 1º retorno é a confirmação de recebimento
            if uid in vistos:
                continue
            vistos.add(uid)
            _, data = mail.fetch(uid, '(BODY.PEEK[])')
            if not data or not isinstance(data[0], tuple):
                continue
            msg = email_lib.message_from_bytes(data[0][1])
            refs = f"{msg.get('In-Reply-To', '')} {msg.get('References', '')}"
            assunto = _decode(msg.get('Subject', ''))
            if any(m in refs for m in mids):
                achado = msg
                break
            texto = f'{assunto}\n{_corpo(msg)}'.lower()
            if any(k in texto for k in chaves):
                achado = msg
                break
        if not achado:
            return {'pendente': True, 'recebido': False}

        try:
            data_msg = parsedate_to_datetime(achado.get('Date', ''))
            if timezone.is_naive(data_msg):
                data_msg = timezone.make_aware(data_msg)
        except Exception:
            data_msg = timezone.now()
        remetente = _decode(achado.get('From', ''))
        assunto = _decode(achado.get('Subject', ''))
        for d in alvos:
            d['recebido'] = True
            d['recebido_em'] = timezone.localtime(data_msg).strftime('%d/%m/%Y %H:%M')
            d['recebido_assunto'] = _ascii(assunto, 200)
            d['recebido_de'] = _ascii(remetente, 200)
            d['info'] = 'Recebimento confirmado'
        correcao.destinos_email = dests
        campos = ['destinos_email']
        if not correcao.resposta_recebida:
            correcao.resposta_recebida = True
            correcao.resposta_remetente = remetente[:200]
            correcao.resposta_assunto = assunto[:300]
            correcao.resposta_texto = _corpo(achado)[:4000]
            correcao.data_resposta = data_msg
            campos += ['resposta_recebida', 'resposta_remetente', 'resposta_assunto',
                       'resposta_texto', 'data_resposta']
        correcao.save(update_fields=campos)
        return {'pendente': True, 'recebido': True, 'assunto': assunto, 'remetente': remetente,
                'data': timezone.localtime(data_msg).strftime('%d/%m/%Y %H:%M')}
    finally:
        if fechar:
            try:
                mail.logout()
            except Exception:
                pass


def correcoes_aguardando():
    """CorrecaoGeoIP recentes com envio à IP2Location ainda sem confirmação."""
    from datetime import timedelta
    from django.utils import timezone
    from clientes.models import CorrecaoGeoIP
    limite = timezone.now() - timedelta(days=DIAS_CONFERENCIA)
    out = []
    for c in CorrecaoGeoIP.objects.filter(data_envio__gte=limite).order_by('data_envio'):
        if any(d.get('label') == IP2LOCATION_LABEL and not d.get('recebido')
               for d in (c.destinos_email or [])):
            out.append(c)
    return out
