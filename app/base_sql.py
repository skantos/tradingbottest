#!/usr/bin/env python3
"""Copia el historial del bot a una base de datos SQL de este equipo. Solo biblioteca estándar.

MESA_DB, en el archivo .env, dice a cuál:
  docker      PostgreSQL en un contenedor (docker-compose.yml). La prepara «python instalar.py».
  sqlserver   un SQL Server de Windows que ya tengas (MESA_SQL_SERVIDOR). Entra con tu usuario de
              Windows y usa sqlcmd: aquí no hay contraseñas.
  ninguna     sin base. El bot funciona igual: el historial queda en los archivos de trader/.

La fuente siguen siendo los archivos de trader/; la base es una copia para consultar. Si está apagada,
el bot no se entera y la copia se pone al día en la siguiente pasada. La cuenta real tiene la suya.

  python app/base_sql.py        crea la base si falta, copia lo nuevo y muestra cuánto hay
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402
from piloto import desfase_ny  # noqa: E402

TRADER = entorno.TRADER
SIN_VENTANA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def texto_plano(x):
    # en una sola línea: así ningún texto puede empezar una línea con GO, \! u otra orden del cliente SQL
    return "'%s'" % " ".join(str(x).split()).replace("'", "''")


class Postgres:
    """PostgreSQL dentro del contenedor «db» de docker-compose.yml. Se habla con su propio psql, sin contraseña ni instalar nada."""
    NOMBRE = "la base de Docker"
    BASE = "mesa_trading_real" if entorno.REAL else "mesa_trading"
    PREFIJO = ""
    ESQUEMA = """
CREATE TABLE IF NOT EXISTS movimientos (
  clave char(64) PRIMARY KEY, t double precision NOT NULL, fecha_ny timestamp(0) NOT NULL, nivel text, texto text NOT NULL);
CREATE TABLE IF NOT EXISTS senales (
  clave text PRIMARY KEY, fecha date NOT NULL, hora text, accion text NOT NULL, entrada double precision, stop_ double precision,
  objetivo double precision, cantidad integer, perdida_max double precision, maquina_tiempo text, tomada boolean, descartada text,
  salida_teorica text, r_teorico double precision);
CREATE TABLE IF NOT EXISTS operaciones (
  clave text PRIMARY KEY, fecha date NOT NULL, hora text, accion text NOT NULL, cantidad integer, compra double precision,
  venta double precision, salida_por text, r_real double precision, resultado_usd double precision);
CREATE TABLE IF NOT EXISTS hallazgos (
  clave text PRIMARY KEY, gravedad text, estado text, titulo text, detalle text, mejora text, resolucion text, veces integer,
  primera text, ultima text);
CREATE OR REPLACE VIEW resumen_diario AS
SELECT fecha, COUNT(*) AS operaciones, SUM(CASE WHEN resultado_usd > 0 THEN 1 ELSE 0 END) AS ganadas,
       ROUND(SUM(resultado_usd)::numeric, 2) AS resultado_usd, ROUND(AVG(r_real)::numeric, 2) AS r_medio
FROM operaciones WHERE resultado_usd IS NOT NULL GROUP BY fecha;
"""

    def correr(self, sql, base=None):
        args = ["docker", "compose", "exec", "-T", "db", "psql", "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-U", "mesa", "-d", base or "postgres"]
        r = subprocess.run(args, input=sql.encode("utf-8"), cwd=entorno.RAIZ, capture_output=True, timeout=60, creationflags=SIN_VENTANA,
                           env=entorno.para_procesos(MESA_DB_CLAVE=entorno.leer("MESA_DB_CLAVE", "")))
        if r.returncode:
            raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:400] or "Docker no respondió")
        return r.stdout.decode("utf-8", "replace").strip()

    def crear(self):
        if not self.correr("SELECT 1 FROM pg_database WHERE datname = '%s';" % self.BASE):
            self.correr("CREATE DATABASE %s;" % self.BASE)
        self.correr(self.ESQUEMA, self.BASE)

    @staticmethod
    def lit(x):
        if x is None:
            return "NULL"
        if isinstance(x, bool):
            return "TRUE" if x else "FALSE"
        return repr(x) if isinstance(x, (int, float)) else texto_plano(x)

    def guardar(self, tabla, f):
        return "INSERT INTO %s (%s) VALUES (%s) ON CONFLICT (clave) DO UPDATE SET %s;" % (
            tabla, ", ".join(f), ", ".join(self.lit(v) for v in f.values()), ", ".join("%s=EXCLUDED.%s" % (c, c) for c in f if c != "clave"))

    @staticmethod
    def juntas(ordenes):
        return "BEGIN;\n%s\nCOMMIT;\n" % "\n".join(ordenes)


class SqlServer:
    """SQL Server de Windows, con tu usuario de Windows (sqlcmd -E)."""
    NOMBRE = "SQL Server"
    BASE = "MesaTradingReal" if entorno.REAL else "MesaTrading"
    PREFIJO = "dbo."
    ESQUEMA = """
