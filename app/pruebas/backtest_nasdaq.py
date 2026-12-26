"""Backtest de la estrategia del Nasdaq (TQQQ / SQQQ) con la MISMA función que decide en el piloto. Solo biblioteca estándar.

    python app/pruebas/backtest_nasdaq.py            # de 2016 a hoy
    python app/pruebas/backtest_nasdaq.py 2024-05-10 # desde esa fecha

Datos: velas de 5 minutos de Alpaca (solo lectura, con tus claves). La primera vez baja unos
11 años de QQQ, TQQQ y SQQQ (3 a 5 minutos) a %LOCALAPPDATA%/mesa-de-trading/cache; después solo agrega lo nuevo.

Reglas, las del piloto: revisa cada 30 minutos de 10:00 a 15:30; señal de subida compra TQQQ, de bajada compra SQQQ; compra en la
apertura de la vela siguiente; stop de protección NQ_STOP; vende por señal o a las 15:55; una compra por fondo y por día; pérdidas
máximas del día hasta US$5; acciones enteras con US$100 a los precios de hoy; costo NQ_COSTO por lado. No opera días de cierre anticipado.
Señal y datos de cada momento usan solo velas ya cerradas. Resultados hipotéticos con datos pasados; no es consejo de inversión.
"""
import datetime as dt
import json
import os
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "app"))
import entorno  # noqa: E402
import piloto as P  # noqa: E402
from alpaca_paper import BASE_DATOS  # noqa: E402

CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "mesa-de-trading", "cache")
FONDOS = (P.NQ_SENAL, P.NQ_SUBE, P.NQ_BAJA)
PUBLICADA = "2024-05-10"   # fecha de la primera versión del estudio: lo posterior no pudo influir en sus reglas
SALDO, PERDIDA_MAX, DIA_MAX, FIN = 100.0, 2.5, 5.0, 955


def pagina(sym, ini, fin, tok):
    q = dict(symbols=sym, timeframe="5Min", start=ini, end=fin, limit=10000, adjustment="split", feed="sip")
    if tok:
        q["page_token"] = tok
    cab = {"APCA-API-KEY-ID": entorno.leer("ALPACA_API_KEY", ""), "APCA-API-SECRET-KEY": entorno.leer("ALPACA_SECRET_KEY", ""),
           "User-Agent": "mesa-de-trading/1.0"}
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE_DATOS + "/v2/stocks/bars?" + urllib.parse.urlencode(q), headers=cab), timeout=40) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise SystemExit("Alpaca respondió %s. Revisa tus claves: python instalar.py revisar." % e.code)
        except OSError:
            pass
        time.sleep(6 * (i + 1))   # el plan gratuito permite 200 consultas por minuto
    raise SystemExit("Alpaca no respondió. Prueba más tarde.")


