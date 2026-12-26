"""Backtest del bot actual de la mesa de trading. Solo biblioteca estándar.

    python app/pruebas/backtest_bot.py                 # 40 sesiones, carpeta de caché por defecto
    python app/pruebas/backtest_bot.py 22              # el último mes (22 sesiones)
    python app/pruebas/backtest_bot.py 40 D:/cache     # otra carpeta para los datos descargados

Reproduce las reglas del piloto con datos reales de Yahoo (velas de 5 min de los últimos ~60 días):
  - lista diaria de 8 alcistas con los cierres del día ANTERIOR (escáner), precio >= $5, volumen >= 1M,
    que el saldo alcance para >= 3 acciones
  - ruptura: primera vela de 5 min que CIERRA sobre el máximo del rango de 15 min (hasta las 15:30)
  - filtro de mercado: SPY sobre su apertura y sobre la mitad de su rango
  - amplitud: >= 55 % de las 400 acciones más negociadas sobre su apertura
  - objetivo: P.OBJETIVO_R (1R desde el 25-12-2026; antes 2R)
  - Máquina del tiempo (skill trader-timemachine) con --offline, solo si P.SIMULACION_FRENA (apagada desde el 25-12-2026)
  - todo el saldo en cada operación (interés compuesto), US$2,50 por operación y US$5 por día de pérdida máxima,
    una posición a la vez, sin límite de operaciones, cierre 15:55, costos 0,10 % por lado, muerte bajo US$95
  - segunda variante: también vende en corto (espejo de las reglas) cuando el mercado baja parejo
    (el piloto real todavía NO opera en corto)

OJO, SESGO: ordena las listas de días pasados con el volumen del día de la DESCARGA (dato que el bot no tenía) y los
resultados cambian mucho según cuándo se descargue: el mismo período (22 oct a 18 dic 2026, reglas antiguas) dio US$112,74 con
datos bajados hacia el 18-12-2026 y US$99,06 con datos del 25-12-2026. No lo uses para decidir si una regla gana; ver la sección 12 de DOCUMENTACION.md.

La primera vez descarga ~1 GB de velas (unas 30 a 40 min). La caché va FUERA de esta carpeta:
por defecto en %LOCALAPPDATA%/mesa-de-trading/cache. Resultados hipotéticos con datos pasados; no es consejo de inversión.
"""
import datetime as dt
import json
import math
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N_DIAS = int(sys.argv[1]) if len(sys.argv) > 1 else 40
CACHE = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "mesa-de-trading", "cache")
os.makedirs(os.path.join(CACHE, "5m"), exist_ok=True)
sys.path.insert(0, os.path.join(RAIZ, ".claude", "skills", "trader-scanner"))
sys.path.insert(0, os.path.join(RAIZ, "app"))
import scan as SC   # noqa: E402
import piloto as P  # noqa: E402

TM = os.path.join(RAIZ, ".claude", "skills", "trader-timemachine", "timemachine.py")
COSTO, MONTO, MAX_LOSS, MAX_DIA, LINEA, UMBRAL = 0.001, 100.0, 2.5, 5.0, 95.0, 0.55


def log(*a):
    print(*a, flush=True)


def piso(x):
    return math.floor(x * 100 + 1e-9) / 100


def techo(x):
    return math.ceil(x * 100 - 1e-9) / 100


def redondo(x):
    return math.floor(x * 100 + 0.5) / 100


def ampm(m):
    h, mm = m // 60, m % 60
    return "%d:%02d %s" % ((h - 1) % 12 + 1, mm, "AM" if h < 12 else "PM")


