"""Comunicación con Telegram mediante la Bot API (solo peticiones HTTP, sin librerías extra)."""
import json
import os

import requests

from . import config

LIMITE_MENSAJE = 4000          # Telegram acepta hasta 4096 caracteres por mensaje


def _url(metodo):
    if not config.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Falta TELEGRAM_BOT_TOKEN (créalo con @BotFather).")
    return f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{metodo}"


# Menú azul de Telegram (botón "Menú" junto al cuadro de texto)
COMANDOS_MENU = [
    ("menu", "Menú con botones: 1 KPIs · 2 Fundamental · 3 Técnico · 4 Valuación"),
    ("kpis", "1. KPIs de mercado · ejemplo: /kpis AAPL"),
    ("fundamental", "2. Análisis fundamental · ejemplo: /fundamental AAPL"),
    ("tecnico", "3. Análisis técnico · ejemplo: /tecnico AAPL"),
    ("valuacion", "4. Valuación · ejemplo: /valuacion AAPL"),
    ("analiza", "Análisis completo de los 3 agentes · /analiza AAPL"),
    ("pdf", "Reporte PDF completo · ejemplo: /pdf AAPL"),
    ("ayuda", "Cómo usar la Mesa Financiera"),
]


def _revisar(respuesta, que):
    datos = respuesta.json()
    if not datos.get("ok"):
        raise RuntimeError(f"Telegram rechazó {que}: {datos.get('description')}")
    return datos


def _con_teclado(datos, teclado):
    """teclado = lista de filas de botones [(texto, callback_data), ...]; se agrega al mensaje si existe."""
    if teclado:
        datos["reply_markup"] = json.dumps({"inline_keyboard": [
            [{"text": t, "callback_data": d} for t, d in fila] for fila in teclado]})
    return datos


def enviar(chat_id, texto, teclado=None):
    """Envía texto, con botones debajo si se indica `teclado`."""
    datos = _con_teclado({"chat_id": chat_id, "text": texto[:LIMITE_MENSAJE]}, teclado)
    return _revisar(requests.post(_url("sendMessage"), data=datos, timeout=20), "el mensaje")


def enviar_documento(chat_id, ruta, leyenda="", teclado=None):
    """Envía un archivo (el reporte PDF) al chat, con botones debajo si se indica `teclado`."""
    datos = _con_teclado({"chat_id": chat_id, "caption": leyenda[:1000]}, teclado)
    with open(ruta, "rb") as archivo:
        respuesta = requests.post(_url("sendDocument"), data=datos,
                                  files={"document": (os.path.basename(ruta), archivo, "application/pdf")},
                                  timeout=60)
    return _revisar(respuesta, "el documento")


def responder_boton(callback_id, texto=""):
    """Quita el 'relojito' del botón que se pulsó."""
    requests.post(_url("answerCallbackQuery"), data={"callback_query_id": callback_id, "text": texto},
                  timeout=20)


def configurar_menu():
    """Registra los comandos en el botón 'Menú' de Telegram (se puede llamar las veces que sea)."""
    comandos = [{"command": c, "description": d} for c, d in COMANDOS_MENU]
    return _revisar(requests.post(_url("setMyCommands"), data={"commands": json.dumps(comandos)}, timeout=20),
                    "el menú de comandos")


def verificar_bot():
    """Devuelve el @usuario del bot o lanza un error claro si el token es inválido."""
    datos = requests.get(_url("getMe"), timeout=20).json()
    if not datos.get("ok"):
        raise RuntimeError("Token de Telegram inválido. Revísalo con @BotFather.")
    return datos["result"]["username"]


def preparar_polling():
    """Quita un webhook previo; si existe, getUpdates no funciona."""
    requests.get(_url("deleteWebhook"), timeout=20)


def obtener_mensajes(offset=None, espera=0):
    """Mensajes pendientes. Telegram los guarda hasta 24 h si nadie los lee."""
    parametros = {"timeout": espera, "allowed_updates": json.dumps(["message", "callback_query"])}
    if offset is not None:
        parametros["offset"] = offset
    datos = requests.get(_url("getUpdates"), params=parametros, timeout=espera + 15).json()
    if not datos.get("ok"):
        raise RuntimeError(f"getUpdates falló: {datos.get('description')}")
    return datos["result"]


def confirmar_leidos(ultimo_update_id):
    """Marca como leídos todos los mensajes hasta ese id, para no procesarlos dos veces."""
    obtener_mensajes(offset=ultimo_update_id + 1)


def chat_autorizado(chat_id):
    """Si TELEGRAM_CHAT_ID está configurado, solo ese chat puede usar el bot."""
    return not config.TELEGRAM_CHAT_ID or str(chat_id) == config.TELEGRAM_CHAT_ID