def bajar(tarea):
    sym, ini, fin = tarea
    out, tok = {}, None
    while True:
        d = pagina(sym, ini + "T00:00:00Z", fin + "T23:59:00Z", tok)
        for b in (d.get("bars") or {}).get(sym) or []:
            ny = P.epoch_a_ny(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).timestamp())
            m = ny.hour * 60 + ny.minute
            if 570 <= m < 960:
                out.setdefault(ny.date().isoformat(), {})[m] = {"o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "v": b["v"]}
        tok = d.get("next_page_token")
        if not tok:
            return sym, out


def datos():
    ruta = os.path.join(CACHE, "nasdaq_5m.json")
    try:
        with open(ruta, encoding="utf-8") as fh:
            D = {s: {d: {int(m): b for m, b in v.items()} for d, v in x.items()} for s, x in json.load(fh).items()}
    except (OSError, ValueError):
        D = {s: {} for s in FONDOS}
    ayer = dt.date.today() - dt.timedelta(days=1)
    tareas = []
    for s in FONDOS:
        desde = dt.date.fromisoformat(max(D[s])) if D[s] else dt.date(2016, 1, 1)
        while desde <= ayer:
            hasta = min(desde + dt.timedelta(days=180), ayer)
            tareas.append((s, desde.isoformat(), hasta.isoformat()))
            desde = hasta + dt.timedelta(days=1)
    if tareas:
        print("Bajando velas de Alpaca (%d tramos)..." % len(tareas), flush=True)
        with ThreadPoolExecutor(3) as ex:
            for s, o in ex.map(bajar, tareas):
                D[s].update(o)
        os.makedirs(CACHE, exist_ok=True)
        with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(D, fh)
        os.replace(ruta + ".tmp", ruta)
    return D


def simular(D, desde="2016"):
    """[(fecha, fondo, hora de compra, hora de venta, motivo, US$)]"""
    Q = D[P.NQ_SENAL]
    fechas = sorted(Q)
    hoy = {s: D[s][max(D[s])][max(D[s][max(D[s])])]["c"] for s in (P.NQ_SUBE, P.NQ_BAJA)}   # precio de hoy: define cuántas acciones caben
    ops, sesiones = [], []
    for i, d in enumerate(fechas):
        if d < desde or len(Q[d]) < 76 or any(len(D[s].get(d) or {}) < 70 for s in hoy):
            continue   # cierre anticipado o datos incompletos
        ventana = {x: Q[x] for x in fechas[max(0, i - 25):i + 1]}
        senal = {}
        for marca in range(P.NQ_DESDE, P.NQ_HASTA + 1, P.NQ_PASO):
            try:
                senal[marca] = P.senal_de(ventana, d, marca)["q"]
            except ValueError:
                senal[marca] = None
        if all(v is None for v in senal.values()):
            continue
        sesiones.append(d)
        pos, usados, riesgo = None, set(), 0.0
        for m in range(P.NQ_DESDE, FIN, 5):
            q = senal.get(m)
            if pos and q is not None and q != pos["q"] and m in pos["b"]:
                ops.append((d, pos["s"], pos["m"], m, "señal", pos["n"] * (pos["b"][m]["o"] * pos["k"] * (1 - P.NQ_COSTO) - pos["e"])))
                pos = None
            if not pos and q and m < P.NQ_HASTA:   # a las 15:30 ya no compra: solo mantiene o vende
                s = P.NQ_SUBE if q > 0 else P.NQ_BAJA
                b = D[s][d]
                if s not in usados and m in b:
                    k = hoy[s] / b[m]["o"]
                    dist = min(hoy[s] * P.NQ_STOP, 0.98 * PERDIDA_MAX)
                    n = min(int(PERDIDA_MAX // dist), int(SALDO // hoy[s]))
                    if n and riesgo + n * dist <= DIA_MAX:
                        pos = {"s": s, "q": q, "m": m, "b": b, "k": k, "n": n, "e": hoy[s] * (1 + P.NQ_COSTO), "stop": hoy[s] - dist}
                        usados.add(s)
                        riesgo += n * dist
            if pos and m in pos["b"] and pos["b"][m]["l"] * pos["k"] <= pos["stop"]:
                p = min(pos["stop"], pos["b"][m]["o"] * pos["k"])
                ops.append((d, pos["s"], pos["m"], m + 5, "stop", pos["n"] * (p * (1 - P.NQ_COSTO) - pos["e"])))
                pos = None
        if pos:
            u = max(x for x in pos["b"] if x < FIN)
            ops.append((d, pos["s"], pos["m"], FIN, "cierre", pos["n"] * (pos["b"][u]["c"] * pos["k"] * (1 - P.NQ_COSTO) - pos["e"])))
    return ops, sesiones


def linea(nombre, ops, ses):
    pl = [o[5] for o in ops]
    if len(pl) < 5:
        print("%-34s %d operaciones" % (nombre, len(pl)))
        return
    ac = mx = caida = 0.0
    for x in pl:
        ac += x
        mx = max(mx, ac)
        caida = min(caida, ac - mx)
    err = st.stdev(pl) / len(pl) ** .5
    print("%-34s %5d ops (%.1f por semana) · gana %2.0f %% · US$%+7.2f (%+.2f al año) · por operación %+.3f ± %.3f · peor caída US$%.2f"
          % (nombre, len(pl), 5 * len(pl) / len(ses), 100 * sum(x > 0 for x in pl) / len(pl), sum(pl), sum(pl) / len(ses) * 252, st.mean(pl), err, caida))


def main():
    desde = sys.argv[1] if len(sys.argv) > 1 else "2016"
    ops, ses = simular(datos(), desde)
    print("Nasdaq con US$100 y las reglas del piloto, %s a %s (%d sesiones), costo %.2f %% por lado\n" % (ses[0], ses[-1], len(ses), 100 * P.NQ_COSTO))
    linea("Todo", ops, ses)
    for n, f in (("Antes de publicarse el estudio", lambda d: d < PUBLICADA), ("Después de publicarse", lambda d: d >= PUBLICADA)):
        s = [d for d in ses if f(d)]
        if s:
            linea(n, [o for o in ops if f(o[0])], s)
            for fondo in (P.NQ_SUBE, P.NQ_BAJA):
                linea("   solo " + fondo, [o for o in ops if f(o[0]) and o[1] == fondo], s)
    a = {}
    for o in ops:
        a[o[0][:4]] = a.get(o[0][:4], 0) + o[5]
    print("\nPor año: " + " | ".join("%s %+.1f" % x for x in sorted(a.items())))
    por = {}
    for o in ops:
        por.setdefault(o[0], []).append(o[5])
    for nombre, n in (("8 semanas", 40), ("1 año", 252)):
        fin, bajo = [], 0
        for i in range(len(ses) - n):
            s = SALDO
            for d in ses[i:i + n]:
                for x in por.get(d, []):
                    s += x if s >= 95 else 0
            bajo += s < 95
            fin.append(s)
        if fin:
            fin.sort()
            print("Empezando cualquier día, tras %s: baja de US$95 el %.0f %% de las veces; saldo mediano US$%.1f (10 %% peor US$%.1f, 10 %% mejor US$%.1f)"
                  % (nombre, 100 * bajo / len(fin), fin[len(fin) // 2], fin[len(fin) // 10], fin[9 * len(fin) // 10]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
