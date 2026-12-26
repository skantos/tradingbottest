#!/usr/bin/env python3
"""Mesa de trading: servidor local de la interfaz gráfica. Solo biblioteca estándar.

    python app/servidor.py            # abre http://127.0.0.1:8765 en tu navegador
    python app/servidor.py --no-abrir # sin abrir el navegador
    python app/servidor.py --puerto 9000

Qué hace:
  - Sirve la interfaz (app/web) solo en 127.0.0.1: nadie de tu red la ve.
  - Ejecuta los scripts de las 11 skills de .claude/skills con una lista
    CERRADA de comandos y argumentos validados. No ejecuta nada más.
  - Lee los archivos de trader/ para dibujar los gráficos.
  - Pide velas a Yahoo (gratis, no oficial, con retraso) para el gráfico.

Qué NO hace:
  - Las pantallas de las skills no envían órdenes: eso es /trader-broker dentro
    de Claude, con tu "sí" escrito y tu clic en "Allow once". Por eso aquí no
    existen approve ni result. Solo el piloto compra y vende, en la cuenta que
    elegiste (ver piloto.py): en la de prueba solo, en la real con tu clic.
  - No cambia "paper", márgenes, cortos ni opciones: eso se edita a mano
    en trader/config.json, a propósito.
"""
import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import base_sql
import entorno
import revisor
from piloto import Piloto

RAIZ = entorno.RAIZ
SKILLS = os.path.join(RAIZ, ".claude", "skills")
WEB = os.path.join(RAIZ, "app", "web")
TRADER = entorno.TRADER   # trader/ o, con la cuenta real, real/trader/
TOKEN = secrets.token_urlsafe(24)
PY = sys.executable or "python"
UA = "Mozilla/5.0 (compatible; mesa-de-trading/1.0)"

SCRIPTS = {
    "scanner": "trader-scanner/scan.py",
    "news": "trader-news/news.py",
    "entry": "trader-entry/entry.py",
    "exit": "trader-exit/exit.py",
    "timemachine": "trader-timemachine/timemachine.py",
    "budget": "trader-budget/size.py",
    "risk": "trader-risk/check.py",
    "broker": "trader-broker/ticket.py",
    "alerts": "trader-alerts/alerts.py",
    "analyst": "trader-analyst/facts.py",
    "pelosi": "trader-pelosi/ptr.py",
}

PILOTO = None   # se crea en main()

ARCHIVOS = {
    "config": "config.json", "watchlist": "watchlist.json", "entry": "entry.json",
    "plan": "plan.json", "orders": "orders.json", "timemachine": "timemachine.json",
    "prices": "prices.json", "portfolio": "portfolio.json", "alerts": "alerts.json",
    "risk": "state/risk.json", "broker": "state/broker.json",
}

ESTATICOS = {"/": ("index.html", "text/html; charset=utf-8"),
             "/index.html": ("index.html", "text/html; charset=utf-8"),
             "/estilo.css": ("estilo.css", "text/css; charset=utf-8"),
             "/app.js": ("app.js", "application/javascript; charset=utf-8"),
             "/graficos.js": ("graficos.js", "application/javascript; charset=utf-8")}


class Invalido(Exception):
    pass


# ------------------------------------------------------------ validación

RE_SYM = re.compile(r"^[A-Z]{1,5}(\.[A-Z])?$")
RE_HHMM = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")
RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_ID = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
RE_STOP = re.compile(r"^(or-mid|or-low|price:\d+(\.\d+)?|pct:\d+(\.\d+)?|atr:\d+(\.\d+)?)$")
RE_TARGET = re.compile(r"^(\d+(\.\d+)?R|price:\d+(\.\d+)?)$")


def hay(p, k):
    v = p.get(k)
    return v is not None and str(v).strip() != ""


def sym(v):
    s = str(v or "").strip().upper()
    if not RE_SYM.match(s):
        raise Invalido("Ticker no válido: %r (usa letras, como TSLA o BRK.B)" % (v,))
    return s


def syms(v, maximo=60):
    if isinstance(v, list):
        partes = v
    else:
        partes = re.split(r"[\s,;]+", str(v or ""))
    out = [sym(x) for x in partes if str(x).strip()]
    if not out:
        raise Invalido("Falta al menos un ticker")
    if len(out) > maximo:
        raise Invalido("Demasiados tickers (máximo %d)" % maximo)
    return out


