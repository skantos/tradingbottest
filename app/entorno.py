#!/usr/bin/env python3
"""Configuración privada de este equipo: el archivo .env. Solo biblioteca estándar.

Aquí se decide con qué cuenta trabaja la mesa y dónde están las credenciales.
Cada valor se busca en este orden:

  1. variables de entorno     2. variables de usuario de Windows     3. archivo .env

El archivo .env está en .gitignore: nunca se sube a GitHub. Ninguna clave se
imprime, se anota en la bitácora ni se pasa a las skills (ver para_procesos).

ALPACA_ENTORNO elige la cuenta y se lee una sola vez, al abrir la mesa:

  paper   cuenta de prueba de Alpaca, con dinero ficticio. Es la normal.
  real    dinero de verdad. Además exige lo que comprueba falta_para_real().

Cada cuenta tiene su carpeta de trabajo, así sus reglas, su saldo y su historial
nunca se mezclan: trader/ para la de prueba y real/trader/ para la de dinero real.
"""
import json
import os
import shutil

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_ENV = os.path.join(RAIZ, ".env")
REGLAS_EJEMPLO = os.path.join(RAIZ, "app", "config.ejemplo.json")
CLAVES_PAPER = ("ALPACA_API_KEY", "ALPACA_SECRET_KEY")
CLAVES_REAL = ("ALPACA_REAL_API_KEY", "ALPACA_REAL_SECRET_KEY")
ACEPTACION = "ACEPTO_OPERAR_CON_DINERO_REAL"
SECRETOS = CLAVES_PAPER + CLAVES_REAL + ("MESA_DB_CLAVE",)
_cache = {"marca": None, "valores": {}}


def leer_archivo_env(ruta=RUTA_ENV):
    """Los pares NOMBRE=valor del archivo; {} si no existe."""
    try:
        with open(ruta, "rb") as fh:
            crudo = fh.read()
    except OSError:
        return {}
    texto = crudo.decode("utf-16" if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")   # el Bloc de notas guarda de varias formas
    valores = {}
    for linea in texto.splitlines():
        nombre, igual, valor = linea.strip().partition("=")
        if not igual or nombre.startswith("#"):
            continue
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1]
        elif valor.startswith("#"):
            valor = ""
        else:
            valor = valor.split(" #", 1)[0].rstrip()
        valores[nombre.replace("export ", "", 1).strip()] = valor
    return valores


def _del_archivo(nombre):
    try:
        st = os.stat(RUTA_ENV)
        marca = (st.st_mtime_ns, st.st_size)
    except OSError:
        marca = None
    if marca != _cache["marca"]:   # si guardas el .env con la mesa abierta, se nota sin reiniciarla
        _cache.update(marca=marca, valores=leer_archivo_env() if marca else {})
    return _cache["valores"].get(nombre)


def _de_windows(nombre):
    if os.name != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return str(winreg.QueryValueEx(k, nombre)[0])
    except OSError:
        return None


def donde(nombre):
    """De dónde sale un valor («entorno», «windows», «.env») sin mostrarlo; None si no está."""
    for lugar, valor in (("entorno", os.environ.get(nombre)), ("windows", _de_windows(nombre)), (".env", _del_archivo(nombre))):
        if valor and valor.strip():
            return lugar
    return None


def leer(nombre, defecto=None):
    for valor in (os.environ.get(nombre), _de_windows(nombre), _del_archivo(nombre)):
        if valor and valor.strip():
            return valor.strip()
    return defecto


def _cual():
    v = (leer("ALPACA_ENTORNO") or "paper").lower()
    if v in ("real", "live"):
        return "real"
    if v not in ("paper", "prueba", "sandbox"):
        print("ALPACA_ENTORNO=%s no se reconoce: uso la cuenta de prueba (paper)." % v, flush=True)
    return "paper"


ENTORNO = _cual()   # fijo mientras la mesa esté abierta: cambiar el .env no pasa a dinero real un bot que ya está corriendo
REAL = ENTORNO == "real"
DATOS = os.path.join(RAIZ, "real") if REAL else RAIZ
TRADER = os.path.join(DATOS, "trader")


def reglas():
    try:
        with open(os.path.join(TRADER, "config.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def preparar():
    """Crea la carpeta de trabajo y unas reglas iniciales prudentes si todavía no hay."""
    os.makedirs(os.path.join(TRADER, "state"), exist_ok=True)
    ruta = os.path.join(TRADER, "config.json")
    if not os.path.exists(ruta):
        shutil.copyfile(REGLAS_EJEMPLO, ruta)


def falta_para_real():
    """Lo que falta para operar con dinero real, en palabras; lista vacía si está todo."""
    falta = []
    if not all(leer(n) for n in CLAVES_REAL):
        falta.append("tus claves de la cuenta real (%s y %s)" % CLAVES_REAL)
    if (leer(ACEPTACION) or "").upper() not in ("SI", "SÍ"):
        falta.append("tu aceptación escrita (%s=SI)" % ACEPTACION)
    if reglas().get("paper") is not False:
        falta.append('"paper": false en real/trader/config.json')
    return falta


def para_procesos(**extra):
    """Entorno para las skills: el normal, pero sin tus claves (no las usan)."""
    env = {k: v for k, v in os.environ.items() if k.upper() not in SECRETOS}
    env.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **extra)
    return env
