"""Pruebas en modo simulación: verifican la cadena sin llaves ni internet.  Ejecutar: pytest -q"""
import json
import os

import pytest

os.environ["MODO_SIMULACION"] = "1"

from mesa import agentes, config, pipeline as pl          # noqa: E402
from mesa import comandos                                  # noqa: E402


@pytest.fixture(autouse=True)
def simulacion(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "MODO_SIMULACION", True)
    monkeypatch.setattr(config, "CARPETA_SALIDAS", str(tmp_path))


def test_formula_posicion_rango_52_semanas():
    ind = agentes.calcular_indicadores({"precio": "250.5", "max_52s": "300", "min_52s": "200", "beta": "0.7"})
    assert ind["posicion_rango_52s_pct"] == 50.5          # (250.5-200)/(300-200)*100
    assert ind["semaforo_beta"].startswith("🟢")


@pytest.mark.parametrize("beta, color", [(0.5, "🟢"), (0.8, "🟡"), (1.2, "🟡"), (1.3, "🔴"), (None, "⚪")])
def test_semaforo_beta(beta, color):
    assert agentes.calcular_indicadores({"beta": beta})["semaforo_beta"].startswith(color)


def test_datos_faltantes_no_rompen_el_calculo():
    ind = agentes.calcular_indicadores({"precio": None, "max_52s": "100", "min_52s": "100"})
    assert ind["posicion_rango_52s_pct"] is None


def test_extraer_json_con_texto_alrededor():
    assert agentes.extraer_json('Aquí tienes: {"a": 1} listo')["a"] == 1
    with pytest.raises(ValueError):
        agentes.extraer_json("sin json")


@pytest.mark.parametrize("entrada, esperado", [(" aapl ", "AAPL"), ("brk.b", "BRK.B")])
def test_ticker_valido(entrada, esperado):
    assert pl.normalizar_ticker(entrada) == esperado


@pytest.mark.parametrize("entrada", ["", "AAPL; rm -rf", "ACCIONMUYLARGAXYZ"])
def test_ticker_invalido(entrada):
    with pytest.raises(ValueError):
        pl.normalizar_ticker(entrada)


def test_cadena_completa_output_es_input():
    avisos = []
    r = pl.pipeline("msft", avisar=avisos.append)
    assert r["entrega_2_analisis"]["ficha"] == r["entrega_1_ficha"]       # 1 → 2
    assert r["entrega_1_ficha"]["ticker"] in r["entrega_3_nota"]          # 2 → 3
    assert agentes.DESCARGO in r["entrega_3_nota"]
    assert any("Entrega 1→2" in a for a in avisos) and any("Entrega 2→3" in a for a in avisos)
    with open(r["archivo"], encoding="utf-8") as f:
        assert json.load(f)["ticker"] == "MSFT"


def test_yahoo_caido_usa_respaldo_demo(monkeypatch):
    monkeypatch.setattr(config, "MODO_SIMULACION", False)

    def falla(ticker):
        raise ConnectionError("sin red")
    monkeypatch.setattr(agentes, "obtener_ficha_yahoo", falla)
    ficha, consultas = agentes.agente_recolector("AAPL")
    assert "DEMO" in ficha["fuente"] and consultas == []


FICHA_YAHOO = {"nombre": "IBM", "sector": "Tech", "precio": 250.5, "cierre_anterior": 252.5,
               "pe_ratio": 40.1, "beta": 0.7, "max_52s": 300, "min_52s": 200, "margen_neto": 0.12,
               "deuda_capital": 220.0, "peg": 0.9, "precio_objetivo": 275.55,
               "historico": {"fechas": [f"2026-01-{i:02d}" for i in range(1, 31)],
                             "cierres": [240 + i * 0.5 for i in range(30)]}}