def num(v, lo=None, hi=None, nombre="valor"):
    try:
        x = float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        raise Invalido("%s no es un número: %r" % (nombre, v))
    if x != x or (lo is not None and x < lo) or (hi is not None and x > hi):
        raise Invalido("%s fuera de rango: %s" % (nombre, v))
    return ("%f" % x).rstrip("0").rstrip(".")


def entero(v, lo=None, hi=None, nombre="valor"):
    try:
        x = int(str(v).strip())
    except (TypeError, ValueError):
        raise Invalido("%s no es un entero: %r" % (nombre, v))
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        raise Invalido("%s fuera de rango: %s" % (nombre, v))
    return str(x)


def hhmm(v):
    s = str(v or "").strip()
    if not RE_HHMM.match(s):
        raise Invalido("Hora no válida: %r (usa HH:MM)" % (v,))
    return s


def fecha(v):
    s = str(v or "").strip()
    if not RE_FECHA.match(s):
        raise Invalido("Fecha no válida: %r (usa AAAA-MM-DD)" % (v,))
    return s


def opcion(v, opciones):
    s = str(v or "").strip()
    if s not in opciones:
        raise Invalido("Opción no válida: %r" % (v,))
    return s


def texto(v, maximo=80):
    s = " ".join(str(v or "").split())
    if not s or len(s) > maximo or s.startswith("-"):
        raise Invalido("Texto no válido: %r" % (v,))
    return s


def si(p, k):
    return bool(p.get(k)) and str(p.get(k)).lower() not in ("0", "false", "no", "off")


# ------------------------------------------------------------ acciones permitidas

def a_scanner(accion, p):
    if accion == "universe":
        return ["universe"]
    if accion in ("daily", "orb"):
        args = [accion, "--show", entero(p.get("show", 40), 1, 500, "Mostrar")]
        if hay(p, "symbols"):
            args += ["--symbols", ",".join(syms(p["symbols"], 500))]
        elif accion == "orb" and si(p, "from_watchlist"):
            args += ["--watchlist", "trader/watchlist.json"]
        if hay(p, "min_price"):
            args += ["--min-price", num(p["min_price"], 0, 100000, "Precio mínimo")]
        if hay(p, "min_volume"):
            args += ["--min-volume", entero(p["min_volume"], 0, 10 ** 10, "Volumen mínimo")]
        if hay(p, "limit"):
            args += ["--limit", entero(p["limit"], 1, 20000, "Límite")]
        if accion == "orb":
            if hay(p, "at"):
                args += ["--at", hhmm(p["at"])]
            if hay(p, "max_confirm"):
                args += ["--max-confirm", entero(p["max_confirm"], 0, 10000, "Máx. confirmar")]
        return args
    raise Invalido("Acción desconocida")


def a_news(accion, p):
    if accion != "check":
        raise Invalido("Acción desconocida")
    args = ["--json", "--hours", num(p.get("hours", 48), 1, 24 * 30, "Horas")]
    if hay(p, "tickers"):
        args += ["--tickers"] + syms(p["tickers"], 40)
    if si(p, "no_sec"):
        args.append("--no-sec")
    if si(p, "all"):
        args.append("--all")
    return args


def a_entry(accion, p):
    if accion == "check":
        args = ["check", sym(p.get("symbol")), "--setup", opcion(p.get("setup", "orb"), ("orb", "level")),
                "--interval", opcion(p.get("interval", "5m"), ("5m", "1m"))]
        if p.get("setup") == "level":
            args += ["--level", num(p.get("level"), 0.0001, 10 ** 7, "Nivel")]
        if hay(p, "or_minutes"):
            args += ["--or-minutes", entero(p["or_minutes"], 5, 120, "Minutos del rango")]
        if hay(p, "min_volume_x"):
            args += ["--min-volume-x", num(p["min_volume_x"], 0, 100, "Volumen x")]
        if si(p, "write"):
            args.append("--write")
        return args
    if accion == "watchlist":
        return ["watchlist"]
    if accion == "watch":
        args = ["watch", sym(p.get("symbol")), "--setup", opcion(p.get("setup", "orb"), ("orb", "level")),
                "--every", num(p.get("every", 30), 5, 600, "Cada")]
        if p.get("setup") == "level":
            args += ["--level", num(p.get("level"), 0.0001, 10 ** 7, "Nivel")]
        if hay(p, "until"):
            args += ["--until", hhmm(p["until"])]
        return args
    raise Invalido("Acción desconocida")


