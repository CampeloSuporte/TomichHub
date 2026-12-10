"""PDF da análise de histórico BGP (aba Histórico / Vazamento do Looking Glass).

Recebe o dicionário de `lg_historico.analisar` e monta o relatório no formato do
relatório das quedas do AS262784: resumo, eventos, gráfico por evento, prefixos,
evidências públicas (links do RIPEstat) e histórico de origem.
"""
import io
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

_DEJAVU = '/usr/share/fonts/truetype/dejavu/'
try:
    pdfmetrics.registerFont(TTFont('DejaVu', _DEJAVU + 'DejaVuSans.ttf'))
    pdfmetrics.registerFont(TTFont('DejaVu-Bold', _DEJAVU + 'DejaVuSans-Bold.ttf'))
    pdfmetrics.registerFont(TTFont('DejaVuMono', _DEJAVU + 'DejaVuSansMono.ttf'))
    F, FB, FM = 'DejaVu', 'DejaVu-Bold', 'DejaVuMono'
except Exception:          # sem DejaVu: Helvetica (perde → e ‑, o resto sai)
    F, FB, FM = 'Helvetica', 'Helvetica-Bold', 'Courier'

AZUL = colors.HexColor('#1f5f99')
CINZA = colors.HexColor('#555555')
BORDA = colors.HexColor('#c8ccd2')
FUNDO_TAB = colors.HexColor('#eef2f6')
LARANJA = colors.HexColor('#e8843c')
BARRA = colors.HexColor('#9fb8d4')

NIVEL = {
    'ok':      (colors.HexColor('#2e8b3e'), colors.HexColor('#eef7ef')),
    'info':    (colors.HexColor('#1f5f99'), colors.HexColor('#edf3f9')),
    'alerta':  (colors.HexColor('#c77a00'), colors.HexColor('#fdf6e9')),
    'critico': (colors.HexColor('#b3261e'), colors.HexColor('#fbeceb')),
}
TIPO = {'aparicao': 'Mais específico no ar', 'retirada': 'Perda de visibilidade',
        'novo': 'Passou a ser anunciado'}
MAX_GRAFICOS = 10

LARGURA = A4[0] - 3.2 * cm

st_titulo = ParagraphStyle('t', fontName=FB, fontSize=17, leading=21, spaceAfter=4)
st_sub = ParagraphStyle('s', fontName=F, fontSize=9, leading=12, textColor=CINZA, spaceAfter=10)
st_h = ParagraphStyle('h', fontName=FB, fontSize=12.5, leading=16, spaceBefore=12, spaceAfter=6,
                      textColor=colors.black)
st_h3 = ParagraphStyle('h3', fontName=FB, fontSize=10, leading=13, spaceBefore=8, spaceAfter=3)
st_p = ParagraphStyle('p', fontName=F, fontSize=9.2, leading=12.5, alignment=TA_LEFT)
st_pp = ParagraphStyle('pp', parent=st_p, fontSize=8, leading=10.5, textColor=CINZA)
st_cel = ParagraphStyle('c', fontName=F, fontSize=8.2, leading=10.5)
st_celb = ParagraphStyle('cb', parent=st_cel, fontName=FB)
st_mono = ParagraphStyle('m', fontName=FM, fontSize=7, leading=9)
st_link = ParagraphStyle('l', fontName=F, fontSize=7.4, leading=9.5, textColor=AZUL)


def _e(txt):
    return escape(str(txt if txt is not None else ''))


def _h(txt):
    """Título de seção com a linha azul embaixo, como no modelo."""
    t = Table([[Paragraph(_e(txt), st_h)]], colWidths=[LARGURA])
    t.setStyle(TableStyle([('LINEBELOW', (0, 0), (-1, -1), 1.6, AZUL),
                           ('LEFTPADDING', (0, 0), (-1, -1), 0),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
    return t


def _caixa(conteudo, nivel):
    cor, fundo = NIVEL.get(nivel, NIVEL['info'])
    t = Table([[conteudo]], colWidths=[LARGURA])
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), fundo),
                           ('LINEBEFORE', (0, 0), (0, -1), 3.5, cor),
                           ('LEFTPADDING', (0, 0), (-1, -1), 10),
                           ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                           ('TOPPADDING', (0, 0), (-1, -1), 7),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 7)]))
    return t


