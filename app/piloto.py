#!/usr/bin/env python3
"""Piloto automático de la mesa de trading. Solo biblioteca estándar.

Encadena los scripts de las skills durante la sesión de Nueva York:

  1. Preparar (antes de la apertura o al encenderlo):
     universo -> escaneo diario -> filtra por tu monto -> noticias de las
     mejores candidatas -> resultados recientes ante la SEC (Analista) ->
     descarta las de riesgo -> lista corta (8).
  2. Vigilar (9:50 a no_entries_after): revisa la entrada de cada candidata
     una vez por minuto (ruptura del rango de apertura de 15 min).
  3. Cuando una se dispara: cotización -> plan de salida (stop a mitad del
     rango, objetivo 1R) -> Máquina del tiempo (solo informa: no frena la
     compra) -> tamaño -> revisión de riesgo -> alertas del plan.
     Si todo pasa: SEÑAL "entra ahora", con el ticket listo para /trader-broker.
  4. En posición (cuando tú dices "ya entré"): sigue el precio, avisa si tocó
     el stop o el objetivo (la orden bracket del broker cierra sola) y a la
     hora flat_by prepara el ticket de cierre.
  5. Registro: cada señal, tomada o no, se evalúa con las velas del día
     (stop primero si una vela toca ambos), en R, para juzgar las reglas.

Segunda estrategia, solo con cuenta de Alpaca: momentum del Nasdaq. Cada media
hora, de 10:00 a 15:30, compara el QQQ con lo que suele moverse a esa hora; si
rompe hacia arriba compra TQQQ, si rompe hacia abajo compra SQQQ (nunca vende
en corto) y sale cuando la señal termina o a flat_by. Se elige en la app.

Tres modos. Los dos primeros son de la cuenta de prueba; el tercero, de la real
(ALPACA_ENTORNO en el archivo .env, ver entorno.py):
  manual       (por defecto) NUNCA envía órdenes: cada orden necesita tu "sí" en
               Claude (/trader-broker) y tu clic en "Allow once".
  paper_auto   envía las órdenes SOLO a tu cuenta PAPER de Alpaca (dinero
               ficticio): compra bracket, sigue stop y objetivo en Alpaca y
               cierra a la hora flat_by. La dirección de Alpaca está fija en
               paper-api (ver alpaca_paper.py): no puede operar dinero real.
  real         DINERO DE VERDAD (ver alpaca_real.py). Cada compra espera tu clic
               en la app; sin él, la señal vence y no pasa nada. El stop, el
               objetivo y el cierre del día sí son automáticos. No se enciende
               solo y no compra acciones que ya tengas en la cuenta.
"""
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import traceback

import entorno
from alpaca_real import Alpaca, ErrorAlpaca, instantaneas

SETUP_PESO = {"breakout_20d": 3, "bull_flag": 3, "reclaim_ma20": 2, "oversold_bounce": 1}
SETUP_ES = {"breakout_20d": "ruptura 20 días", "bull_flag": "bandera alcista", "reclaim_ma20": "recuperó media 20",
            "oversold_bounce": "rebote de sobreventa", "oversold": "sobrevendida"}
EXCLUIR_TAGS = {"halt": "suspensión de cotización", "risk": "riesgo grave (quiebra, exclusión, hackeo o retiro)",
                "deal": "fusión o adquisición en curso", "regulatory": "decisión regulatoria pendiente (FDA, DOJ...)"}
# las mismas palabras que usa trader-news para etiquetar, pero el piloto las busca solo en el TITULAR
REGEX_TAG = {
    "halt": r"\bhalt(?:s|ed)?\b|\btrading (?:pause|suspen)",
    "risk": r"\brecall\b|\bbankrupt|\bdefault\b|\bdelist|\bhack|\bbreach\b|\boutage\b",
    "deal": r"\bacqui(?:re|res|red|sition)\b|\bmerger\b|\bbuyout\b|\btakeover\b",
    "regulatory": r"\bFDA\b|\bapproval\b|\bapproves\b|\bclinical\b|\bFTC\b|\bDOJ\b",
}
# «deal» y «results» sueltos no bastan: hay acuerdos comerciales y resultados de pruebas. Necesitan contexto en el titular
CONTEXTO_COMPRA = r"\b(?:buy|buys|bought|purchase|tender offer|all-cash|all-stock|cash-and-stock|take[ -]private)\b"
CONTEXTO_FINANZAS = r"\b(?:quarter(?:ly)?|Q[1-4]|fiscal|full[- ]year|annual|revenues?|profits?|sales|guidance|financial)\b"


def titular_de_fusion(titulo):
    return bool(re.search(REGEX_TAG["deal"], titulo, re.I)
                or (re.search(r"\bdeal\b", titulo, re.I) and re.search(CONTEXTO_COMPRA, titulo, re.I)))


def titular_de_resultados(titulo):
    return bool(re.search(r"\b(?:earnings|EPS)\b", titulo, re.I)
                or (re.search(r"\bresults\b", titulo, re.I) and re.search(CONTEXTO_FINANZAS, titulo, re.I)))


# estrategia elegida por el usuario el 25-12-2026 para probarla en paper (ver DOCUMENTACION.md, secciones 12 y 13)
OBJETIVO_R = 1.0          # vende al ganar 1 vez lo arriesgado (antes 2)
OBJETIVO = "%gR" % OBJETIVO_R
SIMULACION_FRENA = False  # la Máquina del tiempo se calcula y se anota, pero ya no descarta compras
SUBIDA_MAX_R = 0.5        # si al comprar el precio ya subió más de 0,5R desde la ruptura, no lo persigue
RESULTADOS_DIAS = 3       # Analista: descarta si reportó resultados a la SEC hace 3 días o menos (cubre un fin de semana)
MIN_ACCIONES = 3         # que tu posición máxima alcance para al menos 3 acciones
CANDIDATOS_NOTICIAS = 15  # cuántas revisa en noticias
LISTA_MAX = 8             # cuántas vigila
VENCE_SENAL_MIN = 10      # una señal sin respuesta vence a los 10 minutos
RUPTURA_VIEJA_MIN = 15    # una ruptura de hace más de 15 minutos ya no da señal
HORA_REFRESCO = "09:00"   # hora de Nueva York: el día de la sesión rehace la lista con las noticias de la mañana
COSTO_EST = 0.001         # spread + deslizamiento estimado por lado (Alpaca no cobra comisión por acciones de EE. UU.;
                          # las tasas regulatorias de las ventas son fracciones de centavo en estos montos)
# momentum del Nasdaq: regla publicada («Beat the Market», Zarattini, Aziz y Barbon, 2024) con sus números originales
# (14 sesiones, cada 30 minutos). Pruebas y límites en DOCUMENTACION.md, sección 12.1
NQ_SENAL, NQ_SUBE, NQ_BAJA = "QQQ", "TQQQ", "SQQQ"   # mira el QQQ; compra el fondo 3x a favor o el 3x en contra
NQ_DIAS = 14              # sesiones completas para medir cuánto se mueve normalmente a cada hora
NQ_DESDE, NQ_HASTA, NQ_PASO = 600, 930, 30   # marcas: 10:00, 10:30, ... 15:30 de Nueva York
NQ_STOP = 0.03            # stop de protección: 3 % bajo la compra, sin pasar tu pérdida máxima por operación
NQ_OBJETIVO = "5R"        # muy lejano: lo normal es salir por señal o a flat_by
NQ_TARDE_MIN = 5          # pasados 5 minutos de la marca ya no compra (actuar tarde borra buena parte de la ventaja)
NQ_COSTO = 0.0002         # spread + deslizamiento estimado por lado en TQQQ y SQQQ
# cómo se nombra cada cuenta en los avisos. En el registro, «paper» y «pl_ficticio» son nombres históricos:
# en la carpeta de la cuenta real guardan resultados reales
CTA = {"cta": "real", "CTA": "REAL", "usd": "de dinero real"} if entorno.REAL else {"cta": "paper", "CTA": "PAPER", "usd": "ficticios"}
ESTRATEGIAS = {"ambas": "Nasdaq y rupturas de acciones", "nasdaq": "solo el Nasdaq", "acciones": "solo rupturas de acciones"}
SUFIJOS = re.compile(r"\b(inc|incorporated|corp|corporation|co|company|ltd|limited|plc|holdings?|group|class [a-z]|"
                     r"common stock|ordinary shares?|american depositary shares?|ads|n\.?v|s\.?a|ag|se|the)\b\.?", re.I)


def pasa_simulacion(veredicto, avg_r):
    """True si el R promedio simulado es positivo y la simulación no se inclina hacia el stop.
    Con SIMULACION_FRENA = False solo se anota, para medir con datos si habría acertado."""
    v = (veredicto or "").lower()
    return avg_r is not None and avg_r > 0 and "toward the stop" not in v


def palabra_clave(nombre):
    """La palabra que identifica a la empresa en un titular: 'Carvana Co. Class A' -> 'Carvana'."""
    limpio = SUFIJOS.sub(" ", nombre or "")
    for w in re.findall(r"[A-Za-z][A-Za-z&'\-]+", limpio):
        if len(w) >= 3:
            return w
    return None

SCRIPTS = {
    "scanner": "trader-scanner/scan.py", "news": "trader-news/news.py", "entry": "trader-entry/entry.py",
    "exit": "trader-exit/exit.py", "timemachine": "trader-timemachine/timemachine.py",
    "budget": "trader-budget/size.py", "risk": "trader-risk/check.py", "broker": "trader-broker/ticket.py",
    "alerts": "trader-alerts/alerts.py", "analyst": "trader-analyst/facts.py",
}


def hhmm_a_min(s, defecto):
    m = re.match(r"^(\d{1,2}):(\d{2})$", str(s or "").strip())
    return int(m.group(1)) * 60 + int(m.group(2)) if m else defecto


