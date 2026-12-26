#!/usr/bin/env python3
"""Instalador de la mesa de trading. Solo necesita Python: no instala paquetes ni toca nada fuera de esta carpeta.

  python instalar.py            instala paso a paso (se puede repetir: no borra nada)
  python instalar.py revisar    comprueba que todo esté en orden, sin mostrar ninguna clave
  python instalar.py claves     cambia las claves de la cuenta de prueba
  python instalar.py base       enciende la base de datos de Docker
  python instalar.py real       pasa a la cuenta real: DINERO DE VERDAD (pide tu aceptación escrita)
  python instalar.py prueba     vuelve a la cuenta de prueba

La guía completa está en INSTALACION.md.
"""
import getpass
import json
import os
import re
import secrets
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
RUTA_ENV = os.path.join(RAIZ, ".env")
FRASE = "ACEPTO EL RIESGO"
NUBES = ("onedrive", "dropbox", "google drive", "googledrive", "icloud")
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ABRIR = "doble clic en «Abrir mesa de trading.bat»" if os.name == "nt" else "python3 app/servidor.py"

if sys.version_info < (3, 9):
    sys.exit("Necesitas Python 3.9 o más nuevo (tienes %s). Descárgalo de https://www.python.org/downloads/" % sys.version.split()[0])
sys.path.insert(0, os.path.join(RAIZ, "app"))
for flujo in (sys.stdout, sys.stderr):
    if hasattr(flujo, "reconfigure"):
        flujo.reconfigure(errors="replace")   # una consola antigua no debe botar el instalador por un acento


# ------------------------------------------------------------ pantalla
def titulo(texto):
    print("\n== %s" % texto)


def bien(texto):
    print("   [bien]  %s" % texto)


def aviso(texto):
    print("   [aviso] %s" % texto)


def mal(texto):
    print("   [falta] %s" % texto)


def preguntar(texto):
    try:
        return input("   %s " % texto).strip()
    except EOFError:
        return ""


def si(texto, defecto):
    r = preguntar("%s (%s)" % (texto, "S/n" if defecto else "s/N")).lower()
    return defecto if not r else r[0] == "s"


def pedir_secreto(nombre):
    """Lee una clave sin mostrarla. Vacío = omitir."""
    for _ in range(4):
        try:
            v = (getpass.getpass("   %s: " % nombre) if sys.stdin.isatty() else input()).strip()
        except EOFError:
            return ""
        if not v:
            return ""
        if re.fullmatch(r"[A-Za-z0-9/+_=\-]{16,128}", v):
            print("   (recibida: %d caracteres, no se muestra)" % len(v))
            return v
        print("   Eso no parece una clave completa. Para pegar en esta ventana usa el clic derecho del mouse, y luego Enter.")
    return ""


# ------------------------------------------------------------ archivos
def escribir_env(**cambios):
    """Cambia solo esos valores del .env; respeta el orden y los comentarios."""
    with open(RUTA_ENV, "rb") as fh:
        crudo = fh.read()
    lineas = crudo.decode("utf-16" if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace").splitlines()   # el Bloc de notas guarda de varias formas
    for nombre, valor in cambios.items():
        nueva = "%s=%s" % (nombre, valor)
        for i, linea in enumerate(lineas):
            if re.match(r"\s*(export\s+)?%s\s*=" % re.escape(nombre), linea):
                lineas[i] = nueva
                break
        else:
            lineas.append(nueva)
    tmp = RUTA_ENV + ".tmp"
    abrir = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)   # en Mac y Linux, solo lo lees tú
    with os.fdopen(abrir, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas) + "\n")
    os.replace(tmp, RUTA_ENV)


def crear_env():
    if os.path.exists(RUTA_ENV):
        bien("ya tienes tu archivo .env (no lo toco)")
        return
    shutil.copyfile(os.path.join(RAIZ, ".env.example"), RUTA_ENV)
    escribir_env()
    bien("creé tu archivo .env: ahí viven tus claves y nunca se sube a GitHub")


def cambiar_reglas(carpeta, **cambios):
    ruta = os.path.join(carpeta, "config.json")
    with open(ruta, encoding="utf-8") as fh:
        d = json.load(fh)
    d.update(cambios)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(ruta + ".tmp", ruta)