def _tabela(cab, linhas, larguras):
    dados = [[Paragraph(_e(c), st_celb) for c in cab]]
    for l in linhas:
        dados.append([c if hasattr(c, 'wrap') else Paragraph(_e(c), st_cel) for c in l])
    t = Table(dados, colWidths=larguras, repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), FUNDO_TAB),
                           ('GRID', (0, 0), (-1, -1), 0.5, BORDA),
                           ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('TOPPADDING', (0, 0), (-1, -1), 4),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), 4)]))
    return t


def _grafico(g, total, titulo):
    """Barras: coletores vendo o prefixo por minuto; laranja = janela do evento."""
    barras = g.get('barras') or []
    w, h = LARGURA, 3.4 * cm
    ml, mb, mt = 28, 16, 14
    d = Drawing(w, h)
    d.add(String(0, h - 10, titulo, fontName=FB, fontSize=8))
    area_w, area_h = w - ml - 4, h - mb - mt
    vmax = max([total or 1] + [b['v'] for b in barras]) or 1
    for frac in (0, 0.5, 1):
        y = mb + area_h * frac
        d.add(Line(ml, y, ml + area_w, y, strokeColor=colors.HexColor('#e3e6ea'), strokeWidth=0.4))
        d.add(String(ml - 3, y - 2.5, str(int(vmax * frac)), fontName=F, fontSize=6,
                     textAnchor='end', fillColor=CINZA))
    n = max(len(barras), 1)
    passo = area_w / n
    larg = max(0.6, passo - min(1.2, passo * 0.25))
    for i, b in enumerate(barras):
        if not b['v']:
            continue
        alt = max(0.8, area_h * b['v'] / vmax)
        d.add(Rect(ml + i * passo, mb, larg, alt, strokeColor=None,
                   fillColor=LARANJA if b['on'] else BARRA))
    if barras:
        marcas = sorted({0, n // 2, n - 1})
        for i in marcas:
            d.add(String(ml + i * passo + larg / 2, 4, barras[i]['h'], fontName=F, fontSize=6,
                         textAnchor='middle', fillColor=CINZA))
    return d


def gerar_pdf(d, gerado_em):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm,
                            topMargin=1.4 * cm, bottomMargin=1.4 * cm,
                            title=f'Histórico BGP {d["prefixo"]}', author='CRM NOC')
    s = []
    v = d['veredito']
    origem_txt = ', '.join(f'AS{a}' for a in d['origens_esperadas']) or '?'

    s.append(Paragraph(_e(f'Análise do histórico BGP de {d["prefixo"]}'), st_titulo))
    s.append(Paragraph(_e(
        f'Origem {origem_txt} · período {d["inicio"]} a {d["fim"]} · horários de Brasília · '
        f'RIPE NCC RIS, coletores: {d["rrcs"]} (até {d["total_peers"]} peers) · '
        f'gerado em {gerado_em.strftime("%d/%m/%Y %H:%M")}'), st_sub))

    # 1. Resumo
    s.append(_h('1. Conclusão'))
    cor = '#' + NIVEL.get(v['nivel'], NIVEL['info'])[0].hexval()[2:]
    s.append(_caixa([Paragraph(f'<font color="{cor}"><b>{_e(v["titulo"])}</b></font>', st_p),
                     Spacer(1, 3), Paragraph(_e(v['texto']), st_p)], v['nivel']))
    ups = ', '.join(f'AS{u["asn"]} ({u["peers"]})' for u in d['upstreams_referencia']) or '—'
    s.append(Spacer(1, 6))
    s.append(Paragraph(_e(f'Upstreams que entregavam o prefixo (ou o bloco que o cobre) no início do '
                          f'período, com nº de coletores: {ups}.'), st_pp))
    for a in d['achados']:
        s.append(Spacer(1, 5))
        cor_a = '#' + NIVEL.get(a['nivel'], NIVEL['info'])[0].hexval()[2:]
        s.append(_caixa([Paragraph(f'<font color="{cor_a}"><b>{_e(a["titulo"])}</b></font>', st_p), Spacer(1, 2),
                         Paragraph(_e(a['texto']), st_p)], a['nivel']))

    # 2. Eventos
    linha = d.get('linha_do_tempo') or []
    s.append(_h(f'2. Eventos ({len(linha)})'))
    if linha:
        s.append(_tabela(
            ['Início', 'Fim', 'Duração', 'Tipo', 'Prefixos', 'Pico de coletores', 'Via upstream'],
            [[e['inicio'], e['fim'], f'{e["duracao_min"]} min', TIPO.get(e['tipo'], e['tipo']),
              Paragraph('<br/>'.join(_e(p) for p in e['prefixos']), st_cel),
              str(e['pico_peers']), ', '.join(f'AS{u}' for u in e['upstreams'])] for e in linha],
            [2.0 * cm, 1.5 * cm, 1.8 * cm, 2.9 * cm, 3.4 * cm, 2.0 * cm, LARGURA - 13.6 * cm]))
        s.append(Paragraph(_e('Coletor = peer público do RIPE RIS (rede de observação BGP mundial). '
                              'Pico = quantos viam o prefixo ao mesmo tempo.'), st_pp))
    else:
        s.append(Paragraph('Nenhuma mudança de visibilidade no período.', st_p))

    # 3. Gráficos
    graficos = [(p, e) for p in d['prefixos'] for e in p['eventos']]
    if graficos:
        s.append(_h('3. Anúncio minuto a minuto'))
        s.append(Paragraph(_e('Barras: quantos coletores do RIPE viam o prefixo a cada minuto; em laranja, '
                              'a janela do evento (±15 min de contexto).'), st_pp))
        vistos = set()
        n = 0
        for p, e in graficos:
            chave = (e['inicio'], e['fim'])
            if chave in vistos:          # o mesmo evento nos dois /24 — um gráfico basta
                continue
            vistos.add(chave)
            n += 1
            if n > MAX_GRAFICOS:
                s.append(Paragraph(_e(f'… mais {len(graficos) - MAX_GRAFICOS} gráfico(s) na tela do CRM.'), st_pp))
                break
            tit = (f'{p["prefixo"]} · {e["inicio"]} → {e["fim"]} · {TIPO.get(e["tipo"], e["tipo"])} · '
                   f'pico {e["pico_peers"]}')
            s.append(Spacer(1, 4))
            s.append(_grafico(e['grafico'], d['total_peers'], tit))

    # 4. Prefixos
    s.append(_h('4. Prefixos analisados'))
    papel = {'pedido': 'prefixo pedido', 'sub': 'sub-bloco', 'cobre': 'bloco que cobre'}
    linhas = []
    for p in d['prefixos']:
        orig = '<br/>'.join(
            f'AS{o["asn"]} — {"esperada" if o["esperada"] else "<b>DIFERENTE</b>"} — RPKI {_e(o["rpki"]["status"])}'
            for o in p['origens']) or '—'
        ups_p = '<br/>'.join(f'AS{u["asn"]} ({u["peers"]}){"" if u["conhecido"] else " — novo"}'
                             for u in p['upstreams'][:4]) or '—'
        linhas.append([Paragraph(f'<b>{_e(p["prefixo"])}</b><br/>{papel[p["papel"]]}', st_cel),
                       f'{p["peers_inicio"]} / {p["peers_fim"]} / {p["pico"]}',
                       f'{p["anuncios"]} / {p["retiradas"]}',
                       Paragraph(orig, st_cel), Paragraph(ups_p, st_cel)])
    s.append(_tabela(['Prefixo', 'Coletores início / fim / pico', 'Anúncios / retiradas',
                      'Origem e RPKI', 'Upstreams'], linhas,
                     [3.4 * cm, 2.6 * cm, 2.3 * cm, 4.6 * cm, LARGURA - 12.9 * cm]))

    for p in d['prefixos']:
        if not p['caminhos']:
            continue
        bloco = [Paragraph(_e(f'AS paths de {p["prefixo"]} (sem prepend, nº de peers)'), st_h3)]
        bloco += [Paragraph(_e(f'{c["peers"]:>4}  {c["path"]}'), st_mono) for c in p['caminhos'][:6]]
        s.append(KeepTogether(bloco))

    # 5. Evidências
    s.append(_h('5. Evidências públicas (RIPE NCC)'))
    s.append(Paragraph(_e('Qualquer pessoa pode conferir: os links abrem o dado bruto no navegador. Nos links a '
                          'hora está em UTC (Brasília + 3 h); nos trechos, já em hora de Brasília.'), st_pp))
    vistos = set()
    ja_mostrados = {}
    for p in d['prefixos']:
        for e in p['eventos']:
            ev = e['evidencia']
            chave = (e['inicio'], e['fim'])
            if chave in ja_mostrados:     # mesmo evento em outro /24: só o link
                s.append(Paragraph(_e(f'{p["prefixo"]} — {e["inicio"]} → {e["fim"]}: mesmo evento de '
                                      f'{ja_mostrados[chave]} ({ev["n_anuncios"]} anúncios, '
                                      f'{ev["n_retiradas"]} retiradas).'), st_cel))
                s.append(Paragraph(f'<link href="{_e(ev["link_updates"])}">{_e(ev["link_updates"])}</link>', st_link))
                continue
            ja_mostrados[chave] = p['prefixo']
            bloco = [Paragraph(_e(f'{p["prefixo"]} — {e["inicio"]} → {e["fim"]}'), st_h3),
                     Paragraph(_e(f'{ev["n_anuncios"]} anúncios e {ev["n_retiradas"]} retiradas em {ev["coletor"]}:'), st_pp)]
            bloco += [Paragraph(_e(f'{l["tipo"]:<8} {l["hora"]}  par {l["peer"]:<20} '
                                   f'{("AS_PATH " + l["path"]) if l["path"] else ""}'), st_mono)
                      for l in ev['linhas']]
            for rot, url in (('Atualizações', ev['link_updates']), ('Tabela antes', ev['link_antes']),
                             ('Tabela durante', ev['link_durante'])):
                bloco.append(Paragraph(f'{rot}: <link href="{_e(url)}">{_e(url)}</link>', st_link))
            s.append(KeepTogether(bloco))
        for o in p['origens']:
            url = o['rpki'].get('link')
            if url and (o['asn'], p['prefixo']) not in vistos:
                vistos.add((o['asn'], p['prefixo']))
                roas = '; '.join(f'AS{r["origem"]} {r["prefixo"]} maxLength {r["max_length"]}'
                                 for r in o['rpki'].get('roas') or [])
                s.append(Paragraph(_e(f'RPKI AS{o["asn"]} {p["prefixo"]}: {o["rpki"]["status"]}'
                                      f'{(" — ROA " + roas) if roas else ""}'), st_cel))
                s.append(Paragraph(f'<link href="{_e(url)}">{_e(url)}</link>', st_link))

    # 6. Histórico de origem
    if d.get('historico_origens'):
        s.append(_h('6. Histórico de origem (routing-history, janelas de 8 h)'))
        s.append(_tabela(['Prefixo', 'Origem', 'Peers', 'De', 'Até'],
                         [[o['prefixo'], f'AS{o["origem"]}', str(int(o['peers'] or 0)), o['inicio'], o['fim']]
                          for o in d['historico_origens']],
                         [4.5 * cm, 3 * cm, 2 * cm, 3.5 * cm, LARGURA - 13 * cm]))

    s.append(Spacer(1, 10))
    s.append(Paragraph(_e('Prefixos consultados no bgp-updates: ' + ', '.join(d.get('consultados') or [])), st_pp))
    if d.get('erros'):
        s.append(Paragraph(_e('Consultas que falharam: ' + '; '.join(d['erros'])), st_pp))

    def _rodape(canv, doc_):
        canv.saveState()
        canv.setFont(F, 7)
        canv.setFillColor(CINZA)
        canv.drawString(1.6 * cm, 0.8 * cm, f'Histórico BGP {d["prefixo"]} · CRM NOC · dados RIPE NCC RIS')
        canv.drawRightString(A4[0] - 1.6 * cm, 0.8 * cm, f'página {doc_.page}')
        canv.restoreState()

    doc.build(s, onFirstPage=_rodape, onLaterPages=_rodape)
    return buf.getvalue()
