"""Simulación del bot sesión por sesión ejecutando LAS SKILLS REALES en cada decisión. Solo biblioteca estándar.

    python app/pruebas/simular_con_skills.py            # las últimas 22 sesiones (un mes)
    python app/pruebas/simular_con_skills.py 10         # las últimas 10
    python app/pruebas/simular_con_skills.py 22 D:/cache

A diferencia de backtest_bot.py (que reproduce las reglas en Python), aquí cada paso llama al script de su skill,
con el reloj puesto en ese día y esa hora (--now), igual que el piloto:

  antes de abrir  trader-scanner  scan.py daily  (cierres hasta el día anterior)
                  trader-news     news.py        (titulares de las 48 h previas; descarta noticias propias de riesgo)
  en la sesión    trader-scanner  scan.py orb    (qué acciones de la lista rompieron y a qué hora)
                  trader-entry    entry.py check (confirma la ruptura a esa hora)
                  -- filtros del piloto: SPY a favor y amplitud >= 55 % --
                  trader-exit     exit.py plan   (stop a la mitad del rango, objetivo P.OBJETIVO, cierre 15:55)
                  trader-timemachine  run        (10.000 simulaciones; solo informa, salvo P.SIMULACION_FRENA)
                  trader-budget   size.py        (tamaño con TODO el saldo del bot: el budget se actualiza tras cada venta)
                  trader-risk     check.py       (PASS o BLOCK con tus límites del día)
                  trader-alerts   alerts.py add --from-plan
                  trader-broker   ticket.py show / fill / flatten
  la ejecución de la orden se simula con las velas de 5 min (stop primero si una vela toca ambos), costo 0,10 % por lado.

Trabaja en una COPIA de trader/ dentro de la carpeta de caché: no toca los archivos del bot real.
Necesita la caché de backtest_bot.py (velas de 5 min del SPY y de las 400 más negociadas, y los cierres diarios).
Resultados hipotéticos con datos pasados; no es consejo de inversión.
"""

import collections
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SK = os.path.join(RAIZ, ".claude", "skills")
sys.path.insert(0, os.path.join(SK, "trader-scanner"))
sys.path.insert(0, os.path.join(RAIZ, "app"))
import scan as SC  # noqa: E402
import piloto as P  # noqa: E402

N_DIAS = int(sys.argv[1]) if len(sys.argv) > 1 else 22
CACHE = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "mesa-de-trading", "cache")
MONTO, LINEA, COSTO, UMBRAL = 100.0, 95.0, 0.001, 0.55
PY = sys.executable
TRAB = os.path.join(CACHE, "simulacion_skills")
T = os.path.join(TRAB, "trader")
LLAMADAS = collections.Counter()
LOG = []


def log(*a):
    txt = " ".join(str(x) for x in a)
    LOG.append(txt)
    print(txt, flush=True)


def leer(ruta, defecto=None):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return defecto


def escribir(ruta, doc):
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)


