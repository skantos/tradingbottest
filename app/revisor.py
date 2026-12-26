#!/usr/bin/env python3
"""Revisor del piloto. Solo biblioteca estándar.

Mira al bot desde afuera y anota lo raro. NO envía órdenes, no cambia reglas y
no toca los archivos del bot: solo lee trader/ y consulta (GET) la cuenta de Alpaca.
Lo único que escribe es trader/mejoras.json, trader/MEJORAS.md, el diario
(trader/movimientos.json y trader/MOVIMIENTOS.md) y su candado, más una copia
de todo eso en tu base de datos local, si usas una (app/base_sql.py).
Con la cuenta real todo eso vive en real/trader/.

  python app/revisor.py                 una revisión
  python app/revisor.py vigilar         una revisión cada 5 minutos (la mesa lo enciende sola junto con el piloto)
  python app/revisor.py anotar --clave X --gravedad alta|media|baja --titulo T --detalle D [--mejora M]
  python app/revisor.py resolver --clave X --nota N
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_sql  # noqa: E402
import entorno  # noqa: E402
from alpaca_real import Alpaca, ErrorAlpaca  # noqa: E402
from piloto import CTA, Piloto, desfase_ny, hhmm_a_min  # noqa: E402

TRADER = entorno.TRADER
RUTA = os.path.join(TRADER, "mejoras.json")
RUTA_MD = os.path.join(TRADER, "MEJORAS.md")
RUTA_MOV = os.path.join(TRADER, "movimientos.json")
RUTA_MOV_MD = os.path.join(TRADER, "MOVIMIENTOS.md")
CANDADO = os.path.join(TRADER, "revisor.lock")
CADA = 300                 # segundos entre revisiones con «vigilar»
CONGELADO = 600            # el piloto guarda su estado cada minuto; un escaneo tarda unos 3
COSTO_LADO = 0.001         # el supuesto de los backtests: 0,10 % por lado
# pasos internos que no son movimientos («Lista lista» repite a «Lista para el»)
RUIDO = re.compile(r"^(Escaneo:|Universo:|Uso el escaneo|Noticias:|Armando la lista|Lista de amplitud|Lista lista|\d+ acciones cumplen)")
ORDEN = {"alta": 0, "media": 1, "baja": 2}


def leer(nombre, defecto=None):
    for _ in range(3):   # OneDrive o el piloto pueden tener el archivo tomado un instante
        try:
            with open(os.path.join(TRADER, nombre), encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            return defecto
        except (OSError, ValueError):
            time.sleep(0.3)
    return defecto


def escribir(ruta, texto):
    tmp = "%s.%d.tmp" % (ruta, os.getpid())
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(texto)
    for i in range(5):
        try:
            os.replace(tmp, ruta)
            return
        except PermissionError:
            if i == 4:
                raise
            time.sleep(0.3)


def ahora_ny():
    u = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    return u + desfase_ny(u)


def numero(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def cargar():
    d = leer("mejoras.json", None)
    if d is None and os.path.exists(RUTA):
        raise RuntimeError("trader/mejoras.json existe pero no se puede leer: no lo sobrescribo")
    d = d or {}
    d.setdefault("hallazgos", {})
    return d


def anotar(d, clave, gravedad, titulo, detalle, mejora="", origen="revisor"):
    n = ahora_ny().strftime("%Y-%m-%d %H:%M")
    h = d["hallazgos"].setdefault(clave, {"primera": n, "veces": 0, "estado": "abierto"})
    if h["estado"] == "resuelto":
        h["estado"] = "reapareció"
    h.update(gravedad=gravedad, titulo=titulo, detalle=detalle, mejora=mejora, origen=origen, ultima=n)
    h["veces"] += 1


def guardar(d):
    escribir(RUTA, json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    u = d.get("ultima") or {}
    li = ["# Registro de mejoras del bot", "",
          "Lo genera `app/revisor.py` (no lo edites a mano: se reescribe). Horas de Nueva York.", "",
          "**Última revisión:** %s · %s" % (u.get("hora", "—"), u.get("resumen", "sin datos")), "",
          "## Skills", "", "| Skill | Hoy |", "|---|---|"]
    li += ["| %s | %s |" % (k, v) for k, v in (u.get("skills") or {}).items()]
    hs = sorted(d["hallazgos"].items(), key=lambda kv: (ORDEN.get(kv[1]["gravedad"], 3), kv[0]))
    for nombre, filtro in (("Pendientes", lambda h: h["estado"] != "resuelto"), ("Resueltos", lambda h: h["estado"] == "resuelto")):
        li += ["", "## " + nombre]
        for clave, h in [x for x in hs if filtro(x[1])]:
            li += ["", "### [%s] %s" % (h["gravedad"], h["titulo"]), "",
                   "`%s` · %s · visto %d vez/veces, de %s a %s" % (clave, h["estado"], h["veces"], h["primera"], h["ultima"]),
                   "", h["detalle"]]
            if h.get("mejora"):
                li += ["", "**Mejora propuesta:** " + h["mejora"]]
            if h.get("nota"):
                li += ["", "**Resolución:** " + h["nota"]]
    escribir(RUTA_MD, "\n".join(li) + "\n")


def hora_ny(t):
    u = dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)
    return u + desfase_ny(u)


def seguir(s, reg):
    """Diario permanente: el piloto solo conserva sus últimos 300 mensajes; aquí no se borra ninguno."""
    d = leer("movimientos.json", None)
    if d is None and os.path.exists(RUTA_MOV):
        raise RuntimeError("trader/movimientos.json existe pero no se puede leer: no lo sobrescribo")
    d = d or {"movimientos": [], "operaciones": {}}
    ya = {(x["t"], x["txt"]) for x in d["movimientos"]}
    for l in s.get("log") or []:
        if not RUIDO.match(l["txt"]) and (l["t"], l["txt"]) not in ya:
            d["movimientos"].append({"t": l["t"], "nivel": l.get("nivel"), "txt": l["txt"]})
    d["movimientos"].sort(key=lambda x: x["t"])
    vida = s.get("vida") or {}
    for r in reg:
        p = r.get("paper") or {}
        if p.get("entrada_real") or p.get("salida"):
            # la clave lleva la fecha: si el registro se reinicia, los números de operación se repiten
            d["operaciones"]["%s-%s-%s" % (r["fecha"], r["id"], r["symbol"])] = {
                "fecha": r["fecha"], "hora": r.get("hora"), "symbol": r["symbol"], "qty": p.get("qty") or r.get("qty"),
                "entrada": p.get("entrada_real"), "salida": p.get("salida_real"), "por": p.get("salida"),
                "R": p.get("R_real"), "pl": p.get("pl_ficticio")}
    escribir(RUTA_MOV, json.dumps(d, indent=1, ensure_ascii=False) + "\n")

    ops = [d["operaciones"][k] for k in sorted(d["operaciones"], reverse=True)]
    cerradas = [o for o in ops if o["pl"] is not None]
    val = lambda x, f="%s": "—" if x is None else f % x  # noqa: E731
    li = ["# Movimientos del bot", "",
          "Lo genera `app/revisor.py` cada 5 minutos (no lo edites a mano). %s. Horas de Nueva York."
          % ("DINERO REAL" if entorno.REAL else "Dinero ficticio"), "",
          "**Al %s:** saldo US$%s · %d operaciones cerradas · %d ganadas · resultado US$%+.2f" % (
              ahora_ny().strftime("%Y-%m-%d %H:%M"), vida.get("saldo", "—"), len(cerradas),
              sum(o["pl"] > 0 for o in cerradas), sum(o["pl"] for o in cerradas)),
          "", "## Operaciones", ""]
    if ops:
        li += ["| Fecha | Acción | Cantidad | Compra | Venta | Salida por | R | US$ |", "|---|---|---|---|---|---|---|---|"]
        li += ["| %s %s | %s | %s | %s | %s | %s | %s | %s |" % (
            o["fecha"], o["hora"] or "", o["symbol"], val(o["qty"]), val(o["entrada"]), val(o["salida"]),
            o["por"] or "abierta o sin confirmar", val(o["R"], "%+.2f"), val(o["pl"], "%+.2f")) for o in ops]
    else:
        li.append("Ninguna todavía.")
    dia = None
    for x in reversed(d["movimientos"]):
        h = hora_ny(x["t"])
        if h.date() != dia:
            dia = h.date()
            li += ["", "## %s" % dia.isoformat(), ""]
        li.append("- **%s** %s%s" % (h.strftime("%H:%M"), "⚠ " if x["nivel"] == "err" else "", " ".join(x["txt"].split())))
    escribir(RUTA_MOV_MD, "\n".join(li) + "\n")


def skills_de_hoy(s, reg, hoy):
    """Uso comprobable de cada skill hoy, por las huellas que deja en el estado del piloto."""
    prep = s.get("fecha") == hoy and s.get("preparada_ny")
    lista = s.get("lista") or [] if s.get("fecha") == hoy else []
    miradas = [c for c in lista if c.get("rango") or c.get("estado") != "vigilando"]
    de_hoy = [r for r in reg if r.get("fecha") == hoy]
    con_tm = [r for r in de_hoy if (r.get("tm") or {}).get("verdict")]
    con_orden = [r for r in de_hoy if r.get("qty")]
    compras = [r for r in de_hoy if (r.get("paper") or {}).get("entrada_real")]
    espera = "en espera (solo corre si hay ruptura)"
    an = s.get("analista") or {}
    return {
        "Escáner": "usada (lista armada %s)" % prep if prep else "sin uso hoy",
        "Noticias": "usada (%d descartadas)" % len(s.get("descartadas") or []) if prep else "sin uso hoy",
        "Entrada": "usada (%d de %d acciones leídas)" % (len(miradas), len(lista)) if miradas else "en espera (desde las 9:50)",
        "Salida": "usada (%d planes)" % len(de_hoy) if de_hoy else espera,
        "Máquina del tiempo": "usada (%d simulaciones)" % len(con_tm) if con_tm else espera,
        "Presupuesto": "usada (%d tamaños)" % len(con_orden) if con_orden else espera,
        "Riesgo": "usada (%d aprobadas)" % len(con_orden) if con_orden else espera,
        "Broker": "usada (%d compras anotadas)" % len(compras) if compras else "en espera (solo corre si hay compra)",
        "Alertas": "usada (reloj de la bolsa)",
        "Analista": ("usada (%d empresas revisadas en la SEC, %d con resultados recientes)" % (an.get("revisadas") or 0, an.get("recientes") or 0)
                     if prep and an.get("fecha") == hoy else "sin uso hoy"),
        "Congreso": "informativa: se consulta en la app, no decide compras",
    }


def del_bot(posiciones, reg):
    """En la cuenta real puedes tener acciones tuyas: solo se miran las que compró el bot en los últimos días."""
    if not entorno.REAL:
        return posiciones
    desde = (ahora_ny() - dt.timedelta(days=7)).date().isoformat()
    suyas = {r["symbol"] for r in reg if r.get("tomada") and r["fecha"] >= desde}
    return [x for x in posiciones if x["symbol"] in suyas]


def cuadra(s, posiciones):
    p = s.get("posicion")
    mias = {p["symbol"]: int(numero(p.get("qty")))} if p and p.get("llenada") else {}
    reales = {x["symbol"]: int(numero(x.get("qty"))) for x in posiciones}
    if p and not p.get("llenada"):   # compra enviada y aún sin confirmar: cualquiera de las dos es normal
        reales.pop(p["symbol"], None)
    return mias == reales, mias, reales


def revisar():
    d = cargar()
    antes = d.get("ultima") or {}
    desde = numero(antes.get("t"))
    s, cfg, reg = leer("piloto.json", {}), leer("config.json", {}), leer("piloto_registro.json", [])
    ny, hoy = ahora_ny(), ahora_ny().date().isoformat()
    m = ny.hour * 60 + ny.minute
    vistos = []

    def nota(clave, *a, **k):
        vistos.append(clave)
        anotar(d, clave, *a, **k)

    abierta, posiciones, cuenta, cierre = None, None, None, 960
    try:
        api = Alpaca()
        reloj = api._req("GET", "/v2/clock")
        abierta = bool(reloj.get("is_open"))
        if abierta:
            cierre = hhmm_a_min(reloj["next_close"][11:16], 960)
        cuenta = api.cuenta()
        posiciones = del_bot(api._req("GET", "/v2/positions"), reg)
    except ErrorAlpaca as e:
        nota("alpaca-sin-lectura", "media", "No se pudo leer Alpaca", str(e), "Si se repite, revisar red y claves («python instalar.py revisar»).")

    # 1. ¿está vivo y en el modo correcto?
    lock = leer("piloto.lock", {}) or {}
    vivo = bool(s.get("activo")) and Piloto._pid_vivo(lock.get("pid"))
    try:
        edad = time.time() - os.path.getmtime(os.path.join(TRADER, "piloto.json"))
    except OSError:
        edad = 1e9
    muerto = (s.get("vida") or {}).get("muerto")
    if muerto:
        nota("bot-muerto", "alta", "El bot llegó a su línea de muerte", "Saldo US$%s." % s["vida"].get("saldo"),
             "Revisar las operaciones de esta vida antes de revivirlo.")
    elif abierta and not vivo:
        nota("bot-apagado-en-sesion", "alta", "La bolsa está abierta y el bot no corre",
             "No hay un proceso vivo del piloto.", "Abrir «Abrir mesa de trading.bat» antes de las 9:30 de Nueva York.")
    elif vivo and edad > CONGELADO:
        nota("bot-congelado", "alta", "El bot vive pero no actualiza su estado",
             "piloto.json no cambia hace %d minutos (fase «%s»)." % (edad // 60, s.get("fase")),
             "Mirar la ventana negra y reiniciar si no avanza.")
    if (s.get("modo"), cfg.get("paper")) != (("real", False) if entorno.REAL else ("paper_auto", True)):
        nota("modo-inesperado", "alta", "El bot no está en %s" % ("modo real" if entorno.REAL else "paper automático"),
             "modo=%s, paper=%s." % (s.get("modo"), cfg.get("paper")))
    for k in ("allow_margin", "allow_short", "allow_options"):
        if cfg.get(k):
            nota("interruptor-" + k, "alta", "Interruptor de seguridad encendido", "%s está en true." % k)

    # 2. dinero: saldo propio, presupuesto y cuenta de Alpaca
    v = s.get("vida") or {}
    if v:
        suma = round(numero(v.get("inicial")) + sum(numero(h.get("pl")) for h in v.get("historial") or []), 2)
        if abs(suma - numero(v.get("saldo"))) > 0.02:
            nota("saldo-no-cuadra", "alta", "El saldo del bot no coincide con su historial",
                 "Saldo %s, historial %s." % (v.get("saldo"), suma))
        if vivo and abs(numero(cfg.get("budget")) - numero(v.get("saldo"))) > 0.02:
            nota("presupuesto-distinto", "alta", "El presupuesto no es el saldo del bot",
                 "budget=%s, saldo=%s." % (cfg.get("budget"), v.get("saldo")))
    if posiciones is not None:
        ok, mias, reales = cuadra(s, posiciones)
        if not ok:   # puede ser una compra o venta en ese instante: se confirma antes de anotar
            time.sleep(20)
            s = leer("piloto.json", s)
            try:
                posiciones = del_bot(api._req("GET", "/v2/positions"), leer("piloto_registro.json", reg))
                ok, mias, reales = cuadra(s, posiciones)
            except ErrorAlpaca:
                ok = True
        if not ok:
            nota("posicion-no-cuadra", "alta", "Las posiciones del bot y de Alpaca no coinciden",
                 "Bot: %s. Alpaca (cuenta %s): %s." % (mias or "ninguna", CTA["cta"], reales or "ninguna"),
                 "Revisar la posición en el panel de Alpaca.")
        flat = min(hhmm_a_min(cfg.get("flat_by"), 955), cierre - 5)
        if posiciones and (abierta is False or m >= flat + 3):
            nota("posicion-tras-cierre", "alta", "Quedó una posición abierta después de la hora de cierre",
                 ", ".join(x["symbol"] for x in posiciones), "Cerrarla en el panel y revisar por qué falló el cierre.")
        elif posiciones and abierta and m < flat - 1 and not (s.get("posicion") or {}).get("cerrar_ya"):
            for x in posiciones:
                try:
                    tipos = set()
                    for o in api.ordenes_abiertas(x["symbol"]):
                        tipos |= {o.get("type")} | {g.get("type") for g in o.get("legs") or []}
                    if not tipos & {"stop", "stop_limit", "trailing_stop"} and api.posicion(x["symbol"]):
                        nota("posicion-sin-stop", "alta", "Posición abierta sin stop en Alpaca", x["symbol"],
                             "Poner el stop o cerrar la posición a mano.")
                except ErrorAlpaca:
                    pass
        v = s.get("vida") or {}
        # en la cuenta real hay depósitos, retiros y acciones tuyas: ahí este cruce no dice nada
        if cuenta and not posiciones and not s.get("posicion") and v and not entorno.REAL:
            ganado = numero(v.get("saldo")) - numero(v.get("inicial"))
            clave_vida = v.get("nacio")
            if (d.get("base") or {}).get("vida") != clave_vida:
                d["base"] = {"vida": clave_vida, "patrimonio": round(numero(cuenta["patrimonio"]) - ganado, 2)}
            dif = round(numero(cuenta["patrimonio"]) - d["base"]["patrimonio"] - ganado, 2)
            if abs(dif) > 0.10:
                nota("alpaca-saldo-distinto", "alta", "Alpaca y el saldo del bot difieren",
                     "La cuenta paper se movió US$%+.2f que el bot no registró." % dif,
                     "Buscar una venta contada como «cerrada fuera del piloto» (ver `venta-perdida`).")

    # 3. datos y decisiones
    lista = s.get("lista") or [] if s.get("fecha") == hoy else []
    if abierta and vivo and m >= 600:
        sin = [c["symbol"] for c in lista if str(c.get("ultimo", "")).startswith("Sin datos")]
        if sin:
            nota("velas-sin-datos", "media", "Acciones vigiladas sin datos", ", ".join(sin),
                 "Reintentar o usar las velas de Alpaca como respaldo.")
        a = s.get("amplitud") or {}
        if a.get("ok") is None or "no pude" in str(a.get("detalle")):
            nota("amplitud-sin-medir", "media", "El sensor de amplitud no mide", str(a.get("detalle") or "sin lectura"))
    for c in lista:
        u = str(c.get("ultimo", ""))
        if c.get("estado") == "descartada" and re.search(r"no pude (leer|medir)|todavía no hay suficientes", u):
            nota("descarte-por-falla-%s-%s" % (hoy, c["symbol"]), "alta", "%s se perdió por una falla de datos, no por una regla" % c["symbol"], u,
                 "Ver `falla-descarta-todo-el-dia`.")
        elif c.get("estado") == "descartada" and "llegué tarde" in u:
            nota("llego-tarde-%s-%s" % (hoy, c["symbol"]), "media", "%s: el bot llegó tarde a la ruptura" % c["symbol"], u)
    for l in s.get("log") or []:
        if l.get("nivel") == "err" and numero(l.get("t")) > desde:
            nota("log-" + re.sub(r"[^a-z]+", "-", l["txt"].lower())[:45].strip("-"), "media", "Error en la bitácora del bot",
                 "%s: %s" % (l.get("ny"), l["txt"][:300]))
    for r in reg:
        p = r.get("paper") or {}
        if p.get("error"):
            nota("orden-fallida-%s" % r["id"], "alta", "Orden %s no ejecutada: %s" % (CTA["cta"], r["symbol"]), "%s: %s" % (r["fecha"], p["error"]))
        if p.get("salida") and p.get("qty"):
            tope = 2 * COSTO_LADO * numero(p.get("entrada_real")) * numero(p["qty"])
            if numero(p.get("costo_real")) > 1.5 * tope:
                nota("costo-alto-%s" % r["id"], "media", "Costo de ejecución alto en %s" % r["symbol"],
                     "Costó US$%.2f; el backtest supone US$%.2f." % (p["costo_real"], tope),
                     "Si se repite, exigir más liquidez en la lista.")
    if not cfg.get("sec_user_agent") or "example.com" in str(cfg.get("sec_user_agent")):
        nota("sec-sin-contacto", "alta", "Noticias no lee los reportes 8-K de la SEC",
             "`sec_user_agent` tiene el valor de ejemplo: el filtro de noticias solo mira titulares de Yahoo.",
             "Poner tu nombre y correo en Mis reglas. La SEC los recibe en cada consulta, por eso lo decides tú.")

    # 4. ¿aciertan los filtros? (R teórico de lo tomado y lo descartado)
    def media(xs):
        xs = [x for x in xs if x is not None]
        return "%d, %+.2fR de media" % (len(xs), sum(xs) / len(xs)) if xs else "0"
    tom = media([(r.get("resultado") or {}).get("R") for r in reg if r.get("tomada")])
    des = media([(r.get("resultado") or {}).get("R") for r in reg if r.get("descartada")])

    for clave, h in d["hallazgos"].items():
        if h["origen"] == "revisor":
            h["ahora"] = clave in vistos
    skills = skills_de_hoy(s, reg, hoy)
    resumen = "bot %s · fase %s · bolsa %s · saldo US$%s · tomadas: %s · descartadas: %s · %d avisos ahora" % (
        "encendido" if vivo else "APAGADO", s.get("fase"), {True: "abierta", False: "cerrada"}.get(abierta, "?"),
        (s.get("vida") or {}).get("saldo"), tom, des, len(vistos))
    d["ultima"] = {"t": time.time(), "hora": ny.strftime("%Y-%m-%d %H:%M"), "resumen": resumen, "skills": skills, "avisos": vistos}
    guardar(d)
    try:
        seguir(s, reg)
    except Exception as e:  # noqa: BLE001 (el diario no debe frenar la vigilancia)
        print("No pude actualizar el diario: %s" % e)
    try:
        base_sql.copiar()
    except Exception as e:  # noqa: BLE001 (sin base la vigilancia sigue; se pone al día después)
        print("No pude copiar a %s: %s" % (base_sql.motor().NOMBRE, e))
    print("[%s NY] %s" % (d["ultima"]["hora"], resumen))
    for c in vistos:
        h = d["hallazgos"][c]
        print("  [%s] %s: %s" % (h["gravedad"], h["titulo"], h["detalle"]))
    return vivo


def otro_vigilando():
    """Proceso del revisor que ya está vigilando; None si no hay ninguno."""
    try:
        with open(CANDADO, encoding="utf-8") as fh:
            c = json.load(fh)
        if time.time() - c["t"] < 3 * CADA and Piloto._pid_vivo(c["pid"]):
            return c["pid"]
    except (OSError, ValueError, KeyError):
        pass
    return None


def vigilar():
    otro = otro_vigilando()
    if otro:
        print("Ya hay un revisor vigilando (proceso %s)." % otro)
        return 0
    apagado = 0
    while True:
        try:
            escribir(CANDADO, json.dumps({"pid": os.getpid(), "t": time.time()}))
            apagado = 0 if revisar() else apagado + 1
        except Exception as e:  # noqa: BLE001 (una falla puntual no detiene la vigilancia)
            print("Revisión fallida: %s" % e, flush=True)
        if apagado >= 6:   # media hora con el bot apagado: ya quedó anotado
            print("El bot lleva 30 minutos apagado: termino.")
            return 0
        sys.stdout.flush()
        time.sleep(CADA)


def main():
    ap = argparse.ArgumentParser(description="Revisor del piloto (solo lectura)")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("vigilar")
    a = sub.add_parser("anotar")
    for x in ("clave", "titulo", "detalle"):
        a.add_argument("--" + x, required=True)
    a.add_argument("--gravedad", choices=list(ORDEN), required=True)
    a.add_argument("--mejora", default="")
    r = sub.add_parser("resolver")
    r.add_argument("--clave", required=True)
    r.add_argument("--nota", required=True)
    o = ap.parse_args()
    if o.cmd == "vigilar":
        return vigilar()
    if o.cmd in ("anotar", "resolver"):
        d = cargar()
        if o.cmd == "anotar":
            anotar(d, o.clave, o.gravedad, o.titulo, o.detalle, o.mejora, "auditoría")
        elif o.clave not in d["hallazgos"]:
            print("No existe el hallazgo %s" % o.clave)
            return 1
        else:
            d["hallazgos"][o.clave].update(estado="resuelto", nota=o.nota)
        guardar(d)
        print("Listo: %s" % o.clave)
        return 0
    revisar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
