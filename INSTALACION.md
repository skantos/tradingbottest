# Guía de instalación

De cero a tener la mesa funcionando en tu computador. Al terminar vas a tener un bot que opera acciones de Estados Unidos en tu propia cuenta de Alpaca, primero con **dinero ficticio**, y una base de datos local con todo lo que hizo.

> **Lee esto primero.** Es un programa gratuito, sin garantía, y no es asesoría de inversión. En las pruebas con datos históricos, de cada 20 días el bot ganó 8, perdió 8 y no operó 4. Con dinero real puedes perder lo que pongas. Empieza siempre con la cuenta de prueba.

## Contenido

1. [Qué necesitas](#1-qué-necesitas)
2. [Qué credenciales necesitas](#2-qué-credenciales-necesitas)
3. [Instala los programas](#3-instala-los-programas)
4. [Descarga la mesa](#4-descarga-la-mesa)
5. [Crea tu cuenta de prueba, instala y opera](#5-crea-tu-cuenta-de-prueba-instala-y-opera)
6. [Operar con dinero real (opcional)](#6-operar-con-dinero-real-opcional)
7. [La base de datos local](#7-la-base-de-datos-local)
8. [Comprobar que todo está bien](#8-comprobar-que-todo-está-bien)
9. [Llevar tu bot a otro computador](#9-llevar-tu-bot-a-otro-computador)
10. [Actualizar y desinstalar](#10-actualizar-y-desinstalar)
11. [Problemas frecuentes](#11-problemas-frecuentes)

---

## 1. Qué necesitas

| Qué | ¿Obligatorio? | Detalle |
|---|---|---|
| Un computador con Windows 10 u 11, Mac o Linux | Sí | Tiene que estar **encendido y con internet** mientras abre la bolsa: de 9:30 a 16:00 de Nueva York, de lunes a viernes. Si se suspende, el bot se detiene |
| Python 3.9 o más nuevo | Sí | Gratis. No hay que instalar ningún paquete adicional |
| Una cuenta de Alpaca | Sí | Gratis. La de prueba se abre con un correo, desde cualquier país |
| Docker Desktop | No | Solo para la base de datos local. Sin él, el bot funciona igual y guarda su historial en archivos |
| Git | No | Solo facilita descargar y actualizar |
| Claude Code | No | Solo si además quieres usar las 11 skills conversando. La mesa no lo necesita |

Está probada en Windows 11 y en Linux (Python 3.11). En Mac usa los mismos comandos que Linux, pero no la hemos probado ahí.

## 2. Qué credenciales necesitas

| Credencial | ¿Obligatoria? | Para qué sirve | De dónde sale | Dónde se guarda |
|---|---|---|---|---|
| **Key y Secret de la cuenta de prueba** de Alpaca | Sí, para que el bot opere solo | Comprar y vender con dinero ficticio, y leer precios | Panel de Alpaca, «Paper Trading» → API Keys | `.env` |
| **Key y Secret de la cuenta real** de Alpaca | Solo para dinero real | Comprar y vender con tu dinero | Panel de Alpaca, tu cuenta real → API Keys | `.env` |
| **Nombre y correo para la SEC** | Recomendado | Leer los reportes oficiales de las empresas y descartar las que acaban de publicar resultados. No es una clave: la SEC pide que te identifiques | Los escribes tú | `trader/config.json` |
| **Contraseña de la base de datos** | Solo si usas Docker | Proteger tu base local | La crea el instalador, al azar | `.env` |

No necesitas claves de Yahoo, de la SEC, de GitHub ni de Claude.

**Reglas para cuidarlas**

- El archivo `.env` se queda en tu computador: git lo ignora y nunca se sube.
- No pegues una clave en un chat, un correo, una captura de pantalla ni en otro archivo del proyecto.
- Quien tenga tu clave puede comprar y vender en tu cuenta. No puede retirar dinero al banco con ella, pero sí hacerte perder ([Alpaca](https://alpaca.markets/learn/api-key-security-best-practices-for-alpaca-builders)).
- Si se te escapa una, anúlala de inmediato. Los pasos están en [SECURITY.md](SECURITY.md).

## 3. Instala los programas

### Windows

1. **Python:** descárgalo de [python.org/downloads](https://www.python.org/downloads/) y, en la primera pantalla del instalador, marca **«Add python.exe to PATH»**. Para comprobarlo, abre PowerShell y escribe `python --version`.
2. **Git** (opcional): [git-scm.com/downloads](https://git-scm.com/downloads), con las opciones que trae.
3. **Docker Desktop** (opcional, para la base de datos): [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/). Reinicia si te lo pide, ábrelo una vez, acepta sus condiciones y espera a que diga que está en marcha. En sus ajustes marca que se inicie con Windows, así tu base está lista cada día.

### Mac

1. **Python:** desde [python.org/downloads](https://www.python.org/downloads/). Después abre la carpeta «Python 3.x» de Aplicaciones y ejecuta **Install Certificates.command** (sin eso no puede conectarse).
2. **Docker Desktop** (opcional): elige la versión para tu chip, Apple o Intel.

### Linux

```bash
sudo apt install python3 git
```

Para la base de datos instala Docker Engine con el complemento Compose ([guía oficial](https://docs.docker.com/engine/install/)).

> En Mac y Linux escribe `python3` donde esta guía dice `python`.

## 4. Descarga la mesa

**Elige una carpeta que no se sincronice con la nube** (ni OneDrive, ni Dropbox, ni iCloud, ni Google Drive): ahí va a vivir tu archivo `.env` con las claves. En Windows, el Escritorio y Documentos suelen estar dentro de OneDrive; tu carpeta de usuario no.

Con git, en PowerShell o en la terminal:

```powershell
cd ~
git clone https://github.com/skantos/tradingbottest.git mesa-de-trading
cd mesa-de-trading
```

Sin git: en la página del repositorio pulsa **Code → Download ZIP** y descomprímelo.

## 5. Crea tu cuenta de prueba, instala y opera

### 5.1 Abre tu cuenta de prueba en Alpaca

1. Entra a [app.alpaca.markets/signup](https://app.alpaca.markets/signup) y regístrate con tu correo.
2. Confirma el correo y activa la verificación en dos pasos cuando te la ofrezca. Con eso ya tienes la cuenta de prueba; no te piden documentos ni dinero.
3. Arriba a la izquierda elige la cuenta que dice **Paper Trading**.
4. Busca el recuadro **API Keys** y genera un par nuevo. Aparecen dos textos: **Key** y **Secret**. El Secret **se muestra una sola vez**: deja esa ventana abierta hasta terminar el paso siguiente.

La cuenta de prueba trae US$100.000 ficticios. El bot no los usa todos: lleva su propio saldo, que parte con el monto que tú elijas.

### 5.2 Corre el instalador

- **Windows:** doble clic en **`Instalar.bat`**.
- **Mac y Linux:** `python3 instalar.py`

Hace cinco cosas y puedes repetirlo cuando quieras, porque no borra nada:

1. Crea tu archivo `.env` y tus reglas iniciales.
2. Te pide el Key y el Secret, los prueba con Alpaca y los guarda. No se ven mientras los pegas. **En la ventana negra de Windows se pega con el clic derecho del mouse.**
3. Te pide tu nombre y correo para la SEC.
4. Enciende la base de datos en Docker, si lo tienes. La primera vez descarga PostgreSQL (unos 120 MB).
5. Si clonaste con git, activa una revisión que frena cualquier commit con claves.

Cualquier paso se puede omitir con Enter y completar después.

<details>
<summary>¿Prefieres hacerlo a mano?</summary>

1. Copia `.env.example` con el nombre `.env` y escribe tus claves en la copia.
2. Para la base: escribe una contraseña larga en `MESA_DB_CLAVE` (solo letras y números), pon `MESA_DB=docker` y corre `docker compose up -d`.
3. El contacto de la SEC se pone en la app, en **Mis reglas**.

En vez del `.env` también puedes usar variables de entorno con los mismos nombres; si un valor está en los dos lados, manda la variable de entorno.
</details>

### 5.3 Abre la mesa y enciende el bot

1. **Windows:** doble clic en **`Abrir mesa de trading.bat`**. **Mac y Linux:** `python3 app/servidor.py`. Se abre una ventana negra, que no debes cerrar mientras opere, y tu navegador en `http://127.0.0.1:8765`.
2. Ve a **Piloto automático** y escribe tu monto. El mínimo es US$50; las reglas iniciales están pensadas para **US$100**.
3. En «Cuando haya una señal» elige **Paper automático (Alpaca)**.
4. Elige la estrategia: **Las dos** es la que más días opera.
5. Pulsa **Iniciar piloto**. Si marcas «Encenderlo solo», los días siguientes basta con abrir la mesa.

La primera vez tarda unos minutos en armar la lista de acciones.

### 5.4 Qué esperar cada día

| Hora de Nueva York | Qué hace el bot |
|---|---|
| Antes de las 9:30 | Arma la lista del día. Abre la mesa antes de esta hora |
| 9:50 a 15:30 | Vigila las acciones de la lista, minuto a minuto |
| 10:00 a 15:30 | Revisa el Nasdaq cada media hora |
| 15:55 | Vende lo que siga abierto: nada queda de un día para otro |
| Al cierre | Te muestra **«Resultado de hoy»**, haya operado o no |

La app muestra siempre la hora de Nueva York. Evita que el computador se suspenda: en Windows, Configuración → Sistema → Inicio/apagado y batería → suspensión: **Nunca**.

Los resultados se ven en **Piloto automático → Resultado por día**. Habrá días sin operaciones: es normal. El bot se apaga solo si pierde el 5 % de su monto inicial (con US$100, si baja de US$95).

## 6. Operar con dinero real (opcional)

### 6.1 Antes de decidir

- **Puedes perder dinero**, incluso todo lo que uses.
- La ventaja medida es muy pequeña y puede ser suerte: con US$100, cerca de 8 centavos de dólar por día en promedio. Un día perdedor típico quita US$0,65 y hay rachas malas de semanas.
- Pasa antes por **varias semanas en la cuenta de prueba**. Los criterios para juzgarlo están en [DOCUMENTACION.md, sección 14](DOCUMENTACION.md#14-próximos-pasos-y-cómo-evaluar-el-bot).
- La cuenta de prueba no simula todo: ignora el deslizamiento por demora, el efecto de tus propias órdenes y las tasas regulatorias ([Alpaca](https://docs.alpaca.markets/us/docs/paper-trading)). En real lo normal es un resultado algo peor.
- Averigua cómo se declaran estas ganancias en tu país.

### 6.2 Abre tu cuenta real en Alpaca

La cuenta real es un trámite aparte, dentro del mismo panel. Según Alpaca (consultado el 25 de diciembre de 2026):

| Tema | Qué dice Alpaca |
|---|---|
| Países | Aceptan residentes de más de 195 países, pero no publican la lista completa. Si el tuyo no aparece en «Country of Tax Residence» al hacer el trámite, solo puedes usar la cuenta de prueba. Canadá no está disponible. **Pregunta a su soporte antes de empezar** |
| Documentos | Identificación oficial con foto (por ejemplo, pasaporte), número de identificación tributaria de tu país, una selfie y, si lo piden, un comprobante de domicilio |
| Impuestos | Si no eres residente fiscal de EE. UU., el formulario W-8BEN, que se genera en el mismo trámite |
| Depósito mínimo | Desde US$1 |
| Cómo depositar | Desde la sección de fondos del panel. Las opciones cambian según el país; solo reciben dólares. **Revisa la comisión de tu banco y del intermediario**: en montos chicos puede superar cualquier ganancia |
| Cuentas de menos de US$2.000 | Pueden comprar y vender en el día, sin crédito: solo con el dinero que tengas. Su documentación no aclara si el dinero de una venta se puede usar otra vez el mismo día; si Alpaca rechaza una segunda compra, el bot te avisa y sigue |

Fuentes: [cuenta real fuera de EE. UU.](https://alpaca.markets/learn/live-trading-account-non-us), [conexión a la API](https://alpaca.markets/learn/connect-to-alpaca-api), [reglas de margen](https://docs.alpaca.markets/us/docs/margin-and-short-selling) y [regla intradía](https://docs.alpaca.markets/us/docs/the-intraday-margin-rule). Las condiciones cambian: confirma en su sitio.

### 6.3 Pasa la mesa a la cuenta real

1. En el panel de Alpaca elige tu cuenta real (no «Paper») y genera ahí un par de claves. **Son distintas de las de prueba.**
2. Corre:

   ```powershell
   python instalar.py real
   ```

   Te muestra los riesgos y te pide escribir la frase `ACEPTO EL RIESGO`. Después pide las claves reales y las prueba leyendo tu cuenta, sin enviar ninguna orden. Si algo falla, sigues en la cuenta de prueba.
3. Cierra la mesa y ábrela de nuevo. Sabrás que estás en real por el **borde rojo** y la etiqueta **DINERO REAL**.
4. En **Mis reglas** revisa tus límites antes de encender el piloto.

### 6.4 Qué cambia con dinero real

| | Cuenta de prueba | Cuenta real |
|---|---|---|
| Comprar | Solo, sin preguntarte | **Cada compra espera tu clic.** Suena, te avisa y tienes hasta 10 minutos en acciones y menos de 5 en el Nasdaq. Si no respondes, no compra |
| Vender | Solo: stop, objetivo, fin de la señal o 15:55 | Igual |
| Encenderse al abrir la mesa | Si lo marcas | Nunca: lo enciendes tú |
| Reglas, saldo e historial | `trader/` | `real/trader/`, desde cero |
| Acciones que ya tengas | No aplica | No compra una acción que ya tengas y solo vende las que él compró |
| Límites iniciales | US$2,50 de pérdida estimada por operación y US$5 por día | Los mismos |

El stop limita la pérdida, pero no la garantiza: si el precio salta, se vende más abajo.

### 6.5 Si algo sale mal con una posición abierta

El stop y el objetivo quedan guardados en Alpaca **solo por ese día**. Si se corta la luz o cierras la mesa, siguen protegiéndote hasta el cierre de la bolsa, pero nadie venderá a las 15:55 y al día siguiente la posición amanece **sin stop**. Vuelve a abrir la mesa y enciende el piloto: vende apenas abra la bolsa. O ciérrala tú en el panel de Alpaca, desde el teléfono o cualquier navegador.

### 6.6 Volver a la cuenta de prueba

```powershell
python instalar.py prueba
```

También te ofrece borrar las claves reales de tu `.env`.

## 7. La base de datos local

Es un PostgreSQL 16 dentro de Docker. El bot copia ahí su historial cada 5 minutos mientras está encendido. Solo se puede entrar desde tu computador. Si Docker está apagado, el bot sigue igual y la base se pone al día después.

| Para | Comando (dentro de la carpeta de la mesa) |
|---|---|
| Instalarla o encenderla | `python instalar.py base` |
| Copiar ahora y ver cuánto hay | `python app/base_sql.py` |
| Apagarla sin perder nada | `docker compose stop` |
| Ver tus resultados por día | `docker compose exec db psql -U mesa -d mesa_trading -c "SELECT * FROM resumen_diario ORDER BY fecha DESC"` |
| Borrarla con todos sus datos | `docker compose down -v` |

Tablas: `movimientos` (el diario completo), `senales` (cada oportunidad, tomada o no), `operaciones` (compras y ventas), `hallazgos` (avisos del revisor) y la vista `resumen_diario`. Con dinero real se usa otra base, `mesa_trading_real`.

El respaldo que importa es la carpeta `trader/` (y `real/`): si la base se borra, se vuelve a llenar sola desde ahí.

Para verla con DBeaver, pgAdmin u otro programa: servidor `127.0.0.1`, puerto `5434`, usuario `mesa`, base `mesa_trading`, y la contraseña que está en tu `.env` como `MESA_DB_CLAVE`.

**¿Ya tienes SQL Server en Windows?** Puedes usarlo en vez de Docker. En tu `.env` escribe `MESA_DB=sqlserver` y `MESA_SQL_SERVIDOR=localhost\TU_INSTANCIA`. Entra con tu usuario de Windows, sin contraseña, y necesita la herramienta `sqlcmd`.

**¿No quieres base?** Deja `MESA_DB=ninguna`.

## 8. Comprobar que todo está bien

```powershell
python instalar.py revisar
```

Revisa Python, tus claves contra Alpaca, los precios, tus reglas y la base. No muestra ninguna clave, así que puedes copiar el resultado para pedir ayuda.

## 9. Llevar tu bot a otro computador

1. En el equipo viejo **apaga el piloto y cierra la mesa**. Dos bots con la misma cuenta se estorban.
2. En el equipo nuevo sigue esta guía desde el paso 3.
3. Si quieres conservar tu saldo, reglas e historial, copia la carpeta `trader/` (y `real/`, si operas con dinero real) con un pendrive, antes de abrir la mesa. La base de datos se llena sola con eso.
4. No copies el `.env`: genera claves nuevas en Alpaca y corre `python instalar.py claves`.

## 10. Actualizar y desinstalar

**Actualizar:** cierra la mesa y corre `git pull`. Tu `.env`, tus reglas y tu historial no se tocan. Si descargaste el ZIP, descomprime el nuevo en otra carpeta y copia ahí tu `.env`, `trader/` y `real/`.

**Desinstalar:** cierra la mesa, corre `docker compose down -v` si usaste la base, borra la carpeta y anula tus claves en el panel de Alpaca.

## 11. Problemas frecuentes

| Qué ves | Qué hacer |
|---|---|
| «No encuentro Python» o se abre la tienda de Microsoft | Instala Python de python.org marcando «Add python.exe to PATH» y abre una ventana nueva |
| Al pegar la clave dice que no está completa | En la ventana negra pega con el clic derecho, no con Ctrl+V |
| «Alpaca rechazó tus claves» | Las de prueba y las reales son distintas, y al generar un par nuevo el anterior deja de servir. Genera otro y corre `python instalar.py claves` |
| Cambié el `.env` y no pasa nada | Puede haber una variable de Windows con el mismo nombre, y esa manda. `python instalar.py revisar` te dice de dónde sale cada clave. El cambio de cuenta (`ALPACA_ENTORNO`) solo se aplica al abrir la mesa de nuevo |
| «Docker está instalado pero apagado» | Abre Docker Desktop, espera a que diga que está en marcha y corre `python instalar.py base` |
| «port is already allocated» | Otro programa usa ese puerto. Cambia `MESA_DB_PUERTO` en tu `.env`, por ejemplo a `5435`, y corre `python instalar.py base` |
| `CERTIFICATE_VERIFY_FAILED` en Mac | Ejecuta **Install Certificates.command** de la carpeta de Python en Aplicaciones |
| La página dice que falta el token | Recárgala: la mesa se reinició |
| «Ya hay un piloto encendido en otra ventana» | Cierra la otra ventana negra de la mesa |
| «El presupuesto no la permite» | Esa acción cuesta más que el saldo del bot. Es normal con montos chicos |
| No operó en todo el día | Es normal: pasa más o menos 1 de cada 5 días |

Más casos en [DOCUMENTACION.md, sección 15](DOCUMENTACION.md#15-solución-de-problemas).

---

**Sigue con:** [LEEME.md](LEEME.md), el manual de uso · [DOCUMENTACION.md](DOCUMENTACION.md), cómo decide el bot y los resultados de las pruebas · [SECURITY.md](SECURITY.md), seguridad.