def skill(carpeta, script, args, timeout=420):
    LLAMADAS[carpeta] += 1
    r = subprocess.run([PY, os.path.join(SK, carpeta, script)] + args, cwd=TRAB, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return r.returncode, r.stdout or "", r.stderr or ""


def js(out):
    try:
        return json.loads(out)
    except ValueError:
        i = out.find("{")
        try:
            return json.loads(out[i:]) if i >= 0 else None
        except ValueError:
            return None


def ultima(txt, n=1):
    l = [x for x in (txt or "").strip().splitlines() if x.strip()]
    return " | ".join(l[-n:])[:220]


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


def hhmm(m):
    return "%02d:%02d" % (m // 60, m % 60)


# ------------------------------------------------------------------ preparación
FD = os.path.join(CACHE, "diario_6mo.json")
if not os.path.exists(FD) or not os.path.exists(os.path.join(CACHE, "5m", "SPY.json")):
    sys.exit("Falta la caché: corre primero  python app/pruebas/backtest_bot.py  (descarga los datos).")
shutil.rmtree(TRAB, ignore_errors=True)
os.makedirs(os.path.join(T, "state"))
cfg = leer(os.path.join(RAIZ, "trader", "config.json"), {})
cfg["budget"] = MONTO
escribir(os.path.join(T, "config.json"), cfg)
shutil.copy(os.path.join(RAIZ, "trader", "universe.txt"), os.path.join(T, "universe.txt"))
NOMBRES = {}
for linea in open(os.path.join(T, "universe.txt"), encoding="utf-8", errors="replace"):
    s_, _, n_ = linea.strip().partition("|")
    if s_:
        NOMBRES[s_.upper()] = n_

SPY = cargar("SPY")
dias = [d for d in sorted(SPY) if len(SPY[d]) >= 75 and SPY[d][0]["m"] == 570][-N_DIAS:]
D = json.load(open(FD, encoding="utf-8"))

# cierres diarios como un paquete de gráficos v8 para el escáner (--offline). Sin el precio actual en meta:
# así el filtro de precio usa el último cierre antes de ese día (el volumen sigue siendo el reciente).
BUNDLE = os.path.join(TRAB, "cierres_diarios.json")
paq = {}
for sym, s in D.items():
    meta = {k: v for k, v in (s.get("meta") or {}).items() if k not in ("regularMarketPrice", "fulldayPrice")}
    paq[sym] = {"chart": {"result": [{"meta": meta, "timestamp": s["t"], "indicators": {"quote": [{"close": s["c"]}]}}], "error": None}}
escribir(BUNDLE, paq)
del paq

# amplitud: las 400 acciones más negociadas, % sobre su apertura en cada vela de 5 min
rank = sorted(D, key=lambda k: -(((D[k].get("meta") or {}).get("regularMarketVolume") or 0) * ((D[k].get("meta") or {}).get("regularMarketPrice") or 0)))
dset = set(dias)
arriba = {d: [0] * 78 for d in dias}
total = {d: [0] * 78 for d in dias}
for sym in rank[:400]:
    dd = cargar(sym)
    for d in dset & set(dd or {}):
        bs = dd[d]
        if not bs or bs[0]["m"] != 570:
            continue
        for b in bs:
            k = (b["m"] - 570) // 5
            if 0 <= k < 78:
                total[d][k] += 1
                arriba[d][k] += b["c"] > bs[0]["o"]
del D


def amplitud(d, m):
    k = (m - 5 - 570) // 5
    while k >= 0 and not total[d][k]:
        k -= 1
    return None if k < 0 else arriba[d][k] / total[d][k]


def spy_a_favor(d, m):
    spy = SPY[d]
    prev = [b for b in spy if b["m"] + 5 <= m]
    r = spy[:3]
    if len(r) < 3 or not prev:
        return False, "el SPY aún no completa su rango"
    mitad = (max(b["h"] for b in r) + min(b["l"] for b in r)) / 2
    c = prev[-1]["c"]
    return c > spy[0]["o"] and c > mitad, "SPY %.2f, apertura %.2f, mitad %.2f" % (c, spy[0]["o"], mitad)


def anotar_broker(rec, ds, m):
    ruta = os.path.join(T, "state", "broker.json")
    st = leer(ruta, None) or {"orders": []}
    st.setdefault("orders", []).append(dict(rec, at="%sT%s:00" % (ds, hhmm(m)), date=ds, paper=True, broker="alpaca",
                                            reply="automático: simulación del piloto (dinero ficticio)"))
    escribir(ruta, st)


# ------------------------------------------------------------------ sesiones
saldo, muerto, ops, minimo = MONTO, None, [], MONTO
log("Simulación con las skills reales: %d sesiones, %s a %s. Empieza con US$%.2f; muere bajo US$%.0f.\n"
    % (len(dias), dias[0], dias[-1], MONTO, LINEA))
for dia in dias:
    if muerto:
        break
    ds = dia.isoformat()
    cfg["budget"] = round(saldo, 2)
    escribir(os.path.join(T, "config.json"), cfg)
    log("=== %s %s | saldo US$%.2f" % (["lun", "mar", "mié", "jue", "vie"][dia.weekday()], ds, saldo))

    # 1. escáner diario con los cierres hasta el día anterior
    cod, out, err = skill("trader-scanner", "scan.py", ["daily", "--offline", BUNDLE, "--now", ds + " 08:00", "--show", "3", "--quiet"])
    w = leer(os.path.join(T, "watchlist.json"), {}) or {}
    cap = saldo * float(cfg.get("max_position_pct") or 100) / 100
    cands = []
    for h in w.get("hits") or []:
        setups = [s for s in h.get("setups") or [] if s in P.SETUP_PESO]
        precio = h.get("price") or 0
        if not setups or precio <= 0 or int(cap // precio) < P.MIN_ACCIONES:
            continue
        cands.append((-(max(P.SETUP_PESO[s] for s in setups) + 0.5 * (len(setups) - 1)), -precio * (h.get("volume") or 0), h["symbol"]))
    revisar = [s for *_, s in sorted(cands)[:P.CANDIDATOS_NOTICIAS]]
    log("   escáner: %d coincidencias (%s); %d alcistas que caben en US$%.0f" % (len(w.get("hits") or []), w.get("as_of"), len(cands), cap))

    # 2. noticias de las 15 mejores (mismo filtro que el piloto)
    malas = {}
    if revisar:
        cod, out, err = skill("trader-news", "news.py", ["--json", "--dry-run", "--no-moves", "--hours", "48", "--now", ds + " 09:00", "--tickers"] + revisar)
        for it in (js(out) or {}).get("items") or []:
            t_ = (it.get("ticker") or "").upper()
            titulo = it.get("title") or ""
            clave = P.palabra_clave(NOMBRES.get(t_))
            sobre_ella = (it.get("kind") == "filing" or re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(t_), titulo)
                          or (clave and re.search(r"\b%s\b" % re.escape(clave), titulo, re.I)))
            if not sobre_ella:
                continue
            tags = set(it.get("tags") or [])
            motivo = None
            for tag, texto in P.EXCLUIR_TAGS.items():
                if tag in tags and (it.get("kind") == "filing" or re.search(P.REGEX_TAG[tag], titulo, re.I)):
                    motivo = texto
            if not motivo and "earnings" in tags and (it.get("kind") == "filing" or re.search(r"\b(earnings|results|EPS)\b", titulo, re.I)):
                motivo = "resultados recién publicados"
            if motivo and t_ not in malas:
                malas[t_] = "%s: «%s»" % (motivo, titulo[:90])
    lista = [s for s in revisar if s.upper() not in malas][:P.LISTA_MAX]
    for s, mot in malas.items():
        log("   noticias: descarto %s (%s)" % (s, mot))
    log("   lista: %s" % (", ".join(lista) or "vacía"))
    if not lista:
        continue

    # 3. qué rompió y cuándo: la skill de entrada (la misma que el piloto consulta cada minuto) dice la primera ruptura del día
    #    (el escáner de rupturas solo repasa los últimos 6 días, por eso no sirve para un mes)
    rupturas = []
    for orden_, sym in enumerate(lista):
        cod, out, err = skill("trader-entry", "entry.py", ["check", sym, "--json", "--now", ds + " 15:31"], timeout=180)
        r = js(out) or {}
        if r.get("status") == "triggered":
            m_ = P.ampm_a_min((r.get("trigger") or {}).get("time") or "")
            if m_ is not None:
                rupturas.append((m_, orden_, sym))
    rupturas.sort()
    if not rupturas:
        log("   ninguna rompió el rango hacia arriba")
        continue

    libre = 0
    for tmin, _, sym in rupturas:
        ver = tmin + 1                       # el piloto revisa cada minuto
        if ver <= libre:                     # estaba en otra posición: la revisa al quedar libre
            ver = libre + 1
            if ver - tmin > P.RUPTURA_VIEJA_MIN:
                log("   %-5s rompió %s mientras estaba en otra posición: ya es vieja, la deja" % (sym, hhmm(tmin)))
                continue
        if ver > 930:
            break
        now = "%s %s" % (ds, hhmm(ver))
        cod, out, err = skill("trader-entry", "entry.py", ["check", sym, "--write", "--json", "--now", now], timeout=180)
        r = js(out) or {}
        if r.get("status") != "triggered":
            log("   %-5s %s entrada: %s" % (sym, hhmm(ver), r.get("status") or ultima(err or out)))
            continue
        ok, det = spy_a_favor(dia, ver)
        if not ok:
            log("   %-5s rompió %s · mercado en contra (%s)" % (sym, hhmm(tmin), det))
            continue
        a = amplitud(dia, ver)
        if a is not None and a < UMBRAL:
            log("   %-5s rompió %s · amplitud %.0f %% (< 55 %%)" % (sym, hhmm(tmin), a * 100))
            continue
        for viejo in ("plan.json", "timemachine.json", "orders.json"):
            if os.path.exists(os.path.join(T, viejo)):
                os.remove(os.path.join(T, viejo))
        cod, out, err = skill("trader-exit", "exit.py", ["plan", "--stop", "or-mid", "--target", P.OBJETIVO, "--write", "--json", "--now", now])
        plan = js(out)
        if cod != 0 or not plan:
            log("   %-5s plan de salida rechazado: %s" % (sym, ultima(err or out)))
            continue
        cod, out, err = skill("trader-timemachine", "timemachine.py", ["run", "--write", "--now", now, "--until", cfg.get("flat_by") or "15:55"])
        tm = leer(os.path.join(T, "timemachine.json"), {}) or {}
        mc = tm.get("mc") or {}
        if P.SIMULACION_FRENA and (cod != 0 or not mc):
            log("   %-5s rompió %s · la Máquina del tiempo no pudo simular: %s" % (sym, hhmm(tmin), ultima(err or out)))
            continue
        if P.SIMULACION_FRENA and not P.pasa_simulacion(tm.get("verdict") or "", mc.get("avg_R")):
            log("   %-5s rompió %s · amplitud %s · simulación no pasa: %s (objetivo %.0f %%, stop %.0f %%, R prom %+.2f)"
                % (sym, hhmm(tmin), "—" if a is None else "%.0f %%" % (a * 100), (tm.get("verdict") or "").split(":")[0],
                   100 * (mc.get("p_target") or 0), 100 * (mc.get("p_stop") or 0), mc.get("avg_R") or 0))
            continue
        cod, out, err = skill("trader-budget", "size.py", ["--write", "--now", now])
        orden = next((o for o in (leer(os.path.join(T, "orders.json"), {}) or {}).get("orders") or [] if o.get("symbol", "").upper() == sym), None)
        if cod != 0 or not orden:
            log("   %-5s presupuesto: %s" % (sym, ultima(out or err)))
            continue
        cod, out, err = skill("trader-risk", "check.py", ["--json", "--now", now])
        res = next((x for x in (js(out) or {}).get("results") or [] if str(x.get("symbol", "")).upper() == sym), None)
        if not res or res.get("verdict") != "PASS":
            log("   %-5s riesgo BLOCK: %s" % (sym, "; ".join((res or {}).get("reasons") or []) or ultima(err or out)))
            continue
        skill("trader-alerts", "alerts.py", ["add", "--from-plan"])
        skill("trader-broker", "ticket.py", ["show", "--now", now])

        # ejecución simulada con las velas reales de 5 min
        qty = int(float(orden.get("qty") or 0))
        stop, obj = float(plan["stop"]), float(plan["target"])
        barras = (cargar(sym) or {}).get(dia) or []
        bs = [b for b in barras if b["m"] + 5 > ver and b["m"] + 5 <= 955]
        if not bs or qty < 1:
            log("   %-5s sin velas para ejecutar" % sym)
            continue
        ent = bs[0]["o"] * (1 + COSTO)
        anotar_broker({"status": "placed", "symbol": sym, "side": "buy", "qty": str(qty), "kind": "entry",
                       "max_loss": (orden.get("plan") or {}).get("max_loss") or res.get("max_loss"), "stop": stop,
                       "fingerprint": res.get("fingerprint")}, ds, ver)
        skill("trader-broker", "ticket.py", ["fill", "--symbol", sym, "--side", "buy", "--qty", str(qty), "--price", "%.4f" % ent, "--date", ds, "--now", now])
        salida = None
        for b in bs:
            if b["l"] <= stop:
                salida = ("stop", b["m"] + 5, (min(stop, b["o"]) if b["o"] < stop else stop) * (1 - COSTO))
                break
            if b["h"] >= obj:
                salida = ("objetivo", b["m"] + 5, max(obj, b["o"]) if b["o"] > obj else obj)
                break
        if not salida:
            skill("trader-broker", "ticket.py", ["flatten", "--symbol", sym, "--qty", str(qty)])
            salida = ("cierre 15:55", 955, bs[-1]["c"] * (1 - COSTO))
        anotar_broker({"status": "placed", "symbol": sym, "side": "sell", "qty": str(qty), "kind": "exit"}, ds, salida[1])
        skill("trader-broker", "ticket.py", ["fill", "--symbol", sym, "--side", "sell", "--qty", str(qty), "--price", "%.4f" % salida[2],
                                             "--date", ds, "--now", "%s %s" % (ds, hhmm(min(salida[1], 955)))])
        pl = round((salida[2] - ent) * qty, 2)
        saldo = round(saldo + pl, 2)
        minimo = min(minimo, saldo)
        cfg["budget"] = saldo
        escribir(os.path.join(T, "config.json"), cfg)
        ops.append({"fecha": ds, "symbol": sym, "hora": hhmm(ver), "acc": qty, "monto": round(qty * ent, 2), "entrada": round(ent, 3),
                    "stop": stop, "objetivo": obj, "salida": salida[0], "hora_salida": hhmm(salida[1]), "precio_salida": round(salida[2], 3),
                    "pl": pl, "saldo": saldo, "tm_avg_R": mc.get("avg_R"), "amplitud": None if a is None else round(a, 3)})
        log("   ✅ %-5s COMPRA %s: %d acc. a %.3f (US$%.2f, todo el saldo) · stop %.2f · objetivo %.2f · simulación %+.2fR"
            % (sym, hhmm(ver), qty, ent, qty * ent, stop, obj, mc.get("avg_R") or 0))
        log("      vende %s a las %s a %.3f → US$%+.2f · saldo US$%.2f" % (salida[0], hhmm(salida[1]), salida[2], pl, saldo))
        libre = salida[1]
        if saldo < LINEA:
            muerto = ds
            log("   💀 el bot murió (saldo bajo US$%.0f)" % LINEA)
            break

gan = sum(1 for o in ops if o["pl"] > 0)
log("\nRESULTADO: US$%.2f → US$%.2f (%+.2f, %+.1f %%) | %d operaciones, %d ganadoras | saldo mínimo US$%.2f | %s"
    % (MONTO, saldo, saldo - MONTO, (saldo / MONTO - 1) * 100, len(ops), gan, minimo, ("MURIÓ el %s" % muerto) if muerto else "sobrevive"))
log("Llamadas a skills: " + ", ".join("%s %d" % (k.replace("trader-", ""), v) for k, v in sorted(LLAMADAS.items())))
escribir(os.path.join(TRAB, "resultado.json"), {"dias": [d.isoformat() for d in dias], "final": saldo, "minimo": minimo,
                                                "muerto": muerto, "ops": ops, "llamadas": dict(LLAMADAS), "log": LOG})
log("Detalle: %s" % os.path.join(TRAB, "resultado.json"))
