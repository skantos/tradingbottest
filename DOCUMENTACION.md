# Mesa de trading — documentación completa

*Última actualización: 25 de diciembre de 2026.*

> **Aviso.** Todo esto es una herramienta educativa y de pruebas. Opera con **dinero ficticio** (cuenta *paper* de Alpaca) salvo que actives la cuenta real, que pide tu clic en cada compra. Los resultados de los backtests son hipotéticos, con datos pasados, y no garantizan resultados futuros. No es consejo de inversión.

Para instalarla en un computador nuevo, sigue [INSTALACION.md](INSTALACION.md).

---

## Índice
1. [Qué es](#1-qué-es)
2. [Cómo se usa día a día](#2-cómo-se-usa-día-a-día)
3. [Archivos del proyecto](#3-archivos-del-proyecto)
4. [La app](#4-la-app)
5. [El piloto automático: cómo decide](#5-el-piloto-automático-cómo-decide)
6. [Modos de ejecución](#6-modos-de-ejecución)
7. [Vida del bot](#7-vida-del-bot)
8. [Reglas actuales (config.json)](#8-reglas-actuales-configjson)
9. [Seguridad](#9-seguridad)
10. [Datos y fuentes](#10-datos-y-fuentes)
11. [Costos de ejecución](#11-costos-de-ejecución)
12. [Resultados de las pruebas](#12-resultados-de-las-pruebas)
13. [Decisiones tomadas y por qué](#13-decisiones-tomadas-y-por-qué)
14. [Próximos pasos y cómo evaluar el bot](#14-próximos-pasos-y-cómo-evaluar-el-bot)
15. [Solución de problemas](#15-solución-de-problemas)
16. [Para desarrolladores](#16-para-desarrolladores)
17. [Glosario](#17-glosario)

---

## 1. Qué es

Una mesa de trading para acciones de EE. UU. construida sobre las **11 skills de Day Trader** (carpeta `.claude/skills/`, licencia MIT), con:

- **Una app con interfaz de vidrio esmerilado** que llama a las 11 skills con botones y dibuja gráficos.
- **Un piloto automático** que cada día escanea unas 6.000 acciones, lee noticias, espera la ruptura del rango de apertura, mira el estado del mercado, arma el plan, calcula el tamaño, revisa el riesgo y, en modo *paper*, **compra y vende solo** en la cuenta de prueba de Alpaca. Con la cuenta real te pide confirmar cada compra.
- **Una "vida del bot"**: un saldo propio que empieza con US$100 ficticios y **muere si baja de US$95**.

Estado de la prueba del autor al 25 de diciembre de 2026 (el tuyo lo ves en la app):

| | |
|---|---|
| Modo | **Paper automático** (Alpaca, dinero ficticio) |
| Cuenta Alpaca | De prueba, US$100.000 ficticios |
| Vida del bot | US$100,00 · muere bajo US$95 |
| Encendido automático | Sí (al abrir el `.bat`) |
| Primera sesión | Lunes 21 de diciembre de 2026 |
| Estrategias en prueba | **Nasdaq** (TQQQ / SQQQ, sección 5.7) y **rupturas de 8 acciones** (objetivo 1R), desde el lunes 28 de diciembre de 2026. Se elige una o las dos en la app |
| Operaciones reales hechas | 0 |

---

## 2. Cómo se usa día a día

**Horarios.** La bolsa y el bot usan la hora de Nueva York. La segunda columna es un ejemplo para Chile en diciembre (**+2 horas**; la diferencia cambia en marzo y abril):

| Nueva York | Chile | Qué pasa |
|---|---|---|
| antes de 9:30 | antes de 11:30 | Abres el `.bat`. El piloto se enciende solo y arma la lista del día |
| 9:00 | 11:00 | Si la mesa ya estaba encendida, rehace la lista con las noticias de la mañana |
| 9:30 – 9:45 | 11:30 – 11:45 | Se forma el rango de apertura (15 min) |
| 9:35 en adelante | 11:35 | Mide la amplitud del mercado cada minuto |
| 9:50 – 15:30 | 11:50 – 17:30 | Vigila rupturas y opera si todo se cumple |
| 10:00, 10:30 … 15:30 | 12:00, 12:30 … 17:30 | Revisa la señal del Nasdaq (compra hasta la de las 15:00) |
| 15:55 | 17:55 | Cierra cualquier posición abierta |
| 16:00 | 18:00 | Cierra la bolsa; anota los resultados del día |

**Pasos:**
1. Doble clic en **`Abrir mesa de trading.bat`**. Se abre una ventana negra (el servidor) y el navegador en `http://127.0.0.1:8765`. **No cierres la ventana negra** mientras opere.
2. Deja el computador **encendido y sin suspenderse** de 11:20 a 18:00 (hora de Chile).
3. Mira la vista **Piloto automático**: fase, amplitud, vida del bot, lista del día, registro y bitácora.
4. No cambies las reglas durante la prueba (ver sección 14).

**Días especiales:** el 24 de diciembre la bolsa cierra a las 13:00 de Nueva York (el piloto adelanta sus horarios solo) y el 25 está cerrada. El calendario de NYSE de 2026 y 2027 viene en las skills.

---

## 3. Archivos del proyecto

```
mesa-de-trading/
├── README.md                     ← portada del repositorio
├── INSTALACION.md                ← instalación paso a paso y credenciales
├── LEEME.md                      ← manual de uso
├── DOCUMENTACION.md              ← este archivo
├── SECURITY.md                   ← qué es privado, cómo se protege y qué hacer si se escapa una clave
├── Instalar.bat, instalar.py     ← instalador, comprobación y cambio de cuenta
├── Abrir mesa de trading.bat     ← doble clic para abrir la mesa
├── docker-compose.yml            ← base de datos local (PostgreSQL)
├── .env.example                  ← plantilla del .env, sin claves
├── .env                          ← TUS claves y ajustes. Privado: no está en el repositorio
├── .githooks/pre-commit          ← frena un commit que lleve claves
├── .claude/
│   ├── skills/                   ← las 11 skills originales (no modificadas)
│   └── launch.json               ← vista previa para Claude (no enciende el piloto solo)
├── app/
│   ├── servidor.py               ← servidor local (solo 127.0.0.1), API de la app
│   ├── piloto.py                 ← el piloto automático (toda la lógica de decisión)
│   ├── entorno.py                ← lee el .env y decide la cuenta y la carpeta de trabajo
│   ├── alpaca_paper.py           ← conexión con Alpaca: cuenta PAPER y datos de mercado (solo lectura)
│   ├── alpaca_real.py            ← la única puerta a la cuenta REAL, bloqueada hasta que la actives
│   ├── revisor.py                ← mira al bot desde afuera, lleva el diario y llena la base
│   ├── base_sql.py               ← copia el historial a PostgreSQL (Docker) o a SQL Server
│   ├── buscar_claves.py          ← busca claves y datos personales antes de publicar
│   ├── config.ejemplo.json       ← reglas iniciales de una instalación nueva
│   ├── pruebas/probar_ordenes.py ← pruebas de compra, venta y permisos con un Alpaca falso local
│   ├── pruebas/backtest_nasdaq.py ← backtest de la estrategia del Nasdaq, con la misma función del piloto
│   ├── pruebas/backtest_bot.py   ← backtest antiguo de las rupturas (con sesgo, ver 12.2)
│   └── web/                      ← la interfaz (index.html, estilo.css, app.js, graficos.js)
├── trader/                       ← datos de trabajo de la cuenta de prueba. Privado: no está en el repositorio
└── real/trader/                  ← lo mismo para la cuenta real, si la usas. Privado
```

**Archivos en `trader/`:**

| Archivo | Lo escribe | Qué guarda |
|---|---|---|
| `config.json` | tú (Mis reglas) y el piloto | Las reglas (sección 8) |
| `universe.txt` | escáner | Las ~5.900 acciones de EE. UU. |
| `watchlist.json` | escáner | Las coincidencias del escaneo diario |
| `entry.json` | entrada | La última ruptura detectada |
| `plan.json` | salida | Entrada, stop, objetivo y hora de cierre |
| `timemachine.json` | máquina del tiempo | Las 10.000 simulaciones del último plan |
| `orders.json` | presupuesto / broker | La orden propuesta |
| `prices.json` | alertas | Cotizaciones recientes |
| `portfolio.json` | broker | Efectivo y acciones del bot |
| `alerts.json` | alertas | Alertas de precio y hora |
| `movimientos.json`, `MOVIMIENTOS.md` | revisor (`app/revisor.py`) | Diario permanente: movimientos y operaciones del bot, actualizado cada 5 minutos. **La mesa enciende el revisor sola junto con el piloto** (desde el 25-12-2026) y lo vuelve a levantar si se cae |
| Base de datos local (opcional) | revisor (`app/base_sql.py`) | Copia para consultar: `movimientos`, `senales`, `operaciones`, `hallazgos` y la vista `resumen_diario`. `MESA_DB` en el `.env` elige: `docker` (PostgreSQL, base `mesa_trading`), `sqlserver` (base `MesaTrading`, con tu usuario de Windows) o `ninguna`. Si la base está apagada, el bot sigue igual, la ventana negra lo avisa con «[revisor] No pude copiar…» y la base se pone al día cuando vuelve |
| `state/broker.json` | broker y piloto | Todas las órdenes (lo usa el revisor de riesgo para los límites diarios) |
| `state/risk.json` | riesgo | Veredictos PASS/BLOCK |
| `state/news.json` | noticias | Titulares ya vistos |
| `piloto.json` | piloto | Estado del piloto, lista del día, vida del bot, bitácora, eventos |
| `piloto_registro.json` | piloto | Cada señal y su resultado (teórico y real en paper), y también las rupturas que frenaron los filtros de mercado, con su resultado teórico |
| `amplitud_universo.json` | piloto | Las 400 acciones más negociadas (se renueva cada 5 días) |
| `piloto.lock` | piloto | Candado: existe solo mientras un piloto está encendido |

---

## 4. La app

Se abre con el `.bat`. Menú lateral:

| Vista | Skill | Para qué |
|---|---|---|
| **Inicio** | — | Presupuesto, límites, riesgo del día, flujo de 8 pasos y gráfico de velas |
| **Piloto automático** | todas | Encender/apagar, modo, amplitud en vivo, **resultado por día**, vida del bot, señal o posición, lista, registro, bitácora |
| Escáner | `/trader-scanner` | Escaneo diario y de rupturas, tabla filtrable, gráfico por setup |
| Noticias | `/trader-news` | Titulares de Yahoo y 8-K de la SEC, movimiento desde el cierre |
| Entrada | `/trader-entry` | Revisar o vigilar la ruptura de una acción |
| Salida | `/trader-exit` | Calcular stop y objetivo |
| Máquina del tiempo | `/trader-timemachine` | Simular 10.000 veces el plan (abanico, histograma, historial) |
| Presupuesto | `/trader-budget` | Cuántas acciones (los cuatro límites) |
| Riesgo | `/trader-risk` | PASS o BLOCK contra tus reglas |
| Broker | `/trader-broker` | Tickets, registro, cerrar posición, anotar ejecuciones (esta pantalla no envía órdenes) |
| Alertas | `/trader-alerts` | Reloj de la NYSE, alertas, cotizaciones |
| Analista | `/trader-analyst` | Resultados trimestrales (SEC) |
| Congreso | `/trader-pelosi` | Operaciones declaradas por congresistas |
| Mis reglas | — | Editar `config.json` (excepto los interruptores de seguridad) |

En la parte superior: ticker activo (rellena todos los formularios), reloj de la NYSE, cuenta en uso y estado del piloto. Con la cuenta real, la pantalla lleva un borde rojo y la etiqueta «DINERO REAL».

---

## 5. El piloto automático: cómo decide

### 5.1 Preparación (antes de abrir)
1. **Universo**: si `universe.txt` tiene más de 7 días, lo renueva (Nasdaq Trader).
2. **Escaneo diario** (`scan.py daily`) con los cierres del día anterior. Si la lista se armó hace más de 12 horas, la rehace con datos y noticias frescas. Además, el día de la sesión la rehace una vez a las **9:00 de Nueva York** (`HORA_REFRESCO` en `app/piloto.py`), la misma hora que usa `simular_con_skills.py`, para incluir lo publicado de madrugada. Si en ese momento fallan las noticias o el escaneo, conserva la lista anterior.
3. **Candidatas**: acciones con un setup alcista y precio que quepa al menos 3 veces en la posición máxima (hoy, con US$100, hasta ~US$33). Puntaje por setup:

   | Setup | Puntaje |
   |---|---|
   | Ruptura de 20 días (`breakout_20d`) | 3 |
   | Bandera alcista (`bull_flag`) | 3 |
   | Recuperó la media de 20 (`reclaim_ma20`) | 2 |
   | Rebote de sobreventa (`oversold_bounce`) | 1 |

   (+0,5 por cada setup adicional). Se ordenan por puntaje y luego por monto negociado.
4. **Noticias** (`news.py`) de las 15 mejores: descarta las que tienen un **titular propio** (que nombra a la empresa o su ticker, o un reporte suyo a la SEC) sobre: suspensión, riesgo grave (quiebra, exclusión, hackeo, retiro), fusión o adquisición, decisión regulatoria, o resultados recién publicados. Las palabras sueltas «deal» y «results» no bastan: «deal» cuenta solo si el titular habla de una compra (buy, purchase, all-cash...) y «results» solo si habla de resultados financieros (quarter, Q1-Q4, revenue, profit...).
5. **Analista** (`facts.py`): de las que pasaron Noticias, descarta las que reportaron resultados a la SEC (8-K, punto 2.02) hace 3 días o menos (`RESULTADOS_DIAS`). Usa tu contacto `sec_user_agent`. Si la SEC no responde o no tiene datos de una empresa (pasa con algunas extranjeras), esa acción sigue en la lista.
6. **Lista del día**: las 8 mejores que quedan.
7. **Lista de amplitud**: las 400 acciones más negociadas (si tiene más de 5 días, la renueva).

### 5.2 Vigilancia (9:50 a 15:30 de Nueva York)
Cada minuto, para cada acción de la lista, ejecuta `entry.py check`. **Ruptura** = la primera vela de 5 minutos **completa** que **cierra** sobre el máximo del rango de apertura (9:30 a 9:45). Una ruptura de hace más de 15 minutos ya no cuenta (llegaría tarde).

### 5.3 Filtros cuando una acción rompe
Todos deben cumplirse:

> Si no se puede **leer** el SPY o la amplitud (falla de red o de datos), el bot no compra, pero tampoco descarta la acción: reintenta cada minuto hasta que la ruptura cumpla 15 minutos.
>
> Cuando el SPY o la amplitud **frenan** una ruptura, el bot anota en `piloto_registro.json` el plan que habría tenido (stop a mitad del rango, objetivo 1R; `_plan_teorico` en `app/piloto.py`) y al cierre mide cuánto habría ganado o perdido. Solo sirve para evaluar los filtros: no cambia decisiones ni saldo, y esas acciones no pasaron por la Máquina del tiempo, el presupuesto ni el riesgo.

| Filtro | Regla | Si falla |
|---|---|---|
| **Mercado** | El SPY está sobre su apertura del día **y** sobre la mitad de su rango de 15 min | No opera |
| **Amplitud** | **≥ 55 %** de las 400 acciones más negociadas va sobre su apertura (datos de Alpaca, cada minuto) | No opera (si faltan claves de Alpaca, el sensor se apaga y opera sin él) |
| **Plan** | `exit.py`: stop a la mitad del rango, objetivo a **1R** (`OBJETIVO_R`). Si el precio ya subió desde la ruptura, el plan se rehace con el precio actual y el mismo stop | No opera si el plan es inválido |
| **Precio alejado** | El precio subió más de 0,5R desde la ruptura (`SUBIDA_MAX_R`) | No opera: no lo persigue |
| **Tamaño** | `size.py`: todo el saldo, acciones enteras, dentro de los límites de pérdida | No opera si no alcanza |
| **Riesgo** | `check.py`: PASS (stop, pérdida, límite diario, horario, efectivo, duplicados…) | No opera |

Si todo pasa: agrega alertas del plan y **ejecuta** (sección 6).

La **Máquina del tiempo** (`timemachine.py`, 10.000 sesiones) se calcula en cada ruptura y queda en el registro como «a favor» o «en contra», pero **ya no frena compras** (`SIMULACION_FRENA = False`).

### 5.4 Durante la posición
- El **stop** y el **objetivo** viajan en una orden *bracket* que el broker ejecuta solo.
- Una posición a la vez. Sin límite de operaciones por día.
- Si el stop o el objetivo se ejecuta entre dos lecturas, el bot relee la orden y suma el resultado al saldo. Solo la da por cerrada fuera del piloto tras 3 lecturas seguidas sin posición.
- A las **15:55** cierra lo que quede (en cierre anticipado, a las 12:55). Es day trading: compra y vende el mismo día.
- **Si el PC se apaga con una compra abierta**, nadie la vende a las 15:55, y el stop y el objetivo vencen al cierre de la bolsa: queda abierta y sin stop hasta que vuelvas a encender la mesa. Al volver, el bot mira en Alpaca qué pasó: si el stop o el objetivo se ejecutó, suma el resultado al saldo; si sigue abierta, la vende apenas haya bolsa, antes de buscar otra entrada.

### 5.5 Al final del día
Evalúa cada señal del día (tomada o no) con las velas de 5 minutos: qué habría pasado, en R, con la regla "stop primero si una vela toca ambos". Así el registro sirve para juzgar las reglas.

Cuando opera en Alpaca, con todo vendido, el bot avisa **«Resultado de hoy»**: cuánto ganó o perdió cada operación, el total del día y el saldo, también si no operó. Queda guardado en `trader/piloto.json` (`dias`) y se ve en la tarjeta «Resultado por día» de la vista Piloto automático.

### 5.6 Skills que usa en cada operación
En las rupturas de acciones: Escáner, Noticias, Analista, Entrada, Salida, Alertas, Presupuesto, Riesgo y Broker (`ticket.py fill` para anotar ejecuciones). En la del Nasdaq: Salida, Alertas, Presupuesto, Riesgo y Broker (no hay acciones que escanear ni noticias de empresas). La **Máquina del tiempo** solo informa. **Congreso** no se usa para decidir (las operaciones se publican hasta 45 días tarde): se consulta en su vista de la app.

### 5.7 Estrategia del Nasdaq (paper automático y cuenta real)
Es la regla publicada por Zarattini, Aziz y Barbon en 2024 («Beat the Market»), con sus números originales, aplicada al Nasdaq y adaptada a compras con US$100. Informe con las fuentes: [`reports/Estrategias de los mejores traders.md`](reports/Estrategias%20de%20los%20mejores%20traders.md).

1. **Cada media hora**, de 10:00 a 15:30 de Nueva York, mira el QQQ (fondo del Nasdaq 100).
2. **Zona de ruido:** cuánto se aleja normalmente el QQQ de su apertura a esa misma hora, en promedio de las últimas 14 sesiones completas. La banda alta parte del mayor entre la apertura de hoy y el cierre de ayer; la baja, del menor.
3. **Señal de subida** si el precio supera la banda alta y el precio medio del día (VWAP): compra **TQQQ**, que sube el triple que el Nasdaq en el día.
4. **Señal de bajada** si pierde la banda baja y el VWAP: compra **SQQQ**, que sube cuando el Nasdaq baja, el triple. Nunca vende en corto ni usa margen.
5. **Vende** en la primera revisión en que la señal termina o se da vuelta, o a las 15:55. Si se da vuelta, compra el otro fondo.
6. **Protección:** orden bracket con stop a 3 % (o más cerca, para no pasar tu pérdida máxima) y objetivo muy lejano (5R). Presupuesto y Riesgo revisan cada compra, igual que en las acciones.
7. **Límites:** cada fondo se compra una vez al día (la regla de duplicados de Riesgo no permite repetirlo); no compra si pasaron 5 minutos de la revisión; si Yahoo falla, reintenta y avisa; los días de cierre anticipado descansa. Comparte con las acciones la única posición a la vez y los US$5 de pérdida máxima diaria.

En «Las dos», la revisión del Nasdaq va primero; si hay una acción comprada en ese momento, esa revisión no compra. TQQQ y SQQQ están hechos para durar un día: mantenerlos más tiempo los desvía de lo que prometen ([FINRA](https://www.finra.org/investors/insights/lowdown-leveraged-and-inverse-exchange-traded-products)). El bot siempre los vende el mismo día.

---

## 6. Modos de ejecución

| | Manual | **Paper automático** | **Cuenta real** |
|---|---|---|---|
| Cuando hay señal | Aviso "ENTRA AHORA" con sonido y notificación | Compra sola en la cuenta paper | Aviso con sonido y tarjeta "¿Compras…?" |
| Quién envía la orden | Tú, con `/trader-broker` en Claude (tu "sí" + *Allow once*) | El bot, directo a Alpaca **paper** | El bot, **solo después de tu clic** en esa señal |
| Si no respondes | Vence a los 10 minutos | No aplica | Vence: 10 minutos en acciones, 5 desde la marca en el Nasdaq. No se compra nada |
| Seguimiento | Por precio de Yahoo; botón "Ya entré" / "Ya cerré" | Por la orden real en Alpaca (ejecuciones, piernas del bracket) | Igual que en paper |
| Cierre 15:55 | Aviso "CIERRA AHORA" con el ticket listo | Cancela stop y objetivo y vende a mercado solo | Igual que en paper |
| Encendido automático | Sí, si lo marcas | Sí, si lo marcas | Nunca |
| Carpeta de trabajo | `trader/` | `trader/` | `real/trader/` |

Los dos primeros se eligen en la app. La cuenta real se activa fuera de ella, con `python instalar.py real` ([INSTALACION.md, parte 6](INSTALACION.md#6-operar-con-dinero-real-opcional)), y se lee al abrir la mesa: cambiar el `.env` no pasa a dinero real un bot que ya está corriendo.

**Con la cuenta real**, entre la señal y tu clic pasan minutos. Por eso, antes de enviar la orden el bot comprueba otra vez que no tengas ya esa acción, que el precio siga entre el stop y +0,5R, y que la compra quepa en su saldo (`_freno_real` en `app/piloto.py`). Al vender indica la cantidad exacta que compró, así que no toca acciones tuyas.

Cuando el bot opera en Alpaca también hay un botón **"Cerrar posición ahora"**.

---

## 7. Vida del bot

- Nace con tu monto (por ejemplo **US$100**) al encender el piloto en paper automático o en la cuenta real. Cada cuenta tiene la suya. Si cambias el monto, empieza una vida nueva.
- Cada venta suma o resta su **resultado real** (precios de ejecución de Alpaca, con costos).
- **Interés compuesto**: el presupuesto de cada operación es el saldo actual del bot (`budget` en `config.json` se actualiza solo).
- **Muere** si el saldo baja de la **línea de muerte** (el 95 % del monto inicial; con US$100, US$95): se apaga, avisa con sonido y notificación, y **no vuelve a operar** (aunque esté el encendido automático) hasta que pulses **Revivir**. Las vidas pasadas quedan guardadas.
- La línea se cambia en la tarjeta "Vida del bot".
- El saldo de la cuenta de Alpaca **no cuenta**: el que importa es el del bot.

---

## 8. Reglas actuales (config.json)

| Regla | Valor | Notas |
|---|---|---|
| `budget` | 100 | Cuando opera en Alpaca lo actualiza el piloto con el saldo del bot |
| `cash_buffer_pct` | 0 | Sin reserva: usa todo el saldo |
| `max_position_pct` | 100 | Posición máxima = 100 % del saldo |
| `max_loss_per_trade_usd` | 2,50 | Pérdida máxima si se toca el stop |
| `max_daily_loss_usd` | 5 | Suma de pérdidas máximas de las entradas del día |
| `max_trades_per_day` | 100 | En la práctica sin límite |
| `max_orders_per_day` | 1000 | En la práctica sin límite |
| `min_reward_risk` | 1,0 | El objetivo es 1R y el plan se arma con el precio actual, así que se cumple justo |
| `require_stop` | true | Toda entrada necesita stop |
| `no_entries_before` / `no_entries_after` | 09:45 / 15:30 | Hora de Nueva York |
| `flat_by` | 15:55 | Cierre de todo |
| `paper` | true | **Fijo**: la app no lo cambia. En `real/trader/config.json` es `false` |
| `allow_margin` / `allow_short` / `allow_options` | false | **Fijos**: la app no los cambia |
| `sec_user_agent` | configurado | Lo usan Noticias (8-K) y Analista en cada consulta a la SEC |

Constantes de la estrategia del Nasdaq (`app/piloto.py`): `NQ_DIAS` 14 sesiones, `NQ_PASO` 30 minutos, `NQ_STOP` 3 %, `NQ_OBJETIVO` 5R, `NQ_TARDE_MIN` 5 minutos, `NQ_COSTO` 0,02 % por lado.

Constantes del piloto (`app/piloto.py`): objetivo 1R, simulación solo informativa, no persigue más de 0,5R, resultados recientes ≤ 3 días, lista de 8, 15 candidatas a noticias, mínimo 3 acciones, señal sin respuesta vence a los 10 min, ruptura vieja >15 min, amplitud ≥ 55 % de 400 acciones, línea de muerte 95 % del monto, costo estimado 0,10 % por lado.

---

## 9. Seguridad

Qué es privado, cómo se protege y qué hacer si se escapa una clave está en [SECURITY.md](SECURITY.md). Lo que aplica el código:

- **Compras automáticas solo con dinero ficticio.** `alpaca_paper.py` tiene fija la dirección `https://paper-api.alpaca.markets`; Alpaca rechaza ahí las claves reales. La única otra dirección aceptada es un simulador local (`127.0.0.1`) para pruebas.
- **Dinero real, en un solo archivo y con cuatro permisos.** `alpaca_real.py` es el único que conoce `https://api.alpaca.markets` y no arranca si falta `ALPACA_ENTORNO=real`, las claves reales (con otros nombres que las de prueba), `ACEPTO_OPERAR_CON_DINERO_REAL=SI` o `"paper": false` en `real/trader/config.json`.
- **Claves**: en el archivo `.env`, que git ignora, o en variables de entorno con los mismos nombres (si están en los dos lados, mandan las variables). No se imprimen, no van a la bitácora y no se pasan a los programas de las skills (`entorno.para_procesos`). Si la carpeta está en OneDrive u otra nube, usa las variables de Windows o muévela.
- **Interruptores fijos**: la app no cambia `paper`, `allow_margin`, `allow_short`, `allow_options` ni `fractional`.
- **Un solo piloto**: el candado `piloto.lock` impide que dos pilotos operen a la vez (por ejemplo, el `.bat` y otra ventana). Si la ventana dueña se cierra, el candado se libera solo.
- **Servidor local**: solo escucha en `127.0.0.1`, exige un token por sesión y revisa el encabezado `Host`. Solo ejecuta una lista cerrada de comandos con argumentos validados.
- **Límites de pérdida y línea de muerte** siempre activos.
- **La vista previa en Claude** usa `--sin-auto`: nunca enciende el piloto sola.

---

## 10. Datos y fuentes

| Dato | Fuente | Notas |
|---|---|---|
| Velas de 5 min y diarias | Yahoo Finance (gratis, no oficial) | Con retraso; ~60 días de velas de 5 min |
| Lista de acciones | Nasdaq Trader | Sin ETF, warrants ni preferentes |
| Titulares | Yahoo Finance (RSS) | Solo los actuales: no hay histórico |
| Reportes 8-K | SEC EDGAR | Requiere tu contacto en `sec_user_agent` |
| Amplitud | Alpaca, API de datos, feed IEX gratuito | Solo lectura; 400 acciones en ~3 s |
| Órdenes y posiciones | Alpaca, cuenta de prueba o real | La que diga `ALPACA_ENTORNO` |
| Calendario NYSE | Skills (2026 y 2027) | Feriados y cierres anticipados |

---

## 11. Costos de ejecución

- **Comisión**: Alpaca no cobra comisión por acciones de EE. UU. Las tasas regulatorias de las ventas son fracciones de centavo en estos montos.
- **Costo real**: spread y deslizamiento. Los backtests usan **0,10 % por lado**.
- **En vivo**, el bot registra:
  - costo estimado de cada señal (en US$ y en R);
  - cuánto pagó de más al comprar frente al precio del plan;
  - cuánto recibió de menos al vender frente al stop u objetivo;
  - el total de costos en el registro.
- **No** se usan los costos para decidir: lo probamos y empeoró el resultado (sección 13).

---

## 12. Resultados de las pruebas

Operaciones hipotéticas con US$100 y datos reales, costos de 0,10 % por lado, sin los filtros de Noticias ni Analista (no hay titulares históricos) y sin las acciones que ya salieron de la bolsa.

### 12.1 Resultados vigentes (25 de diciembre de 2026)
Un año que no se usó para elegir las reglas (29 sep 2025 – 14 oct 2026, 263 sesiones, datos de Alpaca) y los meses recientes (29 oct – 23 dic 2026, 38 sesiones, datos de Yahoo). Cada lista se arma con el volumen del día **anterior**. Resultado con US$100 fijos por operación, sin línea de muerte:

| Estrategia | Año: operaciones | Año: resultado | Recientes: operaciones | Recientes: resultado |
|---|---|---|---|---|
| Reglas antiguas (2R, Máquina del tiempo bloquea) | 75 | **−US$24,01** | 13 | −US$5,59 |
| Reglas antiguas con lista de 15 | 116 | −US$41,47 | 21 | +US$0,73 |
| Lista de 15, sin Máquina del tiempo | 198 | −US$31,81 | 29 | −US$2,93 |
| 220 acciones y 7 tipos de movimiento, 5 posiciones, 2R | 1.265 | −US$56,32 | 282 (48 sesiones) | −US$11,88 |
| Acciones que abren ≥ 4 % arriba (noticias), 3R | 134 | −US$49,19 | 23 (48 sesiones) | −US$5,80 |
| **Rupturas en uso: 8 acciones, 1R, sin bloqueo de la Máquina del tiempo** | **187** | **+US$13,73** | **27** | **−US$3,07** |

**Lectura honesta:** la de rupturas en uso es la menos mala de más de 20 combinaciones probadas con acciones, no una que se haya demostrado ganadora.
- Sin sus 3 mejores operaciones, el año queda en +US$4,80 (antes de rehacer el plan con el precio actual medía +US$9,91 y +US$0,97).
- Con saldo compuesto y línea de muerte, el año termina en US$111,58, pero empezando el 29 de octubre el bot habría muerto el 17 de diciembre (US$94,72).
- En el año, las compras que la Máquina del tiempo aprobaba perdieron 0,39 % en promedio y las que rechazaba, 0,21 %: no servía como filtro.
- Medidos unos 46.000 movimientos de 7 tipos, antes de costos ganan y pierden casi lo mismo: operar más, por sí solo, resta.
- Referencia: el SPY subió 16,0 % en ese año y bajó 4,6 % entre el 15 de octubre y el 23 de diciembre.

#### La estrategia del Nasdaq, 2016 a 2026
Con US$100, acciones enteras a precios de hoy (1 TQQQ o 2 SQQQ), stop de 3 % y costo de 0,02 % por lado. Se repite con `python app/pruebas/backtest_nasdaq.py`, que usa la misma función que el piloto (`senal_de`):

| Período | Operaciones | Resultado | Por año | Peor caída |
|---|---|---|---|---|
| 2016 a mayo de 2024 (antes de publicarse la regla) | 1.232 (3,0 por semana) | +US$113,45 | +US$13,78 | −US$15,21 |
| Mayo de 2024 a diciembre de 2026 (después) | 377 (2,9 por semana) | +US$27,13 | +US$10,39 | −US$11,79 |

Por año: 2016 −1,1 · 2017 +8,8 · 2018 +56,3 · 2019 +0,5 · 2020 +2,2 · 2021 +15,4 · 2022 +18,1 · 2023 +7,0 · 2024 +21,4 · 2025 +1,3 · 2026 +10,8.

- **A favor:** gana en 10 de 11 años y en ambos períodos; casi todos los ajustes vecinos (7 a 30 sesiones, bandas de 0,8 a 1,5, cada 60 minutos) también ganan; con la dirección elegida al azar, el resultado posterior a la publicación solo se iguala el 2,5 % de las veces.
- **En contra:** 2018 aporta el 40 % de la ganancia. Desde que se publicó, solo ganan las compras de SQQQ (+US$34,76); las de TQQQ pierden US$7,64, y el resultado de ese período por sí solo no alcanza para descartar la suerte. Revisar cada 15 minutos la deja en cero en ese período, y comprar 5 minutos tarde le quita entre un tercio y la mitad.
- **Costo real:** con las cotizaciones de compra y venta del mercado 25 segundos después de cada señal, las últimas 70 operaciones dan +US$16,90; la simulación, +US$13,81.
- **Se eligió el Nasdaq sabiendo** que otras pruebas independientes ya decían que ahí seguía funcionando y en el S&P 500 no: parte del resultado puede venir de esa elección.
- Gana solo el 39 % de las veces: US$1,06 cuando gana y US$0,52 cuando pierde, en promedio. Hubo una racha de 11 pérdidas seguidas.

**Sola o con las acciones** (311 sesiones, 29 sep 2025 – 23 dic 2026, una posición a la vez):

| Opción | Operaciones por semana | Resultado | Baja de US$95 en 8 semanas |
|---|---|---|---|
| **Solo Nasdaq** | 2,9 | +US$17,82 | 8 % de las veces |
| Solo acciones | 3,5 | +US$9,39 | 20 % |
| Las dos | 5,4 | +US$23,60 | 18 % |

El resultado de las acciones en ese tramo está inflado: su regla se eligió mirando casi las mismas fechas. La del Nasdaq no.

**Visto por día** (las mismas 311 sesiones, US$100, dinero ficticio). De cada 20 días de bolsa:

| Opción | Gana | Pierde | No opera | Día típico que gana | Día típico que pierde | Promedio por día |
|---|---|---|---|---|---|---|
| **Las dos** | 8 | 8 | 4 | +US$0,78 | −US$0,65 | +US$0,08 |
| Solo Nasdaq | 5 | 7 | 8 | +US$0,64 | −US$0,51 | +US$0,06 |
| Solo acciones | 5 | 5 | 10 | +US$0,87 | −US$1,05 | +US$0,03 |

Con «Las dos», el peor día fue −US$3,29, el mejor +US$6,75, ganó el 52 % de las semanas y tuvo hasta 7 días perdedores seguidos.

Lo que se probó para operar o ganar más días, sin éxito:
- **Vender con ganancias chicas** (Nasdaq, 2016 a 2026): con meta de 0,3 % gana el 76 % de los días que opera, pero el total queda en +US$2,9 en 11 años contra +US$141 sin meta. Pocas pérdidas grandes se comen muchas ganancias chicas.
- **La misma regla en otros mercados:** de ocho, solo Nasdaq y semiconductores ganan en los dos períodos. Sumar semiconductores (SOXL / SOXS) a «Las dos» sube los días que opera de 80 % a 86 %, pero baja el resultado de +US$23,6 a +US$4,2 y sube el riesgo de bajar de US$95 en 8 semanas de 18 % a 41 %.
- **Semiconductores solo si al mediodía no había operado:** 82 % de los días, y esas compras no ganan (−US$3,9 desde mayo de 2024).
- **Arriesgar menos por operación** (US$1,50 en vez de US$2,50): el riesgo de muerte baja de 18 % a 12 %, pero el resultado baja de +US$23,6 a +US$6,8.

### 12.2 Historial de experimentos (anteriores al 25 de diciembre)
> **No uses estos números para decidir.** `backtest_bot.py` ordena las listas de días pasados con el volumen del día de la descarga, un dato que el bot no tenía. El período 22 oct – 18 dic daba US$112,74 con datos bajados hacia el 18 de diciembre y da **US$99,06** con datos del 25 de diciembre, con las mismas reglas. Los resultados de esta tabla y de las secciones 12.3 y 12.6 tienen ese problema o no se han vuelto a comprobar.

| Experimento | Resultado | Conclusión |
|---|---|---|
| Semana 14–18 dic, bot original | US$100 → US$99,28 | Punto de partida |
| 13 variantes intradía (40 sesiones, sin costos) | bot original +2,56R; mejor variante +9,14R | Mejor: **filtro de mercado** (positivo en ambas mitades) |
| Versión realista de una semana (costos, todas las acciones) | bot actual US$100,67; variantes US$96,21 a US$98,26 | Vigilar más acciones o 2 posiciones a la vez **empeora** |
| 10 estrategias de varios días (127 sesiones, jun – dic) | todas mueren bajo US$95 (comprar y mantener el SPY: US$94,30) | Descartadas |
| Cortos y fondo inverso SH (sin amplitud) | +US$1,77 / +US$0,50; en otra medición −US$1,23 / +US$1,00 | Mejora mínima o negativa |
| "Stocks in Play" (Zarattini, Barbon y Aziz, 2024) | pierde con costos | Descartada |
| **Sensor de amplitud** (≥55 %) | US$103,84 → **US$107,48** | Adoptado |
| Volatilidad y autoevaluación | sin cambio | No adoptados (con US$100 no actúan) |
| Todo el saldo, luego con interés compuesto (último mes) | US$106,44 → US$107,64 → **US$108,22** | Adoptado |
| Sin límite de operaciones | sin cambio | Adoptado (nunca se alcanzaba) |
| Sin límites de pérdida | sin cambio | **No** adoptado (son un seguro gratuito) |
| Subida + bajada (cortos con amplitud), 2 meses | US$112,74 → **US$120,30** | Pendiente: solo paper (con dinero real exige ~US$2.000 de margen) |
| Margen 2x / 4x con límites | US$135,14 / US$137,07 | No adoptado todavía |
| Margen 4x sin límites | US$203,55, pero una operación perdió US$18,15 | **Rechazado** (sobrevivió por suerte en el orden) |
| Fondos 3x (TQQQ/SQQQ) | US$99,13 | Descartado |
| Descontar costos al decidir | US$112,74 → US$104,75 | **Rechazado** |
| **Último mes ejecutando las 11 skills reales** (con noticias) | US$100 → **US$106,20** (10 operaciones, 6 ganadoras) | Referencia más realista |

### 12.3 Ejemplo de un día: BB, 1 de diciembre de 2026 (reglas antiguas)
Rango 9,50–9,70 → ruptura 11:25 a 9,72 → SPY a favor y amplitud 61 % → simulación +0,20R → stop 9,60 y objetivo 9,96 → plano casi 3 horas → objetivo a las 15:50.

- Bot de entonces (solo al alza, saldo de ese día US$105,28): **10 acciones (~US$97) → +US$2,25**.
- Variante con cortos (más saldo ese día, US$111,09): 11 acciones (~US$107) → +US$2,48. Es la versión que se mostró en el chat con el gráfico.

### 12.4 Limitaciones de las pruebas
- Pocas operaciones (10 a 24): una racha de suerte puede explicar parte del resultado.
- Las reglas se eligieron mirando estos mismos meses: con datos nuevos lo normal es un resultado menor.
- Velas de 5 minutos: no se sabe el orden exacto dentro de cada vela.
- Lista de acciones actual (sesgo de supervivencia). En `backtest_bot.py`, además, volumen del día de la descarga para armar las listas (ver 12.2); la medición de 12.1 no tiene ese problema.
- Los scripts de la medición de las acciones en 12.1 no quedaron en esta carpeta; el del Nasdaq sí (`app/pruebas/backtest_nasdaq.py`).
- Sin filtro de noticias en `backtest_bot.py` (la simulación con skills sí lo usa, pero Yahoo solo guarda los titulares más recientes de cada acción).

### 12.5 Cómo repetir el backtest
```
python app/pruebas/backtest_bot.py 40
```
La primera vez descarga ~1 GB en `%LOCALAPPDATA%\mesa-de-trading\cache` (fuera de esta carpeta) y tarda 30 a 40 minutos. Muestra el bot actual y la variante con cortos, con el sesgo de volumen explicado en 12.2.

### 12.6 Simulación con las skills reales
```
python app/pruebas/simular_con_skills.py 22
```
En vez de reproducir las reglas en Python, **cada decisión llama al script de su skill** con el reloj puesto en ese día y hora (`--now`), igual que el piloto: escáner diario, noticias (48 h previas), entrada (dónde y cuándo rompió), filtros de mercado y amplitud, salida, Máquina del tiempo, presupuesto con **todo el saldo** (el `budget` se actualiza tras cada venta), riesgo, alertas y broker (ticket, ejecución y cierre). La orden se simula con las velas de 5 minutos. Trabaja en una copia de `trader/` dentro de la caché, sin tocar los archivos del bot. Necesita la caché de `backtest_bot.py` y tarda unos 20 a 30 minutos.

Resultado con las reglas antiguas, último mes (17 nov – 18 dic 2026): **US$100 → US$106,20**, 10 operaciones (6 ganadoras), saldo mínimo US$100,00, unas 470 llamadas a skills. Es menos que el backtest en Python (US$108,22) porque aquí sí actúa el filtro de noticias (evitó una pérdida en IONS, pero también descartó MDA, que ganó US$2,40) y la Máquina del tiempo tiene menos historia para los días más antiguos (Yahoo guarda solo 60 días de velas de 5 minutos).

---

## 13. Decisiones tomadas y por qué

1. **Ruptura del rango de apertura de 15 minutos, solo al alza**: es la estrategia que traen las skills; el filtro de mercado fue lo que más la mejoró.
2. **Filtro de mercado (SPY)** y **sensor de amplitud (≥55 %)**: las dos únicas adaptaciones que mejoraron de forma pareja en ambas mitades. Los umbrales se fijaron antes de ver los resultados.
3. **Filtro de noticias sobre titulares propios**: el filtro inicial descartaba acciones por titulares de otras empresas.
4. **Máquina del tiempo solo informativa** (desde el 25-12-2026; antes bloqueaba compras): en un año de datos, lo que aprobaba perdió más que lo que rechazaba. Se sigue anotando para medirla en vivo.
5. **Todo el saldo e interés compuesto**: pedido por el usuario; mejoró el último mes.
6. **Sin límite de operaciones**: pedido por el usuario; nunca se alcanzaba.
7. **Límites de pérdida conservados**: no frenaron ninguna ganancia y protegen ante saltos de precio.
8. **Línea de muerte en US$95**: elegida por el usuario frente a US$100, con la que el bot habría muerto el segundo día de las pruebas.
9. **Sin descuento de costos al decidir**: empeoró el backtest. Los costos se registran y se muestran.
10. **Sin cortos todavía**: las skills los rechazan a propósito y con dinero real no se pueden hacer con US$100.
11. **Sin apalancamiento todavía**: primero validar 1x en paper.
12. **Ejecución automática solo en paper**: nunca dinero real sin un "sí" humano por orden.
13. **Objetivo 1R** (desde el 25-12-2026; antes 2R): elegido por el usuario para probar en paper, porque opera más del doble y fue la menos mala de las variantes. No está demostrado que gane.
14. **Plan con el precio actual**: Presupuesto y Riesgo miden desde el precio más alto; con 1R, un centavo de subida habría bloqueado la compra. En vez de bajar `min_reward_risk`, el plan se rehace con el precio actual, y si ya subió más de 0,5R no se persigue.
15. **Analista conectada**: solo descarta empresas con resultados de hace 3 días o menos. Comprar saltos por noticias perdió en las pruebas.
16. **Ni más acciones ni más movimientos**: vigilar 15, 25 o 220 acciones, repetir rupturas o abrir varias posiciones empeoró el año.
17. **Estrategia del Nasdaq** (desde el 25-12-2026): pedida por el usuario («la que usan los mejores»). De las reglas publicadas que se pueden hacer en el día, fue la única que siguió ganando después de costos. Se dejaron los números originales del estudio, sin ajustarlos a los datos.
18. **SQQQ en vez de vender en corto**: permite ganar en las bajadas solo comprando, sin margen y con pérdida limitada a lo invertido.
19. **Los campeones mantienen días o semanas**: su estilo no se copió porque este bot cierra todo en el día (ver el informe).
20. **«Las dos» por defecto**: el usuario quiere que el bot opere a diario, y es la opción que más días opera (4 de cada 5) sin empeorar el resultado.
21. **Sin operaciones forzadas**: los días sin señal no se inventa una compra; en las pruebas, llenarlos no ganaba.
22. **Cuenta real con un clic por compra** (desde el 25-12-2026): aplica la decisión 12. Lo automático es vender, porque ahí esperar cuesta dinero. La ventaja de estas estrategias no está demostrada y el repositorio es público: comprar solo con dinero de cualquiera sería imprudente.
23. **Carpetas y claves separadas por cuenta**: un saldo ficticio nunca se confunde con uno real, y una clave de prueba no sirve en la real ni al revés.
24. **PostgreSQL en Docker para instalaciones nuevas**: es liviano, funciona en Windows, Mac (Intel y Apple) y Linux, y no pide aceptar una licencia. SQL Server sigue disponible para quien ya lo use: su imagen de Docker no admite procesadores ARM.
25. **Se habla con la base por su propio cliente** (`psql` dentro del contenedor, `sqlcmd` en Windows): así la mesa sigue sin instalar paquetes.

---

## 14. Próximos pasos y cómo evaluar el bot

**Plan:** dejar el bot en paper **8 semanas sin cambiar reglas**, desde el lunes 28 de diciembre de 2026 (unas 30 operaciones), y detenerlo si el saldo baja de US$95.

**Criterios fijados de antemano:**

| Criterio | Para seguir adelante |
|---|---|
| ¿Sigue vivo? | Sí, nunca bajó de US$95 |
| Operaciones | Al menos 30 a 40 |
| Resultado | Positivo después de costos |
| ¿Se parece al backtest? | Gana en más de la mitad de las operaciones (en el año de prueba, 56 %) |
| Ejecución | Sin órdenes fallidas ni costos reales muy por encima de 0,10 % por lado |

**Si cumple**, opciones a probar después, de a una y en paper:
1. Seguir en paper hasta juntar más operaciones: 30 no bastan para distinguir una ventaja de la suerte.
2. Backtest de varios años con la API de datos de Alpaca.
3. Cortos o margen: sus resultados anteriores (US$120,30 y US$135,14) salieron del backtest con sesgo y habría que medirlos de nuevo.

**Si no cumple**, se detiene. Antes de pasar a dinero real, consulta a un asesor financiero.

---

## 15. Solución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| "No hay conexión con el servidor local" | La ventana negra se cerró, o es una pestaña de una prueba vieja | Abre el `.bat` y recarga. En el panel de Claude, la pestaña debe decir `localhost:8765` |
| "Falta el token de la app: recarga la página" | El servidor se reinició | Recarga la página |
| "Ya hay un piloto encendido en otra ventana" | Hay otra mesa abierta | Cierra la otra ventana negra |
| "Alpaca rechazó tus claves" | Claves de la otra cuenta, mal copiadas o reemplazadas por un par nuevo | `python instalar.py claves` (o `python instalar.py real` para la cuenta real) |
| "La cuenta real está bloqueada" | Falta uno de los cuatro permisos | El mismo mensaje dice cuál. Lo más simple: `python instalar.py real` |
| "Tu cuenta real tiene US$… en efectivo" | El monto del bot es mayor que tu efectivo | Escribe un monto menor o deposita más |
| "Esa señal ya no está vigente" | Respondiste después de que venciera | No se compró nada. Espera la siguiente |
| "Nasdaq: no pude leer la señal" | Yahoo no respondió o falta una vela | Reintenta solo durante 5 minutos; si no llega, espera la próxima media hora. Una compra abierta sigue con su stop |
| "El presupuesto no la permite" en TQQQ o SQQQ | Una acción del fondo cuesta más que el saldo | Normal: ese día no la compra |
| Amplitud: "no pude medir" | Problema de red o de Alpaca | El bot no opera mientras tanto; se recupera solo al minuto siguiente |
| "Sin candidatas" | Ninguna acción pasó los filtros | Normal; vuelve a preparar la lista la sesión siguiente |
| El bot no opera en todo el día | Mercado débil o disparejo | Normal: en el backtest no operó en más de la mitad de los días |
| La base de datos no se actualiza | Docker (o SQL Server) está apagado, o el piloto está apagado | Mira si la ventana negra dice «[revisor] No pude copiar…». Para copiar una vez a mano: `python app/base_sql.py` |
| "El bot murió" | El saldo bajó de su línea de muerte | Revisa el registro; si decides seguir, pulsa **Revivir** |
| El computador se suspendió | — | El piloto se detiene; ajusta la energía de Windows para no suspender en horario de bolsa |

---

## 16. Para desarrolladores

**Servidor** (`app/servidor.py`):
```
python app/servidor.py [--puerto 8765] [--no-abrir] [--sin-auto] [--reloj-prueba "AAAA-MM-DD HH:MM" --velocidad N]
```
- `--sin-auto`: no enciende el piloto solo (lo usa la vista previa de Claude).
- `--reloj-prueba` / `--velocidad`: el piloto usa un reloj de Nueva York simulado (para ensayar días pasados); en ese modo no mide la amplitud.

**Instalador** (`instalar.py`): sin argumentos instala; `revisar`, `claves`, `base`, `real` y `prueba` hacen solo eso.

**API** (todas exigen el encabezado `X-Mesa-Token`):

| Ruta | Método | Qué hace |
|---|---|---|
| `/api/estado` | GET | Lee los archivos de `trader/` |
| `/api/ejecutar` | POST | Ejecuta una acción permitida de una skill (`{skill, accion, params}`) |
| `/api/trabajo`, `/api/detener` | GET / POST | Sigue o detiene una ejecución |
| `/api/velas` | GET | Velas de Yahoo para los gráficos |
| `/api/config` | POST | Cambia reglas (no los interruptores fijos) |
| `/api/piloto` | GET | Estado del piloto |
| `/api/piloto/iniciar`, `/detener`, `/auto`, `/modo` | POST | Control del piloto |
| `/api/piloto/estrategia` | POST | `ambas`, `nasdaq` o `acciones` |
| `/api/piloto/responder` | POST | `entre`, `no_entre`, `cerre` (modo manual); `comprar` con el `id` de la señal (cuenta real) |
| `/api/piloto/cerrar_ahora`, `/revivir`, `/linea` | POST | Cuando opera en Alpaca, y vida del bot |

**Antes de cambiar algo en `piloto.py` o en los conectores**, corre `python app/pruebas/probar_ordenes.py`. Usa un Alpaca falso en tu equipo: no necesita claves, internet ni que la bolsa esté abierta. Con `MESA_ALPACA_BASE_PRUEBA=http://127.0.0.1:PUERTO` puedes apuntar toda la mesa a un simulador propio.

**Pruebas hechas durante el desarrollo**: ensayos de días completos con el reloj simulado; un Alpaca simulado local para compra, stop, cierre a las 15:55 y costos; consultas reales de solo lectura a la API de datos de Alpaca; candado de un solo piloto; validaciones del servidor (token, host, comandos no permitidos, interruptores fijos).

---

## 17. Glosario

| Término | Significado |
|---|---|
| **Rango de apertura** | Máximo y mínimo de los primeros 15 minutos (9:30–9:45 NY) |
| **Ruptura** | Una vela que cierra fuera del rango |
| **Stop** | Precio al que se vende para cortar la pérdida |
| **Objetivo** | Precio al que se vende con ganancia |
| **R** | Lo que se arriesga por acción (entrada − stop). 2R = ganar el doble de lo arriesgado |
| **Bracket** | Orden de compra con stop y objetivo incluidos; el broker vende sola al tocar uno |
| **Paper** | Cuenta de prueba (también llamada *sandbox*) con dinero ficticio y precios reales |
| **Real** | Cuenta de Alpaca con tu dinero |
| **Amplitud** | Qué parte del mercado sube: % de las 400 acciones más negociadas sobre su apertura |
| **SPY** | Fondo que sigue al S&P 500; se usa como termómetro del mercado |
| **Spread / deslizamiento** | Diferencia entre el precio visto y el de ejecución: el costo real de operar |
| **Corto** | Vender primero y recomprar después: gana si el precio baja |
| **Apalancamiento (2x, 4x)** | Operar con dinero prestado por el broker: multiplica ganancias y pérdidas |
| **Backtest** | Repetir las reglas con datos pasados para ver qué habría pasado |
| **QQQ / TQQQ / SQQQ** | Fondos del Nasdaq 100: normal, el triple a favor en el día y el triple en contra en el día |
| **VWAP** | Precio medio del día, ponderado por volumen |
| **Zona de ruido** | Lo que el precio se mueve normalmente desde la apertura a cada hora; solo se opera fuera de ella |
| **Línea de muerte** | Saldo bajo el cual el bot se apaga solo (95 % del monto inicial; se puede cambiar) |
