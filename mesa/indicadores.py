"""Cálculos de Euler (regla de oro: los números los calcula Python, la IA solo interpreta).

Cuatro bloques, que son también las opciones del menú de Telegram:
  1. KPIs         · precio, cambio, capitalización, volumen, rango de 52 semanas, beta
  2. Fundamental  · crecimiento, márgenes, rentabilidad, endeudamiento, liquidez, flujo libre
  3. Técnico      · medias móviles, RSI, MACD, volatilidad, rendimientos, caída máxima
  4. Valuación    · múltiplos (P/E, PEG, P/B, P/S, EV/EBITDA), dividendo y precio objetivo
"""
import math
import statistics

SECCIONES = {
    "kpis": "1. KPIs",
    "fundamental": "2. Fundamental",
    "tecnico": "3. Técnico",
    "valuacion": "4. Valuación",
}


def a_numero(valor):
    """Convierte '123.4', '-0.8%' o '1,234' en número; si no se puede (o es NaN), None."""
    try:
        numero = float(str(valor).replace("%", "").replace(",", ""))
    except (TypeError, ValueError):
        return None
    return None if math.isnan(numero) else numero


def _r(valor, decimales=2):
    return None if valor is None else round(valor, decimales)


def _div(a, b):
    return None if a is None or b in (None, 0) else a / b


def _pct(fraccion):
    """0.253 → 25.3 (Yahoo entrega márgenes y crecimientos como fracción)."""
    return None if fraccion is None else round(fraccion * 100, 1)


def _millones(valor):
    return None if valor is None else round(valor / 1_000_000, 1)


# ----------------------------------------------------------------------
# Herramientas técnicas (Python puro, sin pandas)
# ----------------------------------------------------------------------
def media_movil(precios, n):
    return None if len(precios) < n else sum(precios[-n:]) / n


def ema_serie(precios, n):
    if len(precios) < n:
        return []
    k = 2 / (n + 1)
    valores = [sum(precios[:n]) / n]
    for p in precios[n:]:
        valores.append(p * k + valores[-1] * (1 - k))
    return valores


def rsi(precios, n=14):
    """RSI de Wilder: 0-100. >70 sobrecompra, <30 sobreventa."""
    if len(precios) <= n:
        return None
    cambios = [b - a for a, b in zip(precios[:-1], precios[1:])]
    ganancia = sum(max(c, 0) for c in cambios[:n]) / n
    perdida = sum(max(-c, 0) for c in cambios[:n]) / n
    for c in cambios[n:]:
        ganancia = (ganancia * (n - 1) + max(c, 0)) / n
        perdida = (perdida * (n - 1) + max(-c, 0)) / n
    if perdida == 0:
        return 100.0
    return 100 - 100 / (1 + ganancia / perdida)


def macd(precios):
    """Devuelve (macd, señal, histograma) con EMA 12, 26 y 9."""
    corta, larga = ema_serie(precios, 12), ema_serie(precios, 26)
    if not larga:
        return None, None, None
    linea = [c - l for c, l in zip(corta[-len(larga):], larga)]
    senal = ema_serie(linea, 9)
    if not senal:
        return linea[-1], None, None
    return linea[-1], senal[-1], linea[-1] - senal[-1]


def rendimiento(precios, dias):
    if len(precios) <= dias or precios[-dias - 1] == 0:
        return None
    return (precios[-1] / precios[-dias - 1] - 1) * 100


def volatilidad_anual(precios):
    if len(precios) < 21:
        return None
    diarios = [math.log(b / a) for a, b in zip(precios[:-1], precios[1:]) if a > 0 and b > 0]
    return statistics.stdev(diarios) * math.sqrt(252) * 100


def caida_maxima(precios):
    """Peor caída desde un máximo previo (max drawdown), en %."""
    if not precios:
        return None
    pico, peor = precios[0], 0.0
    for p in precios:
        pico = max(pico, p)
        peor = min(peor, (p / pico - 1) * 100)
    return peor


# ----------------------------------------------------------------------
# Los 4 bloques
# ----------------------------------------------------------------------
def semaforo_beta(beta):
    if beta is None:
        return "⚪ sin dato de beta"
    if beta < 0.8:
        return "🟢 volatilidad baja"
    if beta <= 1.2:
        return "🟡 volatilidad similar al mercado"
    return "🔴 volatilidad alta"