def avisar_nube():
    if any(n in RAIZ.lower() for n in NUBES):
        aviso("esta carpeta está dentro de una nube (%s): tu .env se copiaría a tus archivos en línea." % os.path.basename(RAIZ))
        print("           Lo más seguro es mover la carpeta a otro lugar, por ejemplo tu carpeta de usuario, y correr esto de nuevo.")


def otra_fuente(nombre):
    """Las variables de Windows mandan sobre el .env: si existe la misma en los dos lados, conviene saberlo."""
    import entorno
    if entorno.donde(nombre) not in (None, ".env"):
        aviso("%s también existe en las variables de tu sistema, y esa es la que manda. Bórrala de ahí si quieres usar la del .env." % nombre)


# ------------------------------------------------------------ claves de Alpaca
def probar_cuenta(clase):
    """(cuenta, None) si Alpaca acepta las claves; (None, motivo) si no. Solo lee la cuenta: no envía órdenes."""
    from alpaca_real import ErrorAlpaca
    try:
        return clase().cuenta(), None
    except ErrorAlpaca as e:
        return None, str(e)


def describir(c):
    return "cuenta terminada en %s, estado %s, efectivo US$%s%s" % (str(c.get("cuenta") or "")[-3:], c.get("estado"), "{:,.2f}".format(c.get("efectivo") or 0),
                                                                    " (BLOQUEADA para operar)" if c.get("bloqueada") else "")


def pedir_claves(nombres, clase, donde):
    """Pide el par de claves, lo prueba con Alpaca y solo entonces lo devuelve. None si se omite."""
    print("   Dónde están: %s" % donde)
    print("   Lo que escribas no se ve en pantalla. Enter sin escribir nada = omitir.")
    for _ in range(3):
        par = []
        for nombre, etiqueta in zip(nombres, ("Key (API Key ID)", "Secret (Secret Key)")):
            v = pedir_secreto(etiqueta)
            if not v:
                return None
            par.append(v)
        os.environ.update(zip(nombres, par))   # solo para esta prueba, en la memoria de este proceso
        cuenta, motivo = probar_cuenta(clase)
        if cuenta:
            bien("Alpaca las aceptó: %s" % describir(cuenta))
            return dict(zip(nombres, par))
        mal(motivo)
        for n in nombres:
            os.environ.pop(n, None)
        if not si("¿Probar otra vez?", True):
            return None
    return None


def paso_claves(cambiar=False):
    import entorno
    from alpaca_paper import AlpacaPaper
    if AlpacaPaper.claves_presentes() and not cambiar:
        cuenta, motivo = probar_cuenta(AlpacaPaper)
        if cuenta:
            bien("tus claves de prueba funcionan: %s" % describir(cuenta))
            return
        mal(motivo)
    claves = pedir_claves(entorno.CLAVES_PAPER, AlpacaPaper, "app.alpaca.markets, arriba a la izquierda elige «Paper Trading», y en «API Keys» genera un par nuevo")
    if not claves:
        aviso("sin claves nuevas. La mesa abre igual, pero el bot no podrá operar solo. Cuando las tengas: python instalar.py claves")
        return
    escribir_env(**claves)
    for n in claves:
        os.environ.pop(n)
        otra_fuente(n)
    bien("guardadas en tu .env")


# ------------------------------------------------------------ contacto de la SEC
def paso_sec():
    import entorno
    actual = str(entorno.reglas().get("sec_user_agent") or "")
    if actual and "@example.com" not in actual:
        bien("ya hay un contacto para la SEC en tus reglas")
        return
    print("   La SEC (el regulador de EE. UU.) pide nombre y correo a quien lee sus reportes. No es una clave: solo se envía a sec.gov.")
    print("   Sin él, el bot no puede descartar empresas que acaban de publicar resultados.")
    v = preguntar("Nombre y correo, por ejemplo: Ana Pérez ana@correo.com  (Enter = omitir):")
    if not v:
        aviso("sin contacto. Puedes ponerlo después en la app, en «Mis reglas»")
    elif not re.fullmatch(r".*\S\s+[^@\s]+@[^@\s]+\.[^@\s]+", v) or len(v) > 120:
        aviso("eso no es un nombre seguido de un correo: no lo guardé. Puedes ponerlo después en la app, en «Mis reglas»")
    else:
        cambiar_reglas(entorno.TRADER, sec_user_agent=" ".join(v.split()))
        bien("guardado en trader/config.json, que tampoco se sube a GitHub")


