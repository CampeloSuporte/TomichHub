"""Geofeed → IP2Location: verificação da publicação no registro (RFC 9632 / RFC 9877).

A IP2Location **não aceita correção por e-mail** nem link de geofeed enviado a ela
(resposta do suporte em 16/12/2026). Ela só processa geofeed que o sistema dela
descobre sozinho no registro do bloco:

- RFC 9632: atributo `geofeed:` no objeto inetnum do WHOIS (LACNIC);
- RFC 9877: link `rel: geofeed`, `type: application/geofeed+csv` no RDAP;

com o arquivo hospedado no domínio do próprio operador (não GitHub, Google Docs,
pastebin...). Geofeed desatualizado ou com erro é descartado sem aviso.

Por isso o CRM não envia nada: `verificar_publicacao` confere, ao vivo, cada um
desses requisitos para um bloco alocado. A conferência de recebimento no fim do
arquivo ficou só para o envio antigo por e-mail que está no histórico
(CorrecaoGeoIP nº 20, respondido em 16/12/2026).

O JSON de `destinos_email` vai só em ASCII (crm_db é SQL_ASCII).
"""
import ipaddress
import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

IP2LOCATION_LABEL = 'IP2Location'
# remetentes aceitos como resposta mesmo sem In-Reply-To (helpdesk muda o domínio)
IP2LOCATION_DOMINIOS = ('ip2location.com', 'ip2location.io')


def _ascii(texto, limite=300):
    texto = unicodedata.normalize('NFKD', str(texto or ''))
    return texto.encode('ascii', 'ignore').decode('ascii')[:limite]


WHOIS_LACNIC = 'whois.lacnic.net'
RDAP_LACNIC = 'https://rdap.lacnic.net/rdap/ip/'
# hospedagem que a IP2Location recusa (o arquivo tem de estar no domínio do operador)
HOSPEDAGEM_RECUSADA = ('github.com', 'githubusercontent.com', 'docs.google.com', 'drive.google.com',
                       'pastebin.com', 'dropbox.com')
_RE_REGIAO = re.compile(r'^[A-Z]{2}-[A-Z0-9]{1,3}$')


def _whois(consulta, servidor=WHOIS_LACNIC, timeout=15):
    import socket
    with socket.create_connection((servidor, 43), timeout=timeout) as sock:
        sock.sendall(f'{consulta}\r\n'.encode())
        partes = []
        while True:
            dado = sock.recv(65536)
            if not dado:
                break
            partes.append(dado)
    return b''.join(partes).decode('utf-8', errors='replace')


def _item(nome, ok, detalhe):
    """ok: True = atende, False = impede a IP2Location de ler, None = só aviso."""
    return {'item': nome, 'ok': ok, 'detalhe': detalhe}