def bloque_kpis(f):
    precio, maximo, minimo = (a_numero(f.get(k)) for k in ("precio", "max_52s", "min_52s"))
    anterior, beta = a_numero(f.get("cierre_anterior")), a_numero(f.get("beta"))
    cambio = a_numero(f.get("cambio_pct"))
    if cambio is None and precio is not None and anterior:
        cambio = (precio / anterior - 1) * 100
    posicion = None
    if None not in (precio, maximo, minimo) and maximo > minimo:
        posicion = round((precio - minimo) / (maximo - minimo) * 100, 1)
    return {
        "precio": _r(precio), "cambio_pct": _r(cambio),
        "cap_mercado_usd_m": _millones(a_numero(f.get("cap_mercado"))),
        "volumen": a_numero(f.get("volumen")),
        "volumen_vs_promedio": _r(_div(a_numero(f.get("volumen")), a_numero(f.get("volumen_promedio")))),
        "max_52s": _r(maximo), "min_52s": _r(minimo),
        "posicion_rango_52s_pct": posicion,
        "beta": _r(beta), "semaforo_beta": semaforo_beta(beta),
    }


def bloque_fundamental(f):
    deuda = a_numero(f.get("deuda_capital"))            # Yahoo lo da en %: 145 = 1.45 veces
    margen_neto = _pct(a_numero(f.get("margen_neto")))
    roe = _pct(a_numero(f.get("roe")))
    if margen_neto is None:
        rentabilidad = "⚪ sin dato"
    elif margen_neto >= 15:
        rentabilidad = "🟢 margen neto alto"
    elif margen_neto >= 5:
        rentabilidad = "🟡 margen neto moderado"
    else:
        rentabilidad = "🔴 margen neto bajo o negativo"
    if deuda is None:
        apalancamiento = "⚪ sin dato"
    elif deuda < 50:
        apalancamiento = "🟢 deuda baja"
    elif deuda <= 150:
        apalancamiento = "🟡 deuda moderada"
    else:
        apalancamiento = "🔴 deuda alta"
    return {
        "ingresos_usd_m": _millones(a_numero(f.get("ingresos"))),
        "crecimiento_ingresos_pct": _pct(a_numero(f.get("crecimiento_ingresos"))),
        "crecimiento_utilidad_pct": _pct(a_numero(f.get("crecimiento_utilidad"))),
        "margen_bruto_pct": _pct(a_numero(f.get("margen_bruto"))),
        "margen_operativo_pct": _pct(a_numero(f.get("margen_operativo"))),
        "margen_neto_pct": margen_neto,
        "roe_pct": roe, "roa_pct": _pct(a_numero(f.get("roa"))),
        "deuda_capital_veces": _r(_div(deuda, 100)),
        "razon_circulante": _r(a_numero(f.get("razon_circulante"))),
        "flujo_libre_usd_m": _millones(a_numero(f.get("flujo_libre"))),
        "ebitda_usd_m": _millones(a_numero(f.get("ebitda"))),
        "eps": _r(a_numero(f.get("eps"))),
        "semaforo_rentabilidad": rentabilidad, "semaforo_deuda": apalancamiento,
    }


def bloque_tecnico(f):
    precios = [p for p in (a_numero(x) for x in (f.get("historico") or {}).get("cierres", [])) if p]
    ultimo = precios[-1] if precios else a_numero(f.get("precio"))
    sma20, sma50, sma200 = (media_movil(precios, n) for n in (20, 50, 200))
    linea, senal, hist = macd(precios)
    valor_rsi = rsi(precios)

    if None in (ultimo, sma50, sma200):
        tendencia = "⚪ histórico insuficiente"
    elif ultimo > sma50 > sma200:
        tendencia = "🟢 alcista (precio > SMA50 > SMA200)"
    elif ultimo < sma50 < sma200:
        tendencia = "🔴 bajista (precio < SMA50 < SMA200)"
    else:
        tendencia = "🟡 mixta / lateral"
    if valor_rsi is None:
        lectura_rsi = "⚪ sin dato"
    elif valor_rsi > 70:
        lectura_rsi = "🔴 sobrecompra (>70)"
    elif valor_rsi < 30:
        lectura_rsi = "🟢 sobreventa (<30)"
    else:
        lectura_rsi = "🟡 zona neutral (30-70)"
    return {
        "precio_ultimo": _r(ultimo), "sma20": _r(sma20), "sma50": _r(sma50), "sma200": _r(sma200),
        "rsi14": _r(valor_rsi, 1), "lectura_rsi": lectura_rsi,
        "macd": _r(linea, 3), "macd_senal": _r(senal, 3), "macd_histograma": _r(hist, 3),
        "volatilidad_anual_pct": _r(volatilidad_anual(precios), 1),
        "rend_1m_pct": _r(rendimiento(precios, 21), 1), "rend_3m_pct": _r(rendimiento(precios, 63), 1),
        "rend_6m_pct": _r(rendimiento(precios, 126), 1),
        "rend_1a_pct": _r(rendimiento(precios, len(precios) - 1), 1) if len(precios) > 1 else None,
        "caida_maxima_pct": _r(caida_maxima(precios), 1),
        "tendencia": tendencia, "dias_historico": len(precios),
    }