def a_exit(accion, p):
    if accion == "show":
        return ["show"]
    if accion != "plan":
        raise Invalido("Acción desconocida")
    args = ["plan"]
    stop = str(p.get("stop") or "").strip()
    target = str(p.get("target") or "").strip()
    if stop:
        if not RE_STOP.match(stop):
            raise Invalido("Stop no válido: usa or-mid, or-low, price:X, pct:X o atr:K")
        args += ["--stop", stop]
    if target:
        if not RE_TARGET.match(target):
            raise Invalido("Objetivo no válido: usa 1R, 1.5R, 2R... o price:X")
        args += ["--target", target]
    if hay(p, "symbol"):
        args += ["--symbol", sym(p["symbol"])]
    if hay(p, "entry"):
        args += ["--entry", num(p["entry"], 0.0001, 10 ** 7, "Entrada")]
    if hay(p, "or_high"):
        args += ["--or-high", num(p["or_high"], 0.0001, 10 ** 7, "Máximo del rango")]
    if hay(p, "or_low"):
        args += ["--or-low", num(p["or_low"], 0.0001, 10 ** 7, "Mínimo del rango")]
    if hay(p, "setup"):
        args += ["--setup", opcion(p["setup"], ("orb", "level"))]
    if hay(p, "flat_by"):
        args += ["--flat-by", hhmm(p["flat_by"])]
    if si(p, "write"):
        args.append("--write")
    return args


def a_timemachine(accion, p):
    if accion != "run":
        raise Invalido("Acción desconocida")
    args = ["run", "--write", "--replays", entero(p.get("replays", 10000), 500, 50000, "Simulaciones")]
    if hay(p, "until"):
        args += ["--until", hhmm(p["until"])]
    if hay(p, "seed"):
        args += ["--seed", entero(p["seed"], 0, 10 ** 9, "Semilla")]
    return args


def a_budget(accion, p):
    if accion != "size":
        raise Invalido("Acción desconocida")
    args = []
    tipo = p.get("order_type", "market")
    if tipo == "limit_plan":
        args += ["--limit"]
    elif tipo == "limit_price":
        args += ["--limit", num(p.get("limit_price"), 0.0001, 10 ** 7, "Precio límite")]
    if si(p, "json"):
        args.append("--json")      # solo para el gráfico de límites: no escribe nada
    elif si(p, "write"):
        args.append("--write")
    return args


def a_risk(accion, p):
    if accion != "check":
        raise Invalido("Acción desconocida")
    return ["--no-write"] if si(p, "no_write") else []


def a_broker(accion, p):
    if accion == "show":
        return ["show"]
    if accion == "log":
        return ["log"] + (["--all"] if si(p, "all") else [])
    if accion == "flatten":
        args = ["flatten", "--symbol", sym(p.get("symbol"))]
        if hay(p, "qty"):
            args += ["--qty", entero(p["qty"], 1, 10 ** 7, "Acciones")]
        return args
    if accion == "fill":
        return ["fill", "--symbol", sym(p.get("symbol")),
                "--side", opcion(p.get("side"), ("buy", "sell")),
                "--qty", entero(p.get("qty"), 1, 10 ** 7, "Acciones"),
                "--price", num(p.get("price"), 0.0001, 10 ** 7, "Precio")]
    # approve / decline / result no existen aquí a propósito: el "sí" se da en Claude.
    raise Invalido("Acción no disponible en la app: enviar órdenes se hace con /trader-broker en Claude")