# ------------------------------------------------------------ base de datos
def motor_docker():
    """True si Docker está instalado y encendido; si no, el motivo."""
    if not shutil.which("docker"):
        return "no encuentro Docker en este equipo"
    try:
        r = subprocess.run(["docker", "version", "--format", "{{.Server.Version}}"], capture_output=True, timeout=25, creationflags=SIN_VENTANA)
    except (OSError, subprocess.TimeoutExpired):
        return "Docker está instalado pero no responde"
    return True if r.returncode == 0 and r.stdout.strip() else "Docker está instalado pero apagado"


def paso_base():
    import base_sql
    import entorno
    if (entorno.leer("MESA_DB") or "").lower() != "sqlserver":
        hay = motor_docker()
        if hay is not True:
            aviso("%s. El bot funciona igual sin base: el historial queda en los archivos de trader/." % hay)
            print("           Para tenerla: instala Docker Desktop (https://www.docker.com/products/docker-desktop/), ábrelo, y corre: python instalar.py base")
            return False
        if not entorno.leer("MESA_DB_CLAVE"):
            escribir_env(MESA_DB_CLAVE=secrets.token_urlsafe(24))
        print("   Enciendo PostgreSQL en Docker. La primera vez descarga su imagen (unos 120 MB)...", flush=True)
        r = subprocess.run(["docker", "compose", "up", "-d", "--wait"], cwd=RAIZ, env=entorno.para_procesos(MESA_DB_CLAVE=entorno.leer("MESA_DB_CLAVE", "")))
        if r.returncode:
            mal("Docker no pudo encenderla (el motivo está arriba).")
            print("           Si dice «port is already allocated», cambia MESA_DB_PUERTO en tu .env (por ejemplo 5435) y corre: python instalar.py base")
            return False
        escribir_env(MESA_DB="docker")
    try:
        m = base_sql.motor()
        if isinstance(m, base_sql.Postgres):   # si rehiciste el .env, la base vuelve a tener la contraseña que dice ahí
            m.correr("ALTER USER mesa PASSWORD %s;" % base_sql.texto_plano(entorno.leer("MESA_DB_CLAVE")))
        base_sql.copiar()
        bien("%s lista, base %s: %s" % (m.NOMBRE, m.BASE, ", ".join("%s %d" % x for x in base_sql.cuantos().items())))
        if isinstance(m, base_sql.Postgres):
            print("           Para verla con otro programa: 127.0.0.1, puerto %s, usuario mesa, base %s; la contraseña está en tu .env (MESA_DB_CLAVE)."
                  % (entorno.leer("MESA_DB_PUERTO", "5434"), m.BASE))
        return True
    except Exception as e:  # noqa: BLE001 (cualquier falla de la base se explica y no frena la instalación)
        mal("la base no respondió: %s" % e)
        return False


# ------------------------------------------------------------ protección del repositorio
def git(*args):
    try:
        r = subprocess.run(["git"] + list(args), cwd=RAIZ, capture_output=True, timeout=20, creationflags=SIN_VENTANA)
        return r.returncode, r.stdout.decode("utf-8", "replace").strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def paso_git():
    if not os.path.exists(os.path.join(RAIZ, ".git")):
        bien("esta copia no es un repositorio de git: no hay nada que proteger")
        return
    cod, actual = git("config", "core.hooksPath")
    if cod == 0 and actual not in ("", ".githooks"):
        aviso("ya usas otros hooks de git (%s): no los cambio" % actual)
    elif git("config", "core.hooksPath", ".githooks")[0] == 0:
        bien("cada commit revisa que no se te escape una clave (app/buscar_claves.py)")
    else:
        aviso("no encuentro git: esa revisión no quedó activa. Solo importa si vas a subir cambios")