CONSENSO = {"strong_buy": "compra fuerte", "buy": "compra", "hold": "mantener", "underperform": "bajo desempeño",
            "sell": "venta", "strong_sell": "venta fuerte", "none": None}


def bloque_valuacion(f):
    precio, objetivo = a_numero(f.get("precio")), a_numero(f.get("precio_objetivo"))
    pe = a_numero(f.get("pe_ratio"))
    peg = a_numero(f.get("peg"))
    potencial = None if None in (precio, objetivo) or not precio else round((objetivo / precio - 1) * 100, 1)
    if peg is None or peg <= 0:
        lectura_peg = "⚪ sin dato"
    elif peg < 1:
        lectura_peg = "🟢 PEG < 1 (barata vs. su crecimiento)"
    elif peg <= 2:
        lectura_peg = "🟡 PEG 1-2 (razonable)"
    else:
        lectura_peg = "🔴 PEG > 2 (cara vs. su crecimiento)"
    return {
        "pe_ratio": _r(pe), "pe_forward": _r(a_numero(f.get("pe_forward"))), "peg": _r(peg),
        "rendimiento_utilidades_pct": _r(_div(100, pe), 2) if pe and pe > 0 else None,
        "precio_valor_libros": _r(a_numero(f.get("precio_valor_libros"))),
        "precio_ventas": _r(a_numero(f.get("precio_ventas"))),
        "ev_ebitda": _r(a_numero(f.get("ev_ebitda"))),
        "valor_empresa_usd_m": _millones(a_numero(f.get("valor_empresa"))),
        "rendimiento_dividendo_pct": _r(a_numero(f.get("rendimiento_dividendo"))),   # Yahoo ya lo da en %
        "precio_objetivo": _r(objetivo), "potencial_vs_objetivo_pct": potencial,
        "consenso_analistas": CONSENSO.get(str(f.get("recomendacion")).lower(), f.get("recomendacion")), "num_analistas": f.get("num_analistas"),
        "lectura_peg": lectura_peg,
    }


BLOQUES = {"kpis": bloque_kpis, "fundamental": bloque_fundamental,
           "tecnico": bloque_tecnico, "valuacion": bloque_valuacion}