def a_alerts(accion, p):
    if accion == "clock":
        return ["clock", "--json"]
    if accion == "quote":
        if si(p, "holdings"):
            return ["quote", "--holdings", "--write"]
        return ["quote"] + syms(p.get("symbols"), 30) + ["--write"]
    if accion == "add_plan":
        return ["add", "--from-plan"]
    if accion == "add":
        tipo = opcion(p.get("kind"), ("above", "below", "stop", "target", "pct", "opening_bell", "at"))
        if tipo == "opening_bell":
            return ["add", "--opening-bell"]
        if tipo == "at":
            args = ["add", "--at", hhmm(p.get("value"))]
            if hay(p, "label"):
                args += ["--label", texto(p["label"])]
            if si(p, "before_close"):
                args.append("--before-close")
            return args
        args = ["add", "--symbol", sym(p.get("symbol")), "--" + tipo,
                num(p.get("value"), 0.0001 if tipo != "pct" else 0.01, 10 ** 7, "Valor")]
        if tipo == "pct" and hay(p, "direction"):
            args += ["--direction", opcion(p["direction"], ("up", "down"))]
        if si(p, "rearm"):
            args.append("--rearm")
        return args
    if accion == "check":
        return ["check"]
    if accion == "list":
        return ["list"]
    if accion == "reset":
        rid = str(p.get("id") or "").strip()
        if not RE_ID.match(rid):
            raise Invalido("Id de alerta no válido")
        return ["reset", rid]
    raise Invalido("Acción desconocida")


def a_analyst(accion, p):
    if accion != "facts":
        raise Invalido("Acción desconocida")
    args = syms(p.get("tickers"), 5) + ["--json", "--quarters", entero(p.get("quarters", 6), 1, 20, "Trimestres")]
    if si(p, "no_filings"):
        args.append("--no-filings")
    return args


def a_pelosi(accion, p):
    if accion in ("index", "new"):
        args = [accion, "--json"]
        if hay(p, "member"):
            for m in re.split(r"[,;]+", str(p["member"])):
                if m.strip():
                    args += ["--member", texto(m, 60)]
        if hay(p, "year"):
            args += ["--year", entero(p["year"], 2008, 2100, "Año")]
        if hay(p, "since"):
            args += ["--since", fecha(p["since"])]
        if accion == "index":
            args += ["--limit", entero(p.get("limit", 50), 1, 2000, "Límite")]
        if accion == "new" and si(p, "dry_run"):
            args.append("--dry-run")
        return args
    if accion == "fetch":
        doc = str(p.get("doc_id") or "").strip()
        if not re.match(r"^\d{4,12}$", doc):
            raise Invalido("Número de documento no válido")
        args = ["fetch", doc, "--json"]
        if hay(p, "year"):
            args += ["--year", entero(p["year"], 2008, 2100, "Año")]
        return args
    raise Invalido("Acción desconocida")


CONSTRUCTORES = {
    "scanner": a_scanner, "news": a_news, "entry": a_entry, "exit": a_exit,
    "timemachine": a_timemachine, "budget": a_budget, "risk": a_risk, "broker": a_broker,
    "alerts": a_alerts, "analyst": a_analyst, "pelosi": a_pelosi,
}


# ------------------------------------------------------------ trabajos (procesos)

class Trabajo:
    def __init__(self, skill, accion, argv):
        self.id = uuid.uuid4().hex[:12]
        self.skill, self.accion, self.argv = skill, accion, argv
        self.lineas = []          # [(canal, texto)]
        self.codigo = None
        self.inicio = time.time()
        self.fin = None
        self.proc = None
        self.cerrojo = threading.Lock()

    def agregar(self, canal, txt):
        with self.cerrojo:
            self.lineas.append((canal, txt))
            if len(self.lineas) > 20000:
                del self.lineas[:5000]

    def estado(self, desde=0):
        with self.cerrojo:
            nuevas = self.lineas[desde:]
            total = len(self.lineas)
        return {"id": self.id, "skill": self.skill, "accion": self.accion,
                "comando": "python " + " ".join([SCRIPTS[self.skill]] + self.argv),
                "lineas": [{"c": c, "t": t} for c, t in nuevas], "total": total,
                "terminado": self.codigo is not None, "codigo": self.codigo,
                "segundos": round((self.fin or time.time()) - self.inicio, 1)}


TRABAJOS = {}
TRABAJOS_LOCK = threading.Lock()