# ------------------------------------------------------------ órdenes
def instalar():
    print("Instalador de la mesa de trading. Son 5 pasos y se puede repetir sin perder nada.")
    avisar_nube()
    titulo("1 de 5: archivos de este equipo")
    crear_env()
    import entorno
    entorno.preparar()
    bien("tus reglas y tu historial van en trader/ (privada, no se sube a GitHub)")
    titulo("2 de 5: claves de tu cuenta de prueba de Alpaca (dinero ficticio)")
    paso_claves()
    titulo("3 de 5: contacto para la SEC")
    paso_sec()
    titulo("4 de 5: base de datos local")
    paso_base()
    titulo("5 de 5: protección contra subir claves por error")
    paso_git()
    titulo("Listo")
    print("   Abre la mesa: %s" % ABRIR)
    print("   En la app: Piloto automático -> escribe tu monto -> Paper automático (Alpaca) -> Iniciar piloto.")
    print("   Para comprobar todo cuando quieras: python instalar.py revisar")
    return 0


def revisar():
    import base_sql
    import entorno
    from alpaca_real import Alpaca
    fallas = 0
    print("Cuenta elegida: %s" % ("REAL, dinero de verdad" if entorno.REAL else "de prueba, dinero ficticio"))
    bien("Python %s" % sys.version.split()[0])
    avisar_nube()
    if os.path.exists(RUTA_ENV):
        bien("archivo .env")
    else:
        aviso("no hay archivo .env (corre: python instalar.py)")
    if git("ls-files", "--error-unmatch", ".env")[0] == 0:
        fallas += 1
        mal("¡tu .env está dentro del repositorio! Quítalo con: git rm --cached .env   y cambia tus claves en Alpaca")
    reglas = entorno.reglas()
    if reglas:
        bien("reglas: hasta US$%s por operación en pérdida, US$%s por día" % (reglas.get("max_loss_per_trade_usd"), reglas.get("max_daily_loss_usd")))
    else:
        fallas += 1
        mal("no hay reglas todavía (corre: python instalar.py)")
    cuenta, motivo = probar_cuenta(Alpaca)
    if cuenta:
        bien("Alpaca, claves de %s: %s" % ({"entorno": "las variables del sistema", "windows": "las variables de Windows"}.get(entorno.donde(Alpaca.CLAVES[0]), "tu .env"), describir(cuenta)))
    else:
        fallas += 1
        mal(motivo)
    try:
        import servidor
        n = len(servidor.velas("SPY", "5d", "5m")["barras"])
        bien("precios de Yahoo (%d velas de prueba)" % n)
    except Exception as e:  # noqa: BLE001
        fallas += 1
        mal("no pude leer precios de Yahoo: %s" % e)
    if "@example.com" in str(reglas.get("sec_user_agent") or "@example.com"):
        aviso("sin contacto para la SEC: el bot no descarta empresas con resultados recientes (se pone en la app, en «Mis reglas»)")
    else:
        bien("contacto para la SEC")
    m = base_sql.motor()
    if not m:
        aviso("sin base de datos (opcional). Para encenderla: python instalar.py base")
    else:
        try:
            base_sql.copiar()
            bien("%s, base %s: %s" % (m.NOMBRE, m.BASE, ", ".join("%s %d" % x for x in base_sql.cuantos().items())))
        except Exception as e:  # noqa: BLE001
            fallas += 1
            mal("%s no respondió: %s" % (m.NOMBRE, e))
    print("\n%s" % ("Todo en orden." if not fallas else "Hay %d cosa%s por arreglar." % (fallas, "" if fallas == 1 else "s")))
    return 1 if fallas else 0


