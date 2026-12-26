# Los mejores no hacen day trading puro

*Investigación y pruebas del 25 de diciembre de 2026. Es información para tu bot en paper, no un consejo de inversión.*

Los traders con los mejores resultados comprobables ganan de tres maneras, y ninguna es comprar y vender acciones sueltas en el día con poco dinero. **Los fondos de élite** explotan ventajas mínimas millones de veces, con deuda y costos casi nulos. **Los campeones de concursos** compran acciones muy fuertes, cortan rápido las pérdidas y mantienen las ganadoras días o semanas. **Los estudios con reglas publicadas** muestran ventajas para operar en el día, pero casi todas desaparecen al sumar los costos reales. De esas reglas, una sigue viva: seguir al Nasdaq cuando se sale de lo que se mueve normalmente a cada hora. La probé con 11 años de datos, la adapté a compras de US$100 y quedó programada en tu bot. Ganó en 10 de 11 años, cerca de **US$13 al año por cada US$100**, con caídas de hasta US$15. Desde que se publicó, en 2024, gana menos, y ese tramo por sí solo no descarta la suerte.

## Menos del 1 % de los day traders gana de forma consistente

El estudio más completo siguió a todos los day traders de Taiwán durante 15 años. En un año típico operaban unas 360.000 personas: **cerca del 13 % terminaba ganando después de costos y menos del 1 % lo repetía** ([Barber, Lee, Liu y Odean](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf)). En Brasil, entre los principiantes que siguieron más de 300 días en futuros, **el 97 % perdió** y no hubo señales de aprendizaje ([Chague, De-Losso y Giovannetti](https://econpapers.repec.org/RePEc:fgv:eesptd:525)).

Lo útil está en qué distingue al pequeño grupo ganador de Taiwán: experiencia, operar pocos valores y disposición a apostar también a la baja. No ganaban por anticipar los resultados de las empresas ni por dar liquidez al mercado ([mismo estudio](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf)). Es lo contrario de vigilar cientos de acciones y solo comprar, y coincide con lo que medimos en tu bot: cuantas más acciones vigilaba, peor le iba.

## Los profesionales ganan con ventajas que US$100 no puede comprar

El fondo Medallion promedió **66 % anual antes de comisiones y 39 % después** entre 1988 y 2018, y está cerrado al público desde 1993 ([Wikipedia, citando a Zuckerman](https://en.wikipedia.org/wiki/Renaissance_Technologies)). Mantiene miles de posiciones a la vez y, según un relato de segunda mano, acierta apenas el 50,75 % de las veces ([Institutional Investor](https://www.institutionalinvestor.com/article/2bswymr8cih3jeaslxc00/portfolio/famed-medallion-fund-stretches-explanation-to-the-limit-professor-claims)). Virtu, que gana la diferencia entre compra y venta, declaró **un solo día con pérdida en 1.238** ([Business Insider](https://businessinsider.in/everyones-talking-about-the-high-frequency-trading-firm-that-just-had-1-day-of-trading-losses-in-1238-days/amp_articleshow/31849923.cms)).

Su lección no es una señal secreta. Es que una ventaja diminuta sirve solo si el costo es todavía más chico. Ese filtro decide el resto de este informe.

## Los campeones compran fuerza y la mantienen días

El United States Investing Championship pide estados de cuenta reales a sus participantes, aunque no describe una auditoría externa ([reglas](https://financial-competitions.com/rules)). Martin Luk lidera 2026 con **+3.625 % hasta noviembre** entre 712 inscritos; el décimo de su división va +50,5 % ([sitio oficial](https://financial-competitions.com/)). En 2025 terminó con +969,8 % ([clasificaciones](https://financial-competitions.com/previousstandings)). Mark Minervini ganó en 2021 con +334,8 % ([Business Wire](https://www.businesswire.com/news/home/20220124005241/en/2021-United-States-Investing-Championship-Winners-%E2%80%94-Minervini-Smashes-Record)).

Sus métodos se parecen. Luk compra retrocesos en acciones líderes con un stop de 1 a 5 %, arriesga entre 0,5 y 1 % de la cuenta, **acierta solo 20 a 25 % de las veces** y mantiene las ganadoras días o semanas; también sufrió caídas de 50 % en 2021 y 30 % en 2024 ([TradePiko, perfil de terceros](https://www.tradepiko.com/blog/martin-luk-trading-strategy)). Kristjan Kullamägi busca el 1 a 2 % de acciones más fuertes, compra cuando rompen el máximo de la primera vela del día, vende una parte a los 3 a 5 días y sigue el resto con medias de 10 o 20 días ([su blog](https://qullamaggie.com/my-3-timeless-setups-that-have-made-me-tens-of-millions/)).

Hay dos razones para no copiarlos tal cual. La primera es el horario: en 14 estrategias estudiadas, varias de momentum ganaron **por completo durante la noche**, no durante el día ([Lou, Polk y Skouras](https://researchonline.lse.ac.uk/id/eprint/87481)). Un bot que vende todo a las 15:55 renuncia justo a esa parte. La segunda es la suerte: un concurso muestra a quienes terminaron arriba. Una réplica automática de reglas parecidas a las de Luk dio 15 a 18 % anual con deuda de 3x, muy lejos de 969 % ([Mistakes on Investing](https://mistakesoninvesting.substack.com/p/decoding-martin-luks-record-969-championship)).

## De las reglas para operar en el día, una sobrevive a los costos

La más famosa compra la ruptura de los primeros 5 minutos en las 20 acciones con más actividad. El estudio reportó **1.637 % entre 2016 y 2023**, con comisión incluida ([Zarattini, Barbon y Aziz](https://concretumgroup.com/wp-content/uploads/2026/02/A-Profitable-Day-Trading-Strategy-For-The-U.S.-Equity-Market.pdf)). Con precios reales de compra y venta, una réplica obtiene **−0,235 % por operación en 2024-2026** y todos los años en pérdida ([Elangovan](https://globalresearchspace.com/space?star=W7253164523)). Otra, solo con compras y sin deuda, pierde 44,6 % desde 2024 ([OMV0601](https://github.com/OMV0601/ORB/blob/main/RESULTS.md)).

La segunda sigue al S&P 500 cuando sale de su «zona de ruido», lo que suele moverse a esa hora. Publicó 19,6 % anual entre 2007 y 2024, con deuda de hasta 4x ([Zarattini, Aziz y Barbon](https://ideas.repec.org/p/chf/rpseri/rp2497.html)). Después de publicarse se debilitó en el S&P 500, a 4,8 % anual ([réplica de Paz](https://github.com/PazSheimy/spy-intraday-momentum-oos)), pero **tres pruebas independientes la siguen viendo positiva en el Nasdaq** ([RIP Backtest](https://ripbacktest.com/posts/intraday-momentum-strategy-papers/), [Curupira](https://curupira.dev/blog/noise-area-intraday-momentum/), [POB-CL-DT](https://github.com/patrickobirmingham-eng/POB-CL-DT/pull/15)). Ninguna tiene revisión por pares.

Para no depender de ellas, medí cuatro reglas publicadas sobre el Nasdaq con 11 años de datos y el mismo costo, 0,02 % por lado. Retorno anual sin deuda:

| Regla publicada | 2016 a mayo de 2024 | Mayo de 2024 a dic. de 2026 |
|---|---|---|
| **Zona de ruido, cada 30 minutos** | **+5,1 %** | **+4,1 %** |
| Ruptura de los primeros 5 minutos | −1,7 % | −6,2 % |
| Última media hora | −10,0 % | −10,4 % |
| Precio medio (VWAP), cada 5 minutos | −47,0 % | −49,0 % |

La del VWAP ganaba 12,4 % antes de costos: hacía 37 operaciones por semana y los costos se la comieron. Operar más no es la ventaja; operar algo muy líquido, pocas veces, sí ayuda.

## Tu bot sigue al Nasdaq en ambas direcciones, solo comprando

La adaptación respeta tus límites: sin margen, sin ventas en corto y todo cerrado el mismo día. Cada media hora, si el Nasdaq rompe hacia arriba, el bot compra **TQQQ**; si rompe hacia abajo, compra **SQQQ**, un fondo que sube cuando el Nasdaq baja. Vende cuando la señal termina o a las 15:55, con un stop de protección de 3 %. Usé los números originales del estudio, sin ajustarlos a los datos.

| Con US$100 | Operaciones | Resultado por año | Peor caída |
|---|---|---|---|
| 2016 a mayo de 2024 | 3,0 por semana | +US$13,78 | −US$15,21 |
| Mayo de 2024 a dic. de 2026 | 2,9 por semana | +US$10,39 | −US$11,79 |

Lo que sostiene la confianza: funciona con ajustes vecinos, supera a elegir la dirección al azar y, con las cotizaciones reales de las últimas 70 operaciones, rinde un poco más que en la simulación. Lo que la limita es igual de importante. **2018 aporta el 40 % de la ganancia.** Desde 2024 solo ganan las compras de SQQQ; las de TQQQ pierden. Acierta el 39 % de las veces y tuvo 11 pérdidas seguidas. Además, elegí el Nasdaq sabiendo que otros ya lo habían visto funcionar, y eso mejora el pasado más que el futuro. TQQQ y SQQQ son fondos pensados para un solo día; mantenerlos más tiempo los aleja de lo que prometen ([FINRA](https://www.finra.org/investors/insights/lowdown-leveraged-and-inverse-exchange-traded-products)).

## Conclusión

La pregunta «qué estrategia usan los mejores» tiene una respuesta incómoda: usan ventajas que dependen de su tamaño, de su costo o de mantener de un día para otro. Lo trasladable a un bot pequeño son sus principios: perder poco y seguido, ganar más cuando se acierta, concentrarse en algo muy líquido y poder ganar también en las bajadas. La estrategia del Nasdaq cumple los cuatro, y por eso es la candidata más sólida de todo lo que hemos probado.

Sólida no significa segura. Con tu línea de muerte en US$95, el bot habría muerto antes de 8 semanas el 8 % de las veces, y antes de un año el 26 %. El paso que queda abierto es el de los campeones: si algún día aceptas que el bot mantenga posiciones varios días, esa es la dirección que merece la próxima prueba seria.

*Detalle de reglas y pruebas: `DOCUMENTACION.md`, secciones 5.7 y 12.1. Para repetirlas: `python app/pruebas/backtest_nasdaq.py`.*