def lanzar(skill, accion, argv):
    with TRABAJOS_LOCK:
        activos = [t for t in TRABAJOS.values() if t.codigo is None]
        if len(activos) >= 6:
            raise Invalido("Ya hay 6 tareas en marcha: espera a que termine alguna")
        if len(TRABAJOS) > 60:
            for k in sorted(TRABAJOS, key=lambda k: TRABAJOS[k].inicio)[:20]:
                if TRABAJOS[k].codigo is not None:
                    del TRABAJOS[k]
    t = Trabajo(skill, accion, argv)
    env = entorno.para_procesos(PYTHONUNBUFFERED="1")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    t.proc = subprocess.Popen([PY, "-u", os.path.join(SKILLS, SCRIPTS[skill])] + argv, cwd=entorno.DATOS,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                              env=env, creationflags=flags)

    def leer(flujo, canal):
        for crudo in iter(flujo.readline, b""):
            t.agregar(canal, crudo.decode("utf-8", "replace").rstrip("\r\n"))
        flujo.close()

    hilos = [threading.Thread(target=leer, args=(t.proc.stdout, "out"), daemon=True),
             threading.Thread(target=leer, args=(t.proc.stderr, "err"), daemon=True)]
    for h in hilos:
        h.start()

    def esperar():
        codigo = t.proc.wait()
        for h in hilos:
            h.join(timeout=5)
        t.fin = time.time()
        t.codigo = codigo

    threading.Thread(target=esperar, daemon=True).start()
    with TRABAJOS_LOCK:
        TRABAJOS[t.id] = t
    return t


# ------------------------------------------------------------ archivos de trader/

def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def estado_archivos(solo=None):
    out = {}
    for k, rel in ARCHIVOS.items():
        if solo and k not in solo:
            continue
        ruta = os.path.join(TRADER, rel)
        if os.path.isfile(ruta):
            out[k] = {"existe": True, "mtime": os.path.getmtime(ruta), "datos": leer_json(ruta)}
        else:
            out[k] = {"existe": False}
    if not solo or "universe" in solo:
        ruta = os.path.join(TRADER, "universe.txt")
        if os.path.isfile(ruta):
            with open(ruta, encoding="utf-8", errors="replace") as fh:
                n = sum(1 for linea in fh if linea.strip())
            out["universe"] = {"existe": True, "mtime": os.path.getmtime(ruta), "datos": {"simbolos": n}}
        else:
            out["universe"] = {"existe": False}
    return out


CONFIG_TIPOS = {
    "budget": ("num", 1, 10 ** 9), "cash_buffer_pct": ("num", 0, 100), "max_position_pct": ("num", 1, 100),
    "max_order_usd": ("num", 1, 10 ** 9), "min_order_usd": ("num", 0, 10 ** 9),
    "max_loss_per_trade_usd": ("num", 0.01, 10 ** 9), "max_daily_loss_usd": ("num", 0.01, 10 ** 9),
    "max_trades_per_day": ("int", 1, 100), "max_orders_per_day": ("int", 1, 1000),
    "min_reward_risk": ("num", 0, 20), "require_stop": ("bool",), "no_entries_before": ("hhmm",),
    "no_entries_after": ("hhmm",), "flat_by": ("hhmm",), "blocked": ("syms",), "pdt_guard": ("bool",),
    "sec_user_agent": ("ua",),
}
# "paper", "allow_options", "allow_margin", "allow_short" y "fractional" no se tocan desde la app.


def guardar_config(cambios):
    ruta = os.path.join(TRADER, "config.json")
    cfg = leer_json(ruta)
    if not isinstance(cfg, dict):
        cfg = leer_json(entorno.REGLAS_EJEMPLO) or {}
    for k, v in cambios.items():
        if k not in CONFIG_TIPOS:
            raise Invalido("La app no cambia %r: edítalo a mano en trader/config.json" % k)
        tipo = CONFIG_TIPOS[k]
        if tipo[0] == "num":
            x = float(num(v, tipo[1], tipo[2], k))
            cfg[k] = int(x) if x == int(x) else x
        elif tipo[0] == "int":
            cfg[k] = int(entero(v, tipo[1], tipo[2], k))
        elif tipo[0] == "bool":
            cfg[k] = bool(v)
        elif tipo[0] == "hhmm":
            cfg[k] = hhmm(v)
        elif tipo[0] == "syms":
            cfg[k] = syms(v, 500) if (v and (v if isinstance(v, list) else str(v).strip())) else []
        elif tipo[0] == "ua":
            s = " ".join(str(v or "").split())
            if len(s) > 120:
                raise Invalido("El contacto SEC es demasiado largo")
            cfg[k] = s or "Your Name you@example.com"
    os.makedirs(TRADER, exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, ruta)
    return cfg


