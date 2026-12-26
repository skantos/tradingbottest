# Mesa de trading

Un bot de day trading para acciones de Estados Unidos que corre en tu computador, con una interfaz en español, tu propia cuenta de [Alpaca](https://alpaca.markets) y una base de datos local. Empieza con **dinero ficticio**; el dinero real es opcional y pide tu confirmación en cada compra.

![Piloto automático en la cuenta de prueba](docs/piloto.jpg)

> **Aviso.** Es un proyecto educativo, sin garantía, y no es asesoría de inversión. Con dinero real puedes perder lo que pongas.

## Empieza en 5 pasos

Necesitas Python 3.9 o más nuevo. Docker es opcional, para la base de datos.

1. **Crea tu cuenta de prueba** en [app.alpaca.markets/signup](https://app.alpaca.markets/signup). Es gratis y solo pide un correo. En «Paper Trading» → API Keys genera tu Key y tu Secret.
2. **Descarga la mesa** en una carpeta que no se sincronice con la nube:

   ```bash
   git clone https://github.com/skantos/tradingbottest.git mesa-de-trading
   cd mesa-de-trading
   ```

3. **Instala:** doble clic en `Instalar.bat` (Windows) o `python3 instalar.py` (Mac y Linux). Te pide las claves, las prueba y las guarda en tu `.env`, que nunca se sube.
4. **Abre la mesa:** doble clic en `Abrir mesa de trading.bat` o `python3 app/servidor.py`.
5. **Enciende el bot:** Piloto automático → tu monto → Paper automático (Alpaca) → Iniciar piloto.

La **[guía de instalación completa](INSTALACION.md)** explica cada paso, las credenciales, la base de datos, cómo pasar a dinero real y cómo resolver problemas.

## Qué hace

- **Dos estrategias.** Rupturas del rango de apertura en 8 acciones que elige cada mañana entre unas 6.000, y momentum del Nasdaq (compra TQQQ si sube con fuerza o SQQQ si baja).
- **Todo se cierra el mismo día.** Cada compra lleva su stop y su objetivo, y a las 15:55 de Nueva York vende lo que quede.
- **Límites de pérdida** por operación y por día. Además, el bot se apaga solo si pierde el 5 % de su saldo.
- **Resultado diario.** Al cierre te dice cuánto ganó o perdió, también si no operó.
- **Historial en tu equipo.** Archivos locales y, si quieres, un PostgreSQL en Docker para consultarlo.

## Qué resultados esperar

En pruebas con datos históricos y US$100, de cada 20 días ganó 8, perdió 8 y no operó 4. Un día ganador típico deja US$0,78 y uno perdedor quita US$0,65. **Ninguna estrategia gana todos los días**, y lo que funcionó antes puede dejar de funcionar. Los números, con sus límites, están en [DOCUMENTACION.md](DOCUMENTACION.md#12-resultados-de-las-pruebas).

## Prueba o dinero real

| | Cuenta de prueba (`paper`) | Cuenta real (`real`) |
|---|---|---|
| Dinero | Ficticio | Tuyo |
| Compras | Automáticas | Cada una espera tu clic |
| Ventas | Automáticas | Automáticas |
| Cómo se activa | Es la normal | `python instalar.py real`, con aceptación escrita |

## Documentación

| | |
|---|---|
| [INSTALACION.md](INSTALACION.md) | Instalación paso a paso, credenciales y solución de problemas |
| [LEEME.md](LEEME.md) | Manual de uso |
| [DOCUMENTACION.md](DOCUMENTACION.md) | Cómo decide el bot, reglas, pruebas y decisiones |
| [SECURITY.md](SECURITY.md) | Qué es privado, cómo se protege y qué hacer si se escapa una clave |
| [Informe de estrategias](reports/Estrategias%20de%20los%20mejores%20traders.md) | De dónde sale la estrategia del Nasdaq, con sus fuentes |

## Créditos y licencia

Las 11 skills de `.claude/skills/` y `.agents/skills/` son de **Jake Schincariol** ([day-trader-skill](https://github.com/Jakeschincariol/day-trader-skill)), con licencia [MIT](LICENSE). La estrategia del Nasdaq aplica las reglas publicadas por Zarattini, Aziz y Barbon en «Beat the Market» (2024).