IF OBJECT_ID('dbo.movimientos') IS NULL CREATE TABLE dbo.movimientos (
  clave char(64) NOT NULL PRIMARY KEY, t float NOT NULL, fecha_ny datetime2(0) NOT NULL,
  nivel nvarchar(20) NULL, texto nvarchar(max) NOT NULL);
IF OBJECT_ID('dbo.senales') IS NULL CREATE TABLE dbo.senales (
  clave nvarchar(60) NOT NULL PRIMARY KEY, fecha date NOT NULL, hora nvarchar(20) NULL, accion nvarchar(20) NOT NULL,
  entrada float NULL, stop_ float NULL, objetivo float NULL, cantidad int NULL, perdida_max float NULL,
  maquina_tiempo nvarchar(100) NULL, tomada bit NULL, descartada nvarchar(max) NULL,
  salida_teorica nvarchar(50) NULL, r_teorico float NULL);
IF OBJECT_ID('dbo.operaciones') IS NULL CREATE TABLE dbo.operaciones (
  clave nvarchar(60) NOT NULL PRIMARY KEY, fecha date NOT NULL, hora nvarchar(20) NULL, accion nvarchar(20) NOT NULL,
  cantidad int NULL, compra float NULL, venta float NULL, salida_por nvarchar(50) NULL, r_real float NULL, resultado_usd float NULL);
IF OBJECT_ID('dbo.hallazgos') IS NULL CREATE TABLE dbo.hallazgos (
  clave nvarchar(120) NOT NULL PRIMARY KEY, gravedad nvarchar(10) NULL, estado nvarchar(20) NULL, titulo nvarchar(300) NULL,
  detalle nvarchar(max) NULL, mejora nvarchar(max) NULL, resolucion nvarchar(max) NULL, veces int NULL,
  primera nvarchar(20) NULL, ultima nvarchar(20) NULL);
GO
CREATE OR ALTER VIEW dbo.resumen_diario AS
SELECT fecha, COUNT(*) AS operaciones, SUM(CASE WHEN resultado_usd > 0 THEN 1 ELSE 0 END) AS ganadas,
       ROUND(SUM(resultado_usd), 2) AS resultado_usd, ROUND(AVG(r_real), 2) AS r_medio
