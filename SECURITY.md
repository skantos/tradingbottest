# Seguridad

Este repositorio es público y la mesa maneja claves que pueden mover dinero. Aquí está qué se protege, cómo, y qué hacer si algo se escapa.

## Si se te escapó una clave

Hazlo en este orden y sin esperar:

1. **Anúlala.** En el panel de Alpaca, en API Keys, genera un par nuevo. El anterior deja de funcionar en ese momento. Borrar el archivo o el commit no sirve: la clave ya pudo copiarse.
2. **Revisa tu cuenta.** Mira las órdenes y posiciones recientes y cancela lo que no reconozcas.
3. **Guarda la nueva:** `python instalar.py claves` (o `python instalar.py real` si era la de dinero real).
4. **Limpia el historial**, solo después de lo anterior, si llegó a subirse a GitHub: [guía de GitHub](https://docs.github.com/es/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

Con una clave se puede comprar, vender y cancelar órdenes en tu cuenta. Según Alpaca no permite retirar dinero por transferencia ([fuente](https://alpaca.markets/learn/api-key-security-best-practices-for-alpaca-builders)), pero sí hacerte perder.

## Qué es privado y nunca se sube

| Qué | Contiene | Cómo se protege |
|---|---|---|
| `.env` | Tus claves de Alpaca y la contraseña de la base | En `.gitignore`. Se publica solo `.env.example`, sin valores |
| `trader/` y `real/` | Tus reglas, tu nombre y correo para la SEC, tu número de cuenta, tu saldo y tu historial | En `.gitignore` |
| La base de datos | Copia de tu historial | Vive en tu Docker; solo responde en `127.0.0.1`, con una contraseña al azar y sin ninguna por defecto |

Además:

- **Cada commit se revisa.** `.githooks/pre-commit` corre `app/buscar_claves.py` y frena el commit si encuentra claves, correos, números de cuenta, archivos privados o cualquiera de los valores de tu `.env`. Lo activa `python instalar.py`. Para revisar todo el repositorio: `python app/buscar_claves.py`.
- **Las claves no se imprimen** ni quedan en la bitácora, y los programas de las skills no las reciben.
- **No hay paquetes de terceros:** todo usa la biblioteca estándar de Python, así que no hay dependencias que puedan traer código ajeno.
- **La app solo se ve desde tu computador** (`127.0.0.1`), pide un token nuevo en cada arranque y solo ejecuta una lista cerrada de comandos.

## Dinero real

La cuenta real está bloqueada hasta que se cumplen cuatro cosas a la vez: `ALPACA_ENTORNO=real`, claves propias de la cuenta real, tu aceptación escrita y `"paper": false` en `real/trader/config.json`. Aun así, ninguna compra sale sin tu clic, el piloto no se enciende solo y no usa margen, cortos ni opciones. Todo lo que conoce la dirección de dinero real está en un solo archivo, `app/alpaca_real.py`.

## Buenas prácticas

- No pongas la carpeta dentro de OneDrive, Dropbox, iCloud ni Google Drive: el `.env` se copiaría a la nube.
- Activa la verificación en dos pasos en Alpaca y en GitHub.
- Usa claves distintas en cada computador y anula las que ya no uses.
- No expongas el puerto de la app ni el de la base a internet o a tu red.
- Si haces una copia pública de este repositorio, deja activadas la detección de secretos y la protección de subidas de GitHub (Settings → Code security).

## Avisar de una falla

Si encuentras un problema de seguridad, usa **Security → Report a vulnerability** en este repositorio, si está disponible. Si no, abre un issue sin detalles sensibles y pide un canal privado. Nunca pegues claves, números de cuenta ni archivos de `trader/` en un issue.
