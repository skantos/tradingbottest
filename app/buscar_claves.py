#!/usr/bin/env python3
"""Busca claves, datos personales y archivos privados antes de que salgan a GitHub. Solo biblioteca estándar.

  python app/buscar_claves.py                 revisa todo lo que git ya sigue
  python app/buscar_claves.py --preparados    revisa solo lo que está por entrar en el commit (lo usa .githooks/pre-commit)

Muestra dónde está el problema, nunca el valor. Sale con código 1 si encuentra algo.
Si es una falsa alarma, termina esa línea con el comentario: clave-de-ejemplo
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402

PERDON = "clave-de-ejemplo"
PRIVADOS = re.compile(r"(^|/)(\.env(\..+)?|credentials\.json|secrets?\.json|id_(rsa|ed25519)|.+\.(pem|key|p12|pfx))$|^(trader|real)/", re.I)
PERMITIDOS = {".env.example"}
PATRONES = [
    ("clave de Alpaca", re.compile(r"\b(?:PK|AK|CK)(?=[A-Z0-9]*\d)[A-Z0-9]{16,26}\b")),
    ("número de cuenta de Alpaca", re.compile(r"\bPA(?=[A-Z0-9]*\d)[A-Z0-9]{8,12}\b")),
    ("clave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("token de un servicio", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_\-]{20,}|xox[abprs]-[A-Za-z0-9\-]{10,}|AKIA[0-9A-Z]{16}|\d{8,10}:AA[A-Za-z0-9_\-]{30,})")),
    ("valor de una clave", re.compile(r"(?i)(?:secret|password|passwd|contrase|clave|token|api_?key)[A-Za-z_]*[\"']?\s*[=:]\s*[\"']?(?=[A-Za-z0-9/+_\-]*\d)(?=[A-Za-z0-9/+_\-]*[A-Za-z])[A-Za-z0-9/+_\-]{20,}")),
]
CORREO = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
CORREO_LIBRE = re.compile(r"@(?:example\.(?:com|org)|correo\.com|ejemplo\.com|users\.noreply\.github\.com|alpaca\.markets|anthropic\.com|mail\.com|email\.com)$|^(?:git@github\.com)$", re.I)


def git(*args):
    r = subprocess.run(["git"] + list(args), cwd=entorno.RAIZ, capture_output=True)
    if r.returncode:
        sys.exit("git no respondió: %s" % r.stderr.decode("utf-8", "replace").strip())
    return r.stdout


def propios():
    """Los valores privados de ESTE equipo: si uno aparece en un archivo, es una filtración segura."""
    v = {n: entorno.leer(n) for n in entorno.SECRETOS}
    v["tu contacto de la SEC"] = str(entorno.reglas().get("sec_user_agent") or "").split(" ")[-1]
    v["tu correo de git"] = subprocess.run(["git", "config", "--global", "user.email"], capture_output=True).stdout.decode("utf-8", "replace").strip()
    return {n: x for n, x in v.items() if x and len(x) >= 8 and not CORREO_LIBRE.search(x)}


def main():
    preparados = "--preparados" in sys.argv[1:]
    nombres = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z") if preparados else git("ls-files", "-z")
    nombres = [n for n in nombres.decode("utf-8", "replace").split("\0") if n]
    mios, hallazgos = propios(), []
    for nombre in nombres:
        if PRIVADOS.search(nombre) and nombre not in PERMITIDOS:
            hallazgos.append("%s: es un archivo privado, no debe estar en el repositorio" % nombre)
            continue
        datos = git("show", ":" + nombre)   # lo que de verdad entraría, no lo que hay en el disco
        for n, valor in mios.items():
            if valor.encode("utf-8") in datos:
                hallazgos.append("%s: contiene %s de este equipo" % (nombre, n))
        if b"\0" in datos[:4096]:
            continue
        for i, linea in enumerate(datos.decode("utf-8", "replace").splitlines(), 1):
            if PERDON in linea:
                continue
            hallazgos += ["%s:%d: parece %s" % (nombre, i, que) for que, rx in PATRONES if rx.search(linea)]
            if any(not CORREO_LIBRE.search(c) for c in CORREO.findall(linea)):
                hallazgos.append("%s:%d: tiene un correo electrónico" % (nombre, i))
    if hallazgos:
        print("NO SUBAS ESTO TODAVÍA. Encontré %d problema%s:" % (len(hallazgos), "" if len(hallazgos) == 1 else "s"))
        for h in hallazgos:
            print("  - " + h)
        print("Saca el archivo con «git restore --staged ARCHIVO» o borra el dato. Si una clave ya se subió, anúlala en Alpaca: ver SECURITY.md.")
        return 1
    print("Sin claves ni datos personales en %d archivo%s." % (len(nombres), "" if len(nombres) == 1 else "s"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
