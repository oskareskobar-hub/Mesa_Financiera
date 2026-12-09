"""Los tres agentes de la Mesa Financiera.

  Iris  · La Recolectora  (Agente 1) → consulta Yahoo Finance (yfinance) y entrega una FICHA (JSON)
  Euler · El Analista     (Agente 2) → recibe la ficha, Python calcula 4 bloques y Claude interpreta → ANÁLISIS
  Vera  · La Comunicadora (Agente 3) → recibe el análisis y redacta la NOTA final para Telegram
  (Batuta, el orquestador que los dirige, vive en mesa/pipeline.py)

Regla de oro: los números los calcula el código; la IA solo interpreta.
"""
import json

from . import config
from .datos_yahoo import DATOS_DEMO, historico_demo, obtener_ficha_yahoo
from .indicadores import SECCIONES, a_numero, calcular_todo, filas  # noqa: F401  (a_numero se reexporta)

DESCARGO = "Nota educativa, no es recomendación de inversión."
FIRMA_VERA = "✍️ Vera · Comunicadora"
FUENTE_REAL = "Yahoo Finance (yfinance)"

# ----------------------------------------------------------------------
# Conexión con Claude (solo se usa fuera del modo simulación)
# ----------------------------------------------------------------------
_cliente = None


def _cliente_claude():
    global _cliente
    if _cliente is None:
        import anthropic
        _cliente = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    return _cliente


def llamar_claude(system, mensaje, max_tokens=900):
    """Envía un mensaje a Claude y devuelve el texto de la respuesta."""
    respuesta = _cliente_claude().messages.create(
        model=config.MODELO, max_tokens=max_tokens, system=system,
        messages=[{"role": "user", "content": mensaje}])
    return "".join(b.text for b in respuesta.content if b.type == "text").strip()


def extraer_json(texto):
    """Recupera el objeto JSON de un texto (a veces el modelo agrega palabras alrededor)."""
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fin <= inicio:
        raise ValueError("El agente no devolvió JSON")
    return json.loads(texto[inicio:fin + 1])


# ----------------------------------------------------------------------
# IRIS · La Recolectora (Agente 1) · Yahoo Finance
# ----------------------------------------------------------------------
def ficha_demo(ticker, motivo):
    historico = historico_demo()
    cierres = historico["cierres"]
    ficha = {"ticker": ticker, **DATOS_DEMO, "historico": historico,
             "precio": cierres[-1], "cierre_anterior": cierres[-2],
             "max_52s": max(cierres), "min_52s": min(cierres), "fecha_dato": "dato ficticio"}
    ficha["fuente"] = f"DATOS DEMO, no son reales ({motivo})"
    return ficha


def agente_recolector(ticker):
    """Devuelve (ficha, consultas_realizadas)."""
    if config.MODO_SIMULACION:
        return ficha_demo(ticker, "modo simulación"), []
    try:
        ficha = obtener_ficha_yahoo(ticker)
        ficha["ticker"] = ticker
        ficha["fuente"] = FUENTE_REAL
        return ficha, ["yfinance.info", "yfinance.history(1y)"]
    except Exception as error:                     # sin red, ticker inexistente o Yahoo saturado
        return ficha_demo(ticker, f"Yahoo Finance no disponible: {type(error).__name__}"), []


def ficha_resumida(ficha):
    """La ficha sin el histórico diario (para mostrarla en Telegram y enviarla a Claude)."""
    resumen = {k: v for k, v in ficha.items() if k != "historico"}
    historico = ficha.get("historico") or {}
    resumen["historico"] = f"{len(historico.get('cierres', []))} cierres diarios (1 año)"
    return resumen


# ----------------------------------------------------------------------
# EULER · El Analista (Agente 2)
# ----------------------------------------------------------------------
def calcular_indicadores(ficha):
    """Cálculos deterministas (la IA no hace aritmética). Ver mesa/indicadores.py."""
    return calcular_todo(ficha)


PROMPT_ANALISTA = """Eres Euler, el Analista (Agente 2). Recibes la ficha de Iris y unos indicadores YA calculados.
Tu personalidad: riguroso con los números y paciente para explicarlos.
NO recalcules ni cambies cifras. Interprétalas para un principiante, en español.
Responde SOLO con JSON con estas claves (omite las que no se te pidan):
  kpis (1-2 frases: precio, rango de 52 semanas y riesgo/beta),
  fundamental (1-2 frases: crecimiento, márgenes, rentabilidad y deuda),
  tecnico (1-2 frases: tendencia con medias móviles, RSI y MACD),
  valuacion (1-2 frases: múltiplos, aclarando que se comparan contra el sector, y precio objetivo),
  pregunta_para_investigar (1 pregunta que el alumno debería investigar)"""