def verificar_publicacao(bloco_rir, url_esperada=''):
    """Confere, ao vivo, se a IP2Location consegue descobrir e aceitar o geofeed do bloco.

    Devolve {'pronto': bool, 'url': <URL publicada>, 'itens': [...]}. `pronto` só é True se
    nenhum item for False (avisos não bloqueiam).
    """
    import requests

    rede = ipaddress.ip_network(bloco_rir, strict=False)
    ip = str(rede.network_address)
    itens, urls = [], {}

    # 1) WHOIS (RFC 9632)
    try:
        texto = _whois(ip)
        inetnum = re.search(r'^inetnum:\s*(\S+)', texto, re.M | re.I)
        geofeed = re.search(r'^geofeed:\s*(\S+)', texto, re.M | re.I)
        if inetnum and inetnum.group(1) != str(rede):
            itens.append(_item('Bloco no WHOIS', None,
                               f'O inetnum que cobre {ip} é {inetnum.group(1)}, não {rede}.'))
        if geofeed:
            urls['whois'] = geofeed.group(1)
            itens.append(_item('WHOIS LACNIC (RFC 9632)', True, f'geofeed: {geofeed.group(1)}'))
        else:
            itens.append(_item('WHOIS LACNIC (RFC 9632)', False,
                               'Sem atributo geofeed: no inetnum. Cadastre a URL no Registro.br '
                               '(Numeração → bloco → Configurar Geofeed).'))
    except Exception as e:
        itens.append(_item('WHOIS LACNIC (RFC 9632)', None, f'Não consegui consultar: {e}'))

    # 2) RDAP (RFC 9877)
    try:
        r = requests.get(RDAP_LACNIC + ip, timeout=15, headers={'Accept': 'application/rdap+json'})
        r.raise_for_status()
        links = [l for l in r.json().get('links', []) if l.get('rel') == 'geofeed']
        if links:
            l = links[0]
            urls['rdap'] = l.get('href', '')
            tipo_ok = l.get('type') == 'application/geofeed+csv'
            itens.append(_item('RDAP (RFC 9877)', True if tipo_ok else None,
                               f"link rel=geofeed → {l.get('href')}"
                               + ('' if tipo_ok else
                                  f" (type {l.get('type')!r}, esperado application/geofeed+csv)")))
        else:
            itens.append(_item('RDAP (RFC 9877)', False, 'A resposta RDAP não tem link rel=geofeed.'))
    except Exception as e:
        itens.append(_item('RDAP (RFC 9877)', None, f'Não consegui consultar: {e}'))

    url = urls.get('whois') or urls.get('rdap') or ''
    if urls.get('whois') and urls.get('rdap') and urls['whois'] != urls['rdap']:
        itens.append(_item('Mesma URL no WHOIS e no RDAP', None,
                           f"WHOIS: {urls['whois']} · RDAP: {urls['rdap']}"))
    if url_esperada and url and url != url_esperada:
        itens.append(_item('URL do CRM', None,
                           f'O registro aponta para {url}; a URL do CRM para este bloco é {url_esperada}.'))

    if not url:
        itens.append(_item('Arquivo', False, 'Nenhuma URL de geofeed publicada no registro.'))
        return {'pronto': False, 'url': '', 'itens': itens}

    # 3) Hospedagem
    from urllib.parse import urlparse
    host = (urlparse(url).hostname or '').lower()
    if not url.lower().startswith('https://'):
        itens.append(_item('HTTPS', False, 'A URL do geofeed precisa ser https://.'))
    if any(host == h or host.endswith('.' + h) for h in HOSPEDAGEM_RECUSADA):
        itens.append(_item('Domínio próprio', False,
                           f'{host} é hospedagem de terceiros, que a IP2Location recusa.'))
    else:
        itens.append(_item('Domínio próprio', True, host))

    # 4) Arquivo
    try:
        r = requests.get(url, timeout=20, headers={'User-Agent': 'geofeed-check'})
        if r.status_code != 200:
            itens.append(_item('Arquivo abre de fora', False, f'HTTP {r.status_code}'))
        else:
            itens.append(_item('Arquivo abre de fora', True,
                               f"HTTP 200, certificado válido, {r.headers.get('Content-Type', '?')}"))
            itens += _validar_conteudo(r.text, rede)
    except requests.exceptions.SSLError as e:
        itens.append(_item('Arquivo abre de fora', False, f'Certificado TLS inválido: {e}'))
    except Exception as e:
        itens.append(_item('Arquivo abre de fora', False, str(e)))

    return {'pronto': not any(i['ok'] is False for i in itens), 'url': url, 'itens': itens}


def _validar_conteudo(texto, rede):
    """Linhas RFC 8805: prefixo dentro do bloco, país ISO-2, região ISO 3166-2, cidade."""
    linhas, fora, regiao_ruim, sem_cidade = 0, [], [], []
    for bruta in texto.splitlines():
        linha = bruta.strip()
        if not linha or linha.startswith('#'):
            continue
        linhas += 1
        pref, pais, reg, cid = (c.strip() for c in (linha.split(',') + ['', '', ''])[:4])
        try:
            p = ipaddress.ip_network(pref, strict=False)
            if p.version != rede.version or not p.subnet_of(rede):
                fora.append(pref)
        except ValueError:
            fora.append(pref or '(vazio)')
        if not re.fullmatch(r'[A-Z]{2}', pais) or (reg and not _RE_REGIAO.match(reg)):
            regiao_ruim.append(pref)
        if not cid:
            sem_cidade.append(pref)
    if not linhas:
        return [_item('Conteúdo', False, 'O arquivo não tem nenhuma linha de prefixo.')]
    itens = [
        _item('Prefixos dentro do bloco', not fora,
              f'{linhas} linha(s), todas dentro de {rede}' if not fora
              else 'Fora do bloco: ' + ', '.join(fora[:5])),
        _item('País e região (ISO 3166)', not regiao_ruim,
              'OK' if not regiao_ruim else 'Formato inválido em: ' + ', '.join(regiao_ruim[:5])),
    ]
    if sem_cidade:
        itens.append(_item('Cidade', None, 'Sem cidade em: ' + ', '.join(sem_cidade[:5])))
    return itens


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