def hhmm(m):
    return "%02d:%02d" % (m // 60, m % 60)


def cargar(sym):
    f = os.path.join(CACHE, "5m", sym + ".json")
    if not os.path.exists(f):
        try:
            txt = SC.yahoo_get(SC.chart_path(sym, "60d", "5m"))
            open(f, "w", encoding="utf-8").write(txt if isinstance(txt, str) else json.dumps(txt))
        except Exception:  # noqa: BLE001
            return None
    try:
        s = SC.parse_chart(open(f, encoding="utf-8").read(), sym)
    except Exception:  # noqa: BLE001
        return None
    dias = {}
    for i, t in enumerate(s["t"]):
        o, h, l, c = s["o"][i], s["h"][i], s["l"][i], s["c"][i]
        if None in (o, h, l, c):
            continue
        et = SC.ts_to_eastern(t)
        if et.minute % 5 or et.second:
            continue
        dias.setdefault(et.date(), []).append({"m": et.hour * 60 + et.minute, "o": o, "h": h, "l": l, "c": c})
    for d in dias:
        dias[d].sort(key=lambda b: b["m"])
    return dias


SPY = cargar("SPY")
sesiones = sorted(d for d, bs in SPY.items() if len(bs) >= 78)
dias = sesiones[-N_DIAS:]
dset = set(dias)

# ---------------- amplitud con las 400 más negociadas (apertura de hoy como referencia)
_fd = os.path.join(CACHE, "diario_6mo.json")
if not os.path.exists(_fd):
    log("descargando cierres diarios del universo (2 a 3 minutos)...")
    _u = [l.split("|")[0].strip() for l in open(os.path.join(RAIZ, "trader", "universe.txt"), encoding="utf-8") if l.strip()]
    json.dump(SC.fetch_spark(_u, "6mo", "1d", SC.PAUSE)[0], open(_fd, "w", encoding="utf-8"))
D = json.load(open(_fd, encoding="utf-8"))
rank = sorted(D, key=lambda k: -(((D[k].get("meta") or {}).get("regularMarketVolume") or 0) * ((D[k].get("meta") or {}).get("regularMarketPrice") or 0)))
top = rank[:400]
arriba = {d: [0] * 78 for d in dias}
abajo = {d: [0] * 78 for d in dias}
total = {d: [0] * 78 for d in dias}
for sym in top:
    dd = cargar(sym)
    if not dd:
        continue
    for d in dset & set(dd):
        bs = dd[d]
        if not bs or bs[0]["m"] != 570:
            continue
        ap = bs[0]["o"]
        for b in bs:
            k = (b["m"] - 570) // 5
            if 0 <= k < 78:
                total[d][k] += 1
                arriba[d][k] += b["c"] > ap
                abajo[d][k] += b["c"] < ap
log("amplitud: %d acciones; días %s a %s" % (len(top), dias[0], dias[-1]))


def amp(d, m, lado):
    k = (m - 5 - 570) // 5
    while k >= 0 and not total[d][k]:
        k -= 1
    if k < 0:
        return None
    return (arriba if lado == "buy" else abajo)[d][k] / total[d][k]


def rango(barras):
    if len(barras) < 75 or [b["m"] for b in barras[:3]] != [570, 575, 580]:
        return None
    return max(b["h"] for b in barras[:3]), min(b["l"] for b in barras[:3])


def spy_lado(d, m):
    spy = SPY[d]
    r = rango(spy)
    prev = [b for b in spy if b["m"] + 5 <= m]
    if not r or not prev:
        return None
    c, mid = prev[-1]["c"], (r[0] + r[1]) / 2
    return "buy" if (c > spy[0]["o"] and c > mid) else "sell" if (c < spy[0]["o"] and c < mid) else None


TM_F = os.path.join(CACHE, "tm.json")
TMC = json.load(open(TM_F, encoding="utf-8")) if os.path.exists(TM_F) else {}


def maquina(lado, sym, dia, m, entry, stop, target):
    k = ("sell|" if lado == "sell" else "") + "%s|%s|%s|%s|%s" % (sym, dia, entry, stop, target)
    if k not in TMC:
        p = subprocess.run([sys.executable, TM, "run", "--json", "--offline", os.path.join(CACHE, "5m", sym + ".json"),
                            "--symbol", sym, "--side", lado, "--date", dia.isoformat(), "--entry", str(entry), "--stop", str(stop),
                            "--target", str(target), "--entry-time", ampm(m), "--until", "15:55", "--now", "%s %s" % (dia, hhmm(m + 1))],
                           cwd=RAIZ, capture_output=True, timeout=600, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        try:
            r = json.loads(p.stdout.decode("utf-8", "replace"))
            TMC[k] = {"ok": True, "verdict": r.get("verdict"), "avg_R": (r.get("mc") or {}).get("avg_R")}
        except ValueError:
            TMC[k] = {"ok": False}
        json.dump(TMC, open(TM_F, "w", encoding="utf-8"))
    return TMC[k]


lejos = SC.eastern_to_utc(dt.datetime(2030, 1, 1))
serie = {}
for sym, s in D.items():
    vol = (s.get("meta") or {}).get("regularMarketVolume") or 0
    if vol >= 1_000_000:
        b = SC.daily_closes(s, lejos)
        if len(b) >= 30:
            serie[sym] = (b, vol)


def listas(dia):
    alc, baj = [], []
    for sym, (b, vol) in serie.items():
        c = [x for d, x in b if d < dia]
        if len(c) < 30 or c[-1] < 5 or int(MONTO // c[-1]) < P.MIN_ACCIONES:
            continue
        tags, _ = SC.find_setups(c)
        ok = [t for t in tags if t in P.SETUP_PESO]
        if ok:
            alc.append((-(max(P.SETUP_PESO[t] for t in ok) + 0.5 * (len(ok) - 1)), -c[-1] * vol, sym))
        ma20, ma20p = sum(c[-20:]) / 20, sum(c[-21:-1]) / 20
        bt = ([3] if c[-1] < min(c[-21:-1]) else []) + ([2] if c[-2] > ma20p and c[-1] < ma20 else [])
        if bt:
            baj.append((-(max(bt) + 0.5 * (len(bt) - 1)), -c[-1] * vol, sym))
    return [s for *_, s in sorted(alc)[:P.LISTA_MAX]], [s for *_, s in sorted(baj)[:P.LISTA_MAX]]


LISTAS = {d: listas(d) for d in dias}
V5 = {s: cargar(s) for s in sorted({s for a, b in LISTAS.values() for s in a + b})}
log("acciones vigiladas en total: %d" % len(V5))


def simular(nombre, con_baja):
    saldo, muerto, ops = MONTO, None, []
    for dia in dias:
        if muerto:
            continue
        alc, baj = LISTAS[dia]
        cand = []
        for lado, lista in (("buy", alc), ("sell", baj if con_baja else [])):
            for orden, sym in enumerate(lista):
                dd = V5.get(sym)
                if not dd or dia not in dd:
                    continue
                r = rango(dd[dia])
                if not r:
                    continue
                for b in dd[dia][3:]:
                    if b["m"] + 5 > 930:
                        break
                    if (b["c"] > r[0]) if lado == "buy" else (b["c"] < r[1]):
                        cand.append((b["m"] + 5, orden, lado, sym, round(b["c"], 2), r))
                        break
        cand.sort()
        libre, riesgo_dia = 0, 0.0
        for m, _, lado, sym, entry, (oh, ol) in cand:
            if m < libre or spy_lado(dia, m) != lado:
                continue
            a = amp(dia, m, lado)
            if a is None or a < UMBRAL:
                continue
            if lado == "buy":
                stop = piso((oh + ol) / 2)
                riesgo = round(entry - stop, 4)
                objetivo = redondo(entry + P.OBJETIVO_R * riesgo)
            else:
                stop = techo((oh + ol) / 2)
                riesgo = round(stop - entry, 4)
                objetivo = redondo(entry - P.OBJETIVO_R * riesgo)
            if riesgo <= 0 or riesgo < entry * 0.0005 or objetivo <= 0:
                continue
            if P.SIMULACION_FRENA:
                t = maquina(lado, sym, dia, m, entry, stop, objetivo)
                if not t["ok"] or not P.pasa_simulacion(t["verdict"], t["avg_R"]):
                    continue
            acc = min(int(MAX_LOSS // riesgo), int(saldo // entry))
            if acc < 1 or acc * entry < 5 or riesgo_dia + acc * riesgo > MAX_DIA + 1e-9:
                continue
            bs = [b for b in V5[sym][dia] if b["m"] >= m and b["m"] + 5 <= 955]
            if not bs:
                continue
            if lado == "buy":
                ent, res = bs[0]["o"] * (1 + COSTO), None
                for b in bs:
                    if b["l"] <= stop:
                        res = ("stop", b["m"] + 5, (min(stop, b["o"]) if b["o"] < stop else stop) * (1 - COSTO)); break
                    if b["h"] >= objetivo:
                        res = ("objetivo", b["m"] + 5, max(objetivo, b["o"]) if b["o"] > objetivo else objetivo); break
                res = res or ("cierre", bs[-1]["m"] + 5, bs[-1]["c"] * (1 - COSTO))
                pl = (res[2] - ent) * acc
            else:
                ent, res = bs[0]["o"] * (1 - COSTO), None
                for b in bs:
                    if b["h"] >= stop:
                        res = ("stop", b["m"] + 5, (max(stop, b["o"]) if b["o"] > stop else stop) * (1 + COSTO)); break
                    if b["l"] <= objetivo:
                        res = ("objetivo", b["m"] + 5, min(objetivo, b["o"]) if b["o"] < objetivo else objetivo); break
                res = res or ("cierre", bs[-1]["m"] + 5, bs[-1]["c"] * (1 + COSTO))
                pl = (ent - res[2]) * acc
            pl = round(pl, 2)
            saldo += pl
            ops.append({"fecha": dia.isoformat(), "lado": "sube" if lado == "buy" else "baja", "symbol": sym, "hora": ampm(m),
                        "acc": acc, "monto": round(acc * entry, 2), "salida": res[0], "pl": pl, "saldo": round(saldo, 2)})
            if saldo < LINEA and not muerto:
                muerto = dia.isoformat()
            libre = res[1]
            riesgo_dia += acc * riesgo
    mitad = dias[len(dias) // 2].isoformat()
    minimo = min([MONTO] + [o["saldo"] for o in ops])
    log("\n%s: US$100 -> US$%.2f | mínimo US$%.2f | %d operaciones (%d ganadoras) | 1ª mitad US$%+.2f, 2ª mitad US$%+.2f | %s"
        % (nombre, saldo, minimo, len(ops), sum(1 for o in ops if o["pl"] > 0),
           sum(o["pl"] for o in ops if o["fecha"] < mitad), sum(o["pl"] for o in ops if o["fecha"] >= mitad),
           ("MURIÓ el %s" % muerto) if muerto else "sobrevive"))
    for lado in ("sube", "baja"):
        l = [o for o in ops if o["lado"] == lado]
        if l:
            log("   apostando a que %s: %2d operaciones, %2d ganadoras, US$%+.2f" % (lado, len(l), sum(1 for o in l if o["pl"] > 0), sum(o["pl"] for o in l)))
    log("   máximo de operaciones en un día: %d" % (max([sum(1 for o in ops if o["fecha"] == d.isoformat()) for d in dias] or [0])))
    for o in ops:
        log("     %s %-4s %-5s %s %2d acc. (US$%6.2f) -> %-8s US$%+.2f | saldo US$%.2f" % (o["fecha"][5:], o["lado"], o["symbol"], o["hora"].rjust(8), o["acc"], o["monto"], o["salida"], o["pl"], o["saldo"]))
    return {"nombre": nombre, "final": round(saldo, 2), "minimo": minimo, "muerto": muerto, "ops": ops}


res = [simular("SOLO SUBIDA (bot actual)", False), simular("SUBIDA + BAJADA", True)]
json.dump({"dias": [d.isoformat() for d in dias], "variantes": res}, open(os.path.join(CACHE, "resultado_backtest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
log("\nlisto")
