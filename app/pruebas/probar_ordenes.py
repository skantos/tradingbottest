#!/usr/bin/env python3
"""Pruebas de compra y venta con un Alpaca FALSO en este equipo. No necesita claves, internet ni que la bolsa esté abierta.

  python app/pruebas/probar_ordenes.py

Cuenta de prueba: qué pasa con una posición si la mesa se apaga, si Alpaca no responde o si la cierras a mano.
Cuenta real: los cuatro permisos, que ninguna compra salga sin tu clic y que solo se venda lo que compró el bot.
Trabaja en una carpeta temporal: no toca trader/ ni real/, y nunca se conecta con Alpaca de verdad.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIA, SIGUIENTE = "2026-12-28", "2026-12-29"
F = {}   # lo que contesta el Alpaca falso
fallas = 0


class AlpacaFalso(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def contestar(self, codigo, datos):
        b = json.dumps(datos).encode()
        self.send_response(codigo)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = self.path.split("?")[0]
        if F.get("caido"):
            return self.contestar(500, {"message": "caido"})
        if p == "/v2/account":
            return self.contestar(200, dict({"account_number": "X", "status": "ACTIVE", "cash": "1000", "equity": "1000", "buying_power": "1000"}, **F.get("cuenta", {})))
        if p == "/v2/orders/compra":
            return self.contestar(200, F["compra"])
        if p == "/v2/orders/venta":
            return self.contestar(200, F["venta"])
        if p.startswith("/v2/positions/"):
            return self.contestar(200, F["pos"]) if F["pos"] else self.contestar(404, {"message": "no"})
        self.contestar(200, [])

    def do_POST(self):
        F["compras"].append((self.headers["APCA-API-KEY-ID"], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        F["pos"] = {"qty": "10", "current_price": "10.00", "unrealized_pl": "0"}
        self.contestar(200, {"id": "compra"})

    def do_DELETE(self):
        if "/positions/" in self.path:
            F["ventas"].append(self.path)
            F["pos"] = None
        self.contestar(200, {"id": "venta", "qty": "10"})


def ver(nombre, ok, detalle=""):
    global fallas
    fallas += not ok
    print("  %s %s%s" % ("bien " if ok else "FALLA", nombre, "" if ok or detalle == "" else "  (%s)" % detalle))


def motivo(fn, *a):
    try:
        fn(*a)
        return ""
    except Exception as e:  # noqa: BLE001
        return str(e) or type(e).__name__


def piernas(stop="expired"):
    return [{"id": "s", "type": "stop", "status": stop, "filled_avg_price": "9.50", "filled_qty": "10"}, {"id": "t", "type": "limit", "status": "expired"}]


def reiniciar(stop="expired", tiene=True):
    F.clear()
    F.update(compras=[], ventas=[], compra={"id": "compra", "status": "filled", "filled_avg_price": "10.00", "filled_qty": "10", "legs": piernas(stop)},
             venta={"id": "venta", "status": "filled", "filled_avg_price": "10.20", "filled_qty": "10"},
             pos={"qty": "10", "current_price": "10.20", "unrealized_pl": "2"} if tiene else None)


def poner_reloj(b, texto, abierta):
    t = dt.datetime.strptime(texto, "%Y-%m-%d %H:%M")
    b.reloj.ahora = lambda: t
    sig = t.date() if t.hour < 9 else t.date() + dt.timedelta(days=1)
    b.reloj.estado = lambda: {"open": abierta, "reason": "after hours", "early_close": None, "next_open": sig.isoformat() + " 09:30"}


def piloto(P, carpeta, ahora, abierta, lista=True):
    shutil.rmtree(os.path.join(carpeta, "trader"), ignore_errors=True)
    os.makedirs(os.path.join(carpeta, "trader", "state"))
    with open(os.path.join(carpeta, "trader", "config.json"), "w", encoding="utf-8") as fh:
        json.dump({"budget": 100, "no_entries_after": "15:30", "flat_by": "15:55", "paper": not P.entorno.REAL}, fh)
    b = P.Piloto(os.path.dirname(APP), sys.executable, lambda *a: {"barras": []}, lambda c: None, datos=carpeta)
    b._correr, b._amplitud, b._ronda, b._ronda_nasdaq = lambda *a, **k: (0, "", ""), lambda *a, **k: {}, lambda: None, lambda *a: False
    b._preparar = lambda sesion, st: b.s.update(fecha=sesion, lista=[{"symbol": "ZZZ", "estado": "vigilando"}] if lista else [], preparada_en=P.time.time(), preparada_ny="9999")
    b.parar.wait = lambda *a: None
    b.s.update(vida=b._vida_nueva(100), monto=100, fecha=DIA, lista=[{"symbol": "ABC", "estado": "vigilando"}], preparada_en=P.time.time(), preparada_ny="9999")
    poner_reloj(b, ahora, abierta)
    return b


def cuenta_de_prueba(P, carpeta):
    def con_posicion(ahora, abierta, stop="expired", tiene=True, lista=True):
        reiniciar(stop, tiene)
        b = piloto(P, carpeta, ahora, abierta, lista)
        b.s["modo"] = "paper_auto"
        b.s["posicion"] = {"id": 1, "symbol": "ABC", "qty": 10, "entry": 10.0, "stop": 9.5, "target": 11.0, "risk_per_share": 0.5, "modo": "paper", "orden_id": "compra",
                           "llenada": True, "entrada_real": 10.0, "date": DIA, "creada_ny": DIA + " 10:00:00", "entry_time": "10:00 AM"}
        return b

    def vueltas(b, n=1):
        for _ in range(n):
            b._paso()

    b = con_posicion(DIA + " 16:30", False)
    vueltas(b, 4)
    ver("bolsa cerrada con una posición abierta: no la olvida y avisa una vez", bool(b.s["posicion"]) and len(b.s["eventos"]) == 1 and not F["ventas"])
    poner_reloj(b, SIGUIENTE + " 09:31", True)
    vueltas(b)
    ver("al abrir la vende y suma el resultado", b.s["posicion"] is None and len(F["ventas"]) == 1 and b.s["vida"]["saldo"] == 102.0, b.s["vida"]["saldo"])
    ver("vende indicando la cantidad exacta", F["ventas"] == ["/v2/positions/ABC?qty=10"], F["ventas"])
    b = con_posicion(SIGUIENTE + " 11:00", True, lista=False)
    vueltas(b, 3)
    ver("si vuelves al día siguiente en plena sesión, vende de inmediato", b.s["posicion"] is None and len(F["ventas"]) == 1)
    b = con_posicion(DIA + " 16:30", False, stop="filled", tiene=False)
    vueltas(b)
    ver("el stop saltó con el computador apagado: resta la pérdida", b.s["posicion"] is None and b.s["vida"]["saldo"] == 95.0, b.s["vida"]["saldo"])
    b = con_posicion(DIA + " 16:30", False)
    F["caido"] = True
    vueltas(b, 3)
    ver("Alpaca no responde: conserva la posición", bool(b.s["posicion"]))
    b = con_posicion(DIA + " 11:00", True, stop="new")
    vueltas(b)
    ver("a media sesión sigue en posición", bool(b.s["posicion"]) and not F["ventas"])
    poner_reloj(b, DIA + " 15:55", True)
    vueltas(b)
    ver("a las 15:55 cierra", b.s["posicion"] is None and len(F["ventas"]) == 1)
    b = con_posicion(DIA + " 11:00", True, stop="new")
    F["pos"]["qty"] = "4"
    b.s["posicion"]["cerrar_ya"] = True
    vueltas(b)
    ver("si quedan menos acciones, vende solo las que quedan", F["ventas"] == ["/v2/positions/ABC?qty=4"], F["ventas"])
    b = con_posicion(DIA + " 16:30", False, tiene=False)
    vueltas(b, 5)
    ver("la cerraste a mano en Alpaca: la suelta sin vender nada", b.s["posicion"] is None and not F["ventas"])
    b = con_posicion(SIGUIENTE + " 09:30", True)
    b.s["posicion"]["cierre_enviado"] = "venta"
    F["venta"]["status"] = "expired"
    vueltas(b)
    F["venta"]["status"] = "filled"
    vueltas(b)
    ver("una venta que venció se vuelve a enviar", b.s["posicion"] is None and len(F["ventas"]) == 1)
    b = con_posicion(DIA + " 16:30", False, tiene=False)
    b.s["posicion"].update(llenada=False)
    F["compra"].update(status="canceled", legs=[])
    vueltas(b)
    ver("compra cancelada: sin posición y con el mismo saldo", b.s["posicion"] is None and b.s["vida"]["saldo"] == 100.0)


def cuenta_real(P, carpeta):
    import alpaca_real as AR
    EN = P.entorno
    claves = {"ALPACA_REAL_API_KEY": "real-falsa", "ALPACA_REAL_SECRET_KEY": "secreto-falso"}
    reiniciar(tiene=False)
    b = piloto(P, carpeta, DIA + " 11:00", True)
    for nombre, quitar in (("sin las claves reales", "ALPACA_REAL_SECRET_KEY"), ("sin tu aceptación escrita", EN.ACEPTACION)):
        guardado = os.environ.pop(quitar)
        ver("bloqueada %s" % nombre, "bloqueada" in motivo(AR.AlpacaReal) and "bloqueada" in motivo(b.iniciar, 100) and b.hilo is None)
        os.environ[quitar] = guardado
    ruta = os.path.join(EN.TRADER, "config.json")
    reglas = EN.reglas()
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(dict(reglas, paper=True), fh)
    ver('bloqueada con "paper": true en las reglas', "paper" in motivo(AR.AlpacaReal))
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(reglas, fh)
    ver("con los cuatro permisos se conecta", motivo(AR.AlpacaReal) == "")
    F["cuenta"] = {"cash": "40"}
    ver("no enciende si el efectivo no alcanza", "efectivo" in motivo(b.iniciar, 100) and b.hilo is None)
    F["cuenta"] = {}
    b.s["auto"] = True
    b.arrancar_si_auto()
    ver("nunca se enciende sola", b.hilo is None)
    ver("las skills no reciben ninguna clave", not set(EN.para_procesos()) & set(EN.SECRETOS))

    class Encendido:
        @staticmethod
        def is_alive():
            return True

    def con_senal(tuya=False):
        reiniciar(tiene=tuya)
        b = piloto(P, carpeta, DIA + " 11:00", True)
        b.hilo, b._cotizar = Encendido, lambda s: 10.02
        b.registro.append({"id": 7, "fecha": DIA, "symbol": "ABC", "resultado": {"R": 0}, "tomada": None})
        b._pedir_confirmacion({"id": 7, "symbol": "ABC", "qty": 9, "entry": 10.0, "stop": 9.5, "target": 10.5, "risk_per_share": .5, "max_loss": 4.5, "estado": "pendiente",
                               "creada_ny": DIA + " 11:00:00"}, "huella", b.reloj.ahora())
        return b

    b = con_senal()
    for _ in range(5):
        b._paso()
    ver("sin tu clic no envía nada", not F["compras"] and b.s["fase"] == "senal")
    ver("un clic para otra señal no compra", "no se compró nada" in motivo(b.responder, "comprar", 8))
    poner_reloj(b, DIA + " 11:10", True)
    b._paso()
    ver("a los 10 minutos vence y no compra", not F["compras"] and b.s["senal"] is None and b.registro[-1]["tomada"] is False)
    b = con_senal()
    b.responder("comprar", 7)
    b.responder("comprar", 7)
    for _ in range(3):
        b._paso()
    ver("con tu clic (aunque sea doble) compra una sola vez, con la clave real", len(F["compras"]) == 1 and F["compras"][0][0] == claves["ALPACA_REAL_API_KEY"], F["compras"])
    orden = F["compras"][0][1] if F["compras"] else {}
    ver("la compra lleva su stop y su objetivo", orden.get("order_class") == "bracket" and orden["stop_loss"]["stop_price"] == "9.50" and orden["take_profit"]["limit_price"] == "10.50" and orden["qty"] == "9")
    F["compra"].update(filled_qty="9", legs=piernas("new"))
    b.s["posicion"]["qty"] = 9
    poner_reloj(b, DIA + " 15:55", True)
    b._paso()
    ver("a las 15:55 vende solo lo que compró, aunque haya más", F["ventas"] == ["/v2/positions/ABC?qty=9"], F["ventas"])
    b = con_senal(tuya=True)
    b.responder("comprar", 7)
    b._paso()
    ver("si ya tienes esa acción, no compra ni vende", not F["compras"] and not F["ventas"] and "Ya tienes" in b.registro[-1].get("descartada", ""))
    for precio, que in ((9.4, "cayó bajo el stop"), (10.4, "ya subió demasiado"), (None, "no se puede leer")):
        b = con_senal()
        b._cotizar = lambda s, precio=precio: precio
        b.responder("comprar", 7)
        b._paso()
        ver("si el precio %s, no compra" % que, not F["compras"])
    b = con_senal()
    b.hilo, b.proc = None, None
    b.detener()
    ver("al apagar el piloto la propuesta se retira", b.s["senal"] is None and "no se compró nada" in motivo(b.responder, "comprar", 7) and not F["compras"])


def main():
    if len(sys.argv) < 2:   # la cuenta se decide al arrancar el programa: cada una se prueba en su propio proceso
        malas = 0
        for cuenta in ("paper", "real"):
            print("Cuenta %s" % {"paper": "de prueba", "real": "real (con un Alpaca falso)"}[cuenta], flush=True)
            malas += subprocess.run([sys.executable, os.path.abspath(__file__), cuenta]).returncode
        print("Todo bien." if not malas else "HAY FALLAS.")
        return 1 if malas else 0
    cuenta = sys.argv[1]
    srv = HTTPServer(("127.0.0.1", 0), AlpacaFalso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ.update(MESA_ALPACA_BASE_PRUEBA="http://127.0.0.1:%d" % srv.server_port, ALPACA_ENTORNO=cuenta, ALPACA_API_KEY="prueba-falsa", ALPACA_SECRET_KEY="secreto-falso",
                      ALPACA_REAL_API_KEY="real-falsa", ALPACA_REAL_SECRET_KEY="secreto-falso", ACEPTO_OPERAR_CON_DINERO_REAL="SI")
    sys.path.insert(0, APP)
    import piloto as P
    P.print = lambda *a, **k: None   # sin la bitácora del piloto en pantalla
    carpeta = tempfile.mkdtemp()
    P.entorno.TRADER = os.path.join(carpeta, "trader")
    try:
        (cuenta_real if cuenta == "real" else cuenta_de_prueba)(P, carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