def real():
    print("""
*** PASAR A LA CUENTA REAL: DINERO DE VERDAD ***

  - Puedes perder dinero, incluso todo lo que uses. Nadie te lo devuelve.
  - En las pruebas con datos históricos, este bot pierde casi tantos días como gana, y los últimos meses fueron flojos.
  - El stop limita la pérdida, pero no la garantiza: si el precio salta, vende más abajo.
  - Esto es un programa gratuito y sin garantía, no una asesoría de inversión.
  - Cada compra te pedirá un clic en la app. La venta sí es automática: deja la mesa abierta hasta las 16:00 de Nueva York.
  - Lo recomendable es pasar antes varias semanas en la cuenta de prueba.
""")
    if preguntar("Si entiendes y aceptas, escribe exactamente %s:" % FRASE) != FRASE:
        print("   No cambié nada. Sigues en la cuenta de prueba.")
        return 1
    crear_env()
    os.environ.update({"ALPACA_ENTORNO": "real", "ACEPTO_OPERAR_CON_DINERO_REAL": "SI"})   # para esta comprobación; al .env solo pasa si todo sale bien
    import entorno
    from alpaca_real import AlpacaReal
    nueva = not os.path.exists(os.path.join(entorno.TRADER, "config.json"))
    entorno.preparar()
    if nueva:   # hereda tu contacto de la SEC; el saldo, las reglas y el historial empiezan de cero
        try:
            with open(os.path.join(RAIZ, "trader", "config.json"), encoding="utf-8") as fh:
                contacto = json.load(fh).get("sec_user_agent")
        except (OSError, ValueError):
            contacto = None
        if contacto:
            cambiar_reglas(entorno.TRADER, sec_user_agent=contacto)
    cambiar_reglas(entorno.TRADER, paper=False)
    titulo("Claves de tu cuenta real")
    cambios = {}
    if not AlpacaReal.claves_presentes() or si("Ya hay claves de la cuenta real guardadas. ¿Quieres cambiarlas?", False):
        cambios = pedir_claves(entorno.CLAVES_REAL, AlpacaReal, "app.alpaca.markets, arriba a la izquierda elige tu cuenta real (no «Paper»), y en «API Keys» genera un par nuevo")
        cuenta = bool(cambios)
    else:
        cuenta, motivo = probar_cuenta(AlpacaReal)
        (bien(describir(cuenta)) if cuenta else mal(motivo))
    if not cuenta:
        cambiar_reglas(entorno.TRADER, paper=True)
        print("   Sin claves válidas no cambio de cuenta. Sigues en la de prueba.")
        return 1
    escribir_env(ALPACA_ENTORNO="real", ACEPTO_OPERAR_CON_DINERO_REAL="SI", **cambios)
    for n in ("ALPACA_ENTORNO",) + entorno.CLAVES_REAL:
        os.environ.pop(n, None)
        otra_fuente(n)
    r = entorno.reglas()
    titulo("Listo: la próxima vez que abras la mesa estará en la cuenta REAL")
    print("   Tus límites, en real/trader/config.json: US$%s de pérdida por operación y US$%s por día. Se cambian en la app, en «Mis reglas»."
          % (r.get("max_loss_per_trade_usd"), r.get("max_daily_loss_usd")))
    print("   Cierra la mesa si está abierta y ábrela de nuevo: %s" % ABRIR)
    print("   Para volver a la cuenta de prueba: python instalar.py prueba")
    return 0


def prueba():
    if not os.path.exists(RUTA_ENV):
        crear_env()
    escribir_env(ALPACA_ENTORNO="paper")
    otra_fuente("ALPACA_ENTORNO")
    bien("la próxima vez que abras la mesa estará en la cuenta de prueba (dinero ficticio)")
    try:
        with open(os.path.join(RAIZ, "real", "trader", "piloto.json"), encoding="utf-8") as fh:
            p = json.load(fh).get("posicion")
    except (OSError, ValueError):
        p = None
    if p:
        aviso("el bot tenía %s %s abiertas en tu cuenta REAL y ya no las va a vender: ciérralas en el panel de Alpaca." % (p.get("qty"), p.get("symbol")))
    if si("¿Borrar también del .env las claves de la cuenta real?", False):
        escribir_env(ALPACA_REAL_API_KEY="", ALPACA_REAL_SECRET_KEY="", ACEPTO_OPERAR_CON_DINERO_REAL="")
        bien("borradas del .env. Para anularlas del todo, bórralas también en el panel de Alpaca")
    return 0


def claves():
    crear_env()
    titulo("Claves de tu cuenta de prueba de Alpaca")
    paso_claves(cambiar=True)
    return 0


def base():
    crear_env()
    titulo("Base de datos local")
    return 0 if paso_base() else 1


ORDENES = {"instalar": instalar, "revisar": revisar, "claves": claves, "base": base, "real": real, "prueba": prueba}

if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "instalar"
    if orden not in ORDENES or len(sys.argv) > 2:
        sys.exit(__doc__)
    try:
        sys.exit(ORDENES[orden]())
    except KeyboardInterrupt:
        sys.exit("\nCancelado. Puedes volver a correrlo cuando quieras.")
