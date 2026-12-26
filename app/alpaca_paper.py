#!/usr/bin/env python3
"""Conector mínimo con la cuenta PAPER de Alpaca (dinero ficticio). Solo biblioteca estándar.

La dirección está fija en https://paper-api.alpaca.markets. Alpaca rechaza ahí
las claves de una cuenta real, así que este módulo NO puede operar con dinero real.
La única otra dirección que acepta es un simulador local (127.0.0.1) para pruebas.

El dinero real vive en otro módulo (alpaca_real.py), que hereda de este y está
bloqueado hasta que tú lo actives.

Las claves salen del archivo .env o de las variables de Windows (ver entorno.py).
Nunca se escriben en la bitácora.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

import entorno

BASE_PAPER = "https://paper-api.alpaca.markets"


class ErrorAlpaca(Exception):
    pass


class AlpacaPaper:
    BASE = BASE_PAPER
    CLAVES = entorno.CLAVES_PAPER
    CUENTA = "paper"

    def __init__(self):
        prueba = os.environ.get("MESA_ALPACA_BASE_PRUEBA", "").strip()
        if prueba:
            if not re.match(r"^http://(127\.0\.0\.1|localhost):\d+$", prueba):
                raise ErrorAlpaca("MESA_ALPACA_BASE_PRUEBA solo acepta un simulador local (http://127.0.0.1:PUERTO)")
            self.base = prueba
        else:
            self.base = self.BASE

    @classmethod
    def claves_presentes(cls):
        return all(entorno.leer(n) for n in cls.CLAVES)

    def _req(self, metodo, ruta, cuerpo=None, ok404=False):
        key, secret = (entorno.leer(n) for n in self.CLAVES)
        if not key or not secret:
            raise ErrorAlpaca("Faltan tus claves de Alpaca (cuenta %s): corre «python instalar.py» o escríbelas en el archivo .env como %s y %s."
                              % ((self.CUENTA,) + self.CLAVES))
        datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
        req = urllib.request.Request(self.base + ruta, data=datos, method=metodo, headers={
            "APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret,
            "Accept": "application/json", "Content-Type": "application/json",
            "User-Agent": "mesa-de-trading/1.0 (%s)" % self.CUENTA})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                texto = r.read().decode("utf-8")
                return json.loads(texto) if texto.strip() else {}
        except urllib.error.HTTPError as e:
            if e.code == 404 and ok404:
                return None
            try:
                msg = json.loads(e.read().decode("utf-8")).get("message")
            except (ValueError, OSError):
                msg = None
            if e.code in (401, 403) and ruta == "/v2/account":
                raise ErrorAlpaca("Alpaca rechazó tus claves (%s). Deben ser las de la cuenta %s: las de prueba y las de dinero real son distintas."
                                  % (e.code, self.CUENTA.upper()))
            raise ErrorAlpaca("Alpaca respondió %s: %s" % (e.code, msg or "sin detalle"))
        except (urllib.error.URLError, OSError) as e:
            raise ErrorAlpaca("No pude conectar con Alpaca: %s" % e)

    # ------------------------------------------------------------ lectura
    def cuenta(self):
        c = self._req("GET", "/v2/account")
        return {"cuenta": c.get("account_number"), "estado": c.get("status"), "efectivo": _num(c.get("cash")),
                "patrimonio": _num(c.get("equity")), "poder_compra": _num(c.get("buying_power")),
                "bloqueada": bool(c.get("trading_blocked") or c.get("account_blocked")), "moneda": c.get("currency")}

    def orden(self, oid):
        return self._req("GET", "/v2/orders/%s?nested=true" % urllib.parse.quote(oid))

    def ordenes_abiertas(self, simbolo):
        q = urllib.parse.urlencode({"status": "open", "symbols": simbolo, "nested": "true"})
        return self._req("GET", "/v2/orders?" + q) or []

    def posicion(self, simbolo):
        return self._req("GET", "/v2/positions/%s" % urllib.parse.quote(simbolo), ok404=True)

    # ------------------------------------------------------------ órdenes
    def comprar_bracket(self, simbolo, qty, stop, objetivo):
        return self._req("POST", "/v2/orders", {
            "symbol": simbolo, "qty": str(int(qty)), "side": "buy", "type": "market", "time_in_force": "day",
            "order_class": "bracket", "take_profit": {"limit_price": "%.2f" % float(objetivo)},
            "stop_loss": {"stop_price": "%.2f" % float(stop)}})

    def cancelar(self, oid):
        try:
            self._req("DELETE", "/v2/orders/%s" % urllib.parse.quote(oid))
            return True
        except ErrorAlpaca:
            return False

    def cerrar_posicion(self, simbolo, qty):
        """Vende a mercado solo qty acciones: si tuvieras más de las que compró el bot, no las toca."""
        return self._req("DELETE", "/v2/positions/%s?qty=%d" % (urllib.parse.quote(simbolo), int(qty)))


BASE_DATOS = "https://data.alpaca.markets"


def instantaneas(simbolos, lote=100):
    """Datos de mercado (SOLO LECTURA): apertura del día y último precio de muchas acciones, feed IEX gratuito.
    Devuelve {SIMBOLO: {"fecha": "AAAA-MM-DD", "apertura": float, "ultimo": float}}."""
    key, secret = (entorno.leer(n) for n in (entorno.CLAVES_REAL if entorno.REAL else entorno.CLAVES_PAPER))
    if not key or not secret:
        raise ErrorAlpaca("Faltan tus claves de Alpaca para leer datos de mercado.")
    base = os.environ.get("MESA_ALPACA_DATOS_PRUEBA", "").strip() or BASE_DATOS
    if base != BASE_DATOS and not re.match(r"^http://(127\.0\.0\.1|localhost):\d+$", base):
        raise ErrorAlpaca("MESA_ALPACA_DATOS_PRUEBA solo acepta un simulador local")
    out = {}
    simbolos = list(simbolos)
    for i in range(0, len(simbolos), lote):
        parte = list(simbolos[i:i + lote])
        d = None
        for _ in range(6):   # si Alpaca no reconoce un símbolo, rechaza el lote entero: se quita y se reintenta
            url = base + "/v2/stocks/snapshots?" + urllib.parse.urlencode({"symbols": ",".join(parte), "feed": "iex"})
            req = urllib.request.Request(url, headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret,
                                                       "Accept": "application/json", "User-Agent": "mesa-de-trading/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    d = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                try:
                    msg = json.loads(e.read().decode("utf-8")).get("message") or ""
                except (ValueError, OSError):
                    msg = ""
                malo = re.search(r"invalid symbol:\s*([A-Z0-9./]+)", msg)
                if e.code == 400 and malo and malo.group(1) in parte:
                    parte.remove(malo.group(1))
                    continue
                raise ErrorAlpaca("Alpaca (datos) respondió %s: %s" % (e.code, msg or "sin detalle"))
            except (urllib.error.URLError, OSError, ValueError) as e:
                raise ErrorAlpaca("No pude leer datos de Alpaca: %s" % e)
        for sym, snap in ((d or {}).get("snapshots") or d or {}).items():
            db, lt, mb = (snap or {}).get("dailyBar") or {}, (snap or {}).get("latestTrade") or {}, (snap or {}).get("minuteBar") or {}
            ultimo = lt.get("p") or mb.get("c") or db.get("c")
            if db.get("o") and ultimo:
                out[sym] = {"fecha": str(db.get("t") or "")[:10], "apertura": float(db["o"]), "ultimo": float(ultimo)}
    return out


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None