def lectura_simulada(ind, secciones=tuple(SECCIONES)):
    k, f, t, v = ind["kpis"], ind["fundamental"], ind["tecnico"], ind["valuacion"]
    pos = k["posicion_rango_52s_pct"]
    textos = {
        "kpis": ("No hay datos suficientes para ubicar el precio en su rango anual." if pos is None else
                 f"El precio está al {pos} % de su rango de 52 semanas (0 % = mínimo, 100 % = máximo). "
                 f"Riesgo: {k['semaforo_beta']}."),
        "fundamental": f"Rentabilidad: {f['semaforo_rentabilidad']}; endeudamiento: {f['semaforo_deuda']}. "
                       "Compara estos márgenes contra empresas del mismo sector.",
        "tecnico": f"Tendencia {t['tendencia']}; RSI {t['lectura_rsi']}. "
                   "El análisis técnico describe el pasado, no garantiza el futuro.",
        "valuacion": f"{v['lectura_peg']}. El P/E solo se interpreta comparándolo con empresas del mismo sector.",
    }
    lectura = {s: textos[s] for s in secciones}
    lectura["pregunta_para_investigar"] = "¿Cuál es el P/E promedio del sector de esta empresa?"
    # Claves de la versión anterior (las usa la nota simulada)
    lectura["lectura_precio"] = textos["kpis"] if "kpis" in lectura else ""
    return lectura


def agente_analista(ficha, secciones=tuple(SECCIONES)):
    """Calcula los 4 bloques e interpreta solo las secciones pedidas (ahorra tokens)."""
    indicadores = calcular_indicadores(ficha)
    if config.MODO_SIMULACION:
        lectura = lectura_simulada(indicadores, secciones)
    else:
        entrada = json.dumps({"ficha": ficha_resumida(ficha),
                              "indicadores": {s: indicadores[s] for s in secciones},
                              "secciones_a_interpretar": list(secciones)}, ensure_ascii=False)
        texto = llamar_claude(PROMPT_ANALISTA, entrada)
        try:
            lectura = extraer_json(texto)
        except ValueError:
            lectura = {secciones[0]: texto[:400]}
    return {"ficha": ficha, "indicadores": indicadores, "lectura": lectura, "secciones": list(secciones)}


# ----------------------------------------------------------------------
# VERA · La Comunicadora (Agente 3)
# ----------------------------------------------------------------------
PROMPT_COMUNICADOR = f"""Eres Vera, la Comunicadora (Agente 3). Con el análisis de Euler, redacta una nota para Telegram.
Tu personalidad: clara, breve y honesta sobre los límites del análisis.
- Máximo 1200 caracteres, español claro, 3 a 6 emojis como máximo.
- Estructura: título con ticker · KPIs · fundamental · técnico · valuación · pregunta para investigar.
- Cifras monetarias grandes en millones de USD (USD M). Usa solo las cifras recibidas.
- Si la fuente dice DEMO, adviértelo en la primera línea.
- Cierra SIEMPRE con: "{DESCARGO}"
Texto plano, sin Markdown."""


def _encabezado(analisis):
    f = analisis["ficha"]
    aviso = f"⚠️ {f['fuente']}\n" if "DEMO" in str(f.get("fuente")) else ""
    return f"{FIRMA_VERA}\n{aviso}📊 {f['ticker']} · {f.get('nombre') or ''}\nFuente: {f.get('fuente')}\n"


def nota_seccion(analisis, seccion):
    """Nota de una sola opción del menú (KPIs, Fundamental, Técnico o Valuación). Sin costo de IA extra."""
    datos = analisis["indicadores"][seccion]
    lineas = [f"• {etiqueta}: {valor}" for etiqueta, valor in filas(seccion, datos)]
    lectura = analisis["lectura"].get(seccion, "")
    return (_encabezado(analisis) + f"\n{SECCIONES[seccion].upper()}\n" + "\n".join(lineas)
            + (f"\n\n🧮 Euler: {lectura}" if lectura else "") + f"\n\n{DESCARGO}")


def nota_simulada(analisis):
    f, ind, lec = analisis["ficha"], analisis["indicadores"], analisis["lectura"]
    k = ind["kpis"]
    partes = [_encabezado(analisis).rstrip(),
              f"Precio: {f['precio']} USD ({k['cambio_pct']} % en el día)",
              f"Riesgo: {k['semaforo_beta']} (beta {k['beta']})"]
    partes += [f"{SECCIONES[s]}: {lec[s]}" for s in SECCIONES if lec.get(s)]
    partes.append(f"🔎 {lec.get('pregunta_para_investigar', '')}")
    return "\n".join(partes) + f"\n\n{DESCARGO}"


def agente_comunicador(analisis):
    if config.MODO_SIMULACION:
        return nota_simulada(analisis)
    entrada = {"ficha": ficha_resumida(analisis["ficha"]), "indicadores": analisis["indicadores"],
               "lectura": analisis["lectura"]}
    texto = llamar_claude(PROMPT_COMUNICADOR, json.dumps(entrada, ensure_ascii=False), max_tokens=700)
    if DESCARGO not in texto:                      # garantía aunque el modelo lo olvide
        texto += f"\n\n{DESCARGO}"
    return f"{FIRMA_VERA}\n{texto}"
