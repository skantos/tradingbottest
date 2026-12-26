# Manual de uso de la mesa

**¿Todavía no la instalas?** Empieza por la [guía de instalación](INSTALACION.md): cuenta, claves, base de datos y primer arranque.

La mesa tiene dos partes, y puedes usar solo la primera:

- **La app con el piloto automático**, que busca, compra y vende. No necesita Claude.
- **Las 11 skills de Day Trader** (de Jake Schincariol, licencia MIT, sin cambios), para trabajar conversando en Claude Code.

**Con dinero real no compra nada sin tu sí.** Lo único que opera solo es el modo paper automático, con dinero ficticio. Ninguna estrategia asegura ganancias y esto no es un consejo de inversión.

Cada día de bolsa, abre la mesa antes de las 9:30 de Nueva York y deja el computador encendido hasta las 16:00.

📘 **Documentación completa** (cómo decide, reglas, seguridad, resultados de todas las pruebas, decisiones, próximos pasos y solución de problemas): [`DOCUMENTACION.md`](DOCUMENTACION.md).

## Interfaz gráfica

Haz doble clic en **`Abrir mesa de trading.bat`** (en Mac y Linux, `python3 app/servidor.py`). Se abre una ventana negra (no la cierres mientras uses la mesa) y tu navegador en `http://127.0.0.1:8765`. Desde ahí llamas a los scripts de las 11 skills con botones y ves los gráficos: velas con tu plan, abanico de la Máquina del tiempo, límites del presupuesto, veredictos de riesgo y más.

- Solo se ve desde tu equipo y usa los mismos archivos de `trader/` que las skills en Claude.
- **Solo el piloto envía órdenes**, en la cuenta que elegiste. Las pantallas de las skills no: para enviar una orden suelta que pasó el riesgo usa `/trader-broker` en Claude.
- No cambia de cuenta ni permite margen, cortos u opciones.

## Piloto automático

En la app, abre **Piloto automático**, escribe tu monto y pulsa **Iniciar piloto**. Déjalo encendido con la ventana negra abierta durante la sesión (9:30 a 16:00 de Nueva York).

1. Antes de abrir arma la lista: escanea, se queda con setups alcistas que caben en tu monto y descarta las que tienen noticias propias de riesgo (resultados recién publicados, suspensiones, fusiones, decisiones regulatorias). La skill Analista confirma en la SEC cuáles reportaron resultados hace 3 días o menos y también las descarta. A las 9:00 de Nueva York la rehace con las noticias de la mañana.
2. Desde las 9:50 vigila cada minuto la ruptura del rango de apertura.
3. Si una rompe, arma el plan con el precio de ese momento (stop a mitad del rango, objetivo 1R), calcula las acciones y pasa la revisión de riesgo. Si el precio ya subió más de 0,5R, no lo persigue. La Máquina del tiempo lo simula 10.000 veces y queda anotado, pero no frena la compra.
4. Te avisa **ENTRA AHORA** con sonido y notificación. Tú confirmas con `/trader-broker` en Claude y pulsas **Ya entré**.
5. El stop y el objetivo van en la orden bracket; el piloto te avisa si se tocaron. A las 15:55 te avisa **CIERRA AHORA** con el ticket de venta listo.
6. Cada señal queda en el registro con su resultado en R, para que veas con datos si las reglas te sirven (en modo paper primero).

Estos pasos describen el **modo manual**, en el que el bot no compra ni vende: solo avisa. En paper automático y en la cuenta real los pasos 4 y 5 los hace él, como se explica abajo.

Guarda su estado en `trader/piloto.json` y el registro en `trader/piloto_registro.json`. La casilla "Encenderlo solo cada vez que abro la mesa" lo arranca al abrirla.

## Modo paper automático (Alpaca, dinero ficticio)

El bot compra y vende solo en tu cuenta **de prueba** de Alpaca. En este modo la dirección está fija en `paper-api.alpaca.markets` (ver `app/alpaca_paper.py`): con claves de dinero real Alpaca lo rechaza, así que **no puede operar dinero real**.

