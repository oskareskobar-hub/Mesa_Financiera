"""Revisión de mensajes de Telegram. Lo ejecuta GitHub Actions cada 10 minutos.

No necesita tu computadora encendida: lee los comandos (/menu, /kpis, /pdf…) y botones de Telegram,
corre la cadena de agentes para cada uno y responde.

Modo escucha (ESCUCHAR_MINUTOS > 0): después de atender lo pendiente, se queda escuchando unos minutos
y responde AL INSTANTE, igual que bot_continuo.py. Así los botones del menú no esperan 10 minutos.
  python revisar_telegram.py                       → revisa una vez y termina
  ESCUCHAR_MINUTOS=8 python revisar_telegram.py    → revisa y escucha 8 minutos
"""
import os
import sys
import time

import requests

from mesa import config
from mesa.comandos import atender_actualizacion
from mesa.telegram_io import (configurar_menu, confirmar_leidos, obtener_mensajes, preparar_polling,
                              verificar_bot)


def _atender(actualizacion):
    try:
        resultado = atender_actualizacion(actualizacion)
        if resultado:
            print(f"✅ {resultado['ticker']} ({resultado['seccion']}) atendido · evidencia: {resultado['archivo']}")
    except Exception as error:                               # un error no detiene a los demás
        print(f"⚠️ Error con el mensaje {actualizacion['update_id']}: {type(error).__name__}: {error}")


def escuchar(segundos, limite):
    """Responde al instante durante `segundos`. Atiende como máximo `limite` mensajes (cuida el saldo)."""
    fin, atendidos, offset = time.monotonic() + segundos, 0, None
    print(f"👂 Escuchando Telegram {segundos // 60} min (máximo {limite} mensajes)…")
    while atendidos < limite:
        restante = int(fin - time.monotonic())
        if restante <= 1:
            break
        try:
            nuevos = obtener_mensajes(offset=offset, espera=min(25, restante))
        except requests.RequestException as error:
            print("Conexión inestable, reintento en 5 s:", error)
            time.sleep(5)
            continue
        except RuntimeError as error:                       # p. ej. Colab o bot_continuo usan el mismo bot
            print(f"⚠️ Termino la escucha: {error}")
            break
        for actualizacion in nuevos[:limite - atendidos]:
            offset = actualizacion["update_id"] + 1
            atendidos += 1
            try:
                _atender(actualizacion)
            finally:
                confirmar_leidos(actualizacion["update_id"])  # nunca se procesa dos veces
    print(f"🔚 Fin de la escucha ({atendidos} mensaje(s) atendidos).")


def main(escuchar_segundos=None):
    print("Configuración:", config.resumen())
    if not config.TELEGRAM_BOT_TOKEN:
        # Copia de la plantilla sin Secrets: terminar en verde, sin correos de error cada 10 minutos.
        print("ℹ️ Sin TELEGRAM_BOT_TOKEN: nada que revisar. Agrega tus Secrets para activar el bot.")
        return
    try:
        print(f"Bot: @{verificar_bot()}")
    except RuntimeError as error:
        sys.exit(f"❌ {error}")
    if escuchar_segundos is None:
        escuchar_segundos = int(float(os.environ.get("ESCUCHAR_MINUTOS") or 0) * 60)

    preparar_polling()
    try:
        configurar_menu()                                     # botón "Menú" siempre actualizado
    except Exception as error:
        print(f"⚠️ No se pudo registrar el menú: {error}")

    pendientes = obtener_mensajes()
    if pendientes:
        lote = pendientes[:config.MAX_ANALISIS_POR_RUN]      # el resto queda para la siguiente revisión
        print(f"📬 {len(pendientes)} mensaje(s) pendiente(s); se atenderán {len(lote)} en esta revisión.")
        for actualizacion in lote:
            try:
                _atender(actualizacion)
            finally:
                confirmar_leidos(actualizacion["update_id"])  # nunca se procesa dos veces
    else:
        print("📭 No hay mensajes nuevos.")

    if escuchar_segundos > 0:
        escuchar(escuchar_segundos, config.MAX_MENSAJES_ESCUCHA)


if __name__ == "__main__":
    main()