# ------------------------------------------------------------ velas de Yahoo

RANGOS = {("1d", "1m"), ("1d", "5m"), ("5d", "5m"), ("1mo", "5m"), ("5d", "15m"), ("1mo", "30m"), ("1mo", "1d"),
          ("3mo", "1d"), ("6mo", "1d"), ("1y", "1d"), ("2y", "1wk")}
CACHE = {}


def velas(simbolo, rango, intervalo):
    simbolo = sym(simbolo)
    if (rango, intervalo) not in RANGOS:
        raise Invalido("Rango no permitido")
    clave = (simbolo, rango, intervalo)
    ahora = time.time()
    if clave in CACHE and ahora - CACHE[clave][0] < 45:
        return CACHE[clave][1]
    q = urllib.parse.urlencode({"range": rango, "interval": intervalo, "includePrePost": "false"})
    ysym = simbolo.replace(".", "-")
    datos, error = None, None
    for host in ("query2", "query1"):
        url = "https://%s.finance.yahoo.com/v8/finance/chart/%s?%s" % (host, urllib.parse.quote(ysym), q)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                datos = json.loads(r.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            error = "Yahoo respondió %s" % e.code
            if e.code == 404:
                break
        except (urllib.error.URLError, OSError, ValueError) as e:
            error = "No se pudo conectar con Yahoo: %s" % e
    if datos is None:
        raise Invalido(error or "Yahoo no envió datos")
    res = ((datos.get("chart") or {}).get("result") or [None])[0]
    if not res:
        err = (datos.get("chart") or {}).get("error") or {}
        raise Invalido("Yahoo no tiene datos de %s: %s" % (simbolo, err.get("description") or "sin resultado"))
    meta = res.get("meta") or {}
    ts = res.get("timestamp") or []
    q0 = ((res.get("indicators") or {}).get("quote") or [{}])[0]
    barras = []
    for i, t in enumerate(ts):
        try:
            o, h, l, c = q0["open"][i], q0["high"][i], q0["low"][i], q0["close"][i]
        except (KeyError, IndexError, TypeError):
            continue
        if None in (o, h, l, c):
            continue
        v = (q0.get("volume") or [0] * len(ts))[i] or 0
        barras.append({"t": t, "o": round(o, 4), "h": round(h, 4), "l": round(l, 4), "c": round(c, 4), "v": v})
    out = {"simbolo": simbolo, "rango": rango, "intervalo": intervalo, "barras": barras,
           "precio": meta.get("regularMarketPrice"), "cierre_previo": meta.get("chartPreviousClose") or meta.get("previousClose"),
           "nombre": meta.get("longName") or meta.get("shortName") or simbolo, "moneda": meta.get("currency"),
           "consultado": ahora}
    CACHE[clave] = (ahora, out)
    return out


# ------------------------------------------------------------ HTTP

class Manejador(BaseHTTPRequestHandler):
    server_version = "MesaDeTrading/1.0"

    def log_message(self, fmt, *args):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in ("127.0.0.1:%d" % self.server.server_port, "localhost:%d" % self.server.server_port)

    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        if isinstance(cuerpo, (dict, list)):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        elif isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _api_ok(self):
        if not self._host_ok():
            self._enviar(403, {"error": "Host no permitido"})
            return False
        if self.headers.get("X-Mesa-Token") != TOKEN:
            self._enviar(403, {"error": "Falta el token de la app: recarga la página"})
            return False
        return True

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path in ESTATICOS:
            if not self._host_ok():
                return self._enviar(403, "Host no permitido", "text/plain; charset=utf-8")
            nombre, tipo = ESTATICOS[url.path]
            try:
                with open(os.path.join(WEB, nombre), "rb") as fh:
                    datos = fh.read()
            except OSError:
                return self._enviar(404, "No encontrado", "text/plain; charset=utf-8")
            if nombre == "index.html":
                datos = datos.replace(b"__MESA_TOKEN__", TOKEN.encode())
            return self._enviar(200, datos, tipo)
        if not url.path.startswith("/api/"):
            return self._enviar(404, "No encontrado", "text/plain; charset=utf-8")
        if not self._api_ok():
            return
        q = urllib.parse.parse_qs(url.query)
        try:
            if url.path == "/api/estado":
                solo = set((q.get("solo") or [""])[0].split(",")) - {""}
                return self._enviar(200, {"archivos": estado_archivos(solo or None), "ahora": time.time()})
            if url.path == "/api/trabajo":
                t = TRABAJOS.get((q.get("id") or [""])[0])
                if not t:
                    return self._enviar(404, {"error": "Tarea no encontrada"})
                desde = int((q.get("desde") or ["0"])[0] or 0)
                return self._enviar(200, t.estado(desde))
            if url.path == "/api/trabajos":
                with TRABAJOS_LOCK:
                    lista = [t.estado(len(t.lineas)) for t in TRABAJOS.values()]
                return self._enviar(200, {"trabajos": lista})
            if url.path == "/api/piloto":
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/velas":
                return self._enviar(200, velas((q.get("simbolo") or [""])[0], (q.get("rango") or ["1d"])[0],
                                               (q.get("intervalo") or ["5m"])[0]))
        except Invalido as e:
            return self._enviar(400, {"error": str(e)})
        except Exception as e:
            return self._enviar(500, {"error": "Error interno: %s" % e})
        return self._enviar(404, {"error": "Ruta desconocida"})

    def do_POST(self):
        url = urllib.parse.urlparse(self.path)
        if not self._api_ok():
            return
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 200000:
                raise Invalido("Petición demasiado grande")
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8") or "{}")
            if not isinstance(cuerpo, dict):
                raise Invalido("Cuerpo no válido")
            if url.path == "/api/ejecutar":
                skill = str(cuerpo.get("skill") or "")
                if skill not in CONSTRUCTORES:
                    raise Invalido("Skill desconocida")
                accion = str(cuerpo.get("accion") or "")
                argv = CONSTRUCTORES[skill](accion, cuerpo.get("params") or {})
                t = lanzar(skill, accion, argv)
                return self._enviar(200, t.estado(0))
            if url.path == "/api/detener":
                t = TRABAJOS.get(str(cuerpo.get("id") or ""))
                if t and t.codigo is None and t.proc:
                    t.proc.terminate()
                    t.agregar("err", "Detenida por ti.")
                return self._enviar(200, {"ok": True})
            if url.path == "/api/config":
                cfg = guardar_config(cuerpo.get("cambios") or {})
                return self._enviar(200, {"ok": True, "config": cfg})
            if url.path == "/api/piloto/iniciar":
                try:
                    PILOTO.iniciar(num(cuerpo.get("monto"), 50, 10 ** 8, "Monto"), cuerpo.get("auto"))
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/detener":
                PILOTO.detener()
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/auto":
                PILOTO.poner_auto(bool(cuerpo.get("auto")))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/estrategia":
                try:
                    PILOTO.poner_estrategia(opcion(cuerpo.get("estrategia"), ("ambas", "nasdaq", "acciones")))
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/modo":
                try:
                    PILOTO.poner_modo(opcion(cuerpo.get("modo"), ("manual", "paper_auto")))
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/revivir":
                try:
                    PILOTO.revivir()
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/linea":
                try:
                    PILOTO.poner_linea(num(cuerpo.get("linea"), 0.01, 10 ** 8, "Línea de muerte"))
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/cerrar_ahora":
                try:
                    PILOTO.cerrar_ahora()
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
            if url.path == "/api/piloto/responder":
                try:
                    PILOTO.responder(opcion(cuerpo.get("accion"), ("entre", "no_entre", "cerre", "comprar")), cuerpo.get("id"))
                except ValueError as e:
                    raise Invalido(str(e))
                return self._enviar(200, PILOTO.estado())
        except Invalido as e:
            return self._enviar(400, {"error": str(e)})
        except ValueError:
            return self._enviar(400, {"error": "JSON no válido"})
        except Exception as e:
            return self._enviar(500, {"error": "Error interno: %s" % e})
        return self._enviar(404, {"error": "Ruta desconocida"})


def cuidar_revisor(parar, cada=60):
    """Mantiene encendido «revisor.py vigilar» mientras el piloto esté encendido: lleva el diario y llena tu base de datos.
    Si se cae, lo vuelve a levantar. Al cerrar la mesa el revisor pierde su salida y termina solo tras su última copia."""
    proc = None

    def escuchar(p):
        dicho, fallo = None, False
        for crudo in p.stdout:   # en la ventana negra solo se ven las fallas, y no se repiten mientras sigan igual
            linea = crudo.decode("utf-8", "replace").rstrip()
            if linea.startswith(("No pude", "Revisión fallida")):
                fallo = True
                if linea != dicho:
                    dicho = linea
                    print("[revisor] %s" % linea, flush=True)
            elif linea.startswith("["):   # resumen: cierra cada revisión (los avisos van con sangría)
                if dicho and not fallo:
                    dicho = None
                    print("[revisor] Ya funciona de nuevo.", flush=True)
                fallo = False

    try:
        while not parar.is_set():
            try:
                if PILOTO.s.get("activo") and (proc is None or proc.poll() is not None) and not revisor.otro_vigilando():
                    proc = subprocess.Popen([PY, os.path.join(RAIZ, "app", "revisor.py"), "vigilar"], cwd=RAIZ, stdin=subprocess.DEVNULL,
                                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                            env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", ALPACA_ENTORNO=entorno.ENTORNO),
                                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    threading.Thread(target=escuchar, args=(proc,), daemon=True).start()
                    print("[revisor] Encendido: anota los movimientos cada 5 minutos%s." % (" y llena tu base de datos" if base_sql.motor() else ""), flush=True)
            except Exception as e:  # noqa: BLE001 (sin revisor, la mesa y el piloto siguen igual)
                print("[revisor] No pude encenderlo: %s" % e, flush=True)
            parar.wait(cada)
    finally:
        if proc and proc.poll() is None:
            proc.terminate()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Interfaz gráfica de la mesa de trading")
    ap.add_argument("--puerto", type=int, default=8765)
    ap.add_argument("--no-abrir", action="store_true", help="no abrir el navegador")
    ap.add_argument("--reloj-prueba", metavar="'AAAA-MM-DD HH:MM'",
                    help="solo para ensayar: el piloto usa este reloj de Nueva York en vez del real")
    ap.add_argument("--velocidad", type=float, default=1.0, help="con --reloj-prueba: minutos de prueba por minuto real")
    ap.add_argument("--sin-auto", action="store_true", help="no encender el piloto solo aunque esté marcado (vista previa)")
    a = ap.parse_args(argv)
    entorno.preparar()
    global PILOTO
    prueba = None
    if a.reloj_prueba:
        prueba = __import__("datetime").datetime.strptime(a.reloj_prueba, "%Y-%m-%d %H:%M")
        print("MODO PRUEBA: el piloto usa el reloj %s Nueva York a velocidad x%s." % (a.reloj_prueba, a.velocidad))
    PILOTO = Piloto(RAIZ, PY, velas, guardar_config, prueba=prueba, velocidad=a.velocidad, datos=entorno.DATOS)
    servidor = None
    for puerto in range(a.puerto, a.puerto + 15):
        try:
            servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
            break
        except OSError:
            continue
    if servidor is None:
        print("No encontré un puerto libre entre %d y %d." % (a.puerto, a.puerto + 14))
        return 1
    servidor.daemon_threads = True
    url = "http://127.0.0.1:%d/" % servidor.server_port
    print("Mesa de trading abierta en %s" % url)
    print("Solo se ve desde este equipo. Cierra esta ventana (o Ctrl+C) para apagarla.")
    if entorno.REAL:
        falta = entorno.falta_para_real()
        print("\n*** CUENTA REAL: esta mesa opera con DINERO DE VERDAD. Cada compra te pedirá confirmación. ***")
        print("Para volver a la cuenta de prueba: python instalar.py prueba\n")
        if falta:
            print("Todavía no puede operar. Falta: %s." % "; ".join(falta))
    if not a.no_abrir:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    parar_revisor, hilo_revisor = threading.Event(), None
    if not a.sin_auto:
        PILOTO.arrancar_si_auto()
        if not prueba:
            hilo_revisor = threading.Thread(target=cuidar_revisor, args=(parar_revisor,), daemon=True)
            hilo_revisor.start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        parar_revisor.set()
        if hilo_revisor:
            hilo_revisor.join(5)
        PILOTO.parar.set()
        PILOTO._soltar_candado()
        for t in list(TRABAJOS.values()):
            if t.codigo is None and t.proc:
                t.proc.terminate()
        servidor.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