def test_agentes_reales_encadenan_con_yahoo_y_claude_simulados(monkeypatch):
    """Imita Yahoo Finance y Claude para revisar el camino 'real' sin internet ni llaves."""
    monkeypatch.setattr(config, "MODO_SIMULACION", False)
    monkeypatch.setattr(agentes, "obtener_ficha_yahoo", lambda t: dict(FICHA_YAHOO))

    def claude_falso(system, mensaje, max_tokens=900):
        if "Analista" in system:
            datos = json.loads(mensaje)
            assert datos["indicadores"]["kpis"]["posicion_rango_52s_pct"] == 50.5   # recibió la entrega 1
            assert "historico" in datos["ficha"]                                   # resumido, no 250 precios
            return ('{"kpis":"a","fundamental":"b","tecnico":"c","valuacion":"d",'
                    '"pregunta_para_investigar":"e"}')
        assert '"kpis": "a"' in mensaje                                            # recibió la entrega 2
        return "IBM: nota sin descargo"

    monkeypatch.setattr(agentes, "llamar_claude", claude_falso)
    r = pl.pipeline("IBM", avisar=lambda t: None)
    assert r["consultas_yahoo"] and r["entrega_1_ficha"]["fuente"] == agentes.FUENTE_REAL
    assert r["entrega_3_nota"].endswith(agentes.DESCARGO)                   # el descargo se garantiza


def test_bloques_fundamental_y_valuacion():
    ind = agentes.calcular_indicadores(FICHA_YAHOO)
    assert ind["kpis"]["cambio_pct"] == -0.79                               # 250.5/252.5 - 1
    assert ind["fundamental"]["margen_neto_pct"] == 12.0
    assert ind["fundamental"]["deuda_capital_veces"] == 2.2
    assert ind["fundamental"]["semaforo_deuda"].startswith("🔴")
    assert ind["valuacion"]["potencial_vs_objetivo_pct"] == 10.0             # 275.55/250.5 - 1
    assert ind["valuacion"]["lectura_peg"].startswith("🟢")


def test_indicadores_tecnicos():
    from mesa import indicadores as ix
    subiendo = [float(i) for i in range(1, 260)]
    assert ix.rsi(subiendo) == 100.0
    assert ix.media_movil([1, 2, 3, 4], 2) == 3.5
    assert round(ix.rendimiento([100, 110], 1), 6) == 10.0
    assert ix.caida_maxima([100, 120, 90, 130]) == -25.0
    t = ix.bloque_tecnico({"historico": {"cierres": subiendo}})
    assert t["tendencia"].startswith("🟢") and t["lectura_rsi"].startswith("🔴")
    assert t["macd"] > 0 and t["sma200"] is not None


@pytest.mark.parametrize("seccion, titulo", [("kpis", "1. KPIS"), ("fundamental", "2. FUNDAMENTAL"),
                                             ("tecnico", "3. TÉCNICO"), ("valuacion", "4. VALUACIÓN")])
def test_cada_opcion_del_menu(seccion, titulo):
    r = pl.pipeline("AAPL", avisar=lambda t: None, seccion=seccion)
    assert titulo in r["entrega_3_nota"] and agentes.DESCARGO in r["entrega_3_nota"]
    assert r["seccion"] == seccion and seccion in r["archivo"]


def test_reporte_pdf(tmp_path):
    r = pl.pipeline("AAPL", avisar=lambda t: None, pdf=True)
    with open(r["pdf"], "rb") as f:
        contenido = f.read()
    assert contenido.startswith(b"%PDF") and len(contenido) > 20_000


@pytest.mark.parametrize("texto, esperado", [("/tecnico@MiBot msft", ("tecnico", "msft")),
                                             ("3 nvda", ("tecnico", "nvda")), ("/KPIS aapl", ("kpis", "aapl")),
                                             ("/valuación x", ("valuacion", "x")), ("hola", (None, ""))])
def test_interpretar_comandos(texto, esperado):
    assert comandos.interpretar(texto) == esperado


def test_menu_con_botones_y_boton_pulsado(monkeypatch):
    enviados, docs = [], []
    monkeypatch.setattr(comandos, "enviar", lambda chat, texto, teclado=None: enviados.append((texto, teclado)))
    monkeypatch.setattr(comandos, "enviar_documento",
                        lambda chat, ruta, leyenda="", teclado=None: docs.append(ruta))
    monkeypatch.setattr(comandos, "responder_boton", lambda *a: None)
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "111")

    comandos.atender({"chat": {"id": 111}, "text": "/menu aapl"})
    botones = [b for fila in enviados[-1][1] for b in fila]
    assert [b[0].split(" ", 1)[1] for b in botones][:4] == ["KPIs", "Fundamental", "Técnico", "Valuación"]
    assert ("📄 PDF", "pdf|AAPL") in botones

    r = comandos.atender_actualizacion({"update_id": 1, "callback_query": {
        "id": "x", "data": "valuacion|AAPL", "message": {"chat": {"id": 111}}}})
    assert r["seccion"] == "valuacion" and "4. VALUACIÓN" in enviados[-1][0]

    comandos.atender({"chat": {"id": 111}, "text": "/pdf aapl"})
    assert docs and docs[-1].endswith(".pdf")

    comandos.atender({"chat": {"id": 111}, "text": "/kpis"})
    assert "Falta el ticker" in enviados[-1][0]