FROM dbo.operaciones WHERE resultado_usd IS NOT NULL GROUP BY fecha;
GO
"""

    def correr(self, sql, base=None):
        """-x: un titular con $(...) no se toma como variable; -b: un error corta y avisa."""
        with tempfile.TemporaryDirectory() as tmp:   # la respuesta va a un archivo: por consola los acentos se dañan
            ruta, sale = os.path.join(tmp, "guion.sql"), os.path.join(tmp, "salida.txt")
            with open(ruta, "w", encoding="utf-8") as fh:
                fh.write("SET NOCOUNT ON;\n" + sql)
            args = ["sqlcmd", "-S", entorno.leer("MESA_SQL_SERVIDOR", "localhost"), "-E", "-l", "5", "-t", "30", "-b", "-x", "-I", "-W", "-h", "-1",
                    "-s", "|", "-f", "65001", "-i", ruta, "-o", sale]
            r = subprocess.run(args + (["-d", base] if base else []), capture_output=True, timeout=60, creationflags=SIN_VENTANA, env=entorno.para_procesos())
            dicho = ""
            if os.path.exists(sale):
                with open(sale, encoding="utf-8-sig", errors="replace") as fh:
                    dicho = fh.read().strip()
        if r.returncode:
            raise RuntimeError((dicho or r.stderr.decode("utf-8", "replace")).strip()[:400])
        return dicho

    def crear(self):
        self.correr("IF DB_ID('%s') IS NULL CREATE DATABASE [%s];" % (self.BASE, self.BASE))
        self.correr(self.ESQUEMA, self.BASE)

    @staticmethod
    def lit(x):
        if x is None:
            return "NULL"
        if isinstance(x, bool):
            return "1" if x else "0"
        return repr(x) if isinstance(x, (int, float)) else "N" + texto_plano(x)

    def guardar(self, tabla, f):
        return "UPDATE dbo.%s SET %s WHERE clave=%s; IF @@ROWCOUNT=0 INSERT dbo.%s (%s) VALUES (%s);" % (
            tabla, ", ".join("%s=%s" % (c, self.lit(v)) for c, v in f.items() if c != "clave"), self.lit(f["clave"]),
            tabla, ", ".join(f), ", ".join(self.lit(v) for v in f.values()))

    @staticmethod
    def juntas(ordenes):
        return "SET XACT_ABORT ON; BEGIN TRAN;\n%s\nCOMMIT;\n" % "\n".join(ordenes)


MOTORES = {"docker": Postgres, "sqlserver": SqlServer}
_listas = set()


def motor():
    """La base elegida en el .env; None si es «ninguna» o no se eligió."""
    return MOTORES.get((entorno.leer("MESA_DB") or "ninguna").lower(), lambda: None)()


def leer(nombre, defecto):
    try:
        with open(os.path.join(TRADER, nombre), encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return defecto


def hora_ny(t):
    u = dt.datetime.fromtimestamp(t, dt.timezone.utc).replace(tzinfo=None)
    return (u + desfase_ny(u)).strftime("%Y-%m-%dT%H:%M:%S")


def copiar():
    """Copia lo nuevo. False si este equipo no usa base de datos."""
    m = motor()
    if not m:
        return False
    try:
        _copiar(m)
    except Exception:
        _listas.discard(m.BASE)   # por si la base se borró o se reinstaló: la próxima vez la crea de nuevo
        raise
    return True


def _copiar(m):
    mov = leer("movimientos.json", {"movimientos": [], "operaciones": {}})
    reg, hall = leer("piloto_registro.json", []), leer("mejoras.json", {}).get("hallazgos", {})
    if m.BASE not in _listas:   # una vez por proceso basta
        m.crear()
        _listas.add(m.BASE)
    ultimo = float(m.correr("SELECT COALESCE(MAX(t), 0) FROM %smovimientos;" % m.PREFIJO, m.BASE) or 0)
    # la vuelta de «float» a texto puede perder decimales: se repiten los últimos segundos (la clave evita duplicados)
    li = [m.guardar("movimientos", {
        "clave": hashlib.sha256(("%r|%s" % (x["t"], x["txt"])).encode()).hexdigest(), "t": x["t"], "fecha_ny": hora_ny(x["t"]),
        "nivel": x.get("nivel"), "texto": x["txt"]}) for x in mov["movimientos"] if x["t"] >= ultimo - 1000]
    li += [m.guardar("senales", {
        "clave": "%s-%s-%s" % (r["fecha"], r["id"], r["symbol"]), "fecha": r["fecha"], "hora": r.get("hora"), "accion": r["symbol"],
        "entrada": r.get("entry"), "stop_": r.get("stop"), "objetivo": r.get("target"), "cantidad": r.get("qty"),
        "perdida_max": r.get("max_loss"), "maquina_tiempo": ((r.get("tm") or {}).get("verdict") or "")[:100] or None, "tomada": r.get("tomada"),
        "descartada": r.get("descartada"), "salida_teorica": (r.get("resultado") or {}).get("salida"),
        "r_teorico": (r.get("resultado") or {}).get("R")}) for r in reg]
    li += [m.guardar("operaciones", {
        "clave": k, "fecha": o["fecha"], "hora": o.get("hora"), "accion": o["symbol"], "cantidad": o.get("qty"),
        "compra": o.get("entrada"), "venta": o.get("salida"), "salida_por": o.get("por"), "r_real": o.get("R"),
        "resultado_usd": o.get("pl")}) for k, o in mov["operaciones"].items()]
    li += [m.guardar("hallazgos", {
        "clave": k, "gravedad": h.get("gravedad"), "estado": h.get("estado"), "titulo": h.get("titulo"), "detalle": h.get("detalle"),
        "mejora": h.get("mejora"), "resolucion": h.get("nota"), "veces": h.get("veces"), "primera": h.get("primera"),
        "ultima": h.get("ultima")}) for k, h in hall.items()]
    if li:
        m.correr(m.juntas(li), m.BASE)


def cuantos():
    """{tabla: filas}, para comprobar que la base responde."""
    m = motor()
    tablas = ("movimientos", "senales", "operaciones", "hallazgos")
    dicho = m.correr(" UNION ALL ".join("SELECT '%s', COUNT(*) FROM %s%s" % (t, m.PREFIJO, t) for t in tablas) + ";", m.BASE)
    return {p[0].strip(): int(p[1]) for p in (linea.split("|") for linea in dicho.splitlines()) if len(p) == 2}


if __name__ == "__main__":
    try:
        if not copiar():
            print("Este equipo no usa base de datos (MESA_DB en el archivo .env). Para encender la de Docker: python instalar.py base")
            sys.exit(0)
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as e:
        print("No pude copiar a %s: %s" % (motor().NOMBRE, e))
        sys.exit(1)
    print("%s, base %s:" % (motor().NOMBRE, motor().BASE), ", ".join("%s %d" % x for x in cuantos().items()))
