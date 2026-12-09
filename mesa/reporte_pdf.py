"""Reporte PDF de la Mesa Financiera · paleta de colores fríos.

Vera arma el documento con lo que ya calculó Euler (no hay cálculos nuevos aquí):
  portada con KPIs · gráfica de precio con medias móviles · 1. KPIs · 2. Fundamental · 3. Técnico ·
  4. Valuación · nota de Vera · descargo.
"""
import os
import re
from xml.sax.saxutils import escape

from . import config
from .indicadores import SECCIONES, filas

# Paleta fría
NAVY = "#0B2545"
AZUL = "#13315C"
ACERO = "#134074"
CIAN = "#3FA7D6"
TURQUESA = "#0E7C86"
CELESTE = "#8DA9C4"
HIELO = "#EEF4F8"
GRIS = "#5C6B7A"
SEMAFORO = {"🟢": "#2A9D8F", "🟡": "#D4A72C", "🔴": "#C44536", "⚪": "#9AA5B1"}

_EMOJIS = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


def limpiar(texto):
    """Quita emojis (la fuente del PDF no los dibuja) y escapa caracteres especiales."""
    return escape(_EMOJIS.sub("", str(texto)).strip())


def _registrar_fuentes():
    """Usa DejaVu Sans (incluida con matplotlib) para acentos y símbolos; si no, Helvetica."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    try:
        import matplotlib
        carpeta = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
        pdfmetrics.registerFont(TTFont("Mesa", os.path.join(carpeta, "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("Mesa-Bold", os.path.join(carpeta, "DejaVuSans-Bold.ttf")))
        return "Mesa", "Mesa-Bold"
    except Exception:
        return "Helvetica", "Helvetica-Bold"


def _valor_con_semaforo(valor):
    """'🟢 deuda baja' → punto de color + texto."""
    for emoji, color in SEMAFORO.items():
        if str(valor).startswith(emoji):
            return f'<font color="{color}">●</font> {limpiar(valor)}'
    return limpiar(valor)


def _grafica_precio(ficha, indicadores, ruta_png):
    """Precio de 1 año con SMA50 y SMA200 (calculadas aquí solo para dibujar la línea)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from datetime import datetime

    historico = ficha.get("historico") or {}
    cierres = historico.get("cierres") or []
    if len(cierres) < 2:
        return None
    try:
        fechas = [datetime.strptime(f, "%Y-%m-%d") for f in historico["fechas"]]
    except (KeyError, ValueError):
        fechas = list(range(len(cierres)))

    def movil(n):
        return [None if i + 1 < n else sum(cierres[i + 1 - n:i + 1]) / n for i in range(len(cierres))]

    fig, ax = plt.subplots(figsize=(7.2, 2.7), dpi=200)
    ax.fill_between(fechas, cierres, min(cierres) * 0.97, color=CIAN, alpha=0.12)
    ax.plot(fechas, cierres, color=ACERO, linewidth=1.6, label="Precio de cierre")
    ax.plot(fechas, movil(50), color=TURQUESA, linewidth=1.1, label="Media móvil 50 d")
    ax.plot(fechas, movil(200), color=CELESTE, linewidth=1.1, linestyle="--", label="Media móvil 200 d")
    ax.set_ylim(min(cierres) * 0.97, max(cierres) * 1.03)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(CELESTE)
    ax.tick_params(colors=GRIS, labelsize=7)
    ax.grid(axis="y", color=HIELO, linewidth=0.8)
    ax.legend(loc="upper left", fontsize=7, frameon=False, labelcolor=AZUL, ncol=3)
    ax.set_ylabel(ficha.get("moneda") or "USD", color=GRIS, fontsize=7)
    fig.autofmt_xdate(rotation=0, ha="center")
    fig.tight_layout()
    fig.savefig(ruta_png, facecolor="white")
    plt.close(fig)
    return ruta_png


