"""Interpreta lo que el alumno escribe (o pulsa) en Telegram. Lo comparten el bot continuo y GitHub Actions.

Opciones del menú:
  /menu AAPL        → botones  1️⃣ KPIs · 2️⃣ Fundamental · 3️⃣ Técnico · 4️⃣ Valuación · 📄 PDF · 🧠 Completo
  /kpis AAPL        → 1. KPIs            (también: "1 AAPL")
  /fundamental AAPL → 2. Fundamental     (también: "2 AAPL")
  /tecnico AAPL     → 3. Técnico         (también: "3 AAPL")
  /valuacion AAPL   → 4. Valuación       (también: "4 AAPL")
  /analiza AAPL     → análisis completo de los 3 agentes
  /pdf AAPL         → reporte PDF completo (paleta de colores fríos)
"""
from .pipeline import normalizar_ticker, pipeline
from .telegram_io import chat_autorizado, enviar, enviar_documento, responder_boton

AYUDA = ("🤖 Mesa Financiera · Batuta dirige: Iris (Yahoo Finance) → Euler (análisis) → Vera (nota)\n\n"
         "Menú de opciones (agrega el ticker):\n"
         "/menu AAPL → botones con las 4 opciones\n"
         "1️⃣ /kpis AAPL\n"
         "2️⃣ /fundamental AAPL\n"
         "3️⃣ /tecnico AAPL\n"
         "4️⃣ /valuacion AAPL\n"
         "🧠 /analiza AAPL → análisis completo\n"
         "📄 /pdf AAPL → reporte PDF\n\n"
         "Atajo: escribe el número y el ticker, por ejemplo: 3 MSFT")

# palabra o número → acción
ACCIONES = {
    "kpis": "kpis", "kpi": "kpis", "1": "kpis",
    "fundamental": "fundamental", "2": "fundamental",
    "tecnico": "tecnico", "técnico": "tecnico", "3": "tecnico",
    "valuacion": "valuacion", "valuación": "valuacion", "4": "valuacion",
    "analiza": "analiza", "completo": "analiza",
    "pdf": "pdf", "reporte": "pdf",
    "menu": "menu", "menú": "menu", "start": "menu",
    "ayuda": "ayuda", "help": "ayuda",
}


def teclado_menu(ticker):
    """Botones que aparecen SIEMPRE al final de cada reporte, para elegir qué hacer después."""
    return [[("1️⃣ KPIs", f"kpis|{ticker}"), ("2️⃣ Fundamental", f"fundamental|{ticker}")],
            [("3️⃣ Técnico", f"tecnico|{ticker}"), ("4️⃣ Valuación", f"valuacion|{ticker}")],
            [("🧠 Completo", f"analiza|{ticker}"), ("📄 PDF", f"pdf|{ticker}")]]


def interpretar(texto):
    """'/tecnico@MiBot msft' → ('tecnico', 'msft').  'hola' → (None, '')."""
    partes = (texto or "").strip().split()
    if not partes:
        return None, ""
    palabra = partes[0].lower().lstrip("/").split("@")[0]
    return ACCIONES.get(palabra), (partes[1] if len(partes) > 1 else "")


def es_analisis(texto):
    return interpretar(texto)[0] == "analiza"


def ejecutar(chat_id, accion, ticker):
    """Corre la acción pedida y responde en el chat. Devuelve el resultado del pipeline (o None)."""
    if accion == "ayuda" or accion is None:
        enviar(chat_id, AYUDA)
        return None
    if accion == "menu":
        if not ticker:
            enviar(chat_id, "📋 Escribe el ticker con el menú, por ejemplo: /menu AAPL\n\n" + AYUDA)
            return None
        enviar(chat_id, f"📋 Menú para {ticker}. Elige una opción:", teclado=teclado_menu(ticker))
        return None

    avisar = lambda t: enviar(chat_id, t)  # noqa: E731
    if accion == "pdf":
        resultado = pipeline(ticker, avisar=avisar, pdf=True)
        enviar(chat_id, resultado["entrega_3_nota"])
        enviar_documento(chat_id, resultado["pdf"], f"📄 Reporte financiero de {ticker} · Mesa Financiera\n"
                                                     "¿Qué quieres hacer ahora?", teclado=teclado_menu(ticker))
    else:
        resultado = pipeline(ticker, avisar=avisar, seccion=None if accion == "analiza" else accion)
        enviar(chat_id, resultado["entrega_3_nota"], teclado=teclado_menu(ticker))
    return resultado


def _proteger(chat_id, accion, ticker_texto):
    try:
        ticker = normalizar_ticker(ticker_texto) if ticker_texto else ""
    except ValueError:
        enviar(chat_id, "Escribe un ticker válido. Ejemplo: /kpis MSFT")
        return None
    if accion not in (None, "ayuda", "menu") and not ticker:
        enviar(chat_id, f"Falta el ticker. Ejemplo: /{accion} AAPL")
        return None
    try:
        return ejecutar(chat_id, accion, ticker)
    except Exception as error:
        enviar(chat_id, f"⚠️ No pude completar la solicitud ({type(error).__name__}). "
                        "Revisa llaves y saldo, o intenta en unos minutos.",
               teclado=teclado_menu(ticker) if ticker else None)
        raise


def atender(mensaje):
    """Procesa un mensaje de texto de Telegram. Devuelve el resultado del pipeline o None."""
    chat_id = mensaje["chat"]["id"]
    if not chat_autorizado(chat_id):
        enviar(chat_id, "Este bot es privado.")
        return None
    accion, ticker = interpretar(mensaje.get("text"))
    return _proteger(chat_id, accion, ticker)


def atender_boton(boton):
    """Procesa la pulsación de un botón del menú (callback_query)."""
    chat_id = boton["message"]["chat"]["id"]
    responder_boton(boton["id"])
    if not chat_autorizado(chat_id):
        return None
    accion, _, ticker = (boton.get("data") or "").partition("|")
    return _proteger(chat_id, ACCIONES.get(accion), ticker)


def atender_actualizacion(actualizacion):
    """Punto de entrada único: mensaje de texto o botón pulsado."""
    if "callback_query" in actualizacion:
        return atender_boton(actualizacion["callback_query"])
    if "message" in actualizacion:
        return atender(actualizacion["message"])
    return None