def test_bot_ignora_chats_ajenos_y_responde_ayuda(monkeypatch):
    enviados = []
    monkeypatch.setattr(comandos, "enviar", lambda chat, texto, teclado=None: enviados.append((chat, texto)))
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "111")
    assert comandos.atender({"chat": {"id": 999}, "text": "/analiza AAPL"}) is None
    assert enviados[-1][1] == "Este bot es privado."
    comandos.atender({"chat": {"id": 111}, "text": "hola"})
    assert "Mesa Financiera" in enviados[-1][1]
    r = comandos.atender({"chat": {"id": 111}, "text": "/analiza aapl"})
    assert r["ticker"] == "AAPL" and agentes.DESCARGO in enviados[-1][1]


def test_revision_de_github_actions_atiende_y_confirma(monkeypatch):
    """Simula la corrida de GitHub Actions: 4 mensajes pendientes, límite de 3 por revisión."""
    import revisar_telegram as rt
    pendientes = [{"update_id": i, "message": {"chat": {"id": 111}, "text": t}}
                  for i, t in enumerate(["/analiza AAPL", "hola", "/analiza MSFT", "/analiza NVDA"], start=10)]
    confirmados, enviados = [], []
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "111")
    monkeypatch.setattr(config, "MAX_ANALISIS_POR_RUN", 3)
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "token-de-prueba")
    monkeypatch.setattr(rt, "verificar_bot", lambda: "bot_prueba")
    monkeypatch.setattr(rt, "preparar_polling", lambda: None)
    monkeypatch.setattr(rt, "configurar_menu", lambda: None)
    monkeypatch.setattr(rt, "obtener_mensajes", lambda: pendientes)
    monkeypatch.setattr(rt, "confirmar_leidos", confirmados.append)
    monkeypatch.setattr(comandos, "enviar", lambda chat, texto, teclado=None: enviados.append(texto))
    rt.main()
    assert confirmados == [10, 11, 12]                      # NVDA queda para la siguiente revisión
    assert sum(agentes.DESCARGO in t for t in enviados) == 2  # AAPL y MSFT recibieron su nota


def test_revision_sin_token_termina_sin_error(monkeypatch, capsys):
    """Una copia de la plantilla sin Secrets no debe marcar error en Actions cada 10 minutos."""
    import revisar_telegram as rt
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    rt.main()
    assert "nada que revisar" in capsys.readouterr().out


def test_los_agentes_se_presentan_con_su_nombre():
    """Los nombres del mockup (Batuta, Iris, Euler, Vera) aparecen en Telegram."""
    avisos = []
    r = pl.pipeline("AAPL", avisar=avisos.append)
    texto = "\n".join(avisos)
    for nombre in ("Batuta", "Iris", "Euler", "Vera"):
        assert nombre in texto
    assert r["entrega_3_nota"].startswith(agentes.FIRMA_VERA)


def test_notebook_sincronizado():
    """El notebook de Colab copia los módulos de mesa/ con %%writefile: deben ser idénticos."""
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(raiz, "notebook", "Mesa_Financiera_Telegram.ipynb"), encoding="utf-8") as f:
        celdas = ["".join(c["source"]) for c in json.load(f)["cells"] if c["cell_type"] == "code"]
    escritos = {c.split("\n", 1)[0].split()[1]: c.split("\n", 1)[1] for c in celdas if c.startswith("%%writefile")}
    assert {"mesa/agentes.py", "mesa/datos_yahoo.py", "mesa/reporte_pdf.py", "mesa/comandos.py"} <= set(escritos)
    for ruta, contenido in escritos.items():
        with open(os.path.join(raiz, ruta), encoding="utf-8") as f:
            assert f.read().rstrip("\n") == contenido, f"{ruta} cambió: corre python scripts/generar_notebook.py"
    assert not any("alphavantage" in c.lower() for c in celdas)


