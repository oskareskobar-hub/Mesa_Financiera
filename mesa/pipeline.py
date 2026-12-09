"""Batuta, el orquestador: decide el orden y pasa el output de cada agente como input del siguiente.

Como un director de orquesta, no toca ningún instrumento: dirige a Iris, Euler y Vera."""
import json
import os
import re
from datetime import datetime, timezone

from . import config
from .agentes import agente_analista, agente_comunicador, agente_recolector, ficha_resumida, nota_seccion
from .indicadores import SECCIONES

PATRON_TICKER = re.compile(r"[A-Z0-9.\-]{1,12}")


def normalizar_ticker(texto):
    """'aapl ' → 'AAPL'. Lanza ValueError si no parece un ticker."""
    ticker = (texto or "").strip().upper()
    if not PATRON_TICKER.fullmatch(ticker):
        raise ValueError(f"Ticker no válido: '{texto}'. Ejemplo correcto: AAPL")
    return ticker


def pipeline(ticker, avisar=print, guardar=True, seccion=None, pdf=False):
    """Batuta ejecuta la cadena Iris → Euler → Vera.

    avisar:  función que recibe textos de avance (print en terminal, enviar a Telegram en el bot).
    seccion: None = análisis completo; o una opción del menú: "kpis", "fundamental", "tecnico", "valuacion".
    pdf:     True = además genera el reporte PDF (paleta de colores fríos) en la carpeta de salidas.
    Devuelve un diccionario con las tres entregas, útil como evidencia.
    """
    ticker = normalizar_ticker(ticker)
    if seccion is not None and seccion not in SECCIONES:
        raise ValueError(f"Sección no válida: {seccion}. Opciones: {', '.join(SECCIONES)}")
    modo = "SIMULACIÓN" if config.MODO_SIMULACION else "REAL"
    alcance = SECCIONES[seccion] if seccion else "análisis completo"

    avisar(f"🎼 Batuta · Orquestador\nRecibí tu orden: {alcance} de {ticker} (modo {modo}).")
    avisar(f"🛰️ Iris · Recolectora consultando Yahoo Finance para {ticker}…")
    ficha, consultas = agente_recolector(ticker)
    if config.MODO_CLASE:
        avisar("📦 Entrega 1→2 · Iris → Euler (ficha):\n"
               + json.dumps(ficha_resumida(ficha), ensure_ascii=False, indent=1)[:1500]
               + f"\n🔧 Consultas a Yahoo Finance: {', '.join(consultas) or 'ninguna'}")

    avisar("🧮 Euler · Analista calculando e interpretando…")
    secciones = (seccion,) if seccion else tuple(SECCIONES)
    analisis = agente_analista(ficha, secciones)
    if config.MODO_CLASE:
        avisar("📦 Entrega 2→3 · Euler → Vera (indicadores):\n"
               + json.dumps({s: analisis["indicadores"][s] for s in secciones},
                            ensure_ascii=False, indent=1)[:1500])

    avisar("✍️ Vera · Comunicadora redactando la nota…")
    nota = nota_seccion(analisis, seccion) if seccion else agente_comunicador(analisis)

    resultado = {
        "ticker": ticker,
        "modo": modo,
        "seccion": seccion or "completo",
        "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "entrega_1_ficha": ficha,
        "consultas_yahoo": consultas,
        "entrega_2_analisis": analisis,
        "entrega_3_nota": nota,
    }
    if guardar:
        resultado["archivo"] = guardar_evidencia(resultado)
    if pdf:
        from .reporte_pdf import crear_pdf
        avisar("📄 Vera · Comunicadora armando el reporte PDF…")
        resultado["pdf"] = crear_pdf(resultado)
    return resultado


def guardar_evidencia(resultado):
    """Guarda la corrida completa en salidas/TICKER_fecha.json (evidencia para la rúbrica)."""
    os.makedirs(config.CARPETA_SALIDAS, exist_ok=True)
    sello = resultado["fecha_utc"].replace(":", "").replace("-", "")[:15]
    sufijo = "" if resultado.get("seccion", "completo") == "completo" else f"_{resultado['seccion']}"
    ruta = os.path.join(config.CARPETA_SALIDAS, f"{resultado['ticker']}{sufijo}_{sello}.json")
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(resultado, archivo, ensure_ascii=False, indent=2)
    return ruta
