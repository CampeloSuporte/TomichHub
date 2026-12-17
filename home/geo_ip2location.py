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


def verificar_publicacao(bloco_rir, url_esperada='', comparar=True):
    """Confere, ao vivo, se a IP2Location consegue descobrir e aceitar o geofeed do bloco.

    Devolve {'pronto': bool, 'url': <URL publicada>, 'itens': [...], 'comparacao': [...]}.
    `pronto` só é True se nenhum item for False (avisos não bloqueiam). `comparacao` traz, por
    prefixo do arquivo, o que a IP2Location mostra hoje × o geofeed.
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
        return {'pronto': False, 'url': '', 'itens': itens, 'comparacao': []}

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
    linhas = []
    try:
        r = requests.get(url, timeout=20, headers={'User-Agent': 'geofeed-check'})
        if r.status_code != 200:
            itens.append(_item('Arquivo abre de fora', False, f'HTTP {r.status_code}'))
        else:
            itens.append(_item('Arquivo abre de fora', True,
                               f"HTTP 200, certificado válido, {r.headers.get('Content-Type', '?')}"))
            novos, linhas = _validar_conteudo(r.text, rede)
            itens += novos
    except requests.exceptions.SSLError as e:
        itens.append(_item('Arquivo abre de fora', False, f'Certificado TLS inválido: {e}'))
    except Exception as e:
        itens.append(_item('Arquivo abre de fora', False, str(e)))

    pronto = not any(i['ok'] is False for i in itens)
    # 5) O que a IP2Location mostra hoje (não bloqueia: a base dela é mensal)
    comparacao = comparar_com_geofeed(linhas) if (comparar and linhas) else []
    if comparacao:
        itens.append(resumo_comparacao(comparacao))
    return {'pronto': pronto, 'url': url, 'itens': itens, 'comparacao': comparacao}


def _validar_conteudo(texto, rede):
    """Linhas RFC 8805: prefixo dentro do bloco, país ISO-2, região ISO 3166-2, cidade.

    Devolve (itens, [(prefixo, pais, regiao, cidade), ...]) — as linhas válidas do bloco.
    """
    linhas, fora, regiao_ruim, sem_cidade, validas = 0, [], [], [], []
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
            else:
                validas.append((pref, pais, reg, cid))
        except ValueError:
            fora.append(pref or '(vazio)')
        if not re.fullmatch(r'[A-Z]{2}', pais) or (reg and not _RE_REGIAO.match(reg)):
            regiao_ruim.append(pref)
        if not cid:
            sem_cidade.append(pref)
    if not linhas:
        return [_item('Conteúdo', False, 'O arquivo não tem nenhuma linha de prefixo.')], []
    itens = [
        _item('Prefixos dentro do bloco', not fora,
              f'{linhas} linha(s), todas dentro de {rede}' if not fora
              else 'Fora do bloco: ' + ', '.join(fora[:5])),
        _item('País e região (ISO 3166)', not regiao_ruim,
              'OK' if not regiao_ruim else 'Formato inválido em: ' + ', '.join(regiao_ruim[:5])),
    ]
    if sem_cidade:
        itens.append(_item('Cidade', None, 'Sem cidade em: ' + ', '.join(sem_cidade[:5])))
    return itens, validas


# ── O que a IP2Location mostra hoje × o geofeed ─────────────────────────────

IP2LOCATION_API = 'https://api.ip2location.io/'
# sem chave a API pública aceita 1.000 consultas/dia por IP de origem
CACHE_SEGUNDOS = 30 * 60


def consultar_ip2location(ip, timeout=10):
    """Localização que a IP2Location devolve hoje para `ip` (API pública, cache 30 min)."""
    import requests
    from django.core.cache import cache
    chave = f'geo_ip2l:{ip}'
    em_cache = cache.get(chave)
    if em_cache is not None:
        return em_cache
    r = requests.get(IP2LOCATION_API, params={'ip': ip, 'format': 'json'}, timeout=timeout,
                     headers={'User-Agent': 'CRM-GEO/1.0'})
    d = r.json()
    if 'error' in d:
        erro = d['error']
        raise RuntimeError(erro.get('error_message') if isinstance(erro, dict) else str(erro))
    res = {
        'pais': d.get('country_code') or '', 'regiao': d.get('region_name') or '',
        'cidade': d.get('city_name') or '', 'asn': str(d.get('asn') or ''), 'as': d.get('as') or '',
        'lat': d.get('latitude'), 'lon': d.get('longitude'),
    }
    cache.set(chave, res, CACHE_SEGUNDOS)
    return res


def _chave_texto(texto):
    t = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', t).strip()


def _uf_de(pais, regiao):
    """'BR-BA' ou 'Bahia' -> 'BA' (só Brasil); outros países: texto normalizado."""
    from home.views import _BR_UF_POR_NOME
    r = (regiao or '').strip()
    if re.fullmatch(r'[A-Z]{2}-[A-Z0-9]{1,3}', r):
        return r.split('-', 1)[1]
    if (pais or '').upper() == 'BR':
        if re.fullmatch(r'[A-Za-z]{2}', r):
            return r.upper()
        return _BR_UF_POR_NOME.get(_chave_texto(r), _chave_texto(r))
    return _chave_texto(r)


def comparar_com_geofeed(linhas):
    """Para cada linha do geofeed, consulta a IP2Location num IP do prefixo e compara.

    `linhas`: [(prefixo, pais, regiao, cidade), ...]. Devolve lista de dicts por prefixo com
    esperado, atual, bate_pais/bate_regiao/bate_cidade e bate (os três).
    """
    from concurrent.futures import ThreadPoolExecutor

    def um(linha):
        pref, pais, reg, cid = linha
        rede = ipaddress.ip_network(pref, strict=False)
        ip = str(rede.network_address + 1) if rede.num_addresses > 2 else str(rede.network_address)
        item = {'prefixo': pref, 'ip': ip,
                'esperado': {'pais': pais, 'regiao': reg, 'cidade': cid}}
        try:
            atual = consultar_ip2location(ip)
        except Exception as e:
            item.update({'erro': str(e), 'bate': None})
            return item
        bp = atual['pais'].upper() == pais.upper()
        br = (not reg) or _uf_de(pais, reg) == _uf_de(atual['pais'], atual['regiao'])
        bc = (not cid) or _chave_texto(cid) == _chave_texto(atual['cidade'])
        item.update({'atual': atual, 'bate_pais': bp, 'bate_regiao': br, 'bate_cidade': bc,
                     'bate': bp and br and bc})
        return item

    with ThreadPoolExecutor(max_workers=4) as ex:
        return list(ex.map(um, linhas[:64]))


def resumo_comparacao(comparacao):
    """Item do checklist: a IP2Location já mostra o local do geofeed?"""
    validos = [c for c in comparacao if c.get('bate') is not None]
    if not validos:
        return _item('IP2Location já usa o geofeed', None,
                     'Não consegui consultar a IP2Location agora.')
    batem = sum(1 for c in validos if c['bate'])
    if batem == len(validos):
        return _item('IP2Location já usa o geofeed', True,
                     f'Os {batem} prefixo(s) já aparecem no local do geofeed.')
    exemplo = next(c for c in validos if not c['bate'])['atual']
    onde = ', '.join(x for x in (exemplo['cidade'], exemplo['regiao'], exemplo['pais']) if x)
    return _item('IP2Location já usa o geofeed', None,
                 f'{batem} de {len(validos)} prefixo(s) batem; os outros ainda aparecem em {onde}. '
                 'A base dela é atualizada uma vez por mês.')


def montar_email_status(bloco_rir, url, itens, comparacao, asn='', org='', nome=''):
    """Rascunho (inglês) de resposta ao ticket da IP2Location: requisitos cumpridos + o que
    a base mostra hoje × o geofeed, pedindo confirmação de que o feed foi descoberto.

    Não é enviado pelo CRM — a IP2Location pediu para não tratar correção por e-mail.
    """
    req = {i['item']: i for i in itens}
    whois = req.get('WHOIS LACNIC (RFC 9632)', {})
    rdap = req.get('RDAP (RFC 9877)', {})
    corpo = [
        'Hello IP2Location team,',
        '',
        f'Following your reply about our geofeed for {bloco_rir}'
        + (f' (AS{asn})' if asn else '') + (f', {org}' if org else '') + ':',
        'we are not asking for a manual inclusion. Both steps you described are in place:',
        '',
        '  Step 1 - RFC 8805: the geofeed lists every prefix of the block with country,',
        '           ISO 3166-2 region and city.',
        '  Step 2 - Registry: the file is hosted on our own domain (HTTPS) and published',
        f"           in the registry - WHOIS (RFC 9632): {'yes' if whois.get('ok') else 'NO'};"
        f" RDAP (RFC 9877, rel=geofeed): {'yes' if rdap.get('ok') else 'NO'}.",
        f'           Registry URL: {url}',
        '',
        'However, your database still returns a different location for these prefixes:',
        '',
        f"  {'Prefix':<18} {'Geofeed':<36} IP2Location today",
    ]
    for c in comparacao:
        esp = ', '.join(x for x in (c['esperado']['cidade'], c['esperado']['regiao'], c['esperado']['pais']) if x)
        if c.get('atual'):
            a = c['atual']
            hoje = ', '.join(x for x in (a['cidade'], a['regiao'], a['pais']) if x)
            hoje += '  (OK)' if c.get('bate') else ''
        else:
            hoje = '(lookup failed)'
        corpo.append(f"  {c['prefixo']:<18} {esp:<36} {hoje}")
    corpo += [
        '',
        'Could you please confirm that your automated processing has discovered and',
        'validated this geofeed, and in which monthly release the update is expected?',
        'This network is a fixed-line ISP serving end users (not a data center).',
        '',
        'Thank you,',
        nome,
    ]
    assunto = f'Re: Geofeed / geolocation correction request: {bloco_rir}'
    return assunto, '\n'.join(corpo)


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
