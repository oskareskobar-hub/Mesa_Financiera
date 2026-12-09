"""Genera notebook/Mesa_Financiera_Telegram.ipynb a partir de los módulos de mesa/.

Cada celda %%writefile copia un archivo de mesa/, así el notebook de Colab nunca se desfasa del código.
Uso (después de cambiar algo en mesa/):  python scripts/generar_notebook.py
"""
import json
import os
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def leer(rel):
    return open(os.path.join(REPO, rel), encoding="utf-8").read()

celdas = []
def md(texto): celdas.append({"cell_type": "markdown", "metadata": {}, "source": texto.strip("\n")})
def code(texto): celdas.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": texto.strip("\n")})
def modulo(rel): code(f"%%writefile {rel}\n" + leer(rel).rstrip("\n"))

md("""
# 📊🤖 Mesa Financiera en Telegram — Ruta A (Google Colab)
**Dra. Elda C. Morales · Actividad para principiantes**

Construirás un ecosistema de **3 agentes** que trabajan en cadena, dirigidos por **Batuta**, el orquestador:

| Agente | Recibe | Hace | Entrega |
|---|---|---|---|
| 🛰️ **Iris · La Recolectora** (Agente 1) | Ticker que escribes en Telegram | Consulta datos reales de **Yahoo Finance** (librería `yfinance`, sin llave) | Ficha JSON + precios de 1 año |
| 🧮 **Euler · El Analista** (Agente 2) | La ficha de Iris | Python **calcula** 4 bloques (KPIs, fundamental, técnico, valuación); Claude los **interpreta** | Análisis JSON |
| ✍️ **Vera · La Comunicadora** (Agente 3) | El análisis de Euler | Redacta la nota y el **reporte PDF** (paleta de colores fríos) | Mensaje / documento en Telegram |

**Menú de Telegram:** `/menu AAPL` muestra botones **1️⃣ KPIs · 2️⃣ Fundamental · 3️⃣ Técnico · 4️⃣ Valuación** (más 🧠 Completo y 📄 PDF).

**Cómo usar este notebook:** ejecuta las celdas en orden con ▶ (o `Shift + Enter`). Después de cada celda revisa el apartado *"Deberías ver"*.
Las celdas que empiezan con `%%writefile` guardan el código de cada agente en la carpeta `mesa/` (el mismo código del repositorio).

> 💡 ¿Aún no tienes la llave de Claude? Deja `MODO_SIMULACION = True` en la celda 2: todo funciona con datos ficticios.
""")

md("""
## Celda 1 · Instalar librerías
**Deberías ver:** la celda termina sin errores en rojo (puede tardar unos 30 segundos).
""")
code("!pip install -q anthropic requests python-dotenv yfinance reportlab matplotlib\n!mkdir -p mesa salidas")

md("""
## Celda 2 · Configuración y llaves
Las llaves **nunca** se escriben en el código. Guárdalas en el panel **🔑 Secretos** (barra izquierda de Colab) → *Add new secret*, con estos nombres exactos y el interruptor **Notebook access** encendido:

`TELEGRAM_BOT_TOKEN` · `TELEGRAM_CHAT_ID` · `ANTHROPIC_API_KEY`

Yahoo Finance **no necesita llave**.

**Deberías ver:** una tabla con ✅ en cada llave configurada y el modo (SIMULACIÓN o REAL).
""")
code('''
import os

MODO_SIMULACION = True        # ← cámbialo a False cuando tengas tu llave de Claude
MODO_CLASE      = True        # True = el bot muestra cada entrega entre agentes
MODELO          = "claude-haiku-5-5"

def leer_secreto(nombre):
    """Lee un secreto de Colab (o de una variable de entorno fuera de Colab)."""
    try:
        from google.colab import userdata
        return (userdata.get(nombre) or "").strip()
    except Exception:
        return os.environ.get(nombre, "").strip()

for nombre in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "ANTHROPIC_API_KEY"):
    valor = leer_secreto(nombre)
    if valor:
        os.environ[nombre] = valor                     # el paquete mesa/ las lee de aquí
    print(f"{nombre:<22} {'✅ configurada' if valor else '⬜ vacía'}")   # nunca se imprime el valor

os.environ["MODO_SIMULACION"] = "1" if MODO_SIMULACION else "0"
os.environ["MODO_CLASE"] = "1" if MODO_CLASE else "0"
os.environ["MODELO"] = MODELO
if not MODO_SIMULACION and not os.environ.get("ANTHROPIC_API_KEY"):
    print("⚠️ Falta ANTHROPIC_API_KEY: el sistema usará el MODO SIMULACIÓN.")
print("Modo:", "SIMULACIÓN (datos ficticios)" if MODO_SIMULACION else "REAL (Yahoo Finance + Claude)")
''')