# ----------------------------------------------------------------------
# Presentación: etiqueta legible y formato de cada indicador (Telegram y PDF)
# ----------------------------------------------------------------------
ETIQUETAS = {
    "kpis": [
        ("precio", "Precio", "usd"), ("cambio_pct", "Cambio en el día", "pct"),
        ("cap_mercado_usd_m", "Capitalización", "usd_m"), ("volumen", "Volumen", "entero"),
        ("volumen_vs_promedio", "Volumen vs. promedio", "veces"),
        ("max_52s", "Máximo 52 semanas", "usd"), ("min_52s", "Mínimo 52 semanas", "usd"),
        ("posicion_rango_52s_pct", "Posición en rango 52s", "pct"),
        ("beta", "Beta", "num"), ("semaforo_beta", "Semáforo de riesgo", "texto"),
    ],
    "fundamental": [
        ("ingresos_usd_m", "Ingresos (12m)", "usd_m"),
        ("crecimiento_ingresos_pct", "Crecimiento ingresos (a/a)", "pct"),
        ("crecimiento_utilidad_pct", "Crecimiento utilidad (a/a)", "pct"),
        ("margen_bruto_pct", "Margen bruto", "pct"), ("margen_operativo_pct", "Margen operativo", "pct"),
        ("margen_neto_pct", "Margen neto", "pct"), ("roe_pct", "ROE", "pct"), ("roa_pct", "ROA", "pct"),
        ("deuda_capital_veces", "Deuda / Capital", "veces"), ("razon_circulante", "Razón circulante", "veces"),
        ("flujo_libre_usd_m", "Flujo libre de efectivo", "usd_m"), ("ebitda_usd_m", "EBITDA", "usd_m"),
        ("eps", "Utilidad por acción (EPS)", "usd"),
        ("semaforo_rentabilidad", "Semáforo rentabilidad", "texto"),
        ("semaforo_deuda", "Semáforo deuda", "texto"),
    ],
    "tecnico": [
        ("precio_ultimo", "Último cierre", "usd"), ("sma20", "Media móvil 20 días", "usd"),
        ("sma50", "Media móvil 50 días", "usd"), ("sma200", "Media móvil 200 días", "usd"),
        ("tendencia", "Tendencia", "texto"), ("rsi14", "RSI (14)", "num"),
        ("lectura_rsi", "Lectura RSI", "texto"), ("macd", "MACD", "num"),
        ("macd_senal", "Señal MACD", "num"), ("macd_histograma", "Histograma MACD", "num"),
        ("volatilidad_anual_pct", "Volatilidad anualizada", "pct"),
        ("rend_1m_pct", "Rendimiento 1 mes", "pct"), ("rend_3m_pct", "Rendimiento 3 meses", "pct"),
        ("rend_6m_pct", "Rendimiento 6 meses", "pct"), ("rend_1a_pct", "Rendimiento 1 año", "pct"),
        ("caida_maxima_pct", "Caída máxima (1 año)", "pct"),
    ],
    "valuacion": [
        ("pe_ratio", "P/E (12m)", "veces"), ("pe_forward", "P/E estimado", "veces"),
        ("peg", "PEG", "num"), ("lectura_peg", "Lectura PEG", "texto"),
        ("rendimiento_utilidades_pct", "Rendimiento de utilidades (1/PE)", "pct"),
        ("precio_valor_libros", "Precio / Valor en libros", "veces"),
        ("precio_ventas", "Precio / Ventas", "veces"), ("ev_ebitda", "EV / EBITDA", "veces"),
        ("valor_empresa_usd_m", "Valor empresa (EV)", "usd_m"),
        ("rendimiento_dividendo_pct", "Rendimiento por dividendo", "pct"),
        ("precio_objetivo", "Precio objetivo (consenso)", "usd"),
        ("potencial_vs_objetivo_pct", "Potencial vs. objetivo", "pct"),
        ("consenso_analistas", "Consenso analistas", "texto"), ("num_analistas", "Núm. de analistas", "texto"),
    ],
}


def formatear(valor, formato):
    if valor is None or valor == "":
        return "n/d"
    if formato == "texto":
        return str(valor)
    if formato == "usd":
        return f"{valor:,.2f} USD"
    if formato == "usd_m":
        return f"{valor:,.1f} USD M"
    if formato == "pct":
        return f"{valor:.1f} %"
    if formato == "veces":
        return f"{valor:,.2f}x"
    if formato == "entero":
        return f"{valor:,.0f}"
    return f"{valor:,.2f}"


def filas(seccion, datos):
    """[(etiqueta, valor formateado), ...] de un bloque, listo para Telegram o el PDF."""
    return [(etiqueta, formatear(datos.get(clave), fmt)) for clave, etiqueta, fmt in ETIQUETAS[seccion]]


def calcular_todo(ficha):
    """Calcula los 4 bloques. Mantiene en la raíz las claves de la versión anterior (compatibilidad)."""
    resultado = {nombre: funcion(ficha) for nombre, funcion in BLOQUES.items()}
    k = resultado["kpis"]
    resultado.update({
        "posicion_rango_52s_pct": k["posicion_rango_52s_pct"], "semaforo_beta": k["semaforo_beta"],
        "beta": k["beta"], "pe_ratio": resultado["valuacion"]["pe_ratio"], "cambio_pct": k["cambio_pct"],
    })
    return resultado