def min_a_hhmm(m):
    return "%d:%02d" % (m // 60, m % 60)


def ampm_a_min(s):
    m = re.match(r"^(\d{1,2}):(\d{2})\s*([AP]M)?$", str(s or "").strip(), re.I)
    if not m:
        return None
    h = int(m.group(1))
    if m.group(3):
        pm = m.group(3).upper() == "PM"
        if pm and h < 12:
            h += 12
        if not pm and h == 12:
            h = 0
    return h * 60 + int(m.group(2))


def _domingo(anio, mes, n):
    d = dt.date(anio, mes, 1)
    d += dt.timedelta(days=(6 - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def desfase_ny(utc):
    """Horas entre UTC y Nueva York (reglas de horario de verano de EE. UU.)."""
    ini = dt.datetime.combine(_domingo(utc.year, 3, 2), dt.time(7))   # 2:00 EST = 7:00 UTC
    fin = dt.datetime.combine(_domingo(utc.year, 11, 1), dt.time(6))  # 2:00 EDT = 6:00 UTC
    return dt.timedelta(hours=-4 if ini <= utc < fin else -5)


def epoch_a_ny(t):
    u = dt.datetime.utcfromtimestamp(t)
    return u + desfase_ny(u)


def ny_a_epoch(ny):
    u = ny + dt.timedelta(hours=5)
    u = ny - desfase_ny(u)
    return (u - dt.datetime(1970, 1, 1)).total_seconds()


def min_a_ampm(m):
    h, mi = m // 60, m % 60
    return "%d:%02d %s" % ((h - 1) % 12 + 1, mi, "AM" if h < 12 else "PM")


def sesiones_5m(barras):
    """{fecha: {minuto: vela}} de la sesión regular de Nueva York, sin velas a medio formar fuera de los 5 minutos."""
    dias = {}
    for b in barras:
        ny = epoch_a_ny(b["t"])
        m = ny.hour * 60 + ny.minute
        if 570 <= m < 960 and m % 5 == 0 and ny.second == 0:
            dias.setdefault(ny.date().isoformat(), {})[m] = b
    return dias


def senal_nasdaq(barras, hoy, marca):
    return senal_de(sesiones_5m(barras), hoy, marca)


def senal_de(dias, hoy, marca):
    """La señal a la hora «marca» (minutos desde medianoche, Nueva York) con las sesiones del QQQ en velas de 5 minutos.
    La usan el piloto y app/pruebas/backtest_nasdaq.py.

    Zona de ruido: lo que el QQQ se aleja de su apertura a esa hora, en promedio de las últimas NQ_DIAS sesiones completas.
    +1 si el precio supera la banda alta y el precio medio del día (VWAP); -1 si pierde la banda baja y el VWAP; 0 si no.
    Usa solo velas que terminaron antes de la marca. ValueError si faltan datos."""
    previos = sorted(d for d in dias if d < hoy)
    completos = [d for d in previos if len(dias[d]) >= 76 and 570 in dias[d]][-NQ_DIAS:]
    de_hoy = {m: b for m, b in (dias.get(hoy) or {}).items() if m < marca}
    if len(completos) < NQ_DIAS:
        raise ValueError("solo hay %d de %d sesiones anteriores completas" % (len(completos), NQ_DIAS))
    if 570 not in de_hoy or marca - 5 not in de_hoy:
        raise ValueError("todavía no llega la vela de las %s" % min_a_hhmm(marca - 5))
    mov = [abs(dias[d][marca - 5]["c"] / dias[d][570]["o"] - 1) for d in completos if marca - 5 in dias[d]]
    if len(mov) < NQ_DIAS - 2:
        raise ValueError("faltan velas de sesiones anteriores a esa hora")
    ruido = sum(mov) / len(mov)
    volumen = sum(b.get("v") or 0 for b in de_hoy.values())
    if not volumen:
        raise ValueError("las velas de hoy llegaron sin volumen")
    vwap = sum((b["h"] + b["l"] + b["c"]) / 3 * (b.get("v") or 0) for b in de_hoy.values()) / volumen
    ayer = dias[previos[-1]]
    apertura, cierre, precio = de_hoy[570]["o"], ayer[max(ayer)]["c"], de_hoy[marca - 5]["c"]
    alta = max(max(apertura, cierre) * (1 + ruido), vwap)
    baja = min(min(apertura, cierre) * (1 - ruido), vwap)
    return {"q": 1 if precio > alta else -1 if precio < baja else 0, "precio": round(precio, 2), "alta": round(alta, 2),
            "baja": round(baja, 2), "vwap": round(vwap, 2), "ruido": round(100 * ruido, 2)}


class Reloj:
    """Hora de Nueva York y estado de la NYSE: real (trader-alerts clock) o de prueba."""

    def __init__(self, correr, prueba=None, velocidad=1.0):
        self.correr = correr
        self.prueba = prueba
        self.vel = max(0.1, float(velocidad or 1.0))
        self.t0 = time.time()
        self.cache, self.cache_t = None, 0.0

    def ahora(self):
        if self.prueba:
            return self.prueba + dt.timedelta(seconds=(time.time() - self.t0) * self.vel)
        u = dt.datetime.utcnow()
        return u + desfase_ny(u)

    def segundos(self, s):
        """Segundos reales que dura un lapso de s segundos del reloj."""
        return s / self.vel if self.prueba else s

    def estado(self):
        if self.prueba:
            a = self.ahora()
            m = a.hour * 60 + a.minute
            habil = a.weekday() < 5
            abierto = habil and 570 <= m < 960
            sig = a.date() if (habil and m < 570) else a.date() + dt.timedelta(days=1)
            while sig.weekday() >= 5:
                sig += dt.timedelta(days=1)
            return {"now_new_york": a.strftime("%Y-%m-%d %H:%M"), "date": a.date().isoformat(), "open": abierto,
                    "reason": "prueba", "early_close": None, "next_open": "%s 09:30" % sig.isoformat(),
                    "weekday": a.strftime("%A")}
        if self.cache is None or time.time() - self.cache_t > 45:
            cod, out, err = self.correr("alerts", ["clock", "--json"])
            try:
                self.cache = json.loads(out)
                self.cache_t = time.time()
            except ValueError:
                raise RuntimeError("no pude leer el reloj de la NYSE: %s" % (err or out)[-200:])
        return self.cache

    def now_arg(self):
        return ["--now", self.ahora().strftime("%Y-%m-%d %H:%M")] if self.prueba else []


class Piloto:
    def __init__(self, raiz, py, velas, guardar_config, prueba=None, velocidad=1.0, datos=None):
        self.raiz = datos or raiz   # carpeta de trabajo: contiene trader/ (la cuenta real tiene la suya)
        self.trader = os.path.join(self.raiz, "trader")
        self.skills = os.path.join(raiz, ".claude", "skills")
        self.py = py
        self.velas = velas
        self.guardar_config = guardar_config
        self.ruta = os.path.join(self.trader, "piloto.json")
        self.ruta_reg = os.path.join(self.trader, "piloto_registro.json")
        self.ruta_candado = os.path.join(self.trader, "piloto.lock")
        self.yo = "%s-%s" % (os.getpid(), os.urandom(6).hex())
        self.lock = threading.RLock()
        self.parar = threading.Event()
        self.hilo = None
        self.proc = None
        self.reloj = Reloj(self._correr, prueba, velocidad)
        self.ultima_ronda = 0.0
        self.s = self._leer(self.ruta, {}) or {}
        self.s.setdefault("monto", None)
        self.s.setdefault("auto", False)
        self.s.setdefault("eventos", [])
        self.s.setdefault("log", [])
        self.s.setdefault("lista", [])
        self.s.setdefault("descartadas", [])
        self.s.setdefault("modo", "manual")
        self.s.setdefault("alpaca", None)
        self.s.setdefault("estrategia", "ambas")
        self.s.setdefault("nasdaq", None)
        self.s.setdefault("dias", [])     # resultado de cada sesión, también las que no operó
        self.nq_falla = None
        self.s.setdefault("vida", None)   # saldo propio del bot cuando opera en Alpaca (ver _vida_nueva)
        self.s["claves_alpaca"] = Alpaca.claves_presentes()
        self.s["entorno"] = entorno.ENTORNO
        if entorno.REAL:   # un solo modo y sin encendido automático: con dinero real lo enciendes tú, cada vez
            self.s.update(modo="real", auto=False, senal=None)   # una señal de antes de cerrar la mesa ya no vale
        elif self.s["modo"] == "real":
            self.s["modo"] = "manual"
        self.s["activo"] = False
        self.s["fase"] = "detenido"
        self.s["fase_texto"] = "Apagado. Escribe tu monto y pulsa Iniciar."
        v = self.s.get("vida")
        if v and v.get("muerto"):
            self.s["fase"] = "muerto"
            self.s["fase_texto"] = "El bot murió el %s: su saldo bajó a US$%.2f (línea US$%.2f). Revívelo para empezar de nuevo." % (
                v.get("murio"), v.get("saldo"), v.get("linea"))
        self.s["prueba"] = bool(prueba)
        self.registro = self._leer(self.ruta_reg, []) or []

    # ------------------------------------------------------------ utilidades
    def _leer(self, ruta, defecto):
        try:
            with open(ruta, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return defecto

    def _escribir(self, ruta, datos):
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(datos, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, ruta)

    def _guardar(self):
        with self.lock:
            self._escribir(self.ruta, self.s)
            self._escribir(self.ruta_reg, self.registro)

    def _cfg(self):
        return self._leer(os.path.join(self.trader, "config.json"), {}) or {}

    def _nombres(self):
        out = {}
        try:
            with open(os.path.join(self.trader, "universe.txt"), encoding="utf-8", errors="replace") as fh:
                for linea in fh:
                    sym, _, nombre = linea.strip().partition("|")
                    if sym:
                        out[sym.upper()] = nombre
        except OSError:
            pass
        return out

    def _log(self, txt, nivel="info"):
        with self.lock:
            a = self.reloj.ahora()
            self.s["log"].append({"t": time.time(), "ny": a.strftime("%H:%M"), "txt": txt, "nivel": nivel})
            del self.s["log"][:-300]
        print("[piloto %s NY] %s" % (self.reloj.ahora().strftime("%H:%M"), txt), flush=True)

    def _evento(self, tipo, titulo, texto):
        with self.lock:
            n = (self.s["eventos"][-1]["id"] + 1) if self.s["eventos"] else 1
            self.s["eventos"].append({"id": n, "tipo": tipo, "titulo": titulo, "texto": texto, "t": time.time()})
            del self.s["eventos"][:-50]
        self._log("%s: %s" % (titulo, texto), "evento")

    def _fase(self, fase, texto):
        with self.lock:
            cambio = self.s.get("fase") != fase or self.s.get("fase_texto") != texto
            self.s["fase"], self.s["fase_texto"] = fase, texto
        if cambio:
            self._guardar()

    def _correr(self, skill, args, timeout=900):
        """Corre un script de skill; devuelve (código, stdout, stderr)."""
        env = entorno.para_procesos()   # las skills no reciben tus claves
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            p = subprocess.Popen([self.py, os.path.join(self.skills, SCRIPTS[skill])] + args, cwd=self.raiz,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                 env=env, creationflags=flags)
            self.proc = p
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            return 124, "", "tardó demasiado"
        finally:
            self.proc = None
        return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")

    def _json(self, texto):
        try:
            return json.loads(texto)
        except ValueError:
            return None

    @staticmethod
    def _ultima(texto, n=2):
        lineas = [l.strip() for l in str(texto or "").splitlines() if l.strip()]
        return " ".join(lineas[-n:])[:400]

    # ------------------------------------------------------------ candado: un solo piloto por carpeta trader/
    CANDADO_VIGENCIA = 900   # segundos: el piloto vivo lo renueva en cada vuelta (un escaneo tarda ~3 min)

    @staticmethod
    def _pid_vivo(pid):
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            return False
        if os.name == "nt":
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return False
            codigo = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(h, ctypes.byref(codigo))
            k32.CloseHandle(h)
            return bool(ok) and codigo.value == 259   # STILL_ACTIVE
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def _candado_ajeno(self):
        """Quién tiene el candado si es otro piloto vivo; None si está libre o es mío."""
        try:
            with open(self.ruta_candado, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return None
        if d.get("yo") == self.yo or time.time() - float(d.get("t") or 0) > self.CANDADO_VIGENCIA:
            return None
        if not self._pid_vivo(d.get("pid")):
            return None   # el proceso dueño ya no existe (p. ej. cerraste la ventana negra)
        return d

    def _tomar_candado(self):
        self._escribir(self.ruta_candado, {"yo": self.yo, "pid": os.getpid(), "t": time.time()})

    def _soltar_candado(self):
        try:
            with open(self.ruta_candado, encoding="utf-8") as fh:
                if json.load(fh).get("yo") == self.yo:
                    os.remove(self.ruta_candado)
        except (OSError, ValueError):
            pass

    # ------------------------------------------------------------ control
    def estado(self):
        for _ in range(5):   # el hilo del piloto puede estar cambiando el estado justo ahora
            try:
                with self.lock:
                    s = json.loads(json.dumps(self.s))
                    s["registro"] = json.loads(json.dumps(self.registro[-200:]))
                s["reloj_ny"] = self.reloj.ahora().strftime("%Y-%m-%d %H:%M:%S")
                s["claves_alpaca"] = Alpaca.claves_presentes()
                s["falta_real"] = entorno.falta_para_real() if entorno.REAL else []
                return s
            except RuntimeError:
                time.sleep(0.05)
        raise RuntimeError("estado ocupado, reintenta")

    def iniciar(self, monto, auto=None):
        monto = float(monto)
        if not (50 <= monto <= 10 ** 8):
            raise ValueError("El monto debe estar entre US$50 y US$100.000.000")
        otro = self._candado_ajeno()
        if otro:
            raise ValueError("Ya hay un piloto encendido en otra ventana de la mesa (proceso %s). Ciérrala antes, "
                             "para que no compren dos pilotos a la vez." % otro.get("pid"))
        v = self.s.get("vida")
        if self._opera_alpaca() and v and v.get("muerto"):
            raise ValueError("El bot murió el %s (su saldo bajó a US$%.2f, bajo la línea de US$%.2f). "
                             "Revívelo para empezar una vida nueva." % (v.get("murio"), v.get("saldo"), v.get("linea")))
        nuevo = monto != self.s.get("monto")
        if entorno.REAL:
            self._comprobar_real(monto if nuevo or not v else v["saldo"])
        with self.lock:
            if self.hilo and self.hilo.is_alive():
                raise ValueError("El piloto ya está encendido")
            if nuevo and v and self.s.get("posicion"):
                raise ValueError("Tienes una posición abierta en %s: cambia el monto cuando se cierre." % self.s["posicion"]["symbol"])
            self.s["monto"] = int(monto) if monto == int(monto) else monto
            if auto is not None:
                self.s["auto"] = bool(auto) and not entorno.REAL
            if nuevo:
                self.s["fecha"] = None   # monto nuevo: rehacer la lista
        self._tomar_candado()
        if self._opera_alpaca() and not v:
            self.s["vida"] = self._vida_nueva(self.s["monto"])
        elif self._opera_alpaca() and nuevo:   # el bot usa el monto que escribiste, no el saldo de la vida anterior
            self.revivir()
        self.guardar_config({"budget": self._presupuesto()})
        self.parar.clear()
        with self.lock:
            self.s["activo"] = True
        self._fase("arrancando", "Encendiendo...")
        self._log("Piloto encendido con un monto de US$%s." % self.s["monto"])
        self.hilo = threading.Thread(target=self._bucle, daemon=True)
        self.hilo.start()

    def detener(self):
        self.parar.set()
        p = self.proc
        if p and p.poll() is None:
            p.terminate()
        with self.lock:
            self.s["activo"] = False
            senal = self.s.get("senal")
            if senal and self.s.get("modo") == "real":   # apagado no puede comprar: la propuesta se retira
                self.s["senal"] = None
                self._marcar_registro(senal["id"], tomada=False)
        self._soltar_candado()
        self._fase("detenido", "Apagado. Tus archivos de trader/ quedan como estaban.")
        self._log("Piloto apagado.")
        self._guardar()

    def _comprobar_real(self, monto):
        """Antes de encender con dinero real: permisos completos, cuenta sin bloqueos y efectivo que alcance."""
        try:
            info = Alpaca().cuenta()
        except ErrorAlpaca as e:
            raise ValueError(str(e))
        if info.get("bloqueada"):
            raise ValueError("Tu cuenta real de Alpaca aparece bloqueada para operar.")
        if (info.get("efectivo") or 0) < monto and not self.s.get("posicion"):
            raise ValueError("Tu cuenta real tiene US$%.2f en efectivo y el bot usaría US$%.2f. Escribe un monto menor o deposita más."
                             % (info.get("efectivo") or 0, monto))
        self.s["alpaca"] = dict(info, revisada=time.time())

    def poner_auto(self, auto):
        with self.lock:
            self.s["auto"] = bool(auto) and not entorno.REAL
        self._guardar()

    def poner_modo(self, modo):
        """manual o paper_auto. Para paper_auto primero comprueba la cuenta paper de Alpaca."""
        if entorno.REAL:
            raise ValueError("Esta mesa está en la cuenta real. Para volver a la de prueba corre «python instalar.py prueba» y ábrela de nuevo.")
        if modo not in ("manual", "paper_auto"):
            raise ValueError("Modo desconocido")
        if modo == "paper_auto":
            try:
                info = Alpaca().cuenta()
            except ErrorAlpaca as e:
                with self.lock:
                    self.s["claves_alpaca"] = Alpaca.claves_presentes()
                raise ValueError(str(e))
            if info.get("bloqueada"):
                raise ValueError("Tu cuenta paper de Alpaca aparece bloqueada para operar.")
            with self.lock:
                self.s["alpaca"] = dict(info, revisada=time.time())
                self.s["claves_alpaca"] = True
                if not self.s.get("vida"):
                    self.s["vida"] = self._vida_nueva(self.s.get("monto") or 100)
            self._log("Cuenta paper de Alpaca conectada (%s, estado %s)." % (info.get("cuenta"), info.get("estado")))
        with self.lock:
            if self._en_alpaca(self.s.get("posicion")) and modo == "manual":
                raise ValueError("Tienes una posición paper abierta: espera a que se cierre antes de cambiar de modo.")
            self.s["modo"] = modo
        self._log("Modo de ejecución: %s." % ("paper automático (Alpaca, dinero ficticio)" if modo == "paper_auto" else "manual (tú confirmas cada orden)"))
        self._guardar()

    def poner_estrategia(self, estrategia):
        if estrategia not in ESTRATEGIAS:
            raise ValueError("Estrategia desconocida")
        with self.lock:
            self.s["estrategia"] = estrategia
        self._log("Estrategia: %s.%s" % (ESTRATEGIAS[estrategia], "" if self._opera_alpaca() or estrategia == "acciones"
                                         else " La del Nasdaq solo funciona en paper automático."))
        self._guardar()

    def _opera_alpaca(self):
        """True si el bot envía las órdenes a Alpaca (paper automático o cuenta real), no en modo manual."""
        return self.s.get("modo") in ("paper_auto", "real")

    @staticmethod
    def _en_alpaca(p):
        """True si es una posición que compró el bot en Alpaca y que él mismo sigue y cierra."""
        return bool(p) and p.get("modo") in ("paper", "real")

    def _con_nasdaq(self):
        return self._opera_alpaca() and self.s.get("estrategia") in ("ambas", "nasdaq")

    def _con_acciones(self):
        return not self._opera_alpaca() or self.s.get("estrategia") != "nasdaq"

    # ------------------------------------------------------------ vida del bot (cuando opera en Alpaca)
    LINEA_MUERTE = 0.95   # el bot muere si pierde el 5 % de su saldo inicial (con US$100, bajo US$95)

    def _vida_nueva(self, inicial, linea=None):
        a = self.reloj.ahora()
        inicial = round(float(inicial), 2)
        return {"inicial": inicial, "saldo": inicial,
                "linea": float(linea) if linea and float(linea) < inicial else round(inicial * self.LINEA_MUERTE, 2), "muerto": False,
                "nacio": a.strftime("%Y-%m-%d %H:%M"), "murio": None, "historial": []}

    def revivir(self):
        with self.lock:
            if self.hilo and self.hilo.is_alive():
                raise ValueError("Apaga el piloto antes de revivir el bot")
            anterior = self.s.get("vida") or {}
            inicial = self.s.get("monto") or anterior.get("inicial") or 100
            # la línea que elegiste se conserva; si cambiaste el monto, vuelve a ser el 95 % del nuevo
            self.s["vida"] = self._vida_nueva(inicial, anterior.get("linea") if anterior.get("inicial") == inicial else None)
            self.guardar_config({"budget": inicial})
            vidas = self.s.setdefault("vidas_pasadas", [])
            if anterior:
                vidas.append({k: anterior.get(k) for k in ("inicial", "saldo", "linea", "nacio", "murio", "muerto")})
                del vidas[:-20]
        self._log("Bot revivido: vida nueva con US$%s (muere bajo US$%s)." % (self.s["vida"]["inicial"], self.s["vida"]["linea"]))
        self._guardar()

    def poner_linea(self, linea):
        linea = float(linea)
        with self.lock:
            v = self.s.get("vida") or self._vida_nueva(self.s.get("monto") or 100)
            if not (0 < linea < v["inicial"]):
                raise ValueError("La línea de muerte debe estar entre US$0 y tu saldo inicial (US$%s)" % v["inicial"])
            v["linea"] = round(linea, 2)
            self.s["vida"] = v
        self._log("Línea de muerte del bot: US$%.2f." % linea)
        self._guardar()

    def _presupuesto(self):
        """Con qué monto opera: en Alpaca, el saldo actual del bot (crece y baja con sus resultados);
        en modo manual, el monto que escribiste."""
        v = self.s.get("vida")
        if self._opera_alpaca() and v and not v.get("muerto"):
            return round(float(v["saldo"]), 2)
        return self.s.get("monto") or 100

    def _vida_operacion(self, sym, tipo, pl):
        """Suma el resultado de una operación al saldo del bot; si baja de la línea, el bot muere.
        El saldo nuevo pasa a ser el presupuesto (cada operación usa todo lo que el bot tiene)."""
        v = self.s.get("vida")
        if not v or v.get("muerto"):
            return
        a = self.reloj.ahora()
        v["saldo"] = round(v["saldo"] + pl, 2)
        if v["saldo"] >= 1:
            try:
                self.guardar_config({"budget": v["saldo"]})
            except Exception as e:  # noqa: BLE001
                self._log("No pude actualizar el presupuesto con el saldo nuevo: %s" % e, "err")
        v["historial"].append({"fecha": a.strftime("%Y-%m-%d %H:%M"), "symbol": sym, "salida": tipo, "pl": pl, "saldo": v["saldo"]})
        del v["historial"][:-500]
        if v["saldo"] < v["linea"]:
            v["muerto"], v["murio"] = True, a.strftime("%Y-%m-%d %H:%M")
            self._evento("muerte", "El bot murió",
                         "Su saldo bajó a US$%.2f, bajo la línea de US$%.2f (empezó con US$%.2f). Me apago y no vuelvo a operar hasta que lo revivas."
                         % (v["saldo"], v["linea"], v["inicial"]))
            self.parar.set()
            with self.lock:
                self.s["activo"] = False
            self._fase("muerto", "El bot murió: su saldo bajó a US$%.2f (línea US$%.2f)." % (v["saldo"], v["linea"]))
            self._resumen_dia(a.date().isoformat())

    def _resumen_dia(self, hoy):
        """Una vez por sesión, con todo vendido: cuánto ganó o perdió el bot ese día, aunque no haya operado."""
        v, dias = self.s.get("vida"), self.s.setdefault("dias", [])
        if not v or any(d["fecha"] == hoy for d in dias[-5:]):
            return
        ops = [h for h in v["historial"] if h["fecha"][:10] == hoy]
        pl = round(sum(h["pl"] for h in ops), 2)
        with self.lock:
            dias.append({"fecha": hoy, "ops": len(ops), "ganadas": sum(h["pl"] > 0 for h in ops), "pl": pl, "saldo": v["saldo"]})
            del dias[:-500]
        dinero = lambda x: "%sUS$%.2f" % ("+" if x > 0 else "−" if x < 0 else "", abs(x))  # noqa: E731
        if ops:
            texto = "%s. Resultado del día: %s. Saldo: US$%.2f." % (", ".join("%s %s" % (h["symbol"], dinero(h["pl"])) for h in ops), dinero(pl), v["saldo"])
        else:
            texto = "Hoy no operé: ninguna señal pasó los filtros. Saldo: US$%.2f." % v["saldo"]
        self._evento("dia", "Resultado de hoy", texto)
        self._guardar()

    def cerrar_ahora(self):
        with self.lock:
            p = self.s.get("posicion")
            if not self._en_alpaca(p):
                raise ValueError("No hay una posición del bot abierta")
            if not (self.hilo and self.hilo.is_alive()):
                raise ValueError("Enciende el piloto para que pueda cerrarla")
            p.update(cerrar_ya=True, tipo_cierre="pedido")
        self._log("Pediste cerrar %s ahora." % p["symbol"])
        self._guardar()

    def responder(self, accion, sid=None):
        with self.lock:
            senal, pos = self.s.get("senal"), self.s.get("posicion")
            if accion == "comprar":   # tu sí, para esta señal exacta; la orden la envía el bucle (ver _atender_senal_real)
                if self.s.get("modo") != "real" or not senal or senal.get("id") != sid:
                    raise ValueError("Esa señal ya no está vigente: no se compró nada")
                if senal.get("estado") == "confirmada":   # doble clic
                    return
                if not (self.hilo and self.hilo.is_alive()):
                    raise ValueError("El piloto está apagado: no se compró nada")
                senal["estado"] = "confirmada"
                self._log("Confirmaste la compra de %s %s con dinero real." % (senal["qty"], senal["symbol"]))
            elif accion == "entre" and self.s.get("modo") == "real":
                raise ValueError("Con dinero real la compra se confirma con su botón")
            elif accion == "entre":
                if not senal or senal.get("estado") != "pendiente":
                    raise ValueError("No hay una señal pendiente")
                senal["estado"] = "tomada"
                pos = dict(senal, abierta=True, desde=time.time())
                self.s["posicion"], self.s["senal"] = pos, None
                self._marcar_registro(senal["id"], tomada=True)
                self._marcar_lista(senal["symbol"], "operada", "Entraste con %s acciones a ~%s." % (senal["qty"], senal["entry"]))
                self._log("Marcaste que entraste en %s (%s acciones)." % (senal["symbol"], senal["qty"]))
                self._fase("en_posicion", "En posición en %s. El stop y el objetivo están en tu orden bracket." % senal["symbol"])
            elif accion == "no_entre":
                if not senal or senal.get("estado") != "pendiente":
                    raise ValueError("No hay una señal pendiente")
                senal["estado"] = "ignorada"
                self.s["senal"] = None
                self._marcar_registro(senal["id"], tomada=False)
                self._marcar_lista(senal["symbol"], "descartada", "La dejaste pasar.")
                self._log("Dejaste pasar %s. Sigo vigilando el resto." % senal["symbol"])
                self._fase("vigilando", "Vigilando la lista.")
            elif accion == "cerre":
                if not pos:
                    raise ValueError("No hay posición abierta")
                self.s["posicion"] = None
                self._marcar_lista(pos["symbol"], "operada", "Cerraste la posición.")
                self._log("Marcaste que cerraste %s." % pos["symbol"])
                self._fase("vigilando", "Posición cerrada. Sigo vigilando mientras haya tiempo y operaciones disponibles.")
            else:
                raise ValueError("Respuesta desconocida")
        self._guardar()

    def arrancar_si_auto(self):
        if self.s.get("auto") and self.s.get("monto") and not entorno.REAL:
            try:
                self.iniciar(self.s["monto"])
            except ValueError as e:
                self._log("No pude encender solo: %s" % e, "err")

    def _marcar_registro(self, sid, **campos):
        for r in self.registro:
            if r.get("id") == sid:
                r.update(campos)

    def _marcar_lista(self, sym, estado, ultimo):
        for c in self.s.get("lista") or []:
            if c.get("symbol") == sym:
                c["estado"], c["ultimo"] = estado, ultimo

    # ------------------------------------------------------------ bucle
    def _bucle(self):
        while not self.parar.is_set():
            espera = 30
            otro = self._candado_ajeno()
            if otro:   # otro piloto tomó la carpeta: este se apaga para no duplicar órdenes
                self._log("Otro piloto (proceso %s) está usando esta carpeta: me apago para no duplicar órdenes." % otro.get("pid"), "err")
                with self.lock:
                    self.s["activo"] = False
                self._fase("detenido", "Apagado: hay otro piloto encendido en otra ventana de la mesa.")
                return
            self._tomar_candado()
            try:
                espera = self._paso()
            except Exception as e:  # el piloto no se cae por un error de red o de datos
                self._log("Error: %s" % e, "err")
                self._log(self._ultima(traceback.format_exc(), 3), "err")
                espera = 60
            self._guardar()
            self.parar.wait(min(self.reloj.segundos(espera), 60))
        self._soltar_candado()

    def _paso(self):
        st = self.reloj.estado()
        ahora = self.reloj.ahora()
        hoy = ahora.date().isoformat()
        m = ahora.hour * 60 + ahora.minute
        cfg = self._cfg()
        temprano = 180 if st.get("early_close") else 0
        ini = max(hhmm_a_min(cfg.get("no_entries_before"), 585), 585) + 5     # 9:50: rango de 15 min + 1 vela
        fin_entr = hhmm_a_min(cfg.get("no_entries_after"), 930) - temprano
        flat = hhmm_a_min(cfg.get("flat_by"), 955) - temprano
        proxima = (st.get("next_open") or "")[:10]
        sesion = hoy if st.get("open") or proxima == hoy else proxima

        # 1. resultados pendientes de señales de días o horas ya pasados
        for r in self.registro:
            if r.get("resultado") is None and (r["fecha"] < hoy or (r["fecha"] == hoy and m >= flat)):
                self._evaluar(r, flat)

        # day trading estricto: nada pasa la noche. Si el PC se apagó antes de flat_by, la posición quedó abierta y sin stop
        # (las órdenes del bracket vencen al cierre): va antes que todo lo demás y se vende apenas haya bolsa
        p = self.s.get("posicion")
        if self._en_alpaca(p):
            if not st.get("open"):
                self._seguir_alpaca(ahora, flat, abierta=False)
            else:   # antes que armar listas: una compra abierta nunca queda sin vigilar
                if m >= 575 and self._con_acciones() and not self._de_otra_sesion(p, hoy):
                    self._amplitud()
                self._seguir_alpaca(ahora, flat)
                if self._con_nasdaq() and p.get("estrategia") != "nasdaq" and not st.get("early_close") and m < flat:
                    self._marca_nasdaq(ahora)   # con una acción comprada, la señal se lee y se muestra, pero no compra
                return 10

        if self.s.get("modo") == "real" and self.s.get("senal"):   # una compra que espera tu sí va antes que cualquier otra cosa
            return self._atender_senal_real(ahora, m, fin_entr, st)

        if st.get("open"):
            self.s["sesion_vista"] = hoy
        if self._opera_alpaca() and m >= flat and self.s.get("sesion_vista") == hoy and not self.s.get("posicion"):
            self._resumen_dia(hoy)

        # momentum del Nasdaq: una revisión cada media hora, antes que las listas y las acciones. Los días de cierre
        # anticipado descansa (no están en las pruebas)
        nasdaq = self._con_nasdaq() and not st.get("early_close")
        if nasdaq and st.get("open") and not self.s.get("posicion") and NQ_DESDE <= m < fin_entr and self._ronda_nasdaq(ahora, cfg):
            return 10

        # 2. preparar la lista de la sesión
        vieja = not st.get("open") and time.time() - float(self.s.get("preparada_en") or 0) > 12 * 3600
        # el día de la sesión, desde las 9:00 y antes de abrir, la rehace una vez: así entran las noticias de la madrugada
        refresco = (not st.get("open") and sesion == hoy and ahora.strftime("%H:%M") >= HORA_REFRESCO
                    and str(self.s.get("preparada_ny") or "") < "%s %s" % (hoy, HORA_REFRESCO))
        if self._con_acciones() and (self.s.get("fecha") != sesion or vieja or refresco):   # lista de otra sesión, armada hace más de 12 h o sin las noticias de hoy
            self._preparar(sesion, st)
            return 5
        if self._con_acciones() and not self.s.get("lista") and not (nasdaq and st.get("open")):
            self._fase("sin_candidatas", "Ninguna acción pasó los filtros para el %s. Vuelvo a preparar la lista para la próxima sesión." % sesion)
            return 300

        if self._opera_alpaca() and time.time() - ((self.s.get("alpaca") or {}).get("revisada") or 0) > 300:
            try:
                self.s["alpaca"] = dict(Alpaca().cuenta(), revisada=time.time())
            except ErrorAlpaca as e:
                self._log("No pude leer tu cuenta %s: %s" % (CTA["cta"], e), "err")
                self.s["alpaca"] = dict(self.s.get("alpaca") or {}, revisada=time.time())

        if not st.get("open"):
            p = self.s.get("posicion")
            if self._en_alpaca(p):   # se conserva: se vende en la próxima apertura
                self._fase("esperando_apertura", "Bolsa cerrada. %s quedó abierta en tu cuenta %s y sin stop: la vendo apenas abra (%s). Deja la mesa encendida."
                           % (p["symbol"], CTA["cta"], st.get("next_open") or "pronto"))
                return 60
            self.s["posicion"] = None
            motivo = {"weekend": "fin de semana", "holiday": "feriado", "prueba": "fuera de horario"}.get(st.get("reason"), st.get("reason") or "")
            if self._con_acciones():
                self._fase("esperando_apertura", "Bolsa cerrada (%s). Tu lista para el %s está lista: empiezo a vigilar a las 9:50 de Nueva York (abre %s).%s"
                           % (motivo, sesion, st.get("next_open") or "pronto", " Reviso el Nasdaq cada media hora desde las 10:00." if self._con_nasdaq() else ""))
            else:
                self._fase("esperando_apertura", "Bolsa cerrada (%s). Reviso el Nasdaq cada media hora desde las 10:00 de Nueva York (abre %s)."
                           % (motivo, st.get("next_open") or "pronto"))
            return 60

        if m >= 575 and self._con_acciones():   # la amplitud se muestra en la app durante toda la sesión
            self._amplitud()

        # 3. en posición: seguir el precio y la hora de cierre
        if self.s.get("posicion"):   # solo quedan las del modo manual: las de Alpaca ya se atendieron arriba
            self._seguir_posicion(ahora, flat)
            return 30

        # 4. señal pendiente: esperar tu respuesta (vence a los 10 min)
        senal = self.s.get("senal")
        if senal and senal.get("estado") == "pendiente":
            edad = (ahora - dt.datetime.strptime(senal["creada_ny"], "%Y-%m-%d %H:%M:%S")).total_seconds()
            if edad > VENCE_SENAL_MIN * 60 or m >= fin_entr:
                senal["estado"] = "vencida"
                self.s["senal"] = None
                self._marcar_registro(senal["id"], tomada=False)
                self._marcar_lista(senal["symbol"], "descartada", "La señal venció sin respuesta.")
                self._evento("info", "Señal vencida", "Pasaron %d minutos sin respuesta para %s: el precio ya se movió, no entres con ese plan. Sigo vigilando."
                             % (VENCE_SENAL_MIN, senal["symbol"]))
            else:
                self._fase("senal", "ENTRA AHORA en %s: confirma el ticket con /trader-broker en Claude (vence en %d min)."
                           % (senal["symbol"], max(0, VENCE_SENAL_MIN - int(edad // 60))))
                return 15

        if m < (ini if self._con_acciones() else NQ_DESDE):
            if not self._con_acciones():
                self._fase("esperando_rango", "Bolsa abierta. La primera revisión del Nasdaq es a las %s." % min_a_hhmm(NQ_DESDE))
                return 10
            self._fase("esperando_rango", "Bolsa abierta. Se está formando el rango de apertura (9:30 a 9:45); vigilo desde las %s." % min_a_hhmm(ini))
            return 30
        if m >= fin_entr:
            self._fase("sin_entradas", "Pasó tu hora límite de entradas (%s). Hoy no habrá más señales; a las %s anoto los resultados."
                       % (min_a_hhmm(fin_entr), min_a_hhmm(flat)))
            return 60
        tomadas = sum(1 for r in self.registro if r["fecha"] == hoy and r.get("tomada"))
        maximo = int(cfg.get("max_trades_per_day") or 3)
        if tomadas >= maximo:
            self._fase("limite", "Ya tomaste %d operaciones hoy (tu máximo). No busco más entradas." % tomadas)
            return 60

        if not self._con_acciones():
            self._fase("vigilando", self._texto_nasdaq(m) if nasdaq else "Hoy la bolsa cierra temprano: la estrategia del Nasdaq descansa.")
            return 10

        # 5. una ronda de revisión por minuto
        if time.time() - self.ultima_ronda < self.reloj.segundos(60):
            return 10
        self.ultima_ronda = time.time()
        self._ronda()
        return 10

    # ------------------------------------------------------------ preparar
    def _preparar(self, sesion, st):
        self._fase("preparando", "Preparando la lista para el %s..." % sesion)
        inicio = self.reloj.ahora().strftime("%Y-%m-%d %H:%M")
        tenia = self.s.get("fecha") == sesion and bool(self.s.get("lista"))   # rehace una lista que ya servía para esta sesión
        cfg = self._cfg()
        monto = float(self._presupuesto() or cfg.get("budget") or 0)
        cap = monto * float(cfg.get("max_position_pct") or 100) / 100
        bloqueados = set(x.upper() for x in cfg.get("blocked") or [])

        uni = os.path.join(self.trader, "universe.txt")
        if not os.path.isfile(uni) or time.time() - os.path.getmtime(uni) > 7 * 86400:
            self._fase("preparando", "Actualizando la lista de acciones de EE. UU. (Nasdaq Trader)...")
            cod, out, err = self._correr("scanner", ["universe"])
            self._log("Universo: %s" % self._ultima(out or err))
            if cod != 0:
                raise RuntimeError("no pude actualizar el universo: %s" % self._ultima(err or out))

        ruta_w = os.path.join(self.trader, "watchlist.json")
        w = self._leer(ruta_w, None)
        fresca = (w and w.get("mode") == "daily" and os.path.isfile(ruta_w)
                  and time.time() - os.path.getmtime(ruta_w) < 14 * 3600)
        if self.reloj.prueba and w and w.get("mode") == "daily":
            fresca = True
        if not fresca:
            self._fase("preparando", "Escaneando unas 6.000 acciones con los últimos cierres (2 a 3 minutos)...")
            args = ["daily", "--show", "5", "--quiet"] + self.reloj.now_arg()
            if st.get("open"):
                args += ["--min-volume", "300000"]   # en plena sesión el volumen es solo el de hoy
            cod, out, err = self._correr("scanner", args)
            self._log("Escaneo: %s" % self._ultima(out or err, 3))
            w = self._leer(ruta_w, None)
            if not w:
                raise RuntimeError("el escaneo no dejó trader/watchlist.json: %s" % self._ultima(err or out))
        else:
            self._log("Uso el escaneo diario de %s (%d coincidencias)." % (w.get("as_of"), len(w.get("hits") or [])))

        cands = []
        for h in w.get("hits") or []:
            setups = [s for s in h.get("setups") or [] if s in SETUP_PESO]
            precio = h.get("price") or 0
            if not setups or precio <= 0 or h["symbol"].upper() in bloqueados:
                continue
            acciones = int(cap // precio)
            if acciones < MIN_ACCIONES:
                continue
            puntaje = max(SETUP_PESO[s] for s in setups) + 0.5 * (len(setups) - 1)
            cands.append({"symbol": h["symbol"], "price": precio, "setups": setups, "rsi": h.get("rsi"),
                          "volume": h.get("volume"), "monto_negociado": round(precio * (h.get("volume") or 0)),
                          "puntaje": puntaje, "acciones_max": acciones})
        cands.sort(key=lambda c: (-c["puntaje"], -c["monto_negociado"]))
        self._log("%d acciones cumplen un setup alcista y caben al menos %d veces en tu posición máxima (US$%.0f)."
                  % (len(cands), MIN_ACCIONES, cap))
        if tenia and not cands:   # los cierres son los mismos: un escaneo vacío es una falla de datos
            with self.lock:
                self.s["preparada_en"], self.s["preparada_ny"] = time.time(), inicio
            self._log("El escaneo no dejó candidatas: conservo la lista anterior.", "err")
            return
        revisar = cands[:CANDIDATOS_NOTICIAS]
        descartadas, lista = [], []
        if revisar:
            self._fase("preparando", "Leyendo noticias de las %d mejores candidatas..." % len(revisar))
            cod, out, err = self._correr("news", ["--json", "--dry-run", "--no-moves", "--hours", "48",
                                                  "--tickers"] + [c["symbol"] for c in revisar])
            d = self._json(out) or {}
            for nota in d.get("notes") or []:
                self._log("Noticias: %s" % nota)
            fallas = [n for n in d.get("notes") or [] if not n.startswith("SEC filings skipped")]
            if tenia and not d.get("items") and (not d or fallas):   # sin noticias no cambia una lista ya filtrada
                raise RuntimeError("no pude leer las noticias: conservo la lista anterior y reintento. %s" % self._ultima(err, 1))
            nombres = self._nombres()
            malas = {}
            titulares = {}
            for it in d.get("items") or []:
                t = (it.get("ticker") or "").upper()
                titulares[t] = titulares.get(t, 0) + 1
                titulo = it.get("title") or ""
                # solo cuenta si la noticia es SOBRE esa empresa: un reporte suyo a la SEC, o un titular que la nombra
                clave = palabra_clave(nombres.get(t))
                sobre_ella = (it.get("kind") == "filing" or re.search(r"(?<![A-Za-z])%s(?![A-Za-z])" % re.escape(t), titulo)
                              or (clave and re.search(r"\b%s\b" % re.escape(clave), titulo, re.I)))
                if not sobre_ella:
                    continue
                tags = set(it.get("tags") or [])
                motivo = None
                for tag, texto in EXCLUIR_TAGS.items():
                    if tag in tags and (it.get("kind") == "filing" or (
                            titular_de_fusion(titulo) if tag == "deal" else re.search(REGEX_TAG[tag], titulo, re.I))):
                        motivo = texto
                if not motivo and "earnings" in tags and (it.get("kind") == "filing" or titular_de_resultados(titulo)):
                    motivo = "resultados recién publicados (más volatilidad y saltos)"
                if motivo and t not in malas:
                    malas[t] = "%s: «%s»" % (motivo, titulo[:140])
            for t, filed in self._resultados_recientes([c["symbol"].upper() for c in revisar if c["symbol"].upper() not in malas], sesion).items():
                malas[t] = "resultados recién publicados (Analista: reporte a la SEC del %s)" % filed
            for c in revisar:
                c["titulares"] = titulares.get(c["symbol"].upper(), 0)
                if c["symbol"].upper() in malas:
                    descartadas.append({"symbol": c["symbol"], "motivo": malas[c["symbol"].upper()]})
                elif len(lista) < LISTA_MAX:
                    lista.append(dict(c, estado="vigilando", ultimo="Esperando la apertura."))
        with self.lock:
            self.s["fecha"] = sesion
            self.s["lista"] = lista
            self.s["descartadas"] = descartadas
            self.s["senal"] = None
            self.s["preparada_en"] = time.time()
            self.s["preparada_ny"] = inicio
        self._log("Lista para el %s: %s. Descartadas por noticias: %s."
                  % (sesion, ", ".join(c["symbol"] for c in lista) or "ninguna",
                     ", ".join(x["symbol"] for x in descartadas) or "ninguna"))
        if Alpaca.claves_presentes() and not self.reloj.prueba:
            try:
                self._universo_amplitud()
            except Exception as e:  # noqa: BLE001
                self._log("No pude armar la lista para la amplitud: %s" % e, "err")
        if lista:
            self._evento("info", "Lista lista", "Vigilaré %d acciones el %s: %s." % (len(lista), sesion, ", ".join(c["symbol"] for c in lista)))
        else:
            self._evento("info", "Sin candidatas", "Ninguna acción cumplió los filtros para el %s." % sesion)
        self._guardar()

    def _resultados_recientes(self, simbolos, sesion):
        """Skill Analista: {símbolo: fecha} de las que reportaron resultados a la SEC (8-K, punto 2.02) hace RESULTADOS_DIAS
        o menos. Si la SEC no responde o no tiene datos de una empresa, esa acción sigue: Noticias ya la revisó."""
        if not simbolos or self.reloj.prueba:   # en modo prueba la SEC daría reportes posteriores al día simulado
            return {}
        self._fase("preparando", "Analista: revisando en la SEC si alguna de las %d acaba de publicar resultados..." % len(simbolos))
        cod, out, err = self._correr("analyst", ["--json"] + simbolos, timeout=300)
        filas = self._json(out)
        if not isinstance(filas, list):
            self._log("Analista no pudo leer la SEC: %s. Sigo solo con Noticias." % self._ultima(err or out, 1), "err")
            self.s["analista"] = {"fecha": sesion, "revisadas": 0, "recientes": 0}
            return {}
        dia, recientes = dt.date.fromisoformat(sesion), {}
        for f in filas:
            filed = ((f.get("filings") or {}).get("earnings_8k") or {}).get("filed")
            try:
                if 0 <= (dia - dt.date.fromisoformat(str(filed))).days <= RESULTADOS_DIAS:
                    recientes[str(f.get("ticker")).upper()] = filed
            except ValueError:   # sin reporte de resultados en la SEC
                pass
        self.s["analista"] = {"fecha": sesion, "revisadas": len(filas), "recientes": len(recientes)}
        self._log("Analista: %d de %d empresas con datos en la SEC; con resultados recientes: %s."
                  % (len(filas), len(simbolos), ", ".join(sorted(recientes)) or "ninguna"))
        return recientes

    # ------------------------------------------------------------ vigilar entradas
    def _ronda(self):
        lista = [c for c in self.s.get("lista") or [] if c.get("estado") == "vigilando"]
        if not lista:
            self._fase("vigilando", "No quedan acciones por vigilar hoy.%s"
                       % (" Sigo revisando el Nasdaq cada media hora." if self._con_nasdaq() else ""))
            return
        self._fase("vigilando", "Vigilando %d acciones vela a vela (ruptura del rango de apertura)." % len(lista))
        for c in lista:
            if self.parar.is_set():
                return
            cod, out, err = self._correr("entry", ["check", c["symbol"], "--json"] + self.reloj.now_arg(), timeout=120)
            r = self._json(out)
            if not r:
                c["ultimo"] = "Sin datos: %s" % self._ultima(err or out, 1)
                continue
            est = r.get("status")
            if est == "triggered":
                trig = r.get("trigger") or {}
                c["ultimo"] = "Se disparó a las %s a $%s." % (trig.get("time"), trig.get("price"))
                a = self.reloj.ahora()
                tm_ = ampm_a_min(trig.get("time"))
                if tm_ is not None and (a.hour * 60 + a.minute) - tm_ > RUPTURA_VIEJA_MIN:
                    falla = c.pop("falla_datos", None)
                    self._descartar(c, "Rompió a las %s, hace más de %d minutos: el precio ya se movió, llegué tarde.%s"
                                    % (trig.get("time"), RUPTURA_VIEJA_MIN, " Antes falló la lectura: %s." % falla if falla else ""))
                    continue
                ok, detalle = self._mercado_a_favor()
                if ok is None:
                    self._reintentar(c, detalle)
                    continue
                if not ok:
                    self._descartar(c, "Rompió, pero el mercado no acompaña: %s." % detalle, self._plan_teorico(c["symbol"], r))
                    continue
                am = self._amplitud(forzar=True)
                if am.get("falla"):
                    self._reintentar(c, am.get("detalle"))
                    continue
                c.pop("falla_datos", None)
                if am.get("ok") is False:
                    self._descartar(c, "Rompió, pero el mercado no sube parejo: %s." % am.get("detalle"), self._plan_teorico(c["symbol"], r))
                    continue
                if am.get("ok") is None:
                    self._log("Amplitud sin medir (%s): sigo sin ese filtro." % am.get("detalle"))
                if self._disparo(c):
                    return
            elif est == "expired":
                c["estado"], c["ultimo"] = "vencida", "No rompió antes de tu hora límite."
            else:
                orr = r.get("opening_range") or {}
                c["ultimo"] = (r.get("reason") or ("Esperando. Máximo del rango %s." % orr.get("high")))[:220]
                c["rango"] = orr or c.get("rango")
            self._guardar()

    def _reintentar(self, c, detalle):
        """Rompió, pero falló la lectura del mercado. No es un «no»: sigue vigilada y se reintenta en la próxima ronda,
        hasta que la ruptura cumpla RUPTURA_VIEJA_MIN. Mientras no haya lectura, no se compra."""
        c["falla_datos"] = str(detalle)
        c["ultimo"] = "Rompió, pero falta leer el mercado (%s). Reintento en un minuto." % detalle
        self._log("%s: %s" % (c["symbol"], c["ultimo"]), "err")
        self._guardar()

    def _mercado_a_favor(self):
        """Filtro de mercado (la mejor variante del backtest de 40 sesiones): en la última vela completa,
        el SPY está sobre su apertura del día y sobre la mitad de su rango de los primeros 15 minutos.
        True: a favor; False: en contra; None: no se pudo leer (no se opera y se reintenta)."""
        try:
            barras = self._barras_dia("SPY", self.reloj.ahora().date().isoformat())
        except Exception as e:  # noqa: BLE001 (red, Yahoo)
            return None, "no pude leer el SPY (%s)" % e
        rango = [b for b in barras if b["m"] in (570, 575, 580)]
        if len(rango) < 3:
            return None, "no pude leer el SPY: falta su rango de apertura"
        apertura = rango[0]["o"]
        mitad = (max(b["h"] for b in rango) + min(b["l"] for b in rango)) / 2
        ultimo = barras[-1]["c"]
        detalle = "SPY %.2f, apertura %.2f, mitad del rango %.2f" % (ultimo, apertura, mitad)
        return ultimo > apertura and ultimo > mitad, detalle

    # ------------------------------------------------------------ sensor de amplitud (modo adaptativo)
    UMBRAL_AMPLITUD = 0.55    # fijado antes del backtest de 40 sesiones; mejoró el resultado en ambas mitades
    N_AMPLITUD = 400          # las acciones más negociadas (dio lo mismo que medir ~3.000)

    def _universo_amplitud(self):
        """Las 400 acciones más negociadas (precio x volumen), con las funciones del escáner. Se renueva cada 5 días."""
        ruta = os.path.join(self.trader, "amplitud_universo.json")
        d = self._leer(ruta, None)
        if d and time.time() - float(d.get("t") or 0) < 5 * 86400 and len(d.get("simbolos") or []) >= 100:
            return d["simbolos"]
        self._log("Armando la lista de las %d acciones más negociadas para medir la amplitud (2 a 3 minutos)..." % self.N_AMPLITUD)
        carpeta = os.path.join(self.skills, "trader-scanner")
        if carpeta not in sys.path:
            sys.path.insert(0, carpeta)
        import scan as SC  # noqa: E402 (las mismas funciones del escáner)
        with open(os.path.join(self.trader, "universe.txt"), encoding="utf-8", errors="replace") as fh:
            simbolos = [l.split("|")[0].strip() for l in fh if l.strip()]
        datos, _ = SC.fetch_spark(simbolos, "5d", "1d", SC.PAUSE)
        orden = sorted(datos, key=lambda s: -(((datos[s].get("meta") or {}).get("regularMarketVolume") or 0)
                                              * ((datos[s].get("meta") or {}).get("regularMarketPrice") or 0)))
        top = orden[:self.N_AMPLITUD]
        self._escribir(ruta, {"t": time.time(), "fecha": self.reloj.ahora().date().isoformat(), "simbolos": top})
        self._log("Lista de amplitud lista: %d acciones (de %s a %s)." % (len(top), top[0] if top else "-", top[-1] if top else "-"))
        return top

    def _amplitud(self, forzar=False):
        """Qué parte de las 400 acciones más negociadas va sobre su apertura de hoy (datos de Alpaca, solo lectura).
        ok=True: opera; ok=False: no opera; ok=None: sensor apagado (modo prueba o sin claves).
        falla=True acompaña a ok=False cuando no se pudo medir: tampoco opera, pero se reintenta."""
        a = self.s.get("amplitud") or {}
        if not forzar and time.time() - float(a.get("t") or 0) < 55:
            return a
        ahora = self.reloj.ahora()
        if self.reloj.prueba:
            a = {"ok": None, "detalle": "en modo prueba no se mide la amplitud"}
        elif not Alpaca.claves_presentes():
            a = {"ok": None, "detalle": "sin claves de Alpaca: el sensor de amplitud está apagado"}
        else:
            try:
                snaps = instantaneas(self._universo_amplitud())
                hoy = ahora.date().isoformat()
                validos = [x for x in snaps.values() if x["fecha"] == hoy]
                if len(validos) < 100:
                    a = {"ok": False, "falla": True, "detalle": "todavía no hay suficientes aperturas de hoy (%d acciones)" % len(validos)}
                else:
                    arriba = sum(1 for x in validos if x["ultimo"] > x["apertura"])
                    pct = arriba / len(validos)
                    a = {"ok": pct >= self.UMBRAL_AMPLITUD, "pct": round(pct, 3), "n": len(validos), "arriba": arriba,
                         "detalle": "%d de %d acciones más negociadas (%.0f %%) van sobre su apertura; el mínimo es %.0f %%"
                                    % (arriba, len(validos), pct * 100, self.UMBRAL_AMPLITUD * 100)}
            except Exception as e:  # noqa: BLE001 (red, Alpaca, Yahoo)
                a = {"ok": False, "falla": True, "detalle": "no pude medir la amplitud (%s)" % e}
        a["t"], a["hora"] = time.time(), ahora.strftime("%H:%M")
        self.s["amplitud"] = a
        return a

    @staticmethod
    def _plan_teorico(sym, r):
        """El plan que habría tenido una ruptura frenada por los filtros de mercado (stop a mitad del rango, OBJETIVO_R),
        para medir al cierre si el filtro acertó. Solo cuentas: no consulta, no escribe plan.json y no cambia la decisión.
        No pasa por el tamaño ni por el riesgo, así que no asegura que se habría comprado."""
        try:
            t, orr = r["trigger"], r["opening_range"]
            # en centavos enteros y con las mismas reglas que trader-exit: el stop baja al centavo y no puede ir pegado
            e, alto, bajo = (int(round(float(x) * 100)) for x in (t["price"], orr["high"], orr["low"]))
            stop = (alto + bajo) // 2
            riesgo = e - stop
            if alto <= bajo or stop <= 0 or riesgo <= 0 or riesgo < e * 0.0005:
                return None
            return {"symbol": sym, "plan": {"date": r.get("date"), "entry_time": t.get("time"), "entry": e / 100, "stop": stop / 100,
                                            "target": (e + int(round(OBJETIVO_R * riesgo))) / 100, "target_r": OBJETIVO_R,
                                            "risk_per_share": riesgo / 100,
                                            "interval": r.get("interval")}}
        except (KeyError, TypeError, ValueError):
            return None

    def _descartar(self, c, motivo, extra=None):
        c["estado"], c["ultimo"] = "descartada", motivo
        self._log("%s descartada: %s" % (c["symbol"], motivo))
        if extra:
            self._registrar(extra, descartada=motivo)

    def _disparo(self, c):
        """Una candidata se disparó: plan, simulación, tamaño y riesgo. True si hay señal."""
        sym = c["symbol"]
        c["estado"] = "procesando"
        self._fase("procesando", "%s se disparó: armando el plan, la simulación, el tamaño y la revisión de riesgo..." % sym)
        self._log("%s rompió el rango. Armo el plan completo." % sym)
        now = self.reloj.now_arg()
        cod, out, err = self._correr("entry", ["check", sym, "--write", "--json"] + now, timeout=120)
        r = self._json(out) or {}
        if r.get("status") != "triggered":
            c["estado"] = "vigilando"
            return False

        actual = self._cotizar(sym)
        salida = ["plan", "--stop", "or-mid", "--target", OBJETIVO, "--write", "--json"]
        cod, out, err = self._correr("exit", salida + now)
        plan = self._json(out)
        if cod == 0 and plan and actual and actual > plan["entry"]:
            # Presupuesto y Riesgo miden desde el precio más alto (plan o cotización): el plan se rehace desde ahí, con el
            # mismo stop, para que el objetivo siga a OBJETIVO_R de verdad y la pérdida máxima no quede corta
            subio = (actual - plan["entry"]) / plan["risk_per_share"]
            if subio > SUBIDA_MAX_R:
                self._descartar(c, "El precio ya se alejó: rompió a %.2f y va en %.2f (%.1fR más arriba). No lo persigo."
                                % (plan["entry"], actual, subio), {"symbol": sym, "plan": plan})
                return False
            self._log("%s subió de %.2f a %.2f desde la ruptura: rehago el plan con el precio actual." % (sym, plan["entry"], actual))
            cod, out, err = self._correr("exit", salida + ["--entry", "%.2f" % actual, "--time", plan["entry_time"],
                                                           "--entry-bar", str(plan["entry_bar"])] + now)
            plan = self._json(out)
        if cod != 0 or not plan:
            self._descartar(c, "El plan de salida se rechazó: %s" % self._ultima(err or out))
            return False

        cfg = self._cfg()
        flat = cfg.get("flat_by") or "15:55"
        args = ["run", "--write"] + now
        if not self.reloj.estado().get("early_close"):
            args += ["--until", flat]
        cod, out, err = self._correr("timemachine", args)
        # si falla, timemachine.json conserva la simulación de otra acción: no se usa
        tm = (self._leer(os.path.join(self.trader, "timemachine.json"), {}) or {}) if cod == 0 else {}
        mc = tm.get("mc") or {}
        veredicto = tm.get("verdict") or ""
        favorece = pasa_simulacion(veredicto, mc.get("avg_R")) if mc else None
        base = {"symbol": sym, "plan": plan, "tm": {"verdict": tm.get("verdict"), "p_target": mc.get("p_target"),
                                                    "p_stop": mc.get("p_stop"), "p_neither": mc.get("p_neither"),
                                                    "avg_R": mc.get("avg_R"), "p_green": mc.get("p_green"), "favorece": favorece}}
        if not mc:
            motivo = "La Máquina del tiempo no pudo simular (%s)." % self._ultima(err or out)
        else:
            motivo = ("La simulación %s la favorece (%s): objetivo primero %.0f %%, stop primero %.0f %%, R promedio %+.2f."
                      % ("sí" if favorece else "no", veredicto.split(":")[0], 100 * (mc.get("p_target") or 0),
                         100 * (mc.get("p_stop") or 0), mc.get("avg_R") or 0))
        if SIMULACION_FRENA and not favorece:
            self._descartar(c, motivo, base)
            return False
        self._log("%s: %s Solo informa, no frena la compra." % (sym, motivo))
        return self._ordenar(c, base, now, flat)

    def _ordenar(self, c, base, now, flat, extra=None):
        """Tramo final de toda compra: Presupuesto, Riesgo, alertas, registro y orden. True si hay señal o compra."""
        sym, plan, extra = base["symbol"], base["plan"], extra or {}
        cod, out, err = self._correr("budget", ["--write"] + now)
        ordenes = (self._leer(os.path.join(self.trader, "orders.json"), {}) or {}).get("orders") or []
        orden = next((o for o in ordenes if str(o.get("symbol", "")).upper() == sym.upper()), None)
        if cod != 0 or not orden:
            self._descartar(c, "El presupuesto no la permite: %s" % self._ultima(out or err), base)
            return False

        cod, out, err = self._correr("risk", ["--json"] + now)
        rk = self._json(out) or {}
        res = next((x for x in rk.get("results") or [] if str(x.get("symbol", "")).upper() == sym.upper()), None)
        if not res or res.get("verdict") != "PASS":
            motivos = "; ".join((res or {}).get("reasons") or []) or self._ultima(err or out)
            self._descartar(c, "Riesgo dijo BLOCK: %s" % motivos, base)
            return False

        self._correr("alerts", ["add", "--from-plan"], timeout=60)
        a = self.reloj.ahora()
        qty_o = int(float(orden.get("qty") or 0))
        costo = NQ_COSTO if extra.get("estrategia") == "nasdaq" else COSTO_EST
        costo_est = round(2 * costo * float(plan.get("entry") or 0) * qty_o, 2)
        costo_R = round(2 * costo * float(plan.get("entry") or 0) / float(plan.get("risk_per_share") or 1), 2)
        senal = {"costo_est": costo_est, "costo_R": costo_R,
                 "symbol": sym, "qty": qty_o, "entry": plan.get("entry"), "stop": plan.get("stop"),
                 "target": plan.get("target"), "target_r": plan.get("target_r"), "risk_per_share": plan.get("risk_per_share"),
                 "max_loss": (orden.get("plan") or {}).get("max_loss") or res.get("max_loss"), "entry_time": plan.get("entry_time"),
                 "flat_by": plan.get("flat_by") or flat, "date": plan.get("date"), "opening_range": plan.get("opening_range"),
                 "orden": {k: v for k, v in orden.items() if k not in ("why", "plan")}, "por_que": orden.get("why"),
                 "tm": base.get("tm"), "estado": "pendiente", "creada_ny": a.strftime("%Y-%m-%d %H:%M:%S"),
                 "setups": c.get("setups"), **extra}
        senal["id"] = self._registrar(dict(base, senal=senal))
        if self.s.get("modo") == "paper_auto":
            return self._comprar_alpaca(c, senal, res.get("fingerprint"))
        c["estado"] = "senal"
        if self.s.get("modo") == "real":
            return self._pedir_confirmacion(senal, res.get("fingerprint"), a)
        with self.lock:
            self.s["senal"] = senal
        self._evento("entrar", "ENTRA AHORA: %s" % sym,
                     "Compra %d %s a mercado (bracket). Stop %s, objetivo %s, pérdida máxima US$%.2f. Abre Claude y escribe /trader-broker para confirmar."
                     % (senal["qty"], sym, senal["stop"], senal["target"], float(senal["max_loss"] or 0)))
        self._fase("senal", "ENTRA AHORA en %s: confirma el ticket con /trader-broker en Claude (vence en %d min)." % (sym, VENCE_SENAL_MIN))
        self._guardar()
        return True

    # ------------------------------------------------------------ dinero real: ninguna compra sale sin tu sí
    def _pedir_confirmacion(self, senal, huella, ahora):
        vence = ahora + dt.timedelta(minutes=VENCE_SENAL_MIN)
        if senal.get("estrategia") == "nasdaq":   # la ventaja de esta señal se gasta rápido: vale 5 minutos desde la marca
            vence = dt.datetime.combine(ahora.date(), dt.time(senal["marca"] // 60, senal["marca"] % 60)) + dt.timedelta(minutes=NQ_TARDE_MIN)
        senal.update(vence_ny=vence.strftime("%Y-%m-%d %H:%M:%S"), huella=huella)
        with self.lock:
            self.s["senal"] = senal
        self._evento("entrar", "CONFIRMA LA COMPRA: %s" % senal["symbol"],
                     "Comprar %d %s con DINERO REAL a ~US$%.2f. Stop %s, objetivo %s, pérdida máxima estimada US$%.2f. Confírmala en la app antes de las %s de Nueva York."
                     % (senal["qty"], senal["symbol"], float(senal["entry"]), senal["stop"], senal["target"], float(senal["max_loss"] or 0), vence.strftime("%H:%M")))
        self._fase("senal", "Espero tu confirmación para comprar %s con dinero real." % senal["symbol"])
        self._guardar()
        return True

    def _atender_senal_real(self, ahora, m, fin_entr, st):
        """Envía la compra si la confirmaste a tiempo; si no, la deja vencer. Segundos hasta la próxima vuelta."""
        with self.lock:   # tu clic llega por otro hilo: aquí se decide una sola vez qué pasa con la señal
            senal = self.s.get("senal")
            if not senal:
                return 2
            vencida = not st.get("open") or m >= fin_entr or ahora >= dt.datetime.strptime(senal["vence_ny"], "%Y-%m-%d %H:%M:%S")
            confirmada = senal.get("estado") == "confirmada"
            if confirmada or vencida:
                self.s["senal"] = None
        if not confirmada and not vencida:
            self._fase("senal", "Espero tu confirmación para comprar %s con dinero real (hasta las %s de Nueva York)." % (senal["symbol"], senal["vence_ny"][11:16]))
            return 2
        motivo = "La señal venció antes de tu confirmación: no compré." if vencida else self._freno_real(senal)
        if motivo:
            # «descartada» impide que el Nasdaq la vuelva a proponer hoy: solo si ya tienes esa acción; vencida o movida, sí puede volver
            self._marcar_registro(senal["id"], tomada=False, **({"descartada": motivo} if senal.get("es_tuya") else {}))
            self._marcar_lista(senal["symbol"], "descartada", motivo)
            self._evento("info", "No compré %s" % senal["symbol"], motivo + " Sigo vigilando.")
            return 5
        c = next((x for x in self.s.get("lista") or [] if x.get("symbol") == senal["symbol"]), {"symbol": senal["symbol"]})
        self._comprar_alpaca(c, senal, senal.pop("huella", None))
        return 5

    def _freno_real(self, senal):
        """Entre la señal y tu clic pasan minutos: última comprobación. Texto del motivo para no comprar, o None."""
        sym = senal["symbol"]
        try:
            if Alpaca().posicion(sym):
                senal["es_tuya"] = True
                return "Ya tienes %s en tu cuenta real: el bot no la mezcla con lo tuyo." % sym
        except ErrorAlpaca as e:
            return "No pude leer tu cuenta (%s): no envié la orden." % e
        if self.reloj.prueba:   # con el reloj de prueba no hay precio en vivo
            return None
        precio = self._cotizar(sym)
        if not precio:
            return "No pude leer el precio actual de %s: no envié la orden." % sym
        if precio <= float(senal["stop"]) or precio > float(senal["entry"]) + SUBIDA_MAX_R * float(senal["risk_per_share"]):
            return "El precio de %s ya se movió (de %.2f a %.2f): ese plan dejó de servir." % (sym, float(senal["entry"]), precio)
        if precio * senal["qty"] > self._presupuesto():
            return "%s subió a %.2f y la compra ya no cabe en el saldo del bot." % (sym, precio)
        return None

    # ------------------------------------------------------------ momentum del Nasdaq (TQQQ / SQQQ, solo con cuenta de Alpaca)
    def _marca_nasdaq(self, ahora):
        """La señal de la última marca de media hora; se lee una vez y queda en self.s["nasdaq"]. None si aún no se pudo leer."""
        m = ahora.hour * 60 + ahora.minute
        if m < NQ_DESDE:
            return None
        marca = min(NQ_DESDE + (m - NQ_DESDE) // NQ_PASO * NQ_PASO, NQ_HASTA)
        hoy = ahora.date().isoformat()
        n = self.s.get("nasdaq") or {}
        if n.get("fecha") == hoy and n.get("marca") == marca:
            return n
        if (m - marca) * 60 + ahora.second < 10:   # la vela que acaba de cerrar tarda unos segundos en llegar
            return None
        try:
            r = senal_nasdaq(self.velas(NQ_SENAL, "1mo", "5m").get("barras") or [], hoy, marca)
        except Exception as e:  # noqa: BLE001 (red, Yahoo, datos incompletos)
            if self.nq_falla != (hoy, marca):   # se reintenta en cada vuelta; se anota una vez por marca
                self.nq_falla = (hoy, marca)
                self._log("Nasdaq %s: no pude leer la señal (%s). Reintento." % (min_a_hhmm(marca), e), "err")
            return None
        n = dict(r, fecha=hoy, marca=marca, atendida=False)
        with self.lock:
            self.s["nasdaq"] = n
        self._log("Nasdaq %s: QQQ %.2f; compra TQQQ sobre %.2f o SQQQ bajo %.2f. %s."
                  % (min_a_hhmm(marca), n["precio"], n["alta"], n["baja"], {1: "Señal de subida", -1: "Señal de bajada", 0: "Sin señal"}[n["q"]]))
        return n

    def _texto_nasdaq(self, m):
        n = self.s.get("nasdaq") or {}
        sig = NQ_DESDE + ((m - NQ_DESDE) // NQ_PASO + 1) * NQ_PASO
        if n.get("fecha") != self.reloj.ahora().date().isoformat():
            return "Leyendo el Nasdaq..."
        return "Nasdaq a las %s: %s (QQQ %.2f; subida sobre %.2f, bajada bajo %.2f). Próxima revisión: %s." % (
            min_a_hhmm(n["marca"]), {1: "señal de subida", -1: "señal de bajada", 0: "sin señal"}[n["q"]], n["precio"], n["alta"], n["baja"],
            min_a_hhmm(sig))

    def _ronda_nasdaq(self, ahora, cfg):
        """Sin posición abierta: si la marca más reciente dio señal, compra TQQQ o SQQQ. Un intento por marca, y cada fondo
        una sola vez al día (la regla de duplicados de Riesgo no deja repetirlo). True si compró."""
        n = self._marca_nasdaq(ahora)
        if not n or not n.get("q") or n.get("atendida"):
            return False
        n["atendida"] = True
        hoy, sym = n["fecha"], NQ_SUBE if n["q"] > 0 else NQ_BAJA
        if ahora.hour * 60 + ahora.minute - n["marca"] >= NQ_TARDE_MIN:
            self._log("Nasdaq %s: la señal ya tiene más de %d minutos, no compro. Espero la próxima revisión." % (min_a_hhmm(n["marca"]), NQ_TARDE_MIN))
            return False
        de_hoy = [r for r in self.registro if r["fecha"] == hoy and r.get("tomada")]
        if any(r["symbol"] == sym for r in de_hoy):
            self._log("Nasdaq %s: ya compré %s hoy, no lo repito." % (min_a_hhmm(n["marca"]), sym))
            return False
        if len(de_hoy) >= int(cfg.get("max_trades_per_day") or 3):
            return False
        if any(r["symbol"] == sym and r["fecha"] == hoy and r.get("descartada") for r in self.registro):
            return False   # Presupuesto, Riesgo o Alpaca ya la frenaron hoy (quedó anotado): no se insiste cada media hora
        return self._disparo_nasdaq(sym, n, cfg)

    def _disparo_nasdaq(self, sym, n, cfg):
        """Plan con la skill de Salida (stop de protección y objetivo lejano) y el tramo común: Presupuesto, Riesgo y orden."""
        now = self.reloj.now_arg()
        self._fase("procesando", "El Nasdaq rompió hacia %s: armando la compra de %s..." % ("arriba" if n["q"] > 0 else "abajo", sym))
        precio = self._cotizar(sym)
        if not precio:   # sin cotización: el último cierre de 5 minutos
            try:
                precio = math.ceil(self._barras_dia(sym, n["fecha"])[-1]["c"] * 100 - 1e-6) / 100
            except Exception as e:  # noqa: BLE001
                self._log("Nasdaq %s: no pude leer el precio de %s (%s), no compro." % (min_a_hhmm(n["marca"]), sym, e), "err")
                return False
        # el stop queda a 3 %, o más cerca si una sola acción pasaría tu pérdida máxima
        distancia = min(precio * NQ_STOP, 0.98 * float(cfg.get("max_loss_per_trade_usd") or 2.5))
        stop = math.ceil((precio - distancia) * 100 - 1e-6) / 100
        c = {"symbol": sym, "estado": "procesando", "setups": []}
        cod, out, err = self._correr("exit", ["plan", "--symbol", sym, "--setup", "level", "--entry", "%.2f" % precio, "--stop", "price:%.2f" % stop,
                                              "--target", NQ_OBJETIVO, "--date", n["fecha"], "--time", min_a_ampm(n["marca"]),
                                              "--entry-bar", str((n["marca"] - 570) // 5 - 1), "--interval", "5m", "--write", "--json"] + now)
        plan = self._json(out)
        if cod != 0 or not plan:
            self._log("Nasdaq %s: el plan de salida se rechazó: %s" % (min_a_hhmm(n["marca"]), self._ultima(err or out)), "err")
            return False
        return self._ordenar(c, {"symbol": sym, "plan": plan, "estrategia": "nasdaq"}, now, cfg.get("flat_by") or "15:55",
                             {"estrategia": "nasdaq", "q": n["q"], "marca": n["marca"]})

    def _cotizar(self, sym):
        """Último precio de la acción, al centavo hacia arriba (queda en prices.json, que también leen Presupuesto y Riesgo).
        None si no se pudo leer o en modo prueba: el plan sale entonces con el precio de la ruptura."""
        if self.reloj.prueba:
            return None
        cod, out, err = self._correr("alerts", ["quote", sym, "--write"], timeout=60)
        if cod != 0:
            self._log("No pude cotizar %s: %s" % (sym, self._ultima(err or out, 1)), "err")
            return None
        try:
            precios = (self._leer(os.path.join(self.trader, "prices.json"), {}) or {}).get("prices") or {}
            return math.ceil(float(precios[sym]) * 100 - 1e-6) / 100
        except (KeyError, TypeError, ValueError):
            return None

    def _registrar(self, datos, descartada=None):
        plan = datos.get("plan") or {}
        n = (max((r.get("id") or 0) for r in self.registro) + 1) if self.registro else 1
        self.registro.append({
            "id": n, "fecha": plan.get("date") or self.reloj.ahora().date().isoformat(), "symbol": datos["symbol"],
            "hora": plan.get("entry_time"), "entry": plan.get("entry"), "stop": plan.get("stop"), "target": plan.get("target"),
            "target_r": plan.get("target_r"), "risk": plan.get("risk_per_share"), "interval": plan.get("interval") or "5m",
            "qty": (datos.get("senal") or {}).get("qty"), "max_loss": (datos.get("senal") or {}).get("max_loss"),
            "costo_est": (datos.get("senal") or {}).get("costo_est"),
            "tm": datos.get("tm"), "descartada": descartada, "tomada": None, "resultado": None,
            "estrategia": datos.get("estrategia") or "acciones",
        })
        del self.registro[:-1000]
        return n

    # ------------------------------------------------------------ posición abierta
    def _barras_dia(self, sym, fecha):
        d = self.velas(sym, "5d" if self.reloj.prueba else "1d", "5m")
        ahora_e = ny_a_epoch(self.reloj.ahora())
        out = []
        for b in d.get("barras") or []:
            ny = epoch_a_ny(b["t"])
            if ny.date().isoformat() == fecha and b["t"] + 300 <= ahora_e:
                out.append(dict(b, m=ny.hour * 60 + ny.minute))
        return out

    def _seguir_posicion(self, ahora, flat):
        p = self.s["posicion"]
        m = ahora.hour * 60 + ahora.minute
        entrada_m = ampm_a_min(p.get("entry_time"))
        barras = self._barras_dia(p["symbol"], p.get("date") or ahora.date().isoformat())
        despues = [b for b in barras if entrada_m is None or b["m"] >= entrada_m]
        for b in despues:
            if b["l"] <= p["stop"]:
                self._marcar_lista(p["symbol"], "operada", "Salió por el stop (%s) a las %s." % (p["stop"], min_a_hhmm(b["m"])))
                self._evento("stop", "Stop tocado: %s" % p["symbol"],
                             "El precio llegó a %s a las %s. Tu orden bracket debió vender en el broker: confírmalo en Alpaca. El piloto vuelve a vigilar."
                             % (p["stop"], min_a_hhmm(b["m"])))
                self.s["posicion"] = None
                return
            if b["h"] >= p["target"]:
                self._marcar_lista(p["symbol"], "operada", "Salió por el objetivo (%s) a las %s." % (p["target"], min_a_hhmm(b["m"])))
                self._evento("objetivo", "Objetivo tocado: %s" % p["symbol"],
                             "El precio llegó a %s a las %s. Tu orden bracket debió vender en el broker: confírmalo en Alpaca. El piloto vuelve a vigilar."
                             % (p["target"], min_a_hhmm(b["m"])))
                self.s["posicion"] = None
                return
        if despues:
            ult = despues[-1]["c"]
            p["ultimo"] = ult
            p["r_actual"] = round((ult - p["entry"]) / p["risk_per_share"], 2) if p.get("risk_per_share") else None
        if m >= flat and not p.get("cierre_pedido"):
            args = ["flatten", "--symbol", p["symbol"], "--qty", str(p["qty"])]
            cod, out, err = self._correr("broker", args)
            cod2, out2, err2 = self._correr("risk", ["--json"] + self.reloj.now_arg())
            p["cierre_pedido"] = True
            self._evento("cerrar", "CIERRA AHORA: %s" % p["symbol"],
                         "Son las %s, tu hora de cerrar. El ticket de venta de %s acciones está listo: escribe /trader-broker en Claude y confírmalo. %s"
                         % (min_a_hhmm(flat), p["qty"], "" if cod == 0 else "(El ticket dio un aviso: %s)" % self._ultima(err or out)))
        if p.get("cierre_pedido"):
            self._fase("cerrar", "CIERRA AHORA %s: confirma la venta con /trader-broker en Claude y luego pulsa «Ya cerré»." % p["symbol"])
        else:
            self._fase("en_posicion", "En posición en %s: %s. Stop %s, objetivo %s. Cierre a las %s."
                       % (p["symbol"], ("último %s (%+.2fR)" % (p["ultimo"], p["r_actual"])) if p.get("r_actual") is not None else "esperando la próxima vela",
                          p["stop"], p["target"], min_a_hhmm(flat)))

    # ------------------------------------------------------------ órdenes en Alpaca (cuenta de prueba o real)
    def _anotar_broker(self, rec):
        """Anota la orden en trader/state/broker.json, el mismo registro que usa trader-risk para tus límites diarios."""
        ruta = os.path.join(self.trader, "state", "broker.json")
        st = self._leer(ruta, None) or {"orders": []}
        a = self.reloj.ahora()
        st.setdefault("orders", []).append(dict(rec, at=a.strftime("%Y-%m-%dT%H:%M:%S"), date=a.date().isoformat(),
                                                 paper=not entorno.REAL, broker="alpaca",
                                                 reply="confirmada con tu clic en la app" if entorno.REAL and rec.get("kind") == "entry" else
                                                 "automático: cierre del piloto" if entorno.REAL else
                                                 "automático: modo Paper automático del piloto (dinero ficticio)"))
        self._escribir(ruta, st)

    def _fill(self, lado, sym, qty, precio):
        a = self.reloj.ahora()
        cod, out, err = self._correr("broker", ["fill", "--symbol", sym, "--side", lado, "--qty", str(qty),
                                                "--price", "%.4f" % precio, "--date", a.date().isoformat()] + self.reloj.now_arg())
        if cod != 0:
            self._log("No pude anotar la ejecución en portfolio.json: %s" % self._ultima(err or out), "err")

    def _comprar_alpaca(self, c, senal, huella):
        sym, qty = senal["symbol"], senal["qty"]
        try:
            o = Alpaca().comprar_bracket(sym, qty, senal["stop"], senal["target"])
        except ErrorAlpaca as e:
            self._marcar_registro(senal["id"], tomada=False, paper={"error": str(e)})
            self._descartar(c, "Alpaca rechazó la compra %s: %s" % (CTA["cta"], e))
            self._evento("info", "Compra %s rechazada: %s" % (CTA["cta"], sym), str(e))
            return False
        oid = o.get("id")
        self._anotar_broker({"status": "placed", "symbol": sym, "side": "buy", "qty": str(qty), "kind": "entry",
                             "max_loss": senal.get("max_loss"), "stop": senal.get("stop"), "fingerprint": huella,
                             "broker_id": oid, "plain": "BUY %s %s bracket, stop %s, objetivo %s (cuenta %s)"
                             % (qty, sym, senal["stop"], senal["target"], CTA["cta"])})
        senal["estado"] = "tomada"
        pos = dict(senal, modo=CTA["cta"], orden_id=oid, llenada=False, abierta=True, desde=time.time())
        with self.lock:
            self.s["posicion"], self.s["senal"] = pos, None
        self._marcar_registro(senal["id"], tomada=True, paper={"orden_id": oid})
        self._marcar_lista(sym, "operada", "Compra %s enviada: %s acciones (bracket)." % (CTA["cta"], qty))
        self._evento("compra_auto", "Compra %s enviada: %s" % (CTA["cta"], sym),
                     "Compré %d %s a mercado en tu cuenta %s (bracket: stop %s, objetivo %s, pérdida máx. US$%.2f %s)."
                     % (qty, sym, CTA["CTA"], senal["stop"], senal["target"], float(senal.get("max_loss") or 0), CTA["usd"]))
        self._fase("en_posicion", "Compra %s de %s enviada a Alpaca. Esperando la ejecución..." % (CTA["cta"], sym))
        self._guardar()
        return True

    def _seguir_alpaca(self, ahora, flat, abierta=True):
        """abierta=False (bolsa cerrada): solo anota lo que ya pasó en Alpaca; no envía ventas."""
        p = self.s["posicion"]
        sym = p["symbol"]
        m = ahora.hour * 60 + ahora.minute
        try:
            a = Alpaca()
            o = a.orden(p["orden_id"])
        except ErrorAlpaca as e:
            self._log("No pude leer la orden en Alpaca: %s" % e, "err")
            return
        st = o.get("status")
        if not p.get("llenada"):
            if st == "filled":
                precio, q = float(o.get("filled_avg_price")), int(float(o.get("filled_qty") or p["qty"]))
                desliz = round((precio - float(p["entry"])) * q, 2)   # >0: pagó más que el precio del plan
                p.update(llenada=True, entrada_real=precio, qty=q, desliz_entrada=desliz)
                self._fill("buy", sym, q, precio)
                self._marcar_registro(p["id"], paper={"orden_id": p["orden_id"], "entrada_real": precio, "qty": q, "desliz_entrada": desliz})
                self._marcar_lista(sym, "operada", "Comprada en tu cuenta %s: %s a %.2f." % (CTA["cta"], q, precio))
                self._evento("info", "Compra %s ejecutada: %s" % (CTA["cta"], sym), "%d acciones a %.2f. El stop y el objetivo esperan en Alpaca." % (q, precio))
            elif st in ("canceled", "expired", "rejected", "suspended"):
                self._marcar_registro(p["id"], paper={"orden_id": p["orden_id"], "error": "orden %s" % st})
                self._evento("info", "Compra %s no ejecutada: %s" % (CTA["cta"], sym), "Alpaca dejó la orden como «%s». No hay posición." % st)
                self.s["posicion"] = None
                return
            else:
                self._fase("en_posicion", "Compra %s de %s enviada; Alpaca la tiene como «%s»." % (CTA["cta"], sym, st))
                return
        if p.get("cierre_enviado"):
            try:
                oc = a.orden(p["cierre_enviado"])
            except ErrorAlpaca:
                oc = {}
            if oc.get("status") == "filled":
                self._salida_alpaca(p, p.get("tipo_cierre") or "cierre", float(oc.get("filled_avg_price")), int(float(oc.get("filled_qty") or p["qty"])))
            elif oc.get("status") in ("canceled", "expired", "rejected"):
                p.pop("cierre_enviado")   # la venta no se hizo: en la próxima vuelta se intenta de nuevo
                self._log("Alpaca dejó la venta de %s como «%s»: la vuelvo a enviar." % (sym, oc.get("status")), "err")
            else:
                self._fase("cerrar", "La venta de %s está enviada a Alpaca (estado «%s»)." % (sym, oc.get("status") or "?"))
            return
        if self._salida_por_pierna(p, o):
            return
        try:
            pos = a.posicion(sym)
        except ErrorAlpaca as e:
            self._log("No pude leer la posición en Alpaca: %s" % e, "err")
            pos = {}
        if pos is None:
            # el stop o el objetivo pudo ejecutarse entre la lectura de la orden y la de la posición: se vuelve a leer
            try:
                if self._salida_por_pierna(p, a.orden(p["orden_id"])):
                    return
            except ErrorAlpaca as e:
                self._log("No pude releer la orden en Alpaca: %s" % e, "err")
                return
            p["ausente"] = p.get("ausente", 0) + 1
            if p["ausente"] < 3:   # tres lecturas seguidas (unos 30 s) antes de darla por cerrada fuera del piloto
                return
            self._evento("info", "Posición %s cerrada fuera del piloto: %s" % (CTA["cta"], sym),
                         "%s ya no está en tu cuenta %s (¿la cerraste en el panel de Alpaca?). Sigo vigilando." % (sym, CTA["cta"]))
            self._marcar_lista(sym, "operada", "Cerrada fuera del piloto.")
            self.s["posicion"] = None
            return
        if pos:
            p.pop("ausente", None)
            try:
                p["ultimo"] = float(pos.get("current_price"))
                p["pl_ficticio"] = float(pos.get("unrealized_pl"))
                riesgo = p.get("risk_per_share") or 0
                p["r_actual"] = round((p["ultimo"] - p["entrada_real"]) / riesgo, 2) if riesgo else None
            except (TypeError, ValueError):
                pass
        if not abierta:
            if pos and not p.get("noche_avisada"):
                p["noche_avisada"] = True
                self._evento("info", "Posición %s abierta tras el cierre: %s" % (CTA["cta"], sym),
                             "El piloto no la cerró a tiempo y %s quedó abierta, sin stop. La vendo apenas abra la bolsa: deja la mesa encendida." % sym)
            return
        atrasada = self._de_otra_sesion(p, ahora.date().isoformat())
        if p.get("estrategia") == "nasdaq" and not atrasada and m < flat and not p.get("cerrar_ya"):
            n = self._marca_nasdaq(ahora)
            if n and n["marca"] > p["marca"] and n["q"] != p["q"]:
                p.update(cerrar_ya=True, tipo_cierre="señal", motivo_cierre="la señal del Nasdaq %s" % ("se dio vuelta" if n["q"] else "terminó"))
        if atrasada or m >= flat or p.get("cerrar_ya"):
            quedan = int(float((pos or {}).get("qty") or p["qty"]))   # si el stop alcanzó a vender una parte, solo cierra el resto
            self._cerrar_alpaca(p, a, o, min(int(p["qty"]), quedan), "quedó abierta de una sesión anterior" if atrasada
                                else "es tu hora de cierre (%s)" % min_a_hhmm(flat) if m >= flat else p.get("motivo_cierre") or "lo pediste")
            return
        self._fase("en_posicion", "En posición %s en %s: %s. Stop %s y objetivo %s esperan en Alpaca. %sCierro a las %s."
                   % (CTA["CTA"], sym, ("último %.2f (%+.2fR)" % (p["ultimo"], p["r_actual"])) if p.get("r_actual") is not None else "leyendo precio",
                      p["stop"], p["target"], "Vendo antes si termina la señal del Nasdaq (reviso cada media hora). " if p.get("estrategia") == "nasdaq" else "",
                      min_a_hhmm(flat)))

    @staticmethod
    def _de_otra_sesion(p, hoy):
        return str(p.get("creada_ny") or hoy)[:10] < hoy

    def _salida_por_pierna(self, p, o):
        """Si el stop o el objetivo de la orden bracket ya se ejecutó, registra la salida con su resultado."""
        for leg in o.get("legs") or []:
            if leg.get("status") == "filled":
                tipo = "objetivo" if leg.get("type") == "limit" else "stop"
                self._salida_alpaca(p, tipo, float(leg.get("filled_avg_price")), int(float(leg.get("filled_qty") or p["qty"])))
                return True
        return False

    def _cerrar_alpaca(self, p, a, o, qty, motivo):
        sym = p["symbol"]
        self._fase("cerrar", "Cerrando %s en tu cuenta %s: %s." % (sym, CTA["cta"], motivo))
        for leg in o.get("legs") or []:
            if leg.get("status") not in ("filled", "canceled", "expired", "rejected"):
                a.cancelar(leg.get("id"))
        for _ in range(10):
            try:
                if not a.ordenes_abiertas(sym):
                    break
            except ErrorAlpaca:
                pass
            self.parar.wait(2)
        try:
            c = a.cerrar_posicion(sym, qty)
        except ErrorAlpaca as e:
            self._log("No pude cerrar %s todavía: %s. Reintento en unos segundos." % (sym, e), "err")
            return
        q = int(float(c.get("qty") or qty))
        self._anotar_broker({"status": "placed", "symbol": sym, "side": "sell", "qty": str(q), "kind": "exit",
                             "broker_id": c.get("id"), "plain": "SELL %s %s a mercado: %s (cuenta %s)" % (q, sym, motivo, CTA["cta"])})
        precio = None
        for _ in range(15):
            try:
                oc = a.orden(c.get("id"))
            except ErrorAlpaca:
                oc = {}
            if oc.get("status") == "filled":
                precio = float(oc.get("filled_avg_price"))
                q = int(float(oc.get("filled_qty") or q))
                break
            self.parar.wait(2)
        if precio is None:
            self._log("La venta de %s está enviada pero aún no se ejecuta; la reviso en el panel de Alpaca." % sym, "err")
            p["cierre_enviado"] = c.get("id")
            return
        self._salida_alpaca(p, p.get("tipo_cierre") or "cierre", precio, q)

    def _salida_alpaca(self, p, tipo, precio, q):
        sym = p["symbol"]
        self._fill("sell", sym, q, precio)
        entrada = p.get("entrada_real") or p.get("entry")
        riesgo = p.get("risk_per_share") or 0
        r_real = round((precio - entrada) / riesgo, 2) if riesgo else None
        pl = round((precio - entrada) * q, 2)
        plan_salida = {"stop": p.get("stop"), "objetivo": p.get("target")}.get(tipo)
        desliz_sal = round((float(plan_salida) - precio) * q, 2) if plan_salida else 0.0   # >0: recibió menos que el plan
        costo_real = round(float(p.get("desliz_entrada") or 0) + desliz_sal, 2)
        for r in self.registro:
            if r.get("id") == p.get("id"):
                r.setdefault("paper", {}).update(salida=tipo, salida_real=precio, R_real=r_real, pl_ficticio=pl,
                                                 entrada_real=entrada, qty=q, desliz_salida=desliz_sal, costo_real=costo_real)
        nombre = {"objetivo": "el objetivo", "stop": "el stop", "cierre": "la hora de cierre", "señal": "la señal del Nasdaq",
                  "pedido": "tu pedido"}[tipo]
        self._marcar_lista(sym, "operada", "Vendida por %s a %.2f (%s)." % (nombre, precio, ("%+.2fR" % r_real) if r_real is not None else "—"))
        self._evento("venta_auto", "Venta %s: %s por %s" % (CTA["cta"], sym, nombre),
                     "Vendí %d %s a %.2f en tu cuenta %s: %s, %s US$%.2f %s (costos de ejecución frente al plan: US$%.2f). Sigo vigilando si queda tiempo."
                     % (q, sym, precio, CTA["CTA"], ("%+.2fR" % r_real) if r_real is not None else "R —", "ganancia" if pl >= 0 else "pérdida", abs(pl), CTA["usd"], costo_real))
        with self.lock:
            self.s["posicion"] = None
        self._fase("vigilando", "Vendí %s por %s. Sigo vigilando mientras haya tiempo." % (sym, nombre))
        self._vida_operacion(sym, tipo, pl)
        self._guardar()

    # ------------------------------------------------------------ registro
    def _evaluar(self, r, flat):
        """Qué habría pasado siguiendo la señal al pie de la letra (stop primero si una vela toca ambos)."""
        if r.get("estrategia") == "nasdaq":   # sale por señal, no solo por stop u objetivo: vale el resultado real
            pp = r.get("paper") or {}
            if pp.get("R_real") is not None:
                r["resultado"] = {"salida": pp.get("salida"), "precio": pp.get("salida_real"), "R": pp["R_real"]}
            elif r["fecha"] < self.reloj.ahora().date().isoformat():
                r["resultado"] = {"salida": "sin datos", "R": None}
            return
        try:
            d = self.velas(r["symbol"], "5d", "5m")
        except Exception as e:
            r["resultado"] = None
            self._log("No pude evaluar %s %s: %s" % (r["symbol"], r["fecha"], e), "err")
            return
        entrada_m = ampm_a_min(r.get("hora"))
        barras = []
        for b in d.get("barras") or []:
            ny = epoch_a_ny(b["t"])
            mm = ny.hour * 60 + ny.minute
            if ny.date().isoformat() == r["fecha"] and (entrada_m is None or mm >= entrada_m) and mm + 5 <= flat:
                barras.append(dict(b, m=mm))
        if not barras or not r.get("risk"):
            if r["fecha"] < self.reloj.ahora().date().isoformat():
                r["resultado"] = {"salida": "sin datos", "R": None}
            return
        res = None
        for b in barras:
            if b["l"] <= r["stop"]:
                res = {"salida": "stop", "hora": min_a_hhmm(b["m"]), "precio": r["stop"], "R": -1.0}
                break
            if b["h"] >= r["target"]:
                res = {"salida": "objetivo", "hora": min_a_hhmm(b["m"]), "precio": r["target"], "R": r.get("target_r") or round((r["target"] - r["entry"]) / r["risk"], 2)}
                break
        if not res:
            ult = barras[-1]
            res = {"salida": "cierre", "hora": min_a_hhmm(ult["m"] + 5), "precio": ult["c"], "R": round((ult["c"] - r["entry"]) / r["risk"], 2)}
        r["resultado"] = res
        self._log("Resultado de %s (%s %s): %s, %+.2fR." % (r["symbol"], r["fecha"], r.get("hora") or "", res["salida"], res["R"]))
