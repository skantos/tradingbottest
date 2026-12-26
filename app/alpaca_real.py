#!/usr/bin/env python3
"""Conector con la cuenta REAL de Alpaca (dinero de verdad). Solo biblioteca estándar.

Es el único archivo de la mesa que conoce la dirección de dinero real. Hace lo
mismo que alpaca_paper.py, con otra dirección y otras claves, y se niega a
arrancar si falta cualquiera de estas cosas (entorno.falta_para_real):

  1. ALPACA_ENTORNO=real en el .env
  2. las claves de la cuenta real, con nombres distintos de las de prueba
  3. ACEPTO_OPERAR_CON_DINERO_REAL=SI, escrito por ti
  4. "paper": false en real/trader/config.json

«python instalar.py real» te guía por los cuatro. El piloto además pide tu clic
en cada compra: con dinero real ninguna compra sale sola.
"""
import entorno
from alpaca_paper import AlpacaPaper, ErrorAlpaca, instantaneas  # noqa: F401 (piloto.py y revisor.py los toman de aquí)

BASE_REAL = "https://api.alpaca.markets"


class AlpacaReal(AlpacaPaper):
    BASE = BASE_REAL
    CLAVES = entorno.CLAVES_REAL
    CUENTA = "real"

    def __init__(self):
        falta = ([] if entorno.REAL else ["ALPACA_ENTORNO=real en el archivo .env"]) + entorno.falta_para_real()
        if falta:
            raise ErrorAlpaca("La cuenta real está bloqueada. Falta: %s. Corre «python instalar.py real»." % "; ".join(falta))
        super().__init__()


Alpaca = AlpacaReal if entorno.REAL else AlpacaPaper   # la cuenta que eligió este equipo