def crear_pdf(resultado, ruta=None):
    """Genera el PDF a partir del resultado del pipeline completo. Devuelve la ruta del archivo."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)

    normal, negrita = _registrar_fuentes()
    analisis = resultado["entrega_2_analisis"]
    ficha, ind, lectura = analisis["ficha"], analisis["indicadores"], analisis.get("lectura", {})
    ticker = resultado["ticker"]

    os.makedirs(config.CARPETA_SALIDAS, exist_ok=True)
    sello = resultado["fecha_utc"].replace(":", "").replace("-", "")[:15]
    ruta = ruta or os.path.join(config.CARPETA_SALIDAS, f"{ticker}_reporte_{sello}.pdf")
    ruta_png = ruta.replace(".pdf", "_grafica.png")

    c = colors.HexColor
    estilo = {
        "cuerpo": ParagraphStyle("cuerpo", fontName=normal, fontSize=9.5, leading=13, textColor=c(AZUL)),
        "celda": ParagraphStyle("celda", fontName=normal, fontSize=9, leading=11.5, textColor=c(AZUL)),
        "celda_b": ParagraphStyle("celda_b", fontName=negrita, fontSize=9, leading=11.5, textColor=c(NAVY)),
        "seccion": ParagraphStyle("seccion", fontName=negrita, fontSize=13, leading=16, textColor=colors.white),
        "lectura": ParagraphStyle("lectura", fontName=normal, fontSize=9.5, leading=13.5, textColor=c(NAVY),
                                  alignment=TA_LEFT),
        "kpi_t": ParagraphStyle("kpi_t", fontName=normal, fontSize=7.5, leading=9, textColor=c(CELESTE)),
        "kpi_v": ParagraphStyle("kpi_v", fontName=negrita, fontSize=13, leading=16, textColor=colors.white),
        "pie": ParagraphStyle("pie", fontName=normal, fontSize=7.5, leading=10, textColor=c(GRIS)),
    }
    ancho = letter[0] - 3.6 * cm

    def barra_seccion(titulo):
        t = Table([[Paragraph(limpiar(titulo), estilo["seccion"])]], colWidths=[ancho])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), c(ACERO)),
            ("LINEBEFORE", (0, 0), (0, -1), 5, c(CIAN)),
            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        return t

    def tabla_indicadores(seccion):
        datos = filas(seccion, ind[seccion])
        mitad = (len(datos) + 1) // 2
        izq, der = datos[:mitad], datos[mitad:] + [("", "")] * (mitad - len(datos[mitad:]))
        renglones = [[Paragraph(limpiar(a), estilo["celda"]), Paragraph(_valor_con_semaforo(b), estilo["celda_b"]),
                      Paragraph(limpiar(x), estilo["celda"]), Paragraph(_valor_con_semaforo(y), estilo["celda_b"])]
                     for (a, b), (x, y) in zip(izq, der)]
        t = Table(renglones, colWidths=[ancho * 0.27, ancho * 0.23, ancho * 0.27, ancho * 0.23])
        reglas = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                  ("LINEBELOW", (0, 0), (-1, -1), 0.4, c(CELESTE)),
                  ("LINEBEFORE", (2, 0), (2, -1), 0.6, c(CELESTE)),
                  ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                  ("LEFTPADDING", (0, 0), (-1, -1), 6)]
        reglas += [("BACKGROUND", (0, i), (-1, i), c(HIELO)) for i in range(0, len(renglones), 2)]
        t.setStyle(TableStyle(reglas))
        return t

    def caja_lectura(texto, titulo="Lectura de Euler"):
        t = Table([[Paragraph(f"<b>{titulo}:</b> {limpiar(texto)}", estilo["lectura"])]],
                  colWidths=[ancho])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), c("#E3F1F4")),
            ("LINEBEFORE", (0, 0), (0, -1), 3, c(TURQUESA)),
            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        return t

    # --- Tarjetas de KPIs de la portada ---
    k = ind["kpis"]
    tarjetas = [("PRECIO", f"{k['precio']:,.2f}" if k["precio"] is not None else "n/d"),
                ("CAMBIO DÍA", f"{k['cambio_pct']:+.2f} %" if k["cambio_pct"] is not None else "n/d"),
                ("CAPITALIZACIÓN (USD M)", f"{k['cap_mercado_usd_m']:,.0f}" if k["cap_mercado_usd_m"] else "n/d"),
                ("RANGO 52 SEM.", f"{k['posicion_rango_52s_pct']} %" if k["posicion_rango_52s_pct"] is not None
                 else "n/d")]
    celdas = [[Paragraph(t, estilo["kpi_t"]) for t, _ in tarjetas],
              [Paragraph(limpiar(v), estilo["kpi_v"]) for _, v in tarjetas]]
    tabla_kpis = Table(celdas, colWidths=[ancho / 4] * 4)
    tabla_kpis.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), c(AZUL)),
        ("LINEAFTER", (0, 0), (-2, -1), 0.6, c(ACERO)),
        ("LINEABOVE", (0, 0), (-1, 0), 3, c(CIAN)),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10)]))

    # --- Contenido ---
    historia = [Spacer(1, 2.3 * cm), tabla_kpis, Spacer(1, 0.35 * cm)]
    info = (f"<b>Sector:</b> {limpiar(ficha.get('sector') or 'n/d')} · "
            f"<b>Industria:</b> {limpiar(ficha.get('industria') or 'n/d')} · "
            f"<b>Moneda:</b> {limpiar(ficha.get('moneda') or 'USD')} · "
            f"<b>Dato al:</b> {limpiar(ficha.get('fecha_dato') or 'n/d')} · "
            f"<b>Fuente:</b> {limpiar(ficha.get('fuente'))}")
    historia.append(Paragraph(info, estilo["cuerpo"]))
    if "DEMO" in str(ficha.get("fuente")):
        historia.append(Paragraph('<font color="#C44536"><b>Atención:</b> este reporte usa DATOS DEMO, '
                                  "no son reales.</font>", estilo["cuerpo"]))
    historia.append(Spacer(1, 0.3 * cm))
    if _grafica_precio(ficha, ind, ruta_png):
        historia.append(Image(ruta_png, width=ancho, height=ancho * 2.7 / 7.2))
    historia.append(Spacer(1, 0.3 * cm))

    for seccion, titulo in SECCIONES.items():
        bloque = [barra_seccion(titulo), Spacer(1, 0.15 * cm), tabla_indicadores(seccion)]
        if lectura.get(seccion):
            bloque += [Spacer(1, 0.2 * cm), caja_lectura(lectura[seccion])]
        historia += [KeepTogether(bloque), Spacer(1, 0.45 * cm)]

    nota = [barra_seccion("Nota de Vera · Comunicadora"), Spacer(1, 0.2 * cm)]
    texto_nota = resultado.get("entrega_3_nota", "")
    for linea in texto_nota.splitlines():
        if linea.strip() and "Vera · Comunicadora" not in linea:
            nota.append(Paragraph(limpiar(linea), estilo["cuerpo"]))
    if lectura.get("pregunta_para_investigar"):
        nota += [Spacer(1, 0.2 * cm),
                 caja_lectura(lectura["pregunta_para_investigar"], "Pregunta para investigar")]
    historia.append(KeepTogether(nota))

    # --- Encabezado y pie de página ---
    def decorar(lienzo, doc):
        alto = letter[1]
        lienzo.saveState()
        if doc.page == 1:
            lienzo.setFillColor(c(NAVY))
            lienzo.rect(0, alto - 3.1 * cm, letter[0], 3.1 * cm, stroke=0, fill=1)
            lienzo.setFillColor(c(CIAN))
            lienzo.rect(0, alto - 3.25 * cm, letter[0], 0.15 * cm, stroke=0, fill=1)
            lienzo.setFillColor(colors.white)
            lienzo.setFont(negrita, 20)
            lienzo.drawString(1.8 * cm, alto - 1.55 * cm, f"Reporte financiero · {ticker}")
            lienzo.setFont(normal, 10)
            lienzo.setFillColor(c(CELESTE))
            lienzo.drawString(1.8 * cm, alto - 2.25 * cm,
                              f"{_EMOJIS.sub('', str(ficha.get('nombre') or ''))}  ·  Mesa Financiera "
                              f"(Batuta · Iris · Euler · Vera)  ·  {resultado['fecha_utc'][:10]}")
        else:
            lienzo.setFillColor(c(NAVY))
            lienzo.rect(0, alto - 0.9 * cm, letter[0], 0.9 * cm, stroke=0, fill=1)
            lienzo.setFillColor(colors.white)
            lienzo.setFont(negrita, 9)
            lienzo.drawString(1.8 * cm, alto - 0.6 * cm, f"Mesa Financiera · {ticker}")
        lienzo.setStrokeColor(c(CELESTE))
        lienzo.line(1.8 * cm, 1.5 * cm, letter[0] - 1.8 * cm, 1.5 * cm)
        lienzo.setFont(normal, 7.5)
        lienzo.setFillColor(c(GRIS))
        lienzo.drawString(1.8 * cm, 1.05 * cm,
                          "Nota educativa, no es recomendación de inversión. Datos: Yahoo Finance.")
        lienzo.drawRightString(letter[0] - 1.8 * cm, 1.05 * cm, f"Página {doc.page}")
        lienzo.restoreState()

    doc = SimpleDocTemplate(ruta, pagesize=letter, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.4 * cm, bottomMargin=2 * cm,
                            title=f"Reporte financiero {ticker}", author="Mesa Financiera")
    doc.build(historia, onFirstPage=decorar, onLaterPages=decorar)
    if os.path.exists(ruta_png):
        os.remove(ruta_png)
    return ruta