1. Crea tu cuenta de prueba y saca tus claves: está paso a paso en [INSTALACION.md](INSTALACION.md#5-crea-tu-cuenta-de-prueba-instala-y-opera).
2. Guárdalas con `python instalar.py claves`. Quedan en tu archivo `.env`, que nunca se sube a GitHub. No las pegues en un chat.
3. En la app, **Piloto automático → Cuando haya una señal → Paper automático (Alpaca)**. Comprueba tu cuenta y muestra su número y su efectivo ficticio.
4. Pulsa **Iniciar piloto**. Cuando una señal pasa todos los filtros, compra con orden bracket (stop y objetivo en Alpaca), sigue la posición y a las 15:55 cancela lo pendiente y vende. Puedes cerrar antes con **Cerrar posición ahora**.

## Cuenta real (dinero de verdad)

Se activa fuera de la app, con `python instalar.py real`, después de leer la [parte 6 de la guía](INSTALACION.md#6-operar-con-dinero-real-opcional). Al abrir la mesa verás un borde rojo y la etiqueta **DINERO REAL**.

- El bot busca y vigila igual, pero **cada compra espera tu clic** en la tarjeta «¿Compras…?». Suena y te avisa. Tienes hasta 10 minutos en las acciones y menos de 5 en el Nasdaq; si no respondes, no compra.
- Antes de enviarla vuelve a mirar el precio: si ya se alejó del plan o no cabe en el saldo del bot, no compra.
- El stop, el objetivo, la salida por señal y el cierre de las 15:55 son automáticos: deja la mesa abierta hasta que venda.
- No se enciende solo, no compra una acción que ya tengas y solo vende las que él compró.
- Sus reglas, su saldo y su historial están en `real/trader/`, aparte de los de prueba.

Para volver: `python instalar.py prueba`.

## Cómo funciona por dentro

**Estrategia del Nasdaq.** Cada media hora, de 10:00 a 15:30 de Nueva York, el bot compara el Nasdaq con lo que suele moverse a esa hora. Si rompe hacia arriba compra TQQQ; si rompe hacia abajo compra SQQQ, un fondo que sube cuando el Nasdaq baja. Vende cuando la señal termina o a las 15:55. Solo funciona cuando el bot opera en Alpaca (paper automático o cuenta real) y se elige en **Piloto automático → Estrategia**: «Las dos», «Solo Nasdaq» o «Solo acciones». En 11 años de datos ganó cerca de US$13 al año por cada US$100, con caídas de hasta US$15; desde 2024 gana menos. Se repite con `python app/pruebas/backtest_nasdaq.py`, y las fuentes están en `reports/Estrategias de los mejores traders.md`.

**Resultado por día.** Al cierre, el bot te avisa «Resultado de hoy» con lo que ganó o perdió cada operación, el total y el saldo, también si no operó. En **Piloto automático → Resultado por día** ves los últimos días. En las pruebas, con «Las dos», de cada 20 días gana 8, pierde 8 y no opera 4; ninguna estrategia gana todos los días.

**Filtro de mercado (acciones).** El piloto solo opera una ruptura si en ese momento el SPY está sobre su apertura del día y sobre la mitad de su rango de 15 minutos. Se eligió con un backtest que después resultó poco fiable, así que hay que confirmarlo en paper.

**Sensor de amplitud (acciones).** Además del SPY, el piloto solo compra si al menos el 55 % de las 400 acciones más negociadas va sobre su apertura del día. Lo mide cada minuto con la API de datos de Alpaca (solo lectura, con tus claves). La lista de las 400 se guarda en `trader/amplitud_universo.json` y se renueva cada 5 días. También se eligió con ese backtest: hay que confirmarlo en paper. Sin claves de Alpaca el sensor se apaga y el piloto opera sin él.

**Tu base de datos.** Con el piloto encendido también se enciende el revisor: cada 5 minutos guarda movimientos, señales y operaciones en `trader/movimientos.json` y, si la instalaste, en tu base de datos local (PostgreSQL en Docker o un SQL Server tuyo). Si la base está apagada, el bot sigue igual, la ventana negra lo avisa y la base se pone al día después. Cómo encenderla y consultarla: [INSTALACION.md, parte 7](INSTALACION.md#7-la-base-de-datos-local).

**Vida del bot.** Cuando opera en Alpaca, el bot lleva su propio saldo, que empieza con tu monto (por ejemplo US$100). Cada venta suma o resta su resultado. Si pierde el 5 % (con US$100, si baja de la **línea de muerte de US$95**), el bot se apaga, avisa y no vuelve a operar hasta que pulses **Revivir**. La línea se cambia en la tarjeta «Vida del bot». Si cambias el monto, empieza una vida nueva. El saldo de la cuenta de Alpaca (US$100.000 ficticios en la de prueba) no cuenta: el que importa es el del bot.

**Todo el saldo en cada operación.** La posición máxima es el 100 % y no se guarda reserva en efectivo. El presupuesto es el saldo del bot: si gana, la siguiente operación es más grande; si pierde, más chica. La pérdida máxima sigue en US$2,50 por operación y US$5 por día, y no hay límite de operaciones por día (sigue operando una a la vez).

El tamaño de cada compra sale de tu monto y tus reglas, no del saldo de la cuenta de Alpaca. Cada operación queda en `trader/state/broker.json`, así que tus límites diarios siguen contando, y en el registro del piloto con su resultado en R y en dólares. Si pegaste alguna clave en un chat, anúlala y genera otra: los pasos están en [SECURITY.md](SECURITY.md).

**Costos.** Alpaca no cobra comisión por acciones; el costo real es el spread y el deslizamiento (los backtests suponen 0,10 % por lado). El bot muestra el costo estimado de cada señal, cuánto pagó de más al comprar y cuánto recibió de menos al vender, y suma los costos reales en el registro.

**Backtest.** `python app/pruebas/backtest_bot.py 40` repite las reglas actuales con velas reales de los últimos 2 meses (la primera vez descarga ~1 GB en `%LOCALAPPDATA%\mesa-de-trading\cache`, fuera de esta carpeta). **No lo uses para decidir:** arma las listas de días pasados con el volumen del día de la descarga, y por eso el mismo período dio US$112,74 una semana y US$99,06 la siguiente. La medición vigente usa un año de datos de Alpaca: la de rupturas de acciones terminó en +US$13,73 en ese año y en −US$3,07 en los 2 meses recientes, con US$100 por operación. Con `python app/pruebas/simular_con_skills.py 22` cada decisión pasa por las skills reales. Todo es hipotético: hay que confirmarlo en paper.

## Usar las skills en Claude Code (opcional)

1. Abre Claude Code en esta carpeta (app de Claude → pestaña **Code** → elige la carpeta; o en la terminal, entra aquí y escribe `claude`).
2. Escribe `/trader` y te saldrán las 11.
3. Úsalas siempre en esta carpeta: cada una deja su trabajo en `trader/` y la siguiente lo lee.

Necesitas un plan de pago de Claude. Las skills trabajan con la cuenta de prueba (`trader/`), aunque la app esté en la real. La carpeta `.claude` está oculta: en el Mac la ves con Cmd + Mayús + punto.

Original: https://github.com/Jakeschincariol/day-trader-skill (commit 3d0f4ef).