md("""
## Celda 3 · Configuración del paquete
Guarda `mesa/config.py`: lee las llaves desde las variables de entorno de la celda 2.

**Deberías ver:** `Writing mesa/config.py` (o `Overwriting` si la ejecutas otra vez).
""")
code("%%writefile mesa/__init__.py\n" + leer("mesa/__init__.py").rstrip("\n"))
modulo("mesa/config.py")

md("""
## Celda 4 · 🛰️ Iris, la Recolectora (Agente 1) · Yahoo Finance
Curiosa y meticulosa: consulta Yahoo Finance con `yfinance` (cotización, datos de la empresa, estados financieros resumidos y precios de 1 año).
Si Yahoo no responde o el ticker no existe, usa datos DEMO y lo avisa, para que la clase no se detenga.

**Deberías ver:** `Writing mesa/datos_yahoo.py`.
""")
modulo("mesa/datos_yahoo.py")

md("""
## Celda 5 · 🧮 Euler, el Analista (Agente 2) · los 4 bloques
**Regla de oro:** los números los calcula el código; la IA solo interpreta.

| Bloque | Ejemplos de cálculo |
|---|---|
| 1. KPIs | Posición en el rango de 52 semanas $P_{52} = \\dfrac{P_t - P_{\\min}}{P_{\\max} - P_{\\min}} \\times 100$ · semáforo de beta 🟢 β < 0.8 · 🟡 0.8–1.2 · 🔴 > 1.2 |
| 2. Fundamental | Márgenes, ROE/ROA, deuda/capital, razón circulante, flujo libre (USD M) |
| 3. Técnico | Medias móviles 20/50/200, RSI(14), MACD (12, 26, 9), volatilidad anualizada, caída máxima |
| 4. Valuación | P/E, PEG, P/B, P/S, EV/EBITDA, dividendo, potencial vs. precio objetivo |

**Deberías ver:** `Writing mesa/indicadores.py`.
""")
modulo("mesa/indicadores.py")

md("""
## Celda 6 · Los 3 agentes (Iris, Euler y Vera) con sus prompts
Aquí están las personalidades y los prompts. Vera cierra **siempre** con el descargo de responsabilidad.

**Deberías ver:** `Writing mesa/agentes.py`.
""")
modulo("mesa/agentes.py")

md("""
## Celda 7 · ✍️ Vera arma el reporte PDF (paleta de colores fríos)
Azul marino, acero, celeste, turquesa y hielo: portada con KPIs, gráfica de precio con medias móviles, las 4 secciones y la nota de Vera.

**Deberías ver:** `Writing mesa/reporte_pdf.py`.
""")
modulo("mesa/reporte_pdf.py")

md("""
## Celda 8 · 🎼 Batuta, el orquestador
Batuta decide el orden y **pasa el output de cada agente como input del siguiente**.

**Deberías ver:** `Writing mesa/pipeline.py`.
""")
modulo("mesa/pipeline.py")

md("""
## Celda 9 · Telegram: menú, botones y envío del PDF
`telegram_io.py` habla con la Bot API; `comandos.py` interpreta `/menu`, `/kpis`, `/fundamental`, `/tecnico`, `/valuacion`, `/analiza`, `/pdf` y los botones.

**Deberías ver:** `Writing mesa/telegram_io.py` y `Writing mesa/comandos.py`.
""")
modulo("mesa/telegram_io.py")
modulo("mesa/comandos.py")

md("""
## Celda 10 · Cargar el paquete y probar la cadena sin Telegram
**Deberías ver:** las entregas `1→2` y `2→3` y, al final, la nota con el descargo de responsabilidad.
En modo real, la ficha debe decir `"fuente": "Yahoo Finance (yfinance)"`. Toma **captura** de esta salida.
""")
code('''
import importlib, sys
for nombre in [m for m in list(sys.modules) if m == "mesa" or m.startswith("mesa.")]:
    del sys.modules[nombre]                      # recarga limpia si cambiaste algo arriba
from mesa import config
from mesa.pipeline import pipeline
print("Configuración:", config.resumen())

resultado = pipeline("IBM")
print("\\n" + "=" * 60 + "\\nNOTA FINAL (Vera)\\n" + "=" * 60)
print(resultado["entrega_3_nota"])
''')