def test_modo_escucha_responde_botones_al_instante(monkeypatch):
    """En Actions, tras revisar lo pendiente, escucha unos minutos y atiende botones apenas llegan."""
    import revisar_telegram as rt
    tandas = [[],                                                             # revisión inicial: nada
              [{"update_id": 20, "callback_query": {"id": "a", "data": "tecnico|AAPL",
                                                     "message": {"chat": {"id": 111}}}}],
              [{"update_id": 21, "message": {"chat": {"id": 111}, "text": "/kpis msft"}}]]
    llamadas, confirmados, enviados = [], [], []

    def obtener(offset=None, espera=0):
        llamadas.append(offset)
        return tandas.pop(0) if tandas else []
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "111")
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "token-de-prueba")
    monkeypatch.setattr(config, "MAX_MENSAJES_ESCUCHA", 2)                  # termina tras 2 mensajes
    for nombre, valor in [("verificar_bot", lambda: "bot"), ("preparar_polling", lambda: None),
                          ("configurar_menu", lambda: None), ("obtener_mensajes", obtener),
                          ("confirmar_leidos", confirmados.append)]:
        monkeypatch.setattr(rt, nombre, valor)
    monkeypatch.setattr(comandos, "enviar", lambda chat, texto, teclado=None: enviados.append(texto))
    monkeypatch.setattr(comandos, "responder_boton", lambda *a: None)
    rt.main(escuchar_segundos=60)
    assert confirmados == [20, 21] and llamadas[2] == 21                     # el offset avanza
    assert any("3. TÉCNICO" in t for t in enviados) and any("1. KPIS" in t for t in enviados)


@pytest.mark.parametrize("texto", ["/kpis aapl", "/fundamental aapl", "/tecnico aapl", "/valuacion aapl",
                                   "/analiza aapl", "/pdf aapl", "4 msft"])
def test_cada_reporte_termina_con_los_botones(monkeypatch, texto):
    """Después de cualquier reporte, lo ÚLTIMO que llega a Telegram trae los botones del menú."""
    salida = []
    monkeypatch.setattr(comandos, "enviar", lambda chat, t, teclado=None: salida.append(("texto", teclado)))
    monkeypatch.setattr(comandos, "enviar_documento",
                        lambda chat, ruta, leyenda="", teclado=None: salida.append(("pdf", teclado)))
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "111")
    comandos.atender({"chat": {"id": 111}, "text": texto})
    tipo, teclado = salida[-1]
    assert teclado == comandos.teclado_menu(texto.split()[1].upper())
    assert tipo == ("pdf" if "pdf" in texto else "texto")


def test_error_tambien_ofrece_los_botones(monkeypatch):
    salida = []
    monkeypatch.setattr(comandos, "enviar", lambda chat, t, teclado=None: salida.append((t, teclado)))
    monkeypatch.setattr(config, "TELEGRAM_CHAT_ID", "111")

    def falla(*a, **k):
        raise ConnectionError("sin red")
    monkeypatch.setattr(comandos, "pipeline", falla)
    with pytest.raises(ConnectionError):
        comandos.atender({"chat": {"id": 111}, "text": "/kpis aapl"})
    assert "No pude completar" in salida[-1][0] and salida[-1][1] == comandos.teclado_menu("AAPL")


def test_pdf_se_envia_a_telegram_con_botones(monkeypatch, tmp_path):
    from mesa import telegram_io
    capturado = {}

    class Respuesta:
        def json(self):
            return {"ok": True}

    def post(url, data=None, files=None, timeout=None):
        capturado.update(url=url, data=data, files=files)
        return Respuesta()
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "token-de-prueba")
    monkeypatch.setattr(telegram_io.requests, "post", post)
    ruta = tmp_path / "r.pdf"
    ruta.write_bytes(b"%PDF-1.4")
    telegram_io.enviar_documento(111, str(ruta), "Reporte", teclado=comandos.teclado_menu("AAPL"))
    assert capturado["url"].endswith("/sendDocument")
    botones = json.loads(capturado["data"]["reply_markup"])["inline_keyboard"]
    assert botones[0][0] == {"text": "1️⃣ KPIs", "callback_data": "kpis|AAPL"}
