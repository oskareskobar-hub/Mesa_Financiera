"""Fuente de datos de Iris: Yahoo Finance (librería yfinance, sin llave).

Devuelve una FICHA con datos crudos (sin interpretar) y el histórico de precios de 1 año.
Los cálculos (técnicos, rangos, semáforos) NO se hacen aquí: los hace Euler en Python.
"""
import math
from datetime import date, timedelta

# Campos de Yahoo (yf.Ticker(...).info) → nombre en la ficha
CAMPOS_INFO = {
    # Identidad
    "nombre": ("longName", "shortName"),
    "sector": ("sector",),
    "industria": ("industry",),
    "moneda": ("currency",),
    # KPIs de mercado
    "precio": ("currentPrice", "regularMarketPrice"),
    "cierre_anterior": ("previousClose", "regularMarketPreviousClose"),
    "volumen": ("volume", "regularMarketVolume"),
    "volumen_promedio": ("averageVolume",),
    "cap_mercado": ("marketCap",),
    "max_52s": ("fiftyTwoWeekHigh",),
    "min_52s": ("fiftyTwoWeekLow",),
    "beta": ("beta",),
    # Fundamental
    "ingresos": ("totalRevenue",),
    "crecimiento_ingresos": ("revenueGrowth",),
    "crecimiento_utilidad": ("earningsGrowth",),
    "margen_bruto": ("grossMargins",),
    "margen_operativo": ("operatingMargins",),
    "margen_neto": ("profitMargins",),
    "roe": ("returnOnEquity",),
    "roa": ("returnOnAssets",),
    "deuda_capital": ("debtToEquity",),
    "razon_circulante": ("currentRatio",),
    "flujo_libre": ("freeCashflow",),
    "ebitda": ("ebitda",),
    "eps": ("trailingEps",),
    # Valuación
    "pe_ratio": ("trailingPE",),
    "pe_forward": ("forwardPE",),
    "peg": ("trailingPegRatio", "pegRatio"),
    "precio_valor_libros": ("priceToBook",),
    "precio_ventas": ("priceToSalesTrailing12Months",),
    "ev_ebitda": ("enterpriseToEbitda",),
    "valor_empresa": ("enterpriseValue",),
    "rendimiento_dividendo": ("dividendYield",),
    "precio_objetivo": ("targetMeanPrice",),
    "recomendacion": ("recommendationKey",),
    "num_analistas": ("numberOfAnalystOpinions",),
}


def _primero(info, claves):
    for clave in claves:
        valor = info.get(clave)
        if valor is not None and not (isinstance(valor, float) and math.isnan(valor)):
            return valor
    return None


def obtener_ficha_yahoo(ticker):
    """Consulta Yahoo Finance. Lanza un error si no hay precio (ticker inexistente o sin red)."""
    import yfinance as yf                     # se importa aquí: las pruebas no la necesitan

    activo = yf.Ticker(ticker)
    info = activo.info or {}
    historia = activo.history(period="1y", interval="1d", auto_adjust=True)

    ficha = {campo: _primero(info, claves) for campo, claves in CAMPOS_INFO.items()}
    if not historia.empty:
        ficha["historico"] = {
            "fechas": [d.strftime("%Y-%m-%d") for d in historia.index],
            "cierres": [round(float(x), 4) for x in historia["Close"]],
        }
        ficha["fecha_dato"] = ficha["historico"]["fechas"][-1]
        if ficha["precio"] is None:
            ficha["precio"] = ficha["historico"]["cierres"][-1]
    else:
        ficha["historico"] = {"fechas": [], "cierres": []}
        ficha["fecha_dato"] = None

    if ficha["precio"] is None:
        raise ValueError(f"Yahoo Finance no tiene precio para {ticker}")
    return ficha


# ----------------------------------------------------------------------
# Datos DEMO (modo simulación o respaldo si Yahoo no responde)
# ----------------------------------------------------------------------
def historico_demo(dias=252, inicio=120.0):
    """Serie ficticia y determinista (tendencia + ondas) para practicar el análisis técnico sin internet."""
    hoy = date(2026, 1, 2)
    fechas, cierres = [], []
    for i in range(dias):
        precio = inicio * (1 + 0.0012 * i) + 8 * math.sin(i / 9) + 4 * math.sin(i / 3.3)
        fechas.append((hoy + timedelta(days=i)).isoformat())
        cierres.append(round(precio, 2))
    return {"fechas": fechas, "cierres": cierres}


DATOS_DEMO = {
    "nombre": "Empresa ficticia (simulación)", "sector": "Tecnología", "industria": "Software",
    "moneda": "USD", "precio": 150.0, "cierre_anterior": 148.22, "volumen": 52_000_000,
    "volumen_promedio": 48_000_000, "cap_mercado": 2_400_000_000_000, "max_52s": 180.0, "min_52s": 120.0,
    "beta": 1.25, "ingresos": 390_000_000_000, "crecimiento_ingresos": 0.06, "crecimiento_utilidad": 0.09,
    "margen_bruto": 0.45, "margen_operativo": 0.30, "margen_neto": 0.25, "roe": 1.35, "roa": 0.22,
    "deuda_capital": 145.0, "razon_circulante": 0.95, "flujo_libre": 95_000_000_000,
    "ebitda": 130_000_000_000, "eps": 6.1, "pe_ratio": 28.0, "pe_forward": 25.5, "peg": 2.3,
    "precio_valor_libros": 45.0, "precio_ventas": 7.6, "ev_ebitda": 21.0,
    "valor_empresa": 2_450_000_000_000, "rendimiento_dividendo": 0.5, "precio_objetivo": 170.0,
    "recomendacion": "buy", "num_analistas": 38,
}
