# Estrategias de day trading con reglas publicadas

Notas de investigación, 25 de diciembre de 2026.

## Ruptura de los primeros 5 minutos en «acciones en juego»

### Takeaway
La ventaja antes de costos existe, pero los costos reales la convierten en pérdida, y se debilitó después de publicarse.

### Cited Findings
- Reglas (leídas en el estudio): precio de apertura sobre US$5; volumen medio de 14 días de al menos 1 millón; rango medio (ATR) sobre US$0,50; las 20 acciones con más volumen en los primeros 5 minutos frente a su promedio de 14 días; orden de compra en el máximo de la primera vela si fue alcista (de venta en el mínimo si fue bajista); stop a 10 % del ATR; cierre a las 16:00; riesgo de 1 % y deuda hasta 4x; comisión de US$0,0035 por acción — [Zarattini, Barbon y Aziz, 2024, págs. 9-10 y 15-16](https://concretumgroup.com/wp-content/uploads/2026/02/A-Profitable-Day-Trading-Strategy-For-The-U.S.-Equity-Market.pdf)
- Resultado publicado, 2016-2023: 1.637 % en total, 41,6 % anual, Sharpe 2,81. Sin elegir acciones en juego: 29 % en total — [mismo estudio, tabla 2, pág. 17](https://concretumgroup.com/wp-content/uploads/2026/02/A-Profitable-Day-Trading-Strategy-For-The-U.S.-Equity-Market.pdf)
- El costo incluido es la comisión; el estudio no menciona deslizamiento — [Tradoki](https://blog.tradoki.com/posts/opening-range-breakout-stocks-in-play-research) (blog de un producto comercial)
- Réplica con precios reales de compra y venta: antes de costos +0,083 % por operación (2016-2023) y +0,094 % (2024-2026); después, −0,200 % y −0,235 %, con todos los años en pérdida — [Elangovan, 2026, resumen](https://globalresearchspace.com/space?star=W7253164523) (un autor, sin revisión por pares)
- Otra réplica, enero de 2024 a octubre de 2026, con 0,05 % de deslizamiento por lado: solo compras y sin deuda, −44,6 % — [OMV0601/ORB](https://github.com/OMV0601/ORB/blob/main/RESULTS.md)

## «Beat the Market»: momentum intradía con zona de ruido

### Takeaway
En el S&P 500 dejó de funcionar después de publicarse; en el Nasdaq varias pruebas independientes la siguen viendo positiva.

### Cited Findings
- Reglas (leídas en el código de una réplica): banda alta = mayor entre apertura y cierre previo × (1 + movimiento medio desde la apertura a ese minuto en 14 días); banda baja al revés; decisión cada 30 minutos; dentro si supera la banda y el VWAP; todo cerrado al final del día — [PazSheimy](https://github.com/PazSheimy/spy-intraday-momentum-oos)
- Resultado publicado en el SPY, 2007 a inicios de 2024: 1.985 % en total, 19,6 % anual, Sharpe 1,33, con deuda de hasta 4x — [Swiss Finance Institute 24-97](https://ideas.repec.org/p/chf/rpseri/rp2497.html)
- SPY después de publicarse (mayo de 2024 a marzo de 2026): 4,8 % anual y Sharpe 0,39 — [PazSheimy](https://github.com/PazSheimy/spy-intraday-momentum-oos)
- SPY en 2025: −4,9 %; en 2026 hasta julio: −12,9 % — [giovannibrusco](https://github.com/giovannibrusco/zarattini-2024-momentum-spy)
- Nasdaq (contrato NQ, 2020 a septiembre de 2026): único de cuatro mercados que pasó todas las pruebas del autor; positivo cada año — [RIP Backtest](https://ripbacktest.com/posts/intraday-momentum-strategy-papers/)
- Nasdaq (índice US100) después de publicarse: +12,8 % anual, Sharpe 0,87; S&P 500: −2,0 % — [Curupira](https://curupira.dev/blog/noise-area-intraday-momentum/)
- QQQ después de publicarse, con deuda de hasta 2x: +17,3 % anual, Sharpe 1,13; el SPY quedó plano — [POB-CL-DT](https://github.com/patrickobirmingham-eng/POB-CL-DT/pull/15)

### Gaps
- Ninguna de estas pruebas independientes tiene revisión por pares. No encontré una que use TQQQ y SQQQ solo con compras.

## Medición propia (11 años, velas de 5 minutos de Alpaca)

Reglas publicadas para el Nasdaq, sin ajustar, a favor y en contra, sobre 1x del QQQ. Retorno anual:

| Regla | 2016 a mayo de 2024, sin costos | con 0,02 % por lado | Mayo de 2024 a dic. de 2026, sin costos | con 0,02 % por lado |
|---|---|---|---|---|
| Zona de ruido, cada 30 minutos | +14,6 % | **+5,1 %** | +13,2 % | **+4,1 %** |
| Rango de 5 minutos, objetivo 10R | +8,7 % | −1,7 % | +3,6 % | −6,2 % |
| VWAP, cada 5 minutos | +12,4 % | −47,0 % | +7,8 % | −49,0 % |
| Última media hora | −0,4 % | −10,0 % | −0,9 % | −10,4 % |

Adaptación a US$100 con TQQQ y SQQQ: ver `DOCUMENTACION.md`, sección 12.1, y `app/pruebas/backtest_nasdaq.py`.

## Riesgos de los fondos 3x

### Cited Findings
- Buscan un múltiplo del índice en un solo día y se reajustan a diario; mantenerlos más tiempo puede dar un resultado muy distinto, y son para quien entiende cómo funcionan — [FINRA](https://www.finra.org/investors/insights/lowdown-leveraged-and-inverse-exchange-traded-products)
