# Mesa Financiera en Telegram 📊🤖

Actividad del diplomado · **Dra. Elda C. Morales**

Un ecosistema de **tres agentes de IA** que trabajan en cadena: el resultado de uno es la entrada del siguiente.
Tú das la orden desde **Telegram**, **Batuta** (el orquestador) dirige y tres especialistas hacen el trabajo:

| Agente | Personalidad | Qué hace |
|---|---|---|
| **Iris** · La Recolectora | Curiosa y meticulosa; jamás inventa un dato | Consulta datos reales de **Yahoo Finance** (yfinance, sin llave) |
| **Euler** · El Analista | Riguroso con los números | Python calcula KPIs, fundamental, técnico y valuación; Claude interpreta |
| **Vera** · La Comunicadora | Clara, breve y honesta | Redacta la nota para Telegram y el **reporte PDF** (paleta fría) |

```
Tú en Telegram: /menu AAPL
        │
        ▼
 Batuta · Orquestador (mesa/pipeline.py)
        │
        ├─► Iris  · Recolectora ── consulta Yahoo Finance (yfinance) ─► ficha JSON + precios 1 año
        ├─► Euler · Analista ───── Python calcula, Claude interpreta ─► análisis JSON (4 bloques)
        └─► Vera  · Comunicadora ─ redacta la nota y el PDF ─────────► mensaje / documento en Telegram
```

## Menú de Telegram

Escribe `/menu AAPL` y el bot responde con botones:

| Botón | Comando directo | Qué muestra |
|---|---|---|
| 1️⃣ KPIs | `/kpis AAPL` | Precio, cambio del día, capitalización (USD M), volumen, rango 52 semanas, beta |
| 2️⃣ Fundamental | `/fundamental AAPL` | Ingresos, crecimiento, márgenes, ROE/ROA, deuda/capital, liquidez, flujo libre |
| 3️⃣ Técnico | `/tecnico AAPL` | Medias móviles 20/50/200, tendencia, RSI(14), MACD, volatilidad, rendimientos, caída máxima |
| 4️⃣ Valuación | `/valuacion AAPL` | P/E, P/E estimado, PEG, P/B, P/S, EV/EBITDA, dividendo, precio objetivo y potencial |
| 🧠 Completo | `/analiza AAPL` | Las 4 secciones interpretadas por Euler y redactadas por Vera |
| 📄 PDF | `/pdf AAPL` | Reporte PDF con gráfica de precio, tablas y lectura de cada sección |

Atajo: escribe el número y el ticker (`3 MSFT`). Los comandos aparecen también en el botón **Menú** de Telegram.

**¿Qué tan rápido responde?** Con Colab o `python bot_continuo.py`, al instante. Con GitHub Actions, cada revisión
programada (cada 10 minutos) atiende lo pendiente y luego **se queda escuchando 8 minutos**: si pulsas un botón
en ese lapso, la respuesta llega en segundos; si no, en la siguiente revisión.

## Paso cero: crea tu propia copia

👉 **[Usar esta plantilla](https://github.com/new?template_owner=eldamorales&template_name=mesa-financiera-telegram)**
(o el botón verde **Use this template → Create a new repository**). Elige tu usuario, visibilidad **Public** y pulsa *Create repository*.

Tu copia incluye todo, también la carpeta oculta `.github` con las automatizaciones. Ahí guardarás tus llaves y tus cambios.

## Elige tu ruta

| Ruta | Cómo empezar | ¿Computadora encendida? |
|---|---|---|
| **A · Google Colab** | [Abrir el notebook en Colab](https://colab.research.google.com/github/oskareskobar-hub/Mesa_Financiera/blob/main/notebook/Mesa_Financiera_Telegram.ipynb) | Sí, con la pestaña abierta |
| **B · GitHub Actions** | En tu copia: Settings → Secrets → Actions, y luego Actions → *mesa-financiera* → Run workflow | **No** |
| **C · Claude Code** | claude.ai/code con tu copia, o `claude` en la terminal | No, en la versión web |
| **D · Codex** | Codex en la nube o la CLI; lee `AGENTS.md` | No, en la nube |
| **E · Codespaces o clonar** | En tu copia: **Code → Codespaces → Create codespace on main** | Codespaces: no, mientras lo usas |

Las instrucciones paso a paso están en [`docs/`](docs/): Guía del estudiante y Guía del docente con rúbrica.

## Empezar en 1 minuto, sin llaves
```bash
pip install -r requirements.txt pytest
pytest -q                               # 44 passed
python analizar.py AAPL --simulacion    # la cadena completa con datos ficticios
python analizar.py AAPL --simulacion --seccion tecnico   # una sola opción del menú
python analizar.py AAPL --simulacion --pdf               # reporte PDF en salidas/
```

## Clonar en tu computadora (Ruta E)
```bash
git clone https://github.com/TU_USUARIO/mesa-financiera-telegram.git
cd mesa-financiera-telegram
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest
cp .env.example .env                                   # abre .env y pega tus llaves
```

## Llaves necesarias para el modo real
| Secreto | Dónde se obtiene |
|---|---|
| `TELEGRAM_BOT_TOKEN` | @BotFather en Telegram |
| `TELEGRAM_CHAT_ID` | `python obtener_chat_id.py` |
| `ANTHROPIC_API_KEY` | Claude Console (la entrega la docente) |

Los datos de mercado vienen de Yahoo Finance mediante `yfinance` y **no necesitan llave**.
Yahoo no tiene un API oficial: si limita las consultas, Iris usa datos DEMO y lo avisa.

Dónde guardarlas, según la ruta: **Colab** → panel 🔑 · **Actions** → Settings → Secrets and variables → Actions ·
**Codespaces** → tu perfil → Settings → Codespaces → Codespaces secrets · **Tu computadora** → archivo `.env`.
Nunca las escribas en el código ni las subas a GitHub.

> Material educativo. Las notas que generan los agentes **no son recomendaciones de inversión**.