md("""
## Celda 11 · Una sola opción del menú
Cambia `SECCION` por `"kpis"`, `"fundamental"`, `"tecnico"` o `"valuacion"`.

**Deberías ver:** la tabla de indicadores de esa sección y la lectura de Euler.
""")
code('''
SECCION = "tecnico"
print(pipeline("MSFT", seccion=SECCION)["entrega_3_nota"])
''')

md("""
## Celda 12 · 📄 Reporte PDF
**Deberías ver:** la ruta del PDF y, en Colab, se descarga automáticamente.
""")
code('''
TICKER_PDF = "AAPL"
r = pipeline(TICKER_PDF, pdf=True)
print("📄 PDF:", r["pdf"])
try:
    from google.colab import files
    files.download(r["pdf"])
except ImportError:
    pass
''')

md("""
## Celda 13 · 📱 Telegram como centro de mando
Al ejecutar esta celda el bot queda **escuchando** y registra el botón **Menú** de Telegram. Escríbele `/menu AAPL` y pulsa los botones.

- Para apagarlo, pulsa ■ (detener) en la celda.
- Si cierras la pestaña, el bot se apaga. Para que funcione con la computadora apagada usa la **Ruta B (GitHub Actions)**.

**Deberías ver:** `✅ Bot @tu_bot escuchando` y, en Telegram, los mensajes de Batuta, Iris, Euler y Vera.
""")
code('''
import time
import requests
from mesa.comandos import atender_actualizacion
from mesa.telegram_io import configurar_menu, obtener_mensajes, preparar_polling, verificar_bot

def encender_bot():
    print(f"✅ Bot @{verificar_bot()} escuchando. Escríbele /menu AAPL. Pulsa ■ para apagarlo.")
    preparar_polling()
    configurar_menu()
    offset = None
    try:
        while True:
            try:
                for actualizacion in obtener_mensajes(offset=offset, espera=30):
                    offset = actualizacion["update_id"] + 1
                    try:
                        atender_actualizacion(actualizacion)
                    except Exception as error:
                        print(f"⚠️ {type(error).__name__}: {error}")
            except requests.RequestException as error:
                print("Conexión inestable, reintento en 5 s:", error)
                time.sleep(5)
    except KeyboardInterrupt:
        print("👋 Bot detenido.")

if config.TELEGRAM_BOT_TOKEN:
    encender_bot()
else:
    print("⬜ Falta TELEGRAM_BOT_TOKEN: crea tu bot con @BotFather y guárdalo en 🔑 Secretos.")
''')

md("""
## ✅ Lista de validación
- [ ] La celda 10 muestra las entregas 1→2 y 2→3.
- [ ] En modo real, la fuente dice **Yahoo Finance (yfinance)**.
- [ ] La celda 11 muestra una sola sección y la celda 12 descarga el PDF.
- [ ] En Telegram, `/menu AAPL` muestra los botones 1️⃣ KPIs · 2️⃣ Fundamental · 3️⃣ Técnico · 4️⃣ Valuación.
- [ ] `/pdf AAPL` envía la nota y el documento PDF.
- [ ] `/kpis AAPL;x` responde "Escribe un ticker válido".

> Material educativo de la Dra. Elda C. Morales. Las notas **no son recomendaciones de inversión**.
""")

def lineas(texto):
    partes = texto.split("\n")
    return [p + "\n" for p in partes[:-1]] + [partes[-1]]
for c in celdas:
    c["source"] = lineas(c["source"])

original = json.load(open(os.path.join(REPO, "notebook/Mesa_Financiera_Telegram.ipynb"), encoding="utf-8"))
nb = {"cells": celdas, "metadata": original.get("metadata", {}), "nbformat": 4, "nbformat_minor": original.get("nbformat_minor", 5)}
with open(os.path.join(REPO, "notebook/Mesa_Financiera_Telegram.ipynb"), "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
    f.write("\n")
print(len(celdas), "celdas")
