"use strict";
/* Mesa de trading: interfaz de las 11 skills. Habla solo con el servidor local (app/servidor.py). */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const { esc, n2, compacto, C } = G;
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
const fin = (x) => x != null && x !== "" && isFinite(x);
const usd = (x, d = 2) => !fin(x) ? "—" : (x < 0 ? "−" : "") + "US$" + n2(Math.abs(x), d);
const usdN = (x) => usd(x, fin(x) && Number.isInteger(+x) ? 0 : 2);
const prob = (x) => !fin(x) ? "—" : (x * 100).toFixed(1) + " %";
const signo = (x, d = 2, suf = "") => !fin(x) ? "—" : (x > 0 ? "+" : "") + n2(x, d) + suf;
const RE_TICKER = /^[A-Z]{1,5}(\.[A-Z])?$/;

/* ------------------------------------------------------------ catálogo */
const ICONOS = {
  casa: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
  radar: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12l6-6"/>',
  diario: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 8h10M7 12h10M7 16h6"/>',
  mira: '<circle cx="12" cy="12" r="8"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>',
  bandera: '<path d="M5 21V4h11l-2 4 2 4H5"/>',
  reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/>',
  billetera: '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M16 14h2"/>',
  escudo: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  ticket: '<path d="M4 7h16v4a2 2 0 000 4v4H4v-4a2 2 0 000-4z"/><path d="M10 8v2M10 13v2M10 18v0"/>',
  campana: '<path d="M6 16v-5a6 6 0 0112 0v5l2 2H4z"/><path d="M10 20a2 2 0 004 0"/>',
  grafico: '<path d="M4 20V11M10 20V5M16 20v-7M2 20h20"/>',
  capitolio: '<path d="M3 21h18M5 21V11M19 21V11M9 21v-6M15 21v-6M4 11h16M7 11a5 5 0 0110 0"/><path d="M12 3v3"/>',
  ajustes: '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
  play: '<path d="M7 5l12 7-12 7z"/>',
  ojo: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  guardar: '<path d="M5 3h11l3 3v15H5z"/><path d="M8 3v5h8M8 21v-7h8v7"/>',
  rayo: '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
  copiar: '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 012-2h10"/>',
  check: '<path d="M5 12l5 5L20 7"/>',
  equis: '<path d="M6 6l12 12M18 6L6 18"/>',
};
const icono = (k) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONOS[k] || ""}</svg>`;

const SKILLS = [
  { id: "inicio", nombre: "Inicio", desc: "Resumen del día y gráfico", icono: "casa", color: "#e9d5ff" },
  { id: "piloto", nombre: "Piloto automático", desc: "Tú pones el monto, él vigila", icono: "rayo", color: C.cian },
  { id: "scanner", paso: 1, grupo: "Flujo del día", nombre: "Escáner", cmd: "/trader-scanner", desc: "Busca setups en miles de gráficos", icono: "radar", color: C.violeta },
  { id: "news", paso: 2, nombre: "Noticias", cmd: "/trader-news", desc: "Titulares de Yahoo y 8-K de la SEC", icono: "diario", color: C.azul },
  { id: "entry", paso: 3, nombre: "Entrada", cmd: "/trader-entry", desc: "Ruptura del rango de apertura", icono: "mira", color: C.ambar },
  { id: "exit", paso: 4, nombre: "Salida", cmd: "/trader-exit", desc: "Stop y objetivo antes de entrar", icono: "bandera", color: C.rojo },
  { id: "timemachine", paso: 5, nombre: "Máquina del tiempo", cmd: "/trader-timemachine", desc: "10.000 sesiones simuladas", icono: "reloj", color: C.cian },
  { id: "budget", paso: 6, nombre: "Presupuesto", cmd: "/trader-budget", desc: "Cuántas acciones comprar", icono: "billetera", color: C.verde },
  { id: "risk", paso: 7, nombre: "Riesgo", cmd: "/trader-risk", desc: "PASS o BLOCK contra tus reglas", icono: "escudo", color: "#fda4af" },
  { id: "broker", paso: 8, nombre: "Broker", cmd: "/trader-broker", desc: "Tickets y registro (no envía)", icono: "ticket", color: C.rosa },
  { id: "alerts", grupo: "Herramientas", nombre: "Alertas", cmd: "/trader-alerts", desc: "Precios, stop y campana", icono: "campana", color: "#fde68a" },
  { id: "analyst", nombre: "Analista", cmd: "/trader-analyst", desc: "Resultados trimestrales (SEC)", icono: "grafico", color: "#93c5fd" },
  { id: "pelosi", nombre: "Congreso", cmd: "/trader-pelosi", desc: "Operaciones declaradas (STOCK Act)", icono: "capitolio", color: "#c4b5fd" },
  { id: "reglas", grupo: "Ajustes", nombre: "Mis reglas", desc: "trader/config.json", icono: "ajustes", color: "#cbd5e1" },
];
const SKILL = Object.fromEntries(SKILLS.map((s) => [s.id, s]));

const SETUPS = {
  breakout_20d: ["Ruptura 20 días", C.verde, "Ruptura 20d"], bull_flag: ["Bandera alcista", C.cian, "Bandera"],
  reclaim_ma20: ["Recuperó media 20", C.azul, "Media 20"], oversold: ["Sobrevendida", C.rojo, "Sobreventa"],
  oversold_bounce: ["Rebote sobreventa", C.ambar, "Rebote"], orb: ["Ruptura de apertura", C.violeta, "ORB"],
};
const corto = (k) => (SETUPS[k] || [k, null, k])[2];
const ES_ESTADO = { triggered: "Disparada", waiting: "Esperando", expired: "Vencida", "no-data": "Sin datos" };
const ES_LIMITE = { "max loss": "Pérdida máx.", "position cap": "Posición máx.", "max order": "Orden máx.", cash: "Efectivo" };
const ES_REGLA = { above: "Sobre", below: "Bajo", stop: "Stop", target: "Objetivo", pct_move: "Movimiento %", opening_bell: "Campana de apertura", time: "Hora" };
const ES_ETIQ = { earnings: "resultados", analyst: "analistas", deal: "acuerdo", halt: "suspensión", regulatory: "regulatorio", macro: "macro", guidance: "previsión", leadership: "directivos", legal: "legal", offering: "emisión", dividend: "dividendo", bankruptcy: "quiebra", restatement: "reexpresión" };
const VEREDICTOS = [
  [/^close to a coin flip/i, "Cerca de una moneda al aire"], [/^close to break-even/i, "Cerca del punto de equilibrio"],
  [/^leans toward the target/i, "Se inclina hacia el objetivo"], [/^leans toward the stop/i, "Se inclina hacia el stop"],
  [/^strongly toward the target/i, "Claramente hacia el objetivo"], [/^strongly toward the stop/i, "Claramente hacia el stop"],
];
const traducirVeredicto = (v) => { if (!v) return "—"; for (const [re, es] of VEREDICTOS) if (re.test(v)) return es; return v; };
const colorVeredicto = (v) => /target/i.test(v || "") ? C.verde : /stop/i.test(v || "") ? C.rojo : C.ambar;

/* ------------------------------------------------------------ estado */
const S = { vista: "inicio", archivos: {}, ticker: localStorage.getItem("mesa.ticker") || "", salidas: {}, json: {}, reloj: null, graf: {},
  filtroScan: { setup: "", cabe: true, buscar: "", orden: "monto", desc: true } };
const FORM = (() => { try { return JSON.parse(localStorage.getItem("mesa.form") || "{}"); } catch { return {}; } })();
const guardarForm = () => localStorage.setItem("mesa.form", JSON.stringify(FORM));
const A = (k) => (S.archivos[k] && S.archivos[k].existe) ? S.archivos[k].datos : null;
const mtime = (k) => S.archivos[k] && S.archivos[k].mtime;
const cfg = () => A("config") || {};
/* la cuenta la elige el archivo .env (ALPACA_ENTORNO), no la app */
const esReal = () => (S.piloto || {}).entorno === "real" || cfg().paper === false;
const operaAlpaca = (p) => p.modo === "paper_auto" || p.modo === "real";
const enAlpaca = (pos) => !!pos && (pos.modo === "paper" || pos.modo === "real");
const tipoDinero = () => esReal() ? "dinero real" : "dinero ficticio";
const rutaReglas = () => esReal() ? "real/trader/config.json" : "trader/config.json";
const hoyNY = () => G.claveDia(Date.now() / 1000);
const listaOrdenes = (o) => !o ? [] : Array.isArray(o) ? o : (o.orders || []);
const capPosicion = () => { const c = cfg(); return (c.budget || 0) * (c.max_position_pct || 100) / 100; };

function haceCuanto(t) {
  if (!t) return "";
  const s = Math.max(0, Date.now() / 1000 - t);
  if (s < 60) return "hace segundos";
  if (s < 3600) return `hace ${Math.round(s / 60)} min`;
  if (s < 86400) return `hace ${Math.round(s / 3600)} h`;
  return `hace ${Math.round(s / 86400)} d`;
}
function epochNY(fecha, minutos) {
  const [y, m, d] = String(fecha).split("-").map(Number);
  const guess = Date.UTC(y, m - 1, d, Math.floor(minutos / 60), minutos % 60);
  const p = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }).formatToParts(new Date(guess));
  const g = (k) => +p.find((x) => x.type === k).value;
  const comoNY = Date.UTC(g("year"), g("month") - 1, g("day"), g("hour") % 24, g("minute"));
  return (guess + (guess - comoNY)) / 1000;
}
function minutosAMPM(t) {
  const m = /^(\d{1,2}):(\d{2})\s*([AP]M)?$/i.exec(String(t || "").trim());
  if (!m) return null;
  let h = +m[1]; const pm = (m[3] || "").toUpperCase() === "PM";
  if (m[3]) { if (pm && h < 12) h += 12; if (!pm && h === 12) h = 0; }
  return h * 60 + +m[2];
}

/* ------------------------------------------------------------ servidor */
async function api(ruta, cuerpo) {
  const op = { method: cuerpo ? "POST" : "GET", headers: { "X-Mesa-Token": window.MESA_TOKEN } };
  if (cuerpo) { op.headers["Content-Type"] = "application/json"; op.body = JSON.stringify(cuerpo); }
  let r;
  try { r = await fetch(ruta, op); } catch { throw new Error("No hay conexión con el servidor local. Abre «Abrir mesa de trading.bat» (y deja abierta su ventana negra), luego recarga esta página."); }
  let d = null;
  try { d = await r.json(); } catch { d = null; }
  if (!r.ok) throw new Error((d && d.error) || ("Error " + r.status));
  return d;
}
function aviso(html, tipo = "") {
  const el = document.createElement("div");
  el.className = `toast vidrio ${tipo}`;
  el.innerHTML = html;
  $("#avisos").appendChild(el);
  setTimeout(() => el.remove(), tipo === "mal" ? 9000 : 6000);
}
async function cargarEstado() {
  try { S.archivos = (await api("/api/estado")).archivos; } catch (e) { aviso(esc(e.message), "mal"); }
}

async function ejecutar(skill, accion, params = {}, op = {}) {
  const sal = { skill, accion, lineas: [], estado: "vivo", comando: "", codigo: null, segundos: 0, json: !!op.json };
  if (!op.silencioso) { S.salidas[skill] = sal; pintarConsola(skill); pintarBotones(skill); marcarNav(); }
  try {
    const t = await api("/api/ejecutar", { skill, accion, params });
    sal.id = t.id; sal.comando = t.comando; sal.lineas.push(...t.lineas);
    let desde = t.total;
    for (;;) {
      await dormir(op.silencioso ? 600 : 400);
      const e = await api(`/api/trabajo?id=${t.id}&desde=${desde}`);
      sal.lineas.push(...e.lineas); desde = e.total; sal.segundos = e.segundos;
      if (e.terminado) { sal.codigo = e.codigo; break; }
      if (!op.silencioso) pintarConsola(skill);
    }
    sal.estado = sal.codigo === 0 ? "ok" : sal.codigo === 1 ? "uno" : "mal";
  } catch (e) {
    sal.estado = "mal"; sal.lineas.push({ c: "err", t: e.message });
    if (!op.silencioso) aviso(esc(e.message), "mal");
  }
  sal.texto = sal.lineas.filter((l) => l.c === "out").map((l) => l.t).join("\n");
  if (op.json) { try { sal.datos = JSON.parse(sal.texto); } catch { sal.datos = null; } }
  await cargarEstado();
  refrescarCabecera();
  if (!op.silencioso) { pintarConsola(skill); pintarBotones(skill); marcarNav(); }
  return sal;
}
const corriendo = (skill) => S.salidas[skill] && S.salidas[skill].estado === "vivo";
async function detener(skill) {
  const s = S.salidas[skill];
  if (s && s.id) { try { await api("/api/detener", { id: s.id }); } catch (e) { aviso(esc(e.message), "mal"); } }
}

/* ------------------------------------------------------------ formularios */
function valor(skill, k, def) {
  const f = FORM[skill] || {};
  if (f[k] !== undefined) return f[k];
  return typeof def === "function" ? def() : (def ?? "");
}
function campo(skill, c) {
  const v = valor(skill, c.k, c.def);
  if (c.tipo === "check") return `<label class="check"${c.ancho ? ` style="grid-column: span ${c.ancho}"` : ""}><input type="checkbox" data-k="${c.k}" ${v ? "checked" : ""}> ${esc(c.etq)}</label>`;
  let input;
  if (c.tipo === "sel") {
    input = `<select class="entrada" data-k="${c.k}" aria-label="${esc(c.etq)}">${c.ops.map(([ov, ol]) => `<option value="${esc(ov)}" ${String(ov) === String(v) ? "selected" : ""}>${esc(ol)}</option>`).join("")}</select>`;
  } else {
    const mayus = c.tipo === "ticker" || c.tipo === "tickers";
    input = `<input class="entrada${mayus ? " mayus" : ""}" data-k="${c.k}" aria-label="${esc(c.etq)}" value="${esc(v)}" placeholder="${esc(c.ph || "")}"${c.tipo === "num" ? ' inputmode="decimal"' : ""} spellcheck="false" autocomplete="off">`;
  }
  return `<div class="campo"${c.ancho ? ` style="grid-column: span ${c.ancho}"` : ""}><label>${esc(c.etq)}</label>${input}${c.ayuda ? `<span class="ayuda">${esc(c.ayuda)}</span>` : ""}</div>`;
}
const formulario = (skill, campos) => `<div class="form" data-form="${skill}">${campos.map((c) => campo(skill, c)).join("")}</div>`;
function leer(skill) {
  const out = {};
  for (const inp of $$(`[data-form="${skill}"] [data-k]`)) out[inp.dataset.k] = inp.type === "checkbox" ? inp.checked : inp.value.trim();
  FORM[skill] = { ...(FORM[skill] || {}), ...out };
  guardarForm();
  return out;
}
const boton = (skill, hacer, texto, clase = "", ic = "play", titulo = "") =>
  `<button class="boton ${clase}" data-hacer="${hacer}" data-skill="${skill}"${titulo ? ` title="${esc(titulo)}"` : ""}>${icono(ic)}${esc(texto)}</button>`;
function pintarBotones(skill) {
  const vivo = corriendo(skill);
  for (const b of $$(`[data-skill="${skill}"]`)) b.disabled = vivo;
}

/* ------------------------------------------------------------ consola */
const consola = (skill) => `<div class="tarjeta vidrio consola-caja" id="consola-${skill}"></div>`;
function pintarConsola(skill) {
  const el = document.getElementById("consola-" + skill);
  if (!el) return;
  const s = S.salidas[skill];
  if (!s) {
    el.innerHTML = `<div class="consola-cab"><b>Salida del script</b></div><div class="consola"><span class="vacia">Aquí aparece lo que responde el script cuando ejecutas una acción.</span></div>`;
    return;
  }
  const E = { vivo: ["vivo", "En marcha"], ok: ["ok", "Listo"], uno: ["uno", "Terminó con código 1"], mal: ["mal", "Error"] }[s.estado];
  const errs = s.lineas.filter((l) => l.c === "err").map((l) => `<span class="err">${esc(l.t)}</span>`).join("\n");
  let cuerpo;
  if (s.json) {
    cuerpo = s.estado === "vivo" ? `<span class="vacia">Consultando…</span>`
      : s.datos ? `<span class="vacia">Respuesta recibida: los resultados están en las tarjetas de abajo.</span>`
        : esc(s.texto.slice(0, 6000));
    if (errs) cuerpo += "\n" + errs;
  } else {
    cuerpo = s.lineas.length ? s.lineas.map((l) => l.c === "err" ? `<span class="err">${esc(l.t)}</span>` : esc(l.t)).join("\n")
      : `<span class="vacia">Esperando la primera línea…</span>`;
  }
  el.innerHTML = `<div class="consola-cab"><b>Salida del script</b><span class="estado-tarea ${E[0]}">${s.estado === "vivo" ? '<span class="girando"></span>' : ""}${E[1]}</span>` +
    `<span class="nota num">${n2(s.segundos || 0, 1)} s</span>${s.estado === "vivo" ? `<button class="boton mini peligro" data-detener="${skill}">Detener</button>` : ""}` +
    `<span class="espacio"></span><code title="${esc(s.comando)}">${esc(s.comando)}</code></div><div class="consola">${cuerpo}</div>` +
    (s.estado === "uno" ? `<div class="nota">El código 1 suele significar que no encontró nada o que rechazó la operación: el texto de arriba dice por qué.</div>` : "");
  const c = el.querySelector(".consola");
  c.scrollTop = c.scrollHeight;
}

/* ------------------------------------------------------------ piezas */
const kpi = (etq, val, det = "", extra = "") => `<div class="kpi vidrio"><div class="etq">${etq}</div><div class="val">${val}</div>${det ? `<div class="det">${det}</div>` : ""}${extra}</div>`;
const cifra = (e, v, cls = "") => `<div class="cifra"><div class="e">${e}</div><div class="v ${cls}">${v}</div></div>`;
const medidor = (frac) => `<div class="medidor${frac >= 0.75 ? " alto" : ""}"><i style="width:${Math.max(0, Math.min(1, frac)) * 100}%"></i></div>`;
const etiqueta = (t, cls = "") => `<span class="etiqueta ${cls}">${esc(t)}</span>`;
const tarjeta = (titulo, cuerpo, der = "", cls = "") => `<div class="tarjeta vidrio ${cls}"><div class="tarjeta-cab"><h3>${titulo}</h3>${der ? `<div class="der">${der}</div>` : ""}</div>${cuerpo}</div>`;
const archivoInfo = (k, nombre) => S.archivos[k] && S.archivos[k].existe ? `<span class="nota">${esc(nombre)} · ${haceCuanto(mtime(k))}</span>` : `<span class="nota">${esc(nombre)} aún no existe</span>`;

/* ------------------------------------------------------------ gráfico de velas reutilizable */
const RANGOS = [["1d|5m", "1D"], ["5d|15m", "5D"], ["3mo|1d", "3M"], ["1y|1d", "1A"]];
function panelGrafico(id, titulo, defRango = "1d|5m") {
  S.graf[id] = S.graf[id] || { rango: defRango };
  const r = S.graf[id].rango;
  return `<div class="tarjeta vidrio"><div class="tarjeta-cab"><h3 id="${id}-tit">${esc(titulo)}</h3><div class="der">` +
    `<div class="pestanas" data-graf="${id}">${RANGOS.map(([v, t]) => `<button data-rango="${v}" class="${v === r ? "activo" : ""}">${t}</button>`).join("")}</div></div></div>` +
    `<div id="${id}-cuerpo"><div class="vacio">Elige un ticker.</div></div><div class="leyenda" id="${id}-ley"></div></div>`;
}
function superposiciones(sym, d) {
  const o = { lineas: [], marcas: [] }, plan = A("plan"), ent = A("entry");
  const dias = new Set((d.barras || []).map((b) => G.claveDia(b.t)));
  const intradia = /m$/.test(d.intervalo);
  const caja = (fecha, orr) => ({ alto: orr.high, bajo: orr.low, desde: epochNY(fecha, 570), hasta: epochNY(fecha, 570 + (orr.minutes || 15)), etiqueta: `Rango de apertura ${orr.minutes || 15} min` });
  if (plan && plan.symbol === sym) {
    o.lineas.push({ v: plan.target, etiqueta: "Objetivo " + (plan.target_r ? n2(plan.target_r, 1) + "R" : ""), color: C.verde });
    o.lineas.push({ v: plan.entry, etiqueta: "Entrada", color: C.ambar });
    o.lineas.push({ v: plan.stop, etiqueta: "Stop", color: C.rojo });
    if (intradia && plan.opening_range && fin(plan.opening_range.high) && dias.has(plan.date)) o.caja = caja(plan.date, plan.opening_range);
    const m = minutosAMPM(plan.entry_time);
    if (intradia && m != null && dias.has(plan.date)) o.marcas.push({ t: epochNY(plan.date, m - (plan.interval === "1m" ? 1 : 5)), v: plan.entry, etiqueta: "Entrada", color: C.ambar });
  } else if (ent && ent.symbol === sym) {
    if (fin(ent.level)) o.lineas.push({ v: ent.level, etiqueta: "Nivel", color: C.cian });
    if (intradia && ent.opening_range && dias.has(ent.date)) o.caja = caja(ent.date, ent.opening_range);
    const m = minutosAMPM(ent.bar_start);
    if (intradia && ent.status === "triggered" && fin(ent.price) && m != null && dias.has(ent.date)) o.marcas.push({ t: epochNY(ent.date, m), v: ent.price, etiqueta: "Disparo", color: C.ambar });
  }
  return o;
}
async function dibujarGrafico(id, simbolo) {
  const g = S.graf[id] = S.graf[id] || { rango: "1d|5m" };
  g.simbolo = simbolo;
  const cuerpo = document.getElementById(id + "-cuerpo"), tit = document.getElementById(id + "-tit"), ley = document.getElementById(id + "-ley");
  if (!cuerpo) return;
  if (!simbolo) {
    cuerpo.innerHTML = '<div class="vacio">Escribe un ticker en la casilla <b>Ticker</b> de arriba o elige uno en el escáner.</div>';
    if (ley) ley.innerHTML = "";
    return;
  }
  cuerpo.innerHTML = `<div class="vacio"><span class="girando" style="display:inline-block;vertical-align:-2px"></span>&nbsp; Cargando velas de ${esc(simbolo)}…</div>`;
  const [rango, intervalo] = g.rango.split("|");
  try {
    const d = await api(`/api/velas?simbolo=${encodeURIComponent(simbolo)}&rango=${rango}&intervalo=${intervalo}`);
    if (g.simbolo !== simbolo || g.rango !== `${rango}|${intervalo}`) return;
    const sup = superposiciones(simbolo, d);
    if (tit) tit.innerHTML = `${esc(simbolo)} <span class="nota">${esc(d.nombre || "")}</span>`;
    G.velas(cuerpo, d, sup);
    if (ley) {
      const ult = d.barras.length ? d.barras[d.barras.length - 1].c : d.precio;
      const ref = /m$/.test(intervalo) ? d.cierre_previo : (d.barras.length ? d.barras[0].o : null);
      const cambio = fin(ult) && fin(ref) && ref ? (ult / ref - 1) * 100 : null;
      let h = `<span>Último <b class="num">${n2(ult)}</b>${cambio != null ? ` <b class="${cambio >= 0 ? "sube" : "baja"} num">${signo(cambio, 2, " %")}</b>` : ""}</span>`;
      for (const l of sup.lineas) h += `<span><i style="background:${l.color}"></i>${esc(l.etiqueta.trim())} ${n2(l.v)}</span>`;
      if (sup.caja) h += `<span><i style="background:rgba(167,139,250,.5)"></i>${esc(sup.caja.etiqueta)}</span>`;
      h += `<span class="nota">Yahoo, con retraso · hora de Nueva York</span>`;
      ley.innerHTML = h;
    }
  } catch (e) {
    cuerpo.innerHTML = `<div class="vacio">${esc(e.message)}</div>`;
    if (ley) ley.innerHTML = "";
  }
}

/* ------------------------------------------------------------ navegación y cabecera */
function pintarNav() {
  let h = "", grupo = null;
  for (const s of SKILLS) {
    if (s.grupo && s.grupo !== grupo) { grupo = s.grupo; h += `<div class="nav-grupo">${esc(grupo)}</div>`; }
    h += `<button class="nav-item" data-ir="${s.id}">` +
      `<span class="nav-icono" style="color:${s.color}">${icono(s.icono)}</span>` +
      `<span class="nav-texto"><b>${esc(s.nombre)}</b><small>${esc(s.desc)}</small></span>` +
      (s.paso ? `<span class="nav-paso">${s.paso}</span>` : "") + `<span class="punto" data-punto="${s.id}"></span></button>`;
  }
  $("#nav").innerHTML = h;
  marcarNav();
}
function marcarNav() {
  for (const b of $$(".nav-item")) b.classList.toggle("activo", b.dataset.ir === S.vista);
  for (const p of $$("[data-punto]")) {
    const s = S.salidas[p.dataset.punto];
    p.className = "punto" + (s ? (s.estado === "vivo" ? " corriendo" : s.estado === "ok" ? " listo" : "") : "");
  }
}
function refrescarCabecera() {
  const modo = $("#modo");
  document.body.classList.toggle("cuenta-real", esReal());
  if (esReal()) { modo.className = "pastilla real"; modo.innerHTML = "<b>DINERO REAL</b>"; modo.title = "Esta mesa opera en tu cuenta real de Alpaca. Para volver a la de prueba: python instalar.py prueba"; }
  else { modo.className = "pastilla paper"; modo.innerHTML = "<b>Paper</b>&nbsp;modo prueba"; }
}
function pintarReloj() {
  const r = S.reloj, el = $("#reloj");
  if (!r) return;
  const razon = { weekend: "fin de semana", holiday: "feriado", "before the open": "antes de la apertura", "after the close": "después del cierre", "pre-market": "antes de la apertura" };
  const motivo = razon[r.reason] || (/holiday/i.test(r.reason || "") ? "feriado" : r.reason || "");
  const prox = r.next_open ? r.next_open.replace(/^(\d{4})-(\d{2})-(\d{2}) /, (m, y, mo, d) => `${d}/${mo} `) : "";
  el.innerHTML = `<span class="luz ${r.open ? "abierto" : "cerrado"}"></span><span>NYSE <b>${r.open ? "abierta" : "cerrada"}</b>` +
    `${r.open ? (r.early_close ? ` · cierre anticipado ${esc(r.early_close)}` : "") : ` · ${esc(motivo)}${prox ? ` · abre ${esc(prox)}` : ""}`} · NY ${esc((r.now_new_york || "").slice(11))}</span>`;
  el.title = "Reloj de la NYSE (trader-alerts). Hora de Nueva York.";
}
async function actualizarReloj() {
  const s = await ejecutar("alerts", "clock", {}, { silencioso: true, json: true });
  if (s.datos) { S.reloj = s.datos; pintarReloj(); }
}
const CLAVES_TICKER = [["entry", "symbol"], ["exit", "symbol"], ["news", "tickers"], ["analyst", "tickers"], ["alerts", "symbol"], ["alerts", "symbols"], ["broker", "flat_symbol"], ["broker", "fill_symbol"]];
function ponerTicker(t, avisar = false) {
  t = String(t || "").trim().toUpperCase();
  if (t && !RE_TICKER.test(t)) { aviso(`"${esc(t)}" no parece un ticker (usa letras, como TSLA o BRK.B).`, "mal"); $("#ticker").value = S.ticker; return; }
  S.ticker = t;
  localStorage.setItem("mesa.ticker", t);
  $("#ticker").value = t;
  for (const [s, k] of CLAVES_TICKER) { FORM[s] = FORM[s] || {}; FORM[s][k] = t; }
  guardarForm();
  if (avisar && t) aviso(`Ticker activo: <b>${esc(t)}</b>. Ya está en los formularios de todas las skills.`, "ok");
  renderVista();
}

/* ------------------------------------------------------------ vistas */
const HACER = {};
const VISTAS = {};

function irA(id) {
  if (!VISTAS[id]) id = "inicio";
  S.vista = id;
  if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
  renderVista();
  marcarNav();
}
function renderVista() {
  const sk = SKILL[S.vista], v = VISTAS[S.vista];
  $("#titulo").textContent = sk.nombre;
  $("#subtitulo").innerHTML = (sk.cmd ? `<b>${esc(sk.cmd)}</b> · ` : "") + esc(sk.desc);
  const cont = $("#contenido");
  const scroll = cont.scrollTop, misma = cont.dataset.vista === S.vista;
  cont.innerHTML = v.html();
  cont.dataset.vista = S.vista;
  if (misma) cont.scrollTop = scroll; else cont.scrollTop = 0;
  pintarConsola(S.vista);
  pintarBotones(S.vista);
  if (v.despues) v.despues();
}
const pintarVisual = (skill) => { if (S.vista === skill && VISTAS[skill].visual) VISTAS[skill].visual(); };

/* ============ INICIO ============ */
VISTAS.inicio = {
  html() {
    const c = cfg(), r = A("risk"), hoy = hoyNY();
    const riesgoHoy = r && r.date === hoy ? (r.today || {}) : {};
    const usado = riesgoHoy.loss_at_risk || 0, limite = c.max_daily_loss_usd || 0;
    const entradas = riesgoHoy.entries_placed || 0;
    const w = A("watchlist"), tm = A("timemachine");
    return `<div class="rejilla r4">
      ${kpi("Presupuesto", usd(c.budget, 0), `${c.cash_buffer_pct ?? "—"} % siempre en efectivo · posición máx. ${usd(capPosicion(), 0)}`)}
      ${kpi("Pérdida máx. por operación", usdN(c.max_loss_per_trade_usd), c.budget ? `${n2(c.max_loss_per_trade_usd / c.budget * 100, 1)} % del presupuesto · R:R mínimo ${c.min_reward_risk ?? "—"}` : "")}
      ${kpi("Riesgo usado hoy", `${usdN(usado)} <span class="nota">de ${usdN(limite)}</span>`, r && r.date === hoy ? "Según la última revisión de riesgo" : "Sin revisión de riesgo hoy", medidor(limite ? usado / limite : 0))}
      ${kpi("Entradas hoy", `${entradas} <span class="nota">de ${c.max_trades_per_day ?? "—"}</span>`, `Entradas ${c.no_entries_before || "09:45"}–${c.no_entries_after || "15:30"} NY · cerrar a las ${c.flat_by || "15:55"}`, medidor(c.max_trades_per_day ? entradas / c.max_trades_per_day : 0))}
    </div>
    ${tarjeta("Flujo del día", `<div class="flujo">${pasosFlujo()}</div>`, `<span class="nota">Haz clic en un paso para abrirlo</span>`, "mt")}
    <div class="rejilla r-21 mt">
      ${panelGrafico("ini", "Gráfico")}
      <div class="rejilla" style="align-content:start">
        ${tarjeta("Último escaneo", w ? `<div id="ini-scan"></div><div class="nota mt-s">${esc(w.mode === "orb" ? "Rupturas de apertura" : "Escaneo diario")} · datos de ${esc(w.as_of || "")} · ${(w.hits || []).length} coincidencias. Clic en una barra para filtrar.</div>` : `<div class="vacio">Aún no escaneas. <a href="#scanner" data-ir="scanner">Abrir el escáner</a></div>`)}
        ${tarjeta("Máquina del tiempo", tm ? `<div id="ini-tm"></div><div class="mt-s"><b style="color:${colorVeredicto(tm.verdict)}">${esc(traducirVeredicto(tm.verdict))}</b> <span class="nota">· ${esc((tm.plan || {}).symbol || "")} ${esc((tm.plan || {}).date || "")}</span></div>` : `<div class="vacio">Sin simulaciones todavía.</div>`)}
      </div>
    </div>`;
  },
  despues() {
    const plan = A("plan"), sim = S.ticker || (plan && plan.symbol) || "";
    dibujarGrafico("ini", sim);
    const w = A("watchlist");
    if (w && $("#ini-scan")) {
      const cuenta = {};
      for (const h of w.hits || []) for (const s of h.setups || []) cuenta[s] = (cuenta[s] || 0) + 1;
      G.barras($("#ini-scan"), Object.entries(cuenta).map(([k, v]) => ({ etiqueta: corto(k), valor: v, color: (SETUPS[k] || [0, C.violeta])[1], tip: `${(SETUPS[k] || [k])[0]}: ${v} gráficos`, clave: k })),
        { alto: 190, formato: (v) => String(v), alClic: (it) => { S.filtroScan.setup = it.clave; irA("scanner"); } });
    }
    const tm = A("timemachine");
    if (tm && tm.mc && $("#ini-tm")) dona($("#ini-tm"), tm.mc);
  },
};
function dona(el, mc) {
  G.dona(el, [
    { etiqueta: "Objetivo primero", valor: mc.p_target, color: C.verde },
    { etiqueta: "Stop primero", valor: mc.p_stop, color: C.rojo },
    { etiqueta: "Ninguno al cierre", valor: mc.p_neither, color: "rgba(255,255,255,.35)" },
  ], { centro: prob(mc.p_target), sub: "objetivo primero", titulo: "Resultados simulados" });
}
function pasosFlujo() {
  const hoy = hoyNY(), w = A("watchlist"), e = A("entry"), p = A("plan"), tm = A("timemachine"), o = A("orders"), r = A("risk"), b = A("broker");
  const ords = listaOrdenes(o);
  const pasos = [
    ["scanner", w ? "hecho" : "", w ? `${(w.hits || []).length} coincidencias` : "Sin escanear"],
    ["news", S.salidas.news && S.salidas.news.estado !== "vivo" ? "hecho" : "", S.salidas.news ? "Revisadas hoy aquí" : "Sin revisar"],
    ["entry", e ? ({ triggered: "hecho", waiting: "alerta", expired: "mal" }[e.status] || "alerta") : "", e ? `${e.symbol} · ${ES_ESTADO[e.status] || e.status}` : "Sin señal"],
    ["exit", p ? (p.date === hoy ? "hecho" : "alerta") : "", p ? `${p.symbol} · ${p.date === hoy ? "hoy" : p.date}` : "Sin plan"],
    ["timemachine", tm ? "hecho" : "", tm ? traducirVeredicto(tm.verdict) : "Sin simular"],
    ["budget", ords.length ? "hecho" : "", ords.length ? `${ords[0].qty || ""} ${ords[0].symbol || ""}` : "Sin orden"],
    ["risk", r ? (r.block ? "mal" : r.date === hoy ? "hecho" : "alerta") : "", r ? `${r.pass} PASS · ${r.block} BLOCK` : "Sin revisar"],
    ["broker", b ? "hecho" : "", b ? `${(b.orders || []).filter((x) => x.date === hoy).length} decisiones hoy` : "Sin decisiones"],
  ];
  return pasos.map(([id, est, sub]) => `<div class="paso ${est}" data-ir="${id}"><div class="n"><i></i>Paso ${SKILL[id].paso}</div><b>${esc(SKILL[id].nombre)}</b><small title="${esc(sub)}">${esc(sub)}</small></div>`).join("");
}

/* ============ PILOTO AUTOMÁTICO ============ */
const FASES = {
  detenido: ["Apagado", ""], arrancando: ["Encendiendo", "vivo"], preparando: ["Preparando la lista", "vivo"],
  esperando_apertura: ["Esperando la apertura", "espera"], esperando_rango: ["Formando el rango", "espera"],
  vigilando: ["Vigilando", "vivo"], procesando: ["Armando el plan", "vivo"], senal: ["ENTRA AHORA", "entrar"],
  en_posicion: ["En posición", "posicion"], cerrar: ["CIERRA AHORA", "cerrar"], sin_entradas: ["Sin más entradas hoy", "espera"],
  limite: ["Límite diario alcanzado", "espera"], sin_candidatas: ["Sin candidatas", "espera"],
  muerto: ["El bot murió", "cerrar"],
};
const ES_LISTA = { vigilando: ["Vigilando", "cian"], procesando: ["Armando plan", "ambar"], senal: ["Señal", "verde"], operada: ["Operada", "violeta"], descartada: ["Descartada", "rojo"], vencida: ["Sin ruptura", ""] };
VISTAS.piloto = {
  html() {
    const p = S.piloto || {}, c = cfg();
    const real = esReal();
    return `${real ? `<div class="aviso mal"><b>Esta mesa opera con DINERO REAL.</b> El piloto busca las entradas y te propone cada compra: solo se envía si pulsas <b>Comprar</b>. El stop, el objetivo y el cierre del día son automáticos, así que deja la mesa abierta hasta que venda. Puedes perder dinero.${(p.falta_real || []).length ? `<br><b>Todavía no puede operar.</b> Falta: ${p.falta_real.map(esc).join("; ")}.` : ""}</div>` : `<div class="aviso info">El piloto prepara la lista, vigila la entrada y arma el plan completo (stop, objetivo, acciones y revisión de riesgo). <b>Modo manual:</b> te avisa ENTRA AHORA y tú confirmas con <b>/trader-broker</b> en Claude. <b>Modo paper automático:</b> compra y vende solo en tu cuenta de prueba de Alpaca, con <b>dinero ficticio</b>.</div>`}
    <div class="rejilla r-21 mt">
      <div class="tarjeta vidrio">
        <div class="tarjeta-cab"><h3>Tu monto</h3><div class="der" id="pil-estado"></div></div>
        <div class="fila" style="align-items:flex-end;gap:14px">
          <div class="campo" style="width:230px"><label for="pil-monto">Monto para operar (US$)</label><input class="entrada monto num" id="pil-monto" inputmode="decimal" value="${esc(p.monto ?? c.budget ?? "")}" placeholder="1000"></div>
          <span id="pil-botones"></span>
        </div>
        <label class="check mt-s${real ? " oculto" : ""}"><input type="checkbox" id="pil-auto" ${p.auto && !real ? "checked" : ""}> Encenderlo solo cada vez que abro la mesa</label>
        <div class="campo mt-s"><label>Cuando haya una señal</label>${real ? `<div class="nota">Te avisa con sonido y <b>tú confirmas la compra aquí</b>. Con dinero real no hay compras automáticas ni encendido automático.</div>` : `<div class="pestanas" id="pil-modo" style="align-self:flex-start">
          <button data-modo="manual">Me avisa y yo confirmo</button><button data-modo="paper_auto">Paper automático (Alpaca)</button></div>`}</div>
        <div class="campo mt-s"><label>Estrategia${real ? "" : " (solo en paper automático)"}</label><div class="pestanas" id="pil-estr" style="align-self:flex-start">
          <button data-estr="ambas">Las dos</button><button data-estr="nasdaq">Solo Nasdaq</button><button data-estr="acciones">Solo acciones</button></div></div>
        <div id="pil-alpaca" class="mt-s"></div>
        <div id="pil-fase" class="fase mt-s"></div>
        <div id="pil-nq" class="mt-s"></div>
        <div id="pil-amp" class="mt-s"></div>
        <div class="nota mt-s">Usa tus reglas: pérdida máx. <b>${usdN(c.max_loss_per_trade_usd)}</b> por operación y <b>${usdN(c.max_daily_loss_usd)}</b> por día, hasta <b>${c.max_trades_per_day ?? 3}</b> operaciones, entradas ${esc(c.no_entries_before || "09:45")}–${esc(c.no_entries_after || "15:30")} y cierre a las ${esc(c.flat_by || "15:55")} (Nueva York). <a href="#reglas" data-ir="reglas">Cambiarlas</a></div>
      </div>
      ${tarjeta("Cómo decide", `<ol class="lista-pasos">
        <li><b>Antes de abrir:</b> escanea unas 6.000 acciones y se queda con setups alcistas (ruptura de 20 días, bandera, recuperó la media de 20, rebote) cuyo precio quepa al menos 3 veces en tu posición máxima.</li>
        <li><b>Noticias:</b> lee las de las 15 mejores y descarta las que tienen un titular propio sobre resultados recién publicados, suspensiones, fusiones, decisiones regulatorias o riesgos graves. La skill <b>Analista</b> confirma en la SEC cuáles publicaron resultados hace 3 días o menos y también las descarta. Vigila 8.</li>
        <li><b>Desde las 9:50:</b> revisa cada minuto si alguna cierra sobre el máximo del rango de apertura (15 min). Una ruptura de hace más de 15 min ya no cuenta.</li>
        <li><b>Filtro de mercado:</b> solo sigue si en ese momento el SPY está sobre su apertura y sobre la mitad de su rango de 15 min.</li>
        <li><b>Amplitud:</b> además, más del 55 % de las 400 acciones más negociadas tiene que ir sobre su apertura (datos de Alpaca, solo lectura). Así solo compra cuando la subida es de casi todo el mercado.</li>
        <li><b>Si una rompe:</b> stop a la mitad del rango y objetivo 1R (ganar lo mismo que arriesga), calculado con el precio de ese momento; si ya subió más de 0,5R desde la ruptura, no lo persigue. Luego tamaño según tus límites y revisión de riesgo. La <b>Máquina del tiempo</b> simula 10.000 veces y queda anotada, pero no frena la compra.</li>
        <li><b>Nasdaq${real ? "" : " (solo en paper automático)"}:</b> cada media hora, de 10:00 a 15:30, compara el QQQ con lo que suele moverse a esa hora en las últimas 14 sesiones. Si rompe hacia arriba compra TQQQ; si rompe hacia abajo compra SQQQ, un fondo que sube cuando el Nasdaq baja. Vende cuando la señal termina o a la hora de cierre. Stop de protección a 3 % y cada fondo una vez al día.</li>
        <li><b>Salida:</b> el stop y el objetivo van en la orden bracket y el broker los ejecuta; a la hora de cierre te avisa para vender lo que quede.</li>
        <li><b>Vida del bot${real ? "" : " (paper automático)"}:</b> tiene su propio saldo, que empieza con tu monto, y <b>cada operación usa todo ese saldo</b> (crece con las ganancias y baja con las pérdidas). Si baja de la línea de muerte, se apaga y no vuelve a operar hasta que lo revivas.</li></ol>`)}
    </div>
    <div id="pil-dias" class="mt"></div>
    <div id="pil-vida" class="mt"></div>
    <div id="pil-senal"></div>
    <div class="rejilla r-21 mt">
      ${tarjeta(`Lista del día <span class="nota" id="pil-fecha"></span>`, `<div id="pil-lista"></div>`)}
      ${tarjeta("Descartadas por noticias", `<div id="pil-desc"></div>`)}
    </div>
    <div class="mt">${tarjeta(`Registro de señales <span class="nota">(qué habría pasado siguiendo cada señal al pie de la letra)</span>`, `<div id="pil-reg"></div>`)}</div>
    <div class="mt">${tarjeta("Bitácora", `<div class="consola" id="pil-log" style="max-height:300px"></div>`)}</div>`;
  },
  despues() {
    $("#pil-auto").onchange = async (e) => {
      try { S.piloto = await api("/api/piloto/auto", { auto: e.target.checked }); aviso(e.target.checked ? "Se encenderá solo cada vez que abras la mesa." : "Ya no se encenderá solo.", "ok"); }
      catch (err) { aviso(esc(err.message), "mal"); }
    };
    $("#pil-monto").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); const b = $("[data-hacer='piloto.iniciar']"); if (b) b.click(); } });
    for (const b of $$("#pil-modo button")) b.onclick = () => cambiarModo(b.dataset.modo);
    for (const b of $$("#pil-estr button")) b.onclick = () => cambiarEstrategia(b.dataset.estr);
    this._clave = null;
    this.visual();
  },
  visual() {
    const p = S.piloto;
    if (!p || !$("#pil-fase")) return;
    const [nombreFase, claseFase] = p.fase === "cerrar" && enAlpaca(p.posicion) ? ["Cerrando la posición", "posicion"]
      : p.fase === "senal" && p.modo === "real" ? ["CONFIRMA LA COMPRA", "entrar"] : (FASES[p.fase] || [p.fase, ""]);
    for (const b of $$("#pil-modo button")) b.classList.toggle("activo", b.dataset.modo === (p.modo || "manual"));
    const estr = operaAlpaca(p) ? (p.estrategia || "ambas") : "acciones";
    for (const b of $$("#pil-estr button")) { b.classList.toggle("activo", b.dataset.estr === estr); b.disabled = !operaAlpaca(p); }
    $("#pil-nq").innerHTML = estr === "acciones" ? "" : tarjetaNasdaq(p.nasdaq);
    const al = p.alpaca || {};
    $("#pil-alpaca").innerHTML = p.modo === "real"
      ? (al.cuenta ? `<div class="aviso mal"><b>Cuenta real</b> terminada en ${esc(String(al.cuenta).slice(-3))} · ${esc(al.estado || "")} · efectivo ${usd(al.efectivo)}. El bot usa solo el monto que escribas arriba, no todo tu efectivo.</div>`
        : `<div class="nota">Al pulsar <b>Iniciar piloto</b> compruebo tu cuenta real y que tu efectivo alcance para el monto.</div>`)
      : p.modo === "paper_auto"
      ? `<div class="aviso ok"><b>Paper automático activo.</b> Cuenta de prueba ${esc(al.cuenta || "")} · ${esc(al.estado || "")} · efectivo ficticio ${usd(al.efectivo, 0)}. El bot compra y vende solo, con dinero ficticio, usando tu monto de ${usd(p.monto ?? cfg().budget, 0)} y tus reglas.</div>`
      : p.claves_alpaca
        ? `<div class="nota">Encontré tus claves de Alpaca. Elige <b>Paper automático</b> para que el bot opere solo en tu cuenta de prueba.</div>`
        : `<div class="nota">Para el modo paper automático necesitas las claves de tu cuenta de prueba de Alpaca. Guárdalas con <code class="cmd">python instalar.py claves</code>; cómo sacarlas está en INSTALACION.md. Nunca las pegues en un chat.</div>`;
    $("#pil-estado").innerHTML = `${p.prueba ? etiqueta("MODO PRUEBA · NY " + (p.reloj_ny || "").slice(11, 16), "ambar") : ""}${etiqueta(p.activo ? "Encendido" : "Apagado", p.activo ? "verde" : "")}`;
    const cambia = (id, clave, fn) => { const el = $(id); if (el && el.dataset.clave !== clave) { el.dataset.clave = clave; fn(el); } };
    cambia("#pil-botones", String(!!p.activo), (el) => {
      el.innerHTML = p.activo
        ? `<button class="boton peligro" data-hacer="piloto.detener">${icono("equis")}Apagar piloto</button>`
        : `<button class="boton grande" data-hacer="piloto.iniciar">${icono("rayo")}Iniciar piloto</button>`;
    });
    const am = p.amplitud || {};
    $("#pil-amp").innerHTML = am.pct != null
      ? `<div class="fila" style="justify-content:space-between"><span class="nota">Amplitud del mercado <span class="num">(${esc(am.hora || "")} NY)</span></span>${etiqueta(am.ok ? "opera" : "no opera", am.ok ? "verde" : "rojo")}</div>
         <div style="position:relative;margin-top:6px"><div class="medidor" style="margin-top:0"><i style="width:${Math.round(am.pct * 100)}%;background:${am.ok ? "linear-gradient(90deg,#34d399,#67e8f9)" : "linear-gradient(90deg,#fbbf24,#fb7185)"}"></i></div>
         <span title="Mínimo para operar: 55 %" style="position:absolute;left:55%;top:-4px;bottom:-4px;width:2px;background:#fde68a;border-radius:2px"></span></div>
         <div class="nota" style="margin-top:4px"><b class="num">${Math.round(am.pct * 100)} %</b> de ${am.n} acciones van sobre su apertura · mínimo 55 %</div>`
      : `<div class="nota">Amplitud del mercado: ${esc(am.detalle || "se mide desde las 9:35 de Nueva York, con la bolsa abierta.")}</div>`;
    $("#pil-fase").className = `fase mt-s ${claseFase}`;
    $("#pil-fase").innerHTML = `<b>${esc(nombreFase)}</b><span>${esc(p.fase_texto || "")}</span>`;
    $("#pil-fecha").textContent = p.fecha ? `para el ${p.fecha}` : "";
    const pp = enAlpaca(p.posicion) ? p.posicion : null;
    cambia("#pil-dias", JSON.stringify([p.dias, p.modo, estr, ((p.vida || {}).historial || []).length, pp && pp.symbol, pp && pp.pl_ficticio, (p.reloj_ny || "").slice(0, 10)]), (el) => this.dias(el, p, pp, estr));
    cambia("#pil-vida", JSON.stringify([p.vida, p.modo, p.activo]), (el) => this.vida(el, p));
    this.senal(p);
    // lista
    const lista = p.lista || [];
    $("#pil-lista").innerHTML = lista.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Ticker</th><th>Setups</th><th class="der">Precio</th><th class="der">Acciones máx.</th><th>Estado</th><th>Último</th></tr></thead><tbody>${lista.map((x) => {
      const [t, cls] = ES_LISTA[x.estado] || [x.estado, ""];
      return `<tr class="clic" data-ticker="${esc(x.symbol)}"><td><b>${esc(x.symbol)}</b></td><td>${(x.setups || []).map((s) => `<span class="etiqueta" style="color:${(SETUPS[s] || [0, "#fff"])[1]}">${esc(corto(s))}</span>`).join("")}</td><td class="der">${n2(x.price)}</td><td class="der">${x.acciones_max ?? "—"}</td><td>${etiqueta(t, cls)}</td><td class="envolver nota">${esc(x.ultimo || "")}</td></tr>`;
    }).join("")}</tbody></table></div>` : `<div class="vacio">${p.activo ? "Preparando..." : "Enciende el piloto para armar la lista del día."}</div>`;
    const desc = p.descartadas || [];
    $("#pil-desc").innerHTML = desc.length ? desc.map((d) => `<div class="noticia"><div class="meta">${etiqueta(d.symbol, "rojo")}</div><p>${esc(d.motivo)}</p></div>`).join("") : `<div class="vacio">Ninguna.</div>`;
    const reg = p.registro || [];
    cambia("#pil-reg", JSON.stringify(reg), () => this.registro(reg));
    $("#pil-log").innerHTML = (p.log || []).slice(-80).reverse().map((l) => `<span class="${l.nivel === "err" ? "err" : ""}">${esc(l.ny)}  ${l.nivel === "evento" ? "★ " : ""}${esc(l.txt)}</span>`).join("\n") || '<span class="vacia">Sin actividad todavía.</span>';
  },
  dias(el, p, pos, estr) {
    if (!operaAlpaca(p) || !p.vida) { el.innerHTML = ""; return; }
    const hoy = (p.reloj_ny || "").slice(0, 10) || hoyNY();
    const dinero = (x) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${usd(Math.abs(x))}`;
    const clase = (x) => x > 0 ? "sube" : x < 0 ? "baja" : "";
    const ops = (p.vida.historial || []).filter((h) => h.fecha.slice(0, 10) === hoy);
    const plHoy = ops.reduce((s, h) => s + h.pl, 0);
    const dias = (p.dias || []).slice(-20);
    const gana = dias.filter((d) => d.pl > 0).length, pierde = dias.filter((d) => d.pl < 0).length, nada = dias.length - gana - pierde;
    const [eg, ep, en] = ESPERADO_20[estr] || ESPERADO_20.ambas;
    el.innerHTML = tarjeta("Resultado por día", `<div class="rejilla r-12" style="align-items:center">
      <div>
        <div class="nota">Hoy <span class="num">${esc(hoy)}</span> (${tipoDinero()})</div>
        <div style="font-size:40px;font-weight:700;letter-spacing:-.5px" class="num ${clase(plHoy)}">${dinero(plHoy)}</div>
        <div class="nota">${ops.length ? `${ops.length} ${ops.length === 1 ? "operación cerrada" : "operaciones cerradas"}: ${ops.map((h) => `${esc(h.symbol)} ${dinero(h.pl)}`).join(", ")}` : "Todavía no hay operaciones cerradas hoy."}</div>
        ${pos ? `<div class="nota mt-s">Abierta ahora: <b>${esc(pos.symbol)}</b> <b class="num ${clase(pos.pl_ficticio || 0)}">${fin(pos.pl_ficticio) ? dinero(pos.pl_ficticio) : "esperando precio"}</b></div>` : ""}
        <div class="cifras mt-s">${cifra("Días que ganó", gana, gana ? "sube" : "")}${cifra("Días que perdió", pierde, pierde ? "baja" : "")}${cifra("Días sin operar", nada)}</div>
        <div class="nota mt-s">En las pruebas, de cada 20 días: gana ${eg}, pierde ${ep} y no opera ${en}. Ninguna estrategia gana todos los días.</div>
      </div>
      <div>${dias.length ? `<div class="nota">${dias.length === 1 ? "Último día" : `Últimos ${Math.min(12, dias.length)} días`} (US$)</div><div id="pil-dias-graf"></div>` : `<div class="vacio">El primer resultado aparecerá al cierre de la próxima sesión, haya operado o no.</div>`}</div>
    </div>`);
    if (dias.length) {
      G.barras($("#pil-dias-graf"), dias.slice(-12).map((d) => ({ etiqueta: `${+d.fecha.slice(8)}/${+d.fecha.slice(5, 7)}`, valor: d.pl, color: d.pl >= 0 ? C.verde : C.rojo,
        tip: `${d.ops ? `${d.ops} ${d.ops === 1 ? "operación" : "operaciones"}, ${d.ganadas} ganada${d.ganadas === 1 ? "" : "s"}` : "sin operar"} · saldo ${usd(d.saldo)}` })), { formato: (x) => x ? signo(x, 2) : "0", alto: 220, titulo: "Resultado de cada día" });
    }
  },
  vida(el, p) {
    const v = p.vida;
    if (!v) {
      el.innerHTML = operaAlpaca(p) ? "" : `<div class="nota">La <b>vida del bot</b> (saldo propio que parte con tu monto y muere bajo una línea) funciona en modo <b>Paper automático</b>.</div>`;
      return;
    }
    const res = v.saldo - v.inicial, margen = v.saldo - v.linea;
    const frac = (v.inicial - v.linea) > 0 ? margen / (v.inicial - v.linea) : 1;
    const hist = v.historial || [];
    el.innerHTML = tarjeta(`Vida del bot ${v.muerto ? etiqueta("murió el " + (v.murio || ""), "rojo") : etiqueta("vivo", "verde")}`,
      `<div class="rejilla r-12" style="align-items:center">
        <div>
          <div class="nota">Saldo del bot (${tipoDinero()})</div>
          <div style="font-size:40px;font-weight:700;letter-spacing:-.5px" class="num ${res > 0 ? "sube" : res < 0 ? "baja" : ""}">${usd(v.saldo)}</div>
          <div class="nota">Empezó con ${usd(v.inicial)} el ${esc(v.nacio || "")} · ${res >= 0 ? "+" : "−"}${usd(Math.abs(res))} (${signo(v.inicial ? res / v.inicial * 100 : 0, 1, " %")})</div>
          <div class="mt-s nota">Margen antes de morir: <b class="${margen < 1.5 ? "baja" : ""}">${usd(Math.max(0, margen))}</b> sobre la línea de ${usd(v.linea)}</div>
          <div class="medidor${frac < 0.35 ? " alto" : ""}"><i style="width:${Math.max(0, Math.min(1, frac)) * 100}%"></i></div>
          ${v.muerto ? `<div class="aviso mal mt-s">El bot murió: su saldo bajó de ${usd(v.linea)}. No volverá a operar hasta que lo revivas. Revisa el registro de señales antes de darle otra vida.</div>
            <div class="acciones"><button class="boton" data-hacer="piloto.revivir" ${p.activo ? "disabled" : ""}>${icono("rayo")}Revivir con ${usd(p.monto ?? v.inicial, 0)}</button></div>` : ""}
          <div class="fila mt-s"><span class="nota">Muere bajo US$</span><input class="entrada num" id="pil-linea" style="width:90px" inputmode="decimal" value="${esc(v.linea)}"><button class="boton mini sec" data-hacer="piloto.linea">Cambiar línea</button></div>
        </div>
        <div>${hist.length ? `<div class="nota">Saldo después de cada operación</div><div id="pil-vida-graf"></div>` : `<div class="vacio">Aún no hay operaciones en esta vida. Cada compra y venta en tu cuenta ${esReal() ? "real" : "paper"} sumará o restará aquí.</div>`}</div>
      </div>`);
    if (hist.length) {
      const etq = ["inicio", ...hist.map((h) => `${h.fecha.slice(5, 10)} ${h.symbol}`)];
      G.lineas($("#pil-vida-graf"), etq, [
        { nombre: "Saldo", color: v.saldo >= v.inicial ? C.verde : C.rojo, valores: [v.inicial, ...hist.map((h) => h.saldo)] },
        { nombre: "Línea de muerte", color: "rgba(251,113,133,.55)", valores: etq.map(() => v.linea) },
      ], { formato: (x) => usd(x), alto: 220 });
    }
  },
  senal(p) {
    const el = $("#pil-senal");
    const s = p.senal, pos = p.posicion;
    const clave = s ? `s${s.id}-${s.estado}` : pos ? `p${pos.id}-${pos.modo || ""}-${pos.llenada ? 1 : 0}-${pos.cierre_pedido ? "c" : "a"}` : "nada";
    if (clave === this._clave) { this.actualizarSenal(p); return; }
    this._clave = clave;
    if (enAlpaca(pos)) {
      const real = pos.modo === "real";
      el.innerHTML = `<div class="tarjeta vidrio senal-card posicion mt"><div class="senal-cab"><b>En posición ${real ? "REAL" : "PAPER"} · ${esc(pos.symbol)}</b>${real ? etiqueta("dinero real", "rojo") : etiqueta("dinero ficticio", "verde")}<span class="nota">${pos.qty} ${pos.qty === 1 ? "acción" : "acciones"} · ${pos.llenada ? `comprada a ${n2(pos.entrada_real)}` : "orden enviada, esperando ejecución"}</span></div>
        <div class="barra-pos mt" id="pil-barra"><div class="riel"><i class="marca-precio"></i></div><div class="fila" style="justify-content:space-between"><span class="baja">Stop ${n2(pos.stop)} (−1R)</span><span>Entrada ${n2(pos.entrada_real ?? pos.entry)}</span><span class="sube">Objetivo ${n2(pos.target)} (+${n2(pos.target_r, 1)}R)</span></div></div>
        <div class="cifras mt-s" id="pil-pos-cifras"></div>
        <div class="nota mt-s">El stop y el objetivo esperan en Alpaca y se ejecutan solos. A las ${esc(pos.flat_by || "15:55")} cierro la posición automáticamente. ${real ? "Deja la mesa y el computador encendidos hasta entonces." : "No tienes que hacer nada."}</div>
        <div class="acciones"><button class="boton sec" data-hacer="piloto.cerrar_ahora">${icono("equis")}Cerrar posición ahora</button></div></div>
        <div class="mt">${panelGrafico("pil", pos.symbol, "1d|5m")}</div>`;
      dibujarGrafico("pil", pos.symbol);
      this.actualizarSenal(p);
      return;
    }
    if (s && p.modo === "real") {
      const enviada = s.estado !== "pendiente";
      el.innerHTML = `<div class="tarjeta vidrio senal-card entrar mt"><div class="senal-cab"><span class="pulso"></span><b>¿Compras ${esc(s.symbol)}?</b>${etiqueta("dinero real", "rojo")}<span class="nota" id="pil-vence"></span></div>
        <div class="cifras mt-s">${cifra("Comprar", `${s.qty} ${s.qty === 1 ? "acción" : "acciones"}`)}${cifra("Cuesta cerca de", usd(s.qty * s.entry))}${cifra("Stop", n2(s.stop), "baja")}${cifra("Objetivo", n2(s.target), "sube")}${cifra("Pérdida estimada si toca el stop", usd(s.max_loss), "baja")}${fin(s.costo_est) ? cifra("Costo estimado (ida y vuelta)", usd(s.costo_est)) : ""}</div>
        <div class="nota mt-s">Se compra a mercado: el precio final puede variar un poco. El stop limita la pérdida, pero si el precio salta puede vender más abajo. Si no respondes a tiempo, no se compra nada.</div>
        <div class="acciones"><button class="boton grande" data-hacer="piloto.comprar" ${enviada ? "disabled" : ""}>${icono("check")}${enviada ? "Enviando la orden..." : `Comprar con ${usd(s.qty * s.entry)} de dinero real`}</button>${enviada ? "" : `<button class="boton sec" data-hacer="piloto.no_entre">${icono("equis")}No comprar</button>`}</div></div>
        <div class="mt">${panelGrafico("pil", s.symbol, "1d|5m")}</div>`;
      dibujarGrafico("pil", s.symbol);
    } else if (s && s.estado === "pendiente") {
      el.innerHTML = `<div class="tarjeta vidrio senal-card entrar mt"><div class="senal-cab"><span class="pulso"></span><b>ENTRA AHORA · ${esc(s.symbol)}</b><span class="nota" id="pil-vence"></span></div>
        <div class="cifras mt-s">${cifra("Comprar", `${s.qty} acciones`)}${cifra("Entrada aprox.", n2(s.entry))}${cifra("Stop", n2(s.stop), "baja")}${cifra("Objetivo", `${n2(s.target)} (${n2(s.target_r, 1)}R)`, "sube")}${cifra("Pérdida máx. en el stop", usd(s.max_loss), "baja")}${cifra("Simulación", `${prob((s.tm || {}).p_target)} objetivo · ${prob((s.tm || {}).p_stop)} stop`)}${fin(s.costo_est) ? cifra("Costo estimado (ida y vuelta)", `${usd(s.costo_est)} · ${n2(s.costo_R)}R`) : ""}</div>
        <div class="nota mt-s">Máquina del tiempo: <b style="color:${colorVeredicto((s.tm || {}).verdict)}">${esc(traducirVeredicto((s.tm || {}).verdict))}</b> · R promedio simulado ${signo((s.tm || {}).avg_R, 2, "R")}. Solo informa: no frena la compra. Con objetivo ${n2(s.target_r, 1)}R hay que acertar más del ${n2(100 / (1 + (s.target_r || 1)), 0)} % para no perder, sin contar costos.</div>
        <div class="rejilla r-21 mt">${panelGrafico("pil", s.symbol, "1d|5m")}
          <div class="tarjeta vidrio"><div class="tarjeta-cab"><h3>Cómo confirmarla (1 minuto)</h3></div><ol class="lista-pasos">
            <li>Abre Claude en la carpeta <b>mesa-de-trading</b>.</li>
            <li>Escribe <code class="cmd">/trader-broker</code> <button class="boton mini sec" data-copiar="/trader-broker">${icono("copiar")}Copiar</button></li>
            <li>Revisa el ticket: <b>comprar ${s.qty} ${esc(s.symbol)}</b>, stop ${n2(s.stop)}, objetivo ${n2(s.target)}. Responde "sí" nombrando el ticker y la cantidad.</li>
            <li>Pulsa <b>Allow once</b> en la tarjeta de Claude.</li>
            <li>Vuelve aquí y pulsa <b>Ya entré</b>.</li></ol>
            <div class="acciones"><button class="boton" data-hacer="piloto.entre">${icono("check")}Ya entré</button><button class="boton sec" data-hacer="piloto.no_entre">${icono("equis")}No voy a entrar</button></div>
            <div class="nota mt-s">Si no respondes en 10 minutos la señal vence: el precio ya se habrá movido.</div></div></div></div>`;
      dibujarGrafico("pil", s.symbol);
    } else if (pos) {
      const cerrar = !!pos.cierre_pedido;
      el.innerHTML = `<div class="tarjeta vidrio senal-card ${cerrar ? "cerrar" : "posicion"} mt"><div class="senal-cab">${cerrar ? '<span class="pulso rojo"></span>' : ""}<b>${cerrar ? "CIERRA AHORA" : "En posición"} · ${esc(pos.symbol)}</b><span class="nota">${pos.qty} acciones · entrada ${n2(pos.entry)}</span></div>
        <div class="barra-pos mt" id="pil-barra"><div class="riel"><i class="marca-precio"></i></div><div class="fila" style="justify-content:space-between"><span class="baja">Stop ${n2(pos.stop)} (−1R)</span><span>Entrada ${n2(pos.entry)}</span><span class="sube">Objetivo ${n2(pos.target)} (+${n2(pos.target_r, 1)}R)</span></div></div>
        <div class="cifras mt-s" id="pil-pos-cifras"></div>
        ${cerrar ? `<div class="aviso mal mt-s">Es tu hora de cierre. El ticket de venta de <b>${pos.qty} ${esc(pos.symbol)}</b> está listo: escribe <code class="cmd">/trader-broker</code> en Claude <button class="boton mini sec" data-copiar="/trader-broker">${icono("copiar")}Copiar</button>, confírmalo y pulsa Allow once.</div>` : `<div class="nota mt-s">No tienes que hacer nada: si el precio toca el stop o el objetivo, tu orden bracket vende sola en el broker y aquí te aviso. A las ${esc(pos.flat_by || "15:55")} te pediré cerrar lo que quede.</div>`}
        <div class="acciones"><button class="boton ${cerrar ? "" : "sec"}" data-hacer="piloto.cerre">${icono("check")}Ya cerré</button></div></div>
        <div class="mt">${panelGrafico("pil", pos.symbol, "1d|5m")}</div>`;
      dibujarGrafico("pil", pos.symbol);
    } else {
      el.innerHTML = "";
    }
    this.actualizarSenal(p);
  },
  actualizarSenal(p) {
    const s = p.senal, pos = p.posicion;
    if (s && $("#pil-vence") && s.creada_ny && p.reloj_ny) {
      const edad = (new Date(p.reloj_ny.replace(" ", "T")) - new Date(s.creada_ny.replace(" ", "T"))) / 60000;
      const total = s.vence_ny ? (new Date(s.vence_ny.replace(" ", "T")) - new Date(s.creada_ny.replace(" ", "T"))) / 60000 : 10;
      $("#pil-vence").textContent = `· vence en ${Math.max(0, Math.ceil(total - edad))} min`;
    }
    if (pos && $("#pil-barra")) {
      const precio = pos.ultimo ?? pos.entry, rango = pos.target - pos.stop;
      const frac = rango > 0 ? (precio - pos.stop) / rango : 0.5;
      $("#pil-barra .marca-precio").style.left = `${Math.max(0, Math.min(1, frac)) * 100}%`;
      $("#pil-barra .marca-precio").title = `Último ${n2(precio)}`;
      $("#pil-pos-cifras").innerHTML = `${cifra("Último", n2(pos.ultimo))}${cifra("Ahora en R", fin(pos.r_actual) ? signo(pos.r_actual, 2, "R") : "—", (pos.r_actual || 0) >= 0 ? "sube" : "baja")}${enAlpaca(pos) ? cifra(pos.modo === "real" ? "Resultado hasta ahora" : "Resultado ficticio", fin(pos.pl_ficticio) ? (pos.pl_ficticio >= 0 ? "+" : "−") + usd(Math.abs(pos.pl_ficticio)) : "—", (pos.pl_ficticio || 0) >= 0 ? "sube" : "baja") : ""}${cifra("Pérdida máx.", usd(pos.max_loss), "baja")}${enAlpaca(pos) && fin(pos.desliz_entrada) ? cifra("Pagó de más al entrar", usd(pos.desliz_entrada), pos.desliz_entrada > 0 ? "baja" : "sube") : ""}${cifra("Cierre a las", esc(pos.flat_by || "15:55"))}`;
    }
  },
  registro(reg) {
    const el = $("#pil-reg");
    if (!reg.length) { el.innerHTML = `<div class="vacio">Aún no hay señales. Cada señal (tomada o no) se evalúa al final del día con las velas de 5 min.</div>`; return; }
    const senales = reg.filter((r) => !r.descartada), desc = reg.filter((r) => r.descartada);
    const conRes = senales.filter((r) => r.resultado && fin(r.resultado.R));
    const descRes = desc.filter((r) => r.resultado && fin(r.resultado.R));
    const suma = (a) => a.reduce((x, r) => x + r.resultado.R, 0);
    const cuenta = (a, k) => a.filter((r) => r.resultado.salida === k).length;
    let acum = 0;
    const reales = senales.filter((r) => r.paper && fin(r.paper.R_real));
    const ejec = esReal() ? "Cuenta real" : "Paper real";
    el.innerHTML = `<div class="cifras">${reales.length ? cifra(`${ejec}: operaciones / R total`, `${reales.length} / ${signo(reales.reduce((x, r) => x + r.paper.R_real, 0), 2, "R")}`) + cifra(`${ejec}: ${esReal() ? "resultado" : "resultado ficticio"}`, usd(reales.reduce((x, r) => x + (r.paper.pl_ficticio || 0), 0))) + cifra(`${ejec}: costos de ejecución`, usd(reales.reduce((x, r) => x + (r.paper.costo_real || 0), 0))) : ""}${cifra("Señales", senales.length)}${cifra("Tomadas", senales.filter((r) => r.tomada).length)}${cifra("Objetivo / stop / cierre", `${cuenta(conRes, "objetivo")} / ${cuenta(conRes, "stop")} / ${cuenta(conRes, "cierre")}`)}${cifra("R total", conRes.length ? signo(suma(conRes), 2, "R") : "—", suma(conRes) >= 0 ? "sube" : "baja")}${cifra("R promedio", conRes.length ? signo(suma(conRes) / conRes.length, 2, "R") : "—")}${cifra("Frenadas por los filtros: R prom.", descRes.length ? signo(suma(descRes) / descRes.length, 2, "R") : "—")}</div>
      ${conRes.length ? `<div class="rejilla r2 mt"><div><div class="nota">Resultado de cada señal (R)</div><div id="pil-r"></div></div><div><div class="nota">R acumulado</div><div id="pil-acum"></div></div></div>` : ""}
      <div class="tabla-caja mt"><table class="tabla"><thead><tr><th>Fecha</th><th>Ticker</th><th>Hora</th><th class="der">Entrada</th><th class="der">Stop</th><th class="der">Objetivo</th><th>Tomada</th><th>Resultado</th><th class="der">R</th><th class="der">${ejec}</th><th>Nota</th></tr></thead><tbody>
      ${reg.slice().reverse().map((r) => `<tr><td>${esc(r.fecha)}</td><td><b>${esc(r.symbol)}</b>${r.estrategia === "nasdaq" ? " " + etiqueta("Nasdaq", "cian") : ""}</td><td>${esc(r.hora || "")}</td><td class="der">${n2(r.entry)}</td><td class="der">${n2(r.stop)}</td><td class="der">${n2(r.target)}</td><td>${r.descartada ? etiqueta("descartada") : r.tomada ? etiqueta("sí", "verde") : r.tomada === false ? etiqueta("no") : etiqueta("pendiente", "ambar")}</td><td>${r.resultado ? esc(r.resultado.salida + (r.resultado.hora ? " " + r.resultado.hora : "")) : '<span class="nota">al cierre</span>'}</td><td class="der ${r.resultado && r.resultado.R >= 0 ? "sube" : "baja"}">${r.resultado && fin(r.resultado.R) ? signo(r.resultado.R, 2, "R") : "—"}</td><td class="der ${r.paper && r.paper.R_real >= 0 ? "sube" : "baja"}" title="${esc(r.paper && r.paper.salida ? `Salió por ${r.paper.salida} a ${r.paper.salida_real}${fin(r.paper.costo_real) ? ` · costos de ejecución US$${n2(r.paper.costo_real)}` : ""}` : "")}">${r.paper && fin(r.paper.R_real) ? signo(r.paper.R_real, 2, "R") : r.paper && r.paper.error ? '<span class="nota">error</span>' : "—"}</td><td class="envolver nota">${esc(r.descartada || (r.paper && r.paper.error) || (r.tm && r.tm.favorece != null ? `Simulación ${r.tm.favorece ? "a favor" : "en contra"} (solo informa)` : ""))}</td></tr>`).join("")}
      </tbody></table></div><div class="nota mt-s">Con velas de 5 minutos; si una vela toca el stop y el objetivo cuenta como stop. No incluye comisiones ni deslizamiento. Es un resultado hipotético para juzgar las reglas, no tu ganancia real.</div>`;
    if (conRes.length) {
      G.barrasR($("#pil-r"), conRes.map((r) => ({ date: r.fecha + " " + r.symbol, time: r.hora, R: r.resultado.R, outcome: r.resultado.salida === "objetivo" ? "target" : r.resultado.salida === "stop" ? "stop" : "close" })));
      G.lineas($("#pil-acum"), conRes.map((r) => r.fecha.slice(5) + " " + r.symbol), [{ nombre: "R acumulado", color: C.cian, valores: conRes.map((r) => (acum += r.resultado.R)) }], { formato: (v) => signo(v, 2, "R"), cero: true, alto: 200 });
    }
  },
};
HACER["piloto.iniciar"] = async () => {
  despertarAudio();
  const monto = $("#pil-monto").value.replace(/[^\d.,]/g, "").replace(",", ".");
  if (!monto || +monto < 50) { aviso("Escribe un monto de al menos US$50.", "mal"); return; }
  const antes = S.piloto || {}, real = antes.modo === "real";
  const nuevaVida = operaAlpaca(antes) && antes.vida && !antes.vida.muerto && antes.monto != null && +monto !== +antes.monto;
  if (nuevaVida && !confirm(`Cambiaste el monto de ${usd(antes.monto)} a ${usd(+monto)}: el bot empieza una vida nueva con ese saldo. La anterior queda guardada en el historial. ¿Seguir?`)) return;
  if (real && !confirm(`Vas a encender el piloto con DINERO REAL. Usará hasta ${usd(nuevaVida || !antes.vida ? +monto : antes.vida.saldo)} de tu cuenta de Alpaca y te pedirá confirmar cada compra. Puedes perder dinero. ¿Encenderlo?`)) return;
  if ("Notification" in window && Notification.permission === "default") Notification.requestPermission();
  try { S.piloto = await api("/api/piloto/iniciar", { monto, auto: $("#pil-auto").checked }); await cargarEstado(); aviso(`Piloto encendido con US$${esc(monto)}.`, "ok"); pintarVisual("piloto"); }
  catch (e) { aviso(esc(e.message), "mal"); }
};
HACER["piloto.detener"] = async () => {
  const pp = (S.piloto || {}).posicion;
  const msg = enAlpaca(pp)
    ? `Tienes una posición ${pp.modo === "real" ? "de DINERO REAL" : "PAPER"} abierta en ${pp.symbol}. Si apagas el piloto, el stop y el objetivo siguen en Alpaca, pero nadie la cerrará a la hora de cierre. ¿Apagar igual?`
    : "¿Apagar el piloto? Deja de vigilar y no te avisará de entradas ni de la hora de cierre.";
  if (!confirm(msg)) return;
  try { S.piloto = await api("/api/piloto/detener", {}); pintarVisual("piloto"); } catch (e) { aviso(esc(e.message), "mal"); }
};
const ESPERADO_20 = { ambas: [8, 8, 4], nasdaq: [5, 7, 8], acciones: [5, 5, 10] };   // DOCUMENTACION.md 12.1: 311 sesiones hasta el 23-12-2026
const horaDe = (m) => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`;
function tarjetaNasdaq(n) {
  if (!n || n.precio == null) return `<div class="nota">Nasdaq: se revisa cada media hora, de 10:00 a 15:30 de Nueva York, con la bolsa abierta.</div>`;
  const [txt, cls] = n.q > 0 ? ["sube · TQQQ", "verde"] : n.q < 0 ? ["baja · SQQQ", "rojo"] : ["sin señal", ""];
  const min = Math.min(n.baja, n.precio), max = Math.max(n.alta, n.precio), hol = (max - min) * 0.15 || 1;
  const pos = (x) => Math.max(0, Math.min(100, (x - min + hol) / (max - min + 2 * hol) * 100));
  const color = n.q > 0 ? C.verde : n.q < 0 ? C.rojo : "#fde68a";
  return `<div class="fila" style="justify-content:space-between"><span class="nota">Nasdaq (QQQ) <span class="num">${esc(n.fecha)} · ${horaDe(n.marca)} NY</span></span>${etiqueta(txt, cls)}</div>
    <div style="position:relative;height:10px;border-radius:6px;margin-top:6px;background:rgba(255,255,255,.08)" title="Zona de ruido: ${n2(n.baja)} a ${n2(n.alta)}">
      <i style="position:absolute;top:0;bottom:0;left:${pos(n.baja)}%;width:${pos(n.alta) - pos(n.baja)}%;background:rgba(147,197,253,.25);border-radius:6px"></i>
      <span style="position:absolute;left:${pos(n.precio)}%;top:-4px;bottom:-4px;width:3px;margin-left:-1px;border-radius:2px;background:${color}"></span></div>
    <div class="nota" style="margin-top:4px">Precio <b class="num">${n2(n.precio)}</b> · compra TQQQ sobre <b class="num">${n2(n.alta)}</b> o SQQQ bajo <b class="num">${n2(n.baja)}</b></div>`;
}
async function cambiarEstrategia(estrategia) {
  const p = S.piloto || {};
  if (!operaAlpaca(p) || (p.estrategia || "ambas") === estrategia) return;
  try {
    S.piloto = await api("/api/piloto/estrategia", { estrategia });
    aviso({ ambas: "El bot usará las dos estrategias.", nasdaq: "El bot usará solo la del Nasdaq.", acciones: "El bot usará solo las rupturas de acciones." }[estrategia], "ok");
  } catch (e) { aviso(esc(e.message), "mal"); }
  pintarVisual("piloto");
}
async function cambiarModo(modo) {
  const p = S.piloto || {};
  if ((p.modo || "manual") === modo) return;
  if (modo === "paper_auto" && !confirm("Modo paper automático: el bot comprará y venderá SOLO en tu cuenta de prueba de Alpaca (dinero ficticio), sin pedirte confirmación, con tu monto y tus reglas. ¿Activarlo?")) {
    pintarVisual("piloto");
    return;
  }
  try {
    S.piloto = await api("/api/piloto/modo", { modo });
    aviso(modo === "paper_auto" ? "Paper automático activado: conectado a tu cuenta de prueba de Alpaca." : "Modo manual: te avisaré y tú confirmas cada orden.", "ok");
  } catch (e) { aviso(esc(e.message), "mal"); }
  pintarVisual("piloto");
}
HACER["piloto.revivir"] = async () => {
  if (!confirm("¿Revivir el bot? Empieza una vida nueva con tu monto y su saldo vuelve a cero. La vida anterior queda guardada.")) return;
  try { S.piloto = await api("/api/piloto/revivir", {}); aviso("Bot revivido: vida nueva.", "ok"); pintarVisual("piloto"); } catch (e) { aviso(esc(e.message), "mal"); }
};
HACER["piloto.linea"] = async () => {
  const linea = ($("#pil-linea").value || "").replace(",", ".");
  try { S.piloto = await api("/api/piloto/linea", { linea }); aviso(`El bot muere si su saldo baja de US$${esc(linea)}.`, "ok"); pintarVisual("piloto"); } catch (e) { aviso(esc(e.message), "mal"); }
};
HACER["piloto.cerrar_ahora"] = async () => {
  if (!confirm(`¿Cerrar ahora la posición? Cancelo el stop y el objetivo en Alpaca y vendo a mercado (${tipoDinero()}).`)) return;
  try { S.piloto = await api("/api/piloto/cerrar_ahora", {}); aviso("Cerrando la posición...", "ok"); pintarVisual("piloto"); } catch (e) { aviso(esc(e.message), "mal"); }
};
HACER["piloto.comprar"] = async (boton) => {
  const s = (S.piloto || {}).senal;
  if (!s) return;
  boton.disabled = true;   // un solo envío por señal
  try { S.piloto = await api("/api/piloto/responder", { accion: "comprar", id: s.id }); aviso(`Confirmaste la compra de ${esc(s.symbol)}. La estoy enviando a Alpaca.`, "ok"); }
  catch (e) { aviso(esc(e.message), "mal"); }
  pintarVisual("piloto");
};
for (const accion of ["entre", "no_entre", "cerre"]) {
  HACER["piloto." + accion] = async () => {
    try { S.piloto = await api("/api/piloto/responder", { accion }); pintarVisual("piloto"); } catch (e) { aviso(esc(e.message), "mal"); }
  };
}

let audioCtx = null;
function despertarAudio() {
  try { audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)(); if (audioCtx.state === "suspended") audioCtx.resume(); } catch { /* sin audio */ }
}
function pitidos(n = 2, frec = 880) {
  try {
    despertarAudio();
    const ctx = audioCtx;
    for (let i = 0; i < n; i++) {
      const t0 = ctx.currentTime + i * 0.24, o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = frec; o.connect(g); g.connect(ctx.destination);
      g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(0.22, t0 + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.19);
      o.start(t0); o.stop(t0 + 0.2);
    }
  } catch { /* sin audio */ }
}
let parpadeo = null;
function tituloAlerta(texto) {
  clearInterval(parpadeo);
  if (!texto) { document.title = "Mesa de trading"; return; }
  let on = false;
  parpadeo = setInterval(() => { on = !on; document.title = on ? `● ${texto}` : "Mesa de trading"; }, 900);
}
async function sondearPiloto() {
  let p;
  try { p = await api("/api/piloto"); } catch { return; }
  S.piloto = p;
  const eventos = p.eventos || [];
  const ultimo = eventos.length ? eventos[eventos.length - 1].id : 0;
  const visto = +localStorage.getItem("mesa.evento") || 0;
  if (S.eventoVisto == null) S.eventoVisto = visto > ultimo ? 0 : visto;
  for (const e of eventos) {
    if (e.id <= S.eventoVisto) continue;
    const reciente = Date.now() / 1000 - e.t < 20 * 60;
    if (reciente) {
      const fuerte = e.tipo === "entrar" || e.tipo === "cerrar" || e.tipo === "muerte";
      aviso(`<b>${esc(e.titulo)}</b><br>${esc(e.texto)}`, fuerte ? "ok" : "");
      if (e.tipo !== "info") pitidos(fuerte ? 4 : 2, fuerte ? 988 : 784);
      if (e.tipo !== "info" && "Notification" in window && Notification.permission === "granted") new Notification(e.titulo, { body: e.texto, requireInteraction: fuerte });
    }
  }
  S.eventoVisto = ultimo;
  localStorage.setItem("mesa.evento", String(ultimo));
  if (document.body.classList.contains("cuenta-real") !== esReal()) refrescarCabecera();
  tituloAlerta(p.fase === "senal" ? `${p.modo === "real" ? "CONFIRMA" : "ENTRA"}: ${(p.senal || {}).symbol || ""}` : p.fase === "cerrar" && p.posicion && !enAlpaca(p.posicion) ? `CIERRA: ${(p.posicion || {}).symbol || ""}` : "");
  const pill = $("#piloto-pill");
  if (pill) {
    const [nombre, clase] = p.fase === "senal" && p.modo === "real" ? ["CONFIRMA LA COMPRA", "entrar"] : FASES[p.fase] || [p.fase, ""];
    pill.classList.toggle("oculto", !p.activo && !p.senal && !p.posicion);
    pill.className = `pastilla piloto ${clase}${!p.activo && !p.senal && !p.posicion ? " oculto" : ""}`;
    pill.innerHTML = `${icono("rayo")}<b>Piloto</b>&nbsp;${esc(nombre)}`;
  }
  const punto = $('[data-punto="piloto"]');
  if (punto) punto.className = "punto" + (p.fase === "senal" || p.fase === "cerrar" ? " corriendo" : p.activo ? " listo" : "");
  pintarVisual("piloto");
}

/* ============ ESCÁNER ============ */
VISTAS.scanner = {
  html() {
    const u = A("universe"), w = A("watchlist");
    return `<div class="rejilla r-21">
      ${tarjeta("Escanear", formulario("scanner", [
        { k: "min_price", etq: "Precio mínimo (US$)", tipo: "num", def: "5" },
        { k: "min_volume", etq: "Volumen mínimo", tipo: "num", ph: "1000000 diario · 0 ORB" },
        { k: "symbols", etq: "Solo estos tickers (opcional)", tipo: "tickers", ph: "TSLA, NVDA, AMD", ancho: 2 },
        { k: "limit", etq: "Primeros N del universo", tipo: "num", ph: "todos" },
        { k: "at", etq: "Hora de corte ORB", tipo: "hora", ph: "10:15" },
        { k: "max_confirm", etq: "Máx. a confirmar (ORB)", tipo: "num", ph: "200" },
        { k: "show", etq: "Líneas en la salida", tipo: "num", def: "40" },
        { k: "from_watchlist", etq: "ORB solo sobre mi lista actual", tipo: "check", ancho: 2 },
      ]) + `<div class="acciones">${boton("scanner", "scanner.daily", "Escaneo diario")}${boton("scanner", "scanner.orb", "Rupturas de apertura (ORB)", "sec")}${boton("scanner", "scanner.universe", "Actualizar universo", "sec", "radar", "Descarga la lista de acciones de Nasdaq Trader (una vez por semana basta)")}</div>
      <div class="nota mt-s">El diario usa los cierres (antes de la apertura o después del cierre, unos 2–3 min). El ORB corre después de las 9:50 de Nueva York.</div>`)}
      ${tarjeta("Archivos", `<div class="cifras">${cifra("Universo", u ? u.simbolos.toLocaleString("en-US") : "—")}${cifra("Lista", w ? (w.hits || []).length : "—")}${cifra("Escaneados", w ? (w.scanned || 0).toLocaleString("en-US") : "—")}${cifra("Datos de", w ? esc(w.as_of || "") : "—")}</div>
        <div class="mt-s">${archivoInfo("universe", "trader/universe.txt")}<br>${archivoInfo("watchlist", "trader/watchlist.json")}</div>
        <div class="aviso info mt-s">Un escaneo es una lista de gráficos que cumplen una regla, no una lista de compras.</div>`)}
    </div>
    <div class="mt">${consola("scanner")}</div>
    <div id="vis-scanner" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const el = $("#vis-scanner"), w = A("watchlist");
    if (!el) return;
    if (!w) { el.innerHTML = ""; return; }
    const hits = w.hits || [], f = S.filtroScan, cap = capPosicion(), orb = w.mode === "orb";
    const cuenta = {};
    for (const h of hits) for (const s of h.setups || []) cuenta[s] = (cuenta[s] || 0) + 1;
    el.innerHTML = `<div class="rejilla r-12">
      ${tarjeta("Coincidencias por setup", `<div id="scan-barras"></div><div class="nota mt-s">Clic en una barra para filtrar la tabla.</div>`)}
      ${tarjeta(`Lista <span class="nota">(${esc(orb ? "rupturas de apertura" : "escaneo diario")}, datos de ${esc(w.as_of || "")})</span>`,
        `<div class="fila" style="margin-bottom:10px">
          <select class="entrada" id="scan-setup" style="width:auto"><option value="">Todos los setups</option>${Object.keys(cuenta).map((k) => `<option value="${k}" ${f.setup === k ? "selected" : ""}>${esc((SETUPS[k] || [k])[0])} (${cuenta[k]})</option>`).join("")}</select>
          <input class="entrada mayus" id="scan-buscar" placeholder="Buscar ticker" value="${esc(f.buscar)}" style="width:150px">
          <label class="check"><input type="checkbox" id="scan-cabe" ${f.cabe ? "checked" : ""}> Cabe en mi posición máx. (${usd(cap, 0)})</label>
          <span class="espacio"></span><span class="nota" id="scan-cuenta"></span></div>
          <div class="tabla-caja" id="scan-tabla"></div>`)}
    </div>
    <div class="mt">${panelGrafico("scn", "Gráfico del ticker elegido", "3mo|1d")}</div>`;
    G.barras($("#scan-barras"), Object.entries(cuenta).map(([k, v]) => ({ etiqueta: corto(k), valor: v, color: (SETUPS[k] || [0, C.violeta])[1], tip: `${(SETUPS[k] || [k])[0]}: ${v}`, clave: k })),
      { alto: 220, formato: (v) => String(v), alClic: (it) => { S.filtroScan.setup = S.filtroScan.setup === it.clave ? "" : it.clave; this.visual(); } });
    $("#scan-setup").onchange = (e) => { f.setup = e.target.value; this.tabla(); };
    $("#scan-buscar").oninput = (e) => { f.buscar = e.target.value.trim().toUpperCase(); this.tabla(); };
    $("#scan-cabe").onchange = (e) => { f.cabe = e.target.checked; this.tabla(); };
    this.tabla();
    dibujarGrafico("scn", S.ticker);
  },
  tabla() {
    const w = A("watchlist"), f = S.filtroScan, cap = capPosicion(), orb = w.mode === "orb";
    let filas = (w.hits || []).map((h) => ({ ...h, monto: (h.price || 0) * (h.volume || 0), acciones: h.price ? Math.floor(cap / h.price) : 0 }));
    if (f.setup) filas = filas.filter((h) => (h.setups || []).includes(f.setup));
    if (f.buscar) filas = filas.filter((h) => h.symbol.includes(f.buscar));
    if (f.cabe && cap) filas = filas.filter((h) => h.price && h.price <= cap);
    const k = f.orden;
    filas.sort((a, b) => { const x = a[k] ?? -Infinity, y = b[k] ?? -Infinity; return (typeof x === "string" ? x.localeCompare(y) : x - y) * (f.desc ? -1 : 1); });
    $("#scan-cuenta").textContent = `${filas.length} de ${(w.hits || []).length}`;
    const cols = orb
      ? [["symbol", "Ticker"], ["at", "Hora"], ["price", "Precio", 1], ["or_high", "Máx. rango", 1], ["pct_over", "% sobre", 1], ["acciones", "Acciones máx.", 1]]
      : [["symbol", "Ticker"], ["setups", "Setups"], ["price", "Precio", 1], ["rsi", "RSI", 1], ["volume", "Volumen", 1], ["monto", "Monto negociado", 1], ["acciones", "Acciones máx.", 1]];
    const celda = (h, c) => {
      const v = h[c];
      if (c === "symbol") return `<b>${esc(v)}</b>`;
      if (c === "setups") return (v || []).map((s) => `<span class="etiqueta" style="color:${(SETUPS[s] || [0, "#fff"])[1]}">${esc((SETUPS[s] || [s])[0])}</span>`).join("");
      if (c === "price" || c === "or_high") return n2(v);
      if (c === "rsi") return `<span class="${v < 30 ? "baja" : v > 70 ? "sube" : ""}">${n2(v, 1)}</span>`;
      if (c === "volume") return compacto(v);
      if (c === "monto") return "US$" + compacto(v);
      if (c === "pct_over") return signo(v, 2, " %");
      if (c === "acciones") return v > 0 ? String(v) : `<span class="baja">0</span>`;
      return esc(v ?? "—");
    };
    const max = 400;
    $("#scan-tabla").innerHTML = `<table class="tabla"><thead><tr>${cols.map(([c, t, d]) => `<th class="ordenable ${d ? "der" : ""}" data-orden="${c}">${t}${f.orden === c ? (f.desc ? " ▾" : " ▴") : ""}</th>`).join("")}</tr></thead><tbody>` +
      filas.slice(0, max).map((h) => `<tr class="clic ${h.symbol === S.ticker ? "sel" : ""}" data-ticker="${esc(h.symbol)}">${cols.map(([c, , d]) => `<td class="${d ? "der" : ""}">${celda(h, c)}</td>`).join("")}</tr>`).join("") +
      `</tbody></table>${filas.length > max ? `<div class="nota" style="padding:8px 12px">Se muestran ${max} de ${filas.length}. Filtra para ver el resto.</div>` : ""}${!filas.length ? '<div class="vacio">Nada con esos filtros.</div>' : ""}`;
    for (const th of $$("#scan-tabla th[data-orden]")) th.onclick = () => { if (f.orden === th.dataset.orden) f.desc = !f.desc; else { f.orden = th.dataset.orden; f.desc = th.dataset.orden !== "symbol"; } this.tabla(); };
  },
};
HACER["scanner.universe"] = async () => { await ejecutar("scanner", "universe", {}); renderVista(); };
HACER["scanner.daily"] = async () => { const f = leer("scanner"); await ejecutar("scanner", "daily", { min_price: f.min_price, min_volume: f.min_volume, symbols: f.symbols, limit: f.limit, show: f.show || 40 }); renderVista(); };
HACER["scanner.orb"] = async () => {
  const f = leer("scanner");
  await ejecutar("scanner", "orb", { min_price: f.min_price, min_volume: f.min_volume, symbols: f.symbols, limit: f.limit, show: f.show || 40, at: f.at, max_confirm: f.max_confirm, from_watchlist: f.from_watchlist });
  renderVista();
};

/* ============ NOTICIAS ============ */
VISTAS.news = {
  html() {
    const ua = String(cfg().sec_user_agent || "");
    const sinUA = !ua || /you@example\.com/.test(ua);
    return `<div class="rejilla r-21">
      ${tarjeta("Buscar noticias", formulario("news", [
        { k: "tickers", etq: "Tickers", tipo: "tickers", def: () => S.ticker, ph: "TSLA, NVDA", ancho: 2, ayuda: "Hasta 40. Vacío = el ticker activo." },
        { k: "hours", etq: "Últimas horas", tipo: "num", def: "48" },
        { k: "no_sec", etq: "Solo titulares (sin SEC)", tipo: "check" },
        { k: "all", etq: "Mostrar también las ya vistas", tipo: "check" },
      ]) + `<div class="acciones">${boton("news", "news.check", "Buscar noticias")}</div>`)}
      ${tarjeta("Fuentes", `<div class="texto-2">Titulares de Yahoo Finance por ticker, reportes 8-K de la SEC (resultados, cambios de CEO, acuerdos, quiebras) y el movimiento desde el cierre anterior. Solo muestra lo nuevo desde la última vez.</div>
        ${sinUA ? `<div class="aviso info mt-s">Para incluir los 8-K de la SEC, pon tu nombre y correo de contacto en <a href="#reglas" data-ir="reglas">Mis reglas</a>. La SEC lo exige. Sin eso verás solo titulares.</div>` : ""}`)}
    </div>
    <div class="mt">${consola("news")}</div><div id="vis-news" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const el = $("#vis-news"), d = S.json.news;
    if (!el) return;
    if (!d) { el.innerHTML = ""; return; }
    const moves = d.moves || [], items = d.items || [];
    const fNY = new Intl.DateTimeFormat("es", { timeZone: "America/New_York", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: false });
    el.innerHTML = `<div class="rejilla r-12">
      ${tarjeta("Movimiento desde el cierre anterior", moves.length ? `<div id="news-mov"></div>` : `<div class="vacio">Sin precios.</div>`)}
      ${tarjeta(`Noticias <span class="nota">(${items.length})</span>`, items.length ? items.map((it) => `<div class="noticia ${it.new ? "nueva" : ""}">
          <div class="meta">${etiqueta(it.ticker, "violeta")}${it.new ? etiqueta("nueva", "cian") : ""}${it.kind === "filing" ? etiqueta("SEC " + (it.form || "8-K"), "ambar") : ""}${(it.tags || []).map((t) => etiqueta(ES_ETIQ[t] || t)).join("")}<span>${esc(it.source || "")}</span><span>${it.time ? esc(fNY.format(new Date(it.time))) + " NY" : ""}</span></div>
          <h4>${it.link ? `<a href="${esc(it.link)}" target="_blank" rel="noopener noreferrer">${esc(it.title)}</a>` : esc(it.title)}</h4>
          ${it.summary ? `<p>${esc(String(it.summary).replace(/<[^>]+>/g, "").slice(0, 280))}</p>` : ""}</div>`).join("")
        : `<div class="vacio">Nada nuevo en el periodo elegido.</div>`)}
    </div>${(d.notes || []).length ? `<div class="aviso mt">${d.notes.map(esc).join("<br>")}</div>` : ""}`;
    if (moves.length) G.barras($("#news-mov"), moves.map((m) => ({ etiqueta: m.ticker, valor: m.pct, color: m.pct >= 0 ? C.verde : C.rojo, tip: `${n2(m.prev_close)} → ${n2(m.price)} (${signo(m.pct, 2, " %")})` })), { formato: (v) => signo(v, 2, " %"), alto: 220 });
  },
};
HACER["news.check"] = async () => {
  const f = leer("news");
  const tickers = f.tickers || S.ticker;
  if (!tickers) { aviso("Escribe uno o más tickers.", "mal"); return; }
  const s = await ejecutar("news", "check", { tickers, hours: f.hours || 48, no_sec: f.no_sec, all: f.all }, { json: true });
  S.json.news = s.datos;
  pintarVisual("news");
};

/* ============ ENTRADA ============ */
VISTAS.entry = {
  html() {
    return `<div class="rejilla r-21">
      ${tarjeta("Señal de entrada", formulario("entry", [
        { k: "symbol", etq: "Ticker", tipo: "ticker", def: () => S.ticker },
        { k: "setup", etq: "Setup", tipo: "sel", def: "orb", ops: [["orb", "Ruptura del rango de apertura"], ["level", "Cierre sobre un nivel"]] },
        { k: "level", etq: "Nivel (setup nivel)", tipo: "num", ph: "p. ej. 371.20" },
        { k: "interval", etq: "Velas", tipo: "sel", def: "5m", ops: [["5m", "5 minutos"], ["1m", "1 minuto"]] },
        { k: "or_minutes", etq: "Minutos del rango", tipo: "num", def: "15" },
        { k: "min_volume_x", etq: "Volumen mín. (× rango)", tipo: "num", ph: "opcional, p. ej. 1.5" },
        { k: "every", etq: "Vigilar cada (s)", tipo: "num", def: "30" },
        { k: "until", etq: "Vigilar hasta (NY)", tipo: "hora", ph: "15:30" },
        { k: "write", etq: "Guardar en trader/entry.json", tipo: "check", def: true, ancho: 2 },
      ]) + `<div class="acciones">${boton("entry", "entry.check", "Revisar ahora")}${boton("entry", "entry.watch", "Vigilar barra a barra", "sec", "ojo", "Corre hasta que se dispare, venza o llegue la hora límite")}${boton("entry", "entry.watchlist", "Revisar toda mi lista", "sec", "radar")}</div>
      <div class="nota mt-s">Se dispara con la primera vela COMPLETA que cierra sobre el máximo del rango (o sobre tu nivel). Solo compras. Nunca envía órdenes.</div>`)}
      ${tarjeta("Última señal", `<div id="ent-card"></div>`, archivoInfo("entry", "entry.json"))}
    </div>
    <div class="mt">${consola("entry")}</div>
    <div class="mt">${panelGrafico("ent", "Gráfico", "1d|5m")}</div>`;
  },
  despues() { this.visual(); },
  visual() {
    const e = A("entry"), el = $("#ent-card");
    if (el) {
      el.innerHTML = !e ? `<div class="vacio">Aún no hay señal guardada.</div>` : `<div class="fila" style="margin-bottom:10px"><b style="font-size:18px">${esc(e.symbol)}</b>${etiqueta(ES_ESTADO[e.status] || e.status, { triggered: "verde", waiting: "ambar", expired: "rojo" }[e.status] || "")}<span class="nota">${esc(e.date || "")}</span></div>
        <div class="cifras">${cifra("Disparo", e.time ? esc(e.time) : "—")}${cifra("Precio", n2(e.price))}${cifra("Máx. rango", e.opening_range ? n2(e.opening_range.high) : "—")}${cifra("Mín. rango", e.opening_range ? n2(e.opening_range.low) : "—")}${e.level ? cifra("Nivel", n2(e.level)) : ""}</div>
        ${e.reason ? `<div class="nota mt-s">${esc(e.reason)}</div>` : ""}
        ${e.status === "triggered" ? `<div class="acciones"><button class="boton mini" data-ir="exit">Siguiente: planear la salida →</button></div>` : ""}`;
    }
    const f = FORM.entry || {};
    dibujarGrafico("ent", f.symbol || S.ticker || (e && e.symbol) || "");
  },
};
const paramsEntrada = (f) => ({ symbol: f.symbol || S.ticker, setup: f.setup, level: f.level, interval: f.interval, or_minutes: f.or_minutes, min_volume_x: f.min_volume_x, write: f.write, every: f.every || 30, until: f.until });
HACER["entry.check"] = async () => { const f = leer("entry"); await ejecutar("entry", "check", paramsEntrada(f)); pintarVisual("entry"); };
HACER["entry.watch"] = async () => { const f = leer("entry"); await ejecutar("entry", "watch", paramsEntrada(f)); pintarVisual("entry"); };
HACER["entry.watchlist"] = async () => {
  const n = (A("watchlist") && A("watchlist").hits || []).length;
  if (n > 40 && !confirm(`Tu lista tiene ${n} tickers: revisar todos puede tardar varios minutos y hace una consulta a Yahoo por ticker. ¿Seguir?`)) return;
  await ejecutar("entry", "watchlist", {}); pintarVisual("entry");
};

/* ============ SALIDA ============ */
VISTAS.exit = {
  html() {
    const c = cfg();
    return `<div class="rejilla r-21">
      ${tarjeta("Plan de salida", formulario("exit", [
        { k: "modo", etq: "Partir de", tipo: "sel", def: "entry", ops: [["entry", "Mi señal (trader/entry.json)"], ["manual", "Datos que escribo yo"]], ancho: 2 },
        { k: "symbol", etq: "Ticker (manual)", tipo: "ticker", def: () => S.ticker },
        { k: "entry", etq: "Entrada (manual)", tipo: "num", ph: "364.18" },
        { k: "or_high", etq: "Máx. del rango", tipo: "num", ph: "opcional" },
        { k: "or_low", etq: "Mín. del rango", tipo: "num", ph: "opcional" },
        { k: "setup", etq: "Setup (manual)", tipo: "sel", def: "orb", ops: [["orb", "Ruptura de apertura"], ["level", "Nivel"]] },
        { k: "stop_regla", etq: "Stop", tipo: "sel", def: "or-mid", ops: [["or-mid", "Mitad del rango"], ["or-low", "Mínimo del rango"], ["pct", "Porcentaje bajo la entrada"], ["price", "Precio exacto"], ["atr", "Múltiplo del ATR"]] },
        { k: "stop_valor", etq: "Valor del stop", tipo: "num", ph: "% · precio · K" },
        { k: "target_regla", etq: "Objetivo", tipo: "sel", def: "2R", ops: [["1R", "1R"], ["1.5R", "1,5R"], ["2R", "2R"], ["3R", "3R"], ["price", "Precio exacto"]] },
        { k: "target_valor", etq: "Precio objetivo", tipo: "num", ph: "solo si es precio" },
        { k: "flat_by", etq: "Cerrar a las (NY)", tipo: "hora", ph: c.flat_by || "15:55" },
        { k: "write", etq: "Guardar en trader/plan.json", tipo: "check", def: true },
      ]) + `<div class="acciones">${boton("exit", "exit.plan", "Calcular plan")}${boton("exit", "exit.show", "Ver plan guardado", "sec", "ojo")}</div>
      <div class="nota mt-s">R = entrada − stop. Rechaza un stop sobre la entrada, un objetivo bajo ella o un stop tan ajustado que el spread lo saltaría.</div>`)}
      ${tarjeta("Plan guardado", `<div id="exi-card"></div>`, archivoInfo("plan", "plan.json"))}
    </div>
    <div class="mt">${consola("exit")}</div>
    <div class="mt">${panelGrafico("exi", "Gráfico con el plan", "1d|5m")}</div>`;
  },
  despues() { this.visual(); },
  visual() {
    const p = A("plan"), el = $("#exi-card");
    if (el) el.innerHTML = !p ? `<div class="vacio">Aún no hay plan.</div>` : tarjetaPlan(p) + (p.date !== hoyNY() ? `<div class="aviso mt-s">Este plan es del ${esc(p.date)}. El presupuesto y el riesgo rechazan un plan de otro día.</div>` : `<div class="acciones"><button class="boton mini" data-ir="timemachine">Siguiente: simularlo →</button></div>`);
    dibujarGrafico("exi", (p && p.symbol) || S.ticker);
  },
};
function tarjetaPlan(p) {
  return `<div class="fila" style="margin-bottom:10px"><b style="font-size:18px">${esc(p.symbol)}</b>${etiqueta(p.setup === "level" ? "Nivel" : "Ruptura de apertura", "violeta")}<span class="nota">${esc(p.date || "")} ${esc(p.entry_time || "")}</span></div>
    <div class="cifras">${cifra("Entrada", n2(p.entry), "")}${cifra("Stop", n2(p.stop), "baja")}${cifra("Objetivo", n2(p.target), "sube")}${cifra("Riesgo / acción", n2(p.risk_per_share))}${cifra("Objetivo en R", fin(p.target_r) ? n2(p.target_r, 1) + "R" : "—")}${cifra("Cerrar a las", esc(p.flat_by || "—"))}</div>
    ${p.stop_label || p.target_label ? `<div class="nota mt-s">Stop: ${esc(p.stop_label || "")} · Objetivo: ${esc(p.target_label || "")}</div>` : ""}`;
}
HACER["exit.plan"] = async () => {
  const f = leer("exit");
  const stop = ["pct", "price", "atr"].includes(f.stop_regla) ? `${f.stop_regla}:${f.stop_valor}` : f.stop_regla;
  const target = f.target_regla === "price" ? `price:${f.target_valor}` : f.target_regla;
  if (/:$/.test(stop) || /:$/.test(target)) { aviso("Falta el valor del stop o del objetivo.", "mal"); return; }
  const p = { stop, target, flat_by: f.flat_by, write: f.write };
  if (f.modo === "manual") Object.assign(p, { symbol: f.symbol || S.ticker, entry: f.entry, or_high: f.or_high, or_low: f.or_low, setup: f.setup });
  await ejecutar("exit", "plan", p);
  pintarVisual("exit");
};
HACER["exit.show"] = async () => { await ejecutar("exit", "show", {}); pintarVisual("exit"); };

/* ============ MÁQUINA DEL TIEMPO ============ */
VISTAS.timemachine = {
  html() {
    const p = A("plan"), c = cfg();
    return `<div class="rejilla r-21">
      ${tarjeta("Simular el plan", (p ? tarjetaPlan(p) + "<hr class='sep'>" : `<div class="aviso">Primero necesitas un plan: <a href="#exit" data-ir="exit">ve a Salida</a>.</div><hr class="sep">`) + formulario("timemachine", [
        { k: "replays", etq: "Simulaciones", tipo: "num", def: "10000" },
        { k: "until", etq: "Terminar cada sesión a las (NY)", tipo: "hora", def: c.flat_by || "", ph: "16:00" },
        { k: "seed", etq: "Semilla", tipo: "num", def: "19", ayuda: "Misma semilla = mismos números" },
      ]) + `<div class="acciones">${boton("timemachine", "tm.run", "Simular")}</div>
      <div class="nota mt-s">Reconstruye el resto del día con las velas de 5 min de los últimos 60 días de la propia acción. No es una predicción: resultados, noticias y suspensiones pueden hacer lo que esos 60 días nunca hicieron.</div>`)}
      ${tarjeta("Resultado", `<div id="tm-dona"></div><div id="tm-veredicto" class="mt-s"></div>`, archivoInfo("timemachine", "timemachine.json"))}
    </div>
    <div class="mt">${consola("timemachine")}</div>
    <div id="vis-tm" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const tm = A("timemachine"), el = $("#vis-tm");
    if (!el) return;
    if (!tm || !tm.mc) { el.innerHTML = ""; if ($("#tm-dona")) $("#tm-dona").innerHTML = `<div class="vacio">Sin simulaciones todavía.</div>`; return; }
    const mc = tm.mc, p = tm.plan || {}, h = tm.history || {};
    dona($("#tm-dona"), mc);
    $("#tm-veredicto").innerHTML = `<div style="font-size:18px;font-weight:700;color:${colorVeredicto(tm.verdict)}">${esc(traducirVeredicto(tm.verdict))}</div><div class="nota">${esc(tm.verdict || "")}</div>${[].concat(tm.verdict_notes || []).map((n) => `<div class="nota">${esc(n)}</div>`).join("")}`;
    const inicio = minutosAMPM(p.entry_time);
    el.innerHTML = `<div class="cifras">${cifra("Termina en verde", prob(mc.p_green), "sube")}${cifra("R promedio", signo(mc.avg_R, 2, "R"), mc.avg_R >= 0 ? "sube" : "baja")}${cifra("Mediana al cierre", n2(mc.median_close))}${cifra("Rango 5–95 %", `${n2(mc.p5_close)} – ${n2(mc.p95_close)}`)}${cifra("Simulaciones", (mc.replays || 0).toLocaleString("en-US"))}${cifra("Datos hasta", esc((tm.data || {}).last_bar || "—"))}</div>
      <div class="rejilla r-21 mt">
        ${tarjeta(`Abanico de ${esc(p.symbol || "")} <span class="nota">(mediana, 25–75 % y 5–95 %)</span>`, `<div id="tm-abanico"></div><div class="leyenda"><span><i style="background:${C.cian}"></i>Mediana</span><span><i style="background:rgba(167,139,250,.6)"></i>50 % central</span><span><i style="background:rgba(167,139,250,.25)"></i>90 % central</span><span><i style="background:rgba(52,211,153,.4)"></i><i style="background:rgba(251,113,133,.4)"></i>Muestras de caminos</span></div>`)}
        ${tarjeta("Precio al terminar", `<div id="tm-hist"></div>`)}
      </div>
      <div class="mt">${tarjeta(`Historial: la misma regla en sesiones pasadas <span class="nota">(${h.sessions || 0} sesiones, se activó en ${h.triggered || 0})</span>`,
        h.skipped || h.note ? `<div class="nota">${esc(h.note || "No aplica a este setup.")}</div>` : `<div class="cifras" style="margin-bottom:12px">${cifra("Objetivo primero", h.target ?? "—", "sube")}${cifra("Stop primero", h.stop ?? "—", "baja")}${cifra("Ninguno", h.close ?? "—")}${cifra("Terminó en verde", h.green ?? "—")}</div><div id="tm-r"></div>`)}</div>
      ${(tm.warnings || []).length ? `<div class="aviso mt">${tm.warnings.map(esc).join("<br>")}</div>` : ""}
      ${tm.note ? `<div class="nota mt-s">${esc(tm.note)}</div>` : ""}`;
    G.abanico($("#tm-abanico"), { bandas: mc.bands, caminos: mc.sample_paths, entrada: p.entry, stop: p.stop, objetivo: p.target, inicio, paso: 5 });
    if (mc.hist) G.histograma($("#tm-hist"), { ...mc.hist, entrada: p.entry, alto: 250, marcas: [{ v: p.stop, etiqueta: "Stop", color: C.rojo }, { v: p.entry, etiqueta: "Entrada", color: C.ambar }, { v: p.target, etiqueta: "Objetivo", color: C.verde }] });
    if ($("#tm-r")) G.barrasR($("#tm-r"), h.trades || []);
  },
};
HACER["tm.run"] = async () => {
  if (!A("plan")) { aviso("Primero crea un plan en Salida.", "mal"); return; }
  const f = leer("timemachine");
  await ejecutar("timemachine", "run", { replays: f.replays || 10000, until: f.until, seed: f.seed || 19 });
  renderVista();
};

/* ============ PRESUPUESTO ============ */
VISTAS.budget = {
  html() {
    const p = A("plan");
    return `<div class="rejilla r-21">
      ${tarjeta("Calcular tamaño", (p ? tarjetaPlan(p) + "<hr class='sep'>" : `<div class="aviso">Primero necesitas un plan: <a href="#exit" data-ir="exit">ve a Salida</a>.</div><hr class="sep">`) + formulario("budget", [
        { k: "order_type", etq: "Tipo de orden", tipo: "sel", def: "market", ops: [["market", "A mercado"], ["limit_plan", "Límite al precio del plan"], ["limit_price", "Límite a un precio"]] },
        { k: "limit_price", etq: "Precio límite", tipo: "num", ph: "solo si es límite a un precio" },
        { k: "write", etq: "Guardar la orden en trader/orders.json", tipo: "check", def: true, ancho: 2 },
      ]) + `<div class="acciones">${boton("budget", "budget.size", "Calcular tamaño")}</div>
      <div class="nota mt-s">Solo acciones enteras. El tamaño es el menor de cuatro límites. Nada se envía: es una propuesta para el Riesgo y el Broker.</div>`)}
      ${tarjeta("Orden propuesta", `<div id="bud-orden"></div>`, archivoInfo("orders", "orders.json"))}
    </div>
    <div class="mt">${consola("budget")}</div>
    <div id="vis-budget" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const o = listaOrdenes(A("orders")), el = $("#bud-orden");
    if (el) el.innerHTML = o.length ? o.map(tarjetaOrden).join("") + `<div class="acciones"><button class="boton mini" data-ir="risk">Siguiente: revisar el riesgo →</button></div>` : `<div class="vacio">Aún no hay orden propuesta.</div>`;
    const v = $("#vis-budget"), j = S.json.budget;
    if (!v) return;
    const s = j && j.sizing;
    if (!s || !s.limits) { v.innerHTML = ""; return; }
    v.innerHTML = tarjeta("Los cuatro límites <span class='nota'>(acciones que permite cada uno; gana el menor)</span>",
      `<div id="bud-lim"></div><div class="cifras mt-s">${cifra("Acciones", s.qty)}${cifra("Monto", usd(s.cost))}${cifra("Pérdida máx. en el stop", usd(s.max_loss), "baja")}${cifra("Decide", esc(ES_LIMITE[s.bound_by] || s.bound_by))}</div>
      <div class="nota mt-s">Un stop es una orden, no una promesa: en un mercado rápido puede ejecutarse por debajo del stop.</div>${(j.notes || []).length ? `<div class="aviso mt-s">${j.notes.map(esc).join("<br>")}</div>` : ""}`);
    G.barrasH($("#bud-lim"), s.limits.map((l) => ({ etiqueta: ES_LIMITE[l.name] || l.name, valor: l.shares, resaltar: l.binds, color: l.binds ? C.verde : C.violeta, nota: `· ${usd(l.usd, 0)}` })), { formato: (v) => `${v} acciones`, izq: 130 });
  },
};
function tarjetaOrden(o) {
  return `<div class="veredicto"><h4>${esc((o.side || "").toUpperCase() === "BUY" ? "Comprar" : "Vender")} ${esc(o.qty || o.notional || "")} ${esc(o.symbol || "")} ${etiqueta(o.type === "limit" ? "límite " + (o.limit_price || "") : "a mercado")}${o.order_class === "bracket" ? etiqueta("bracket", "violeta") : ""}</h4>
    <div class="cifras">${o.stop_loss_stop_price ? cifra("Stop-loss", esc(o.stop_loss_stop_price), "baja") : ""}${o.take_profit_limit_price ? cifra("Take-profit", esc(o.take_profit_limit_price), "sube") : ""}${o.plan && fin(o.plan.max_loss) ? cifra("Pérdida máx.", usd(o.plan.max_loss), "baja") : ""}${cifra("Vigencia", esc(o.time_in_force || "day"))}</div>
    ${o.why ? `<div class="nota mt-s">${esc(o.why)}</div>` : ""}</div>`;
}
HACER["budget.size"] = async () => {
  if (!A("plan")) { aviso("Primero crea un plan en Salida.", "mal"); return; }
  const f = leer("budget"), p = { order_type: f.order_type, limit_price: f.limit_price, write: f.write };
  await ejecutar("budget", "size", p);
  const j = await ejecutar("budget", "size", { ...p, json: true }, { silencioso: true, json: true });
  S.json.budget = j.datos;
  pintarVisual("budget");
};

/* ============ RIESGO ============ */
VISTAS.risk = {
  html() {
    const o = listaOrdenes(A("orders"));
    return `<div class="rejilla r-21">
      ${tarjeta("Revisar contra tus reglas", (o.length ? o.map(tarjetaOrden).join("") : `<div class="aviso">No hay orden propuesta: <a href="#budget" data-ir="budget">ve a Presupuesto</a>.</div>`) + `<hr class="sep">` + formulario("risk", [
        { k: "no_write", etq: "Solo revisar, sin registrar el veredicto", tipo: "check", ancho: 2 },
      ]) + `<div class="acciones">${boton("risk", "risk.check", "Revisar orden", "", "escudo")}</div>
      <div class="nota mt-s">Revisa stop, pérdida por operación, recompensa:riesgo, límite diario, operaciones por día, horario, efectivo y posición. Salir de una posición nunca se bloquea.</div>`)}
      ${tarjeta("Hoy", `<div id="risk-hoy"></div>`, archivoInfo("risk", "state/risk.json"))}
    </div>
    <div class="mt">${consola("risk")}</div>
    <div id="vis-risk" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const r = A("risk"), c = cfg(), hoy = hoyNY(), el = $("#risk-hoy"), v = $("#vis-risk");
    const t = r && r.date === hoy ? (r.today || {}) : {};
    if (el) el.innerHTML = `<div class="kpi" style="padding:4px 0"><div class="etq">Riesgo usado hoy</div><div class="val">${usd(t.loss_at_risk || 0)} <span class="nota">de ${usd(c.max_daily_loss_usd)}</span></div>${medidor(c.max_daily_loss_usd ? (t.loss_at_risk || 0) / c.max_daily_loss_usd : 0)}</div>
      <div class="cifras mt-s">${cifra("Entradas hoy", `${t.entries_placed || 0} / ${c.max_trades_per_day ?? "—"}`)}${cifra("Órdenes hoy", `${t.orders_placed || 0} / ${c.max_orders_per_day ?? "—"}`)}${cifra("Efectivo tras la orden", r && r.date === hoy ? usd(r.cash_after) : "—")}</div>
      ${r && r.date !== hoy ? `<div class="aviso mt-s">El último veredicto es del ${esc(r.date)}. Vuelve a revisar hoy.</div>` : ""}`;
    if (!v) return;
    if (!r) { v.innerHTML = ""; return; }
    v.innerHTML = tarjeta(`Veredictos <span class="nota">${esc(r.now_new_york || "")} NY · ${r.pass} PASS · ${r.block} BLOCK</span>`,
      (r.results || []).map((x) => `<div class="veredicto ${x.verdict === "PASS" ? "pass" : "block"}"><h4>${etiqueta(x.verdict, x.verdict === "PASS" ? "verde" : "rojo")} ${esc((x.side || "").toUpperCase())} ${esc(x.amount || "")} ${esc(x.symbol || "")} <span class="nota">${esc(x.kind === "exit" ? "salida" : "entrada")}</span></h4>
        <div class="cifras">${cifra("Entrada ref.", n2(x.entry_ref))}${cifra("Stop", n2(x.stop), "baja")}${cifra("Objetivo", n2(x.target), "sube")}${cifra("Pérdida máx.", usd(x.max_loss), "baja")}${cifra("Recompensa:riesgo", fin(x.reward_risk) ? n2(x.reward_risk) : "—")}</div>
        ${(x.reasons || []).length ? `<ul>${x.reasons.map((s) => `<li class="baja">${esc(s)}</li>`).join("")}</ul>` : ""}
        ${(x.warnings || []).length ? `<ul>${x.warnings.map((s) => `<li style="color:#fde68a">${esc(s)}</li>`).join("")}</ul>` : ""}
        ${(x.info || []).length ? `<ul>${x.info.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>` : ""}</div>`).join("") +
      ((r.warnings || []).length ? `<div class="aviso mt-s">${r.warnings.map(esc).join("<br>")}</div>` : "") +
      (r.pass ? `<div class="aviso info mt-s">Una orden que pasó se envía desde Claude: escribe <b>/trader-broker</b>. Te mostrará el ticket, pedirá tu "sí" escrito y luego la tarjeta Allow once.</div>` : ""));
  },
};
HACER["risk.check"] = async () => { const f = leer("risk"); await ejecutar("risk", "check", { no_write: f.no_write }); pintarVisual("risk"); };

/* ============ BROKER ============ */
VISTAS.broker = {
  html() {
    return `<div class="aviso info"><b>Esta pantalla no envía órdenes.</b> Para enviar una orden que pasó el riesgo, abre Claude en esta carpeta y escribe <b>/trader-broker</b>: te mostrará el ticket, registrará tu "sí" palabra por palabra y luego te pedirá clic en <b>Allow once</b>. Cuenta ${esReal() ? "<b>REAL</b>" : "paper (prueba)"}.</div>
    <div class="rejilla r3 mt">
      ${tarjeta("Tickets y registro", `<div class="acciones" style="margin-top:0">${boton("broker", "broker.show", "Ver tickets", "", "ticket")}${boton("broker", "broker.log", "Decisiones de hoy", "sec", "ojo")}${boton("broker", "broker.logall", "Todas", "sec", "ojo")}</div><div class="nota mt-s">Un ticket está listo (READY) solo si el Riesgo pasó esa orden exacta hoy.</div>`)}
      ${tarjeta("Cerrar una posición", formulario("broker", [
        { k: "flat_symbol", etq: "Ticker", tipo: "ticker", def: () => S.ticker },
        { k: "flat_qty", etq: "Acciones", tipo: "num", ph: "las de tu cartera" },
      ]) + `<div class="acciones">${boton("broker", "broker.flatten", "Crear ticket de cierre", "sec", "bandera")}</div><div class="nota mt-s">Escribe un ticket de venta en orders.json. También pasa por Riesgo y por tu sí.</div>`)}
      ${tarjeta("Registrar una ejecución", formulario("broker", [
        { k: "fill_symbol", etq: "Ticker", tipo: "ticker", def: () => S.ticker },
        { k: "fill_side", etq: "Lado", tipo: "sel", def: "buy", ops: [["buy", "Compra"], ["sell", "Venta"]] },
        { k: "fill_qty", etq: "Acciones", tipo: "num" },
        { k: "fill_price", etq: "Precio", tipo: "num" },
      ]) + `<div class="acciones">${boton("broker", "broker.fill", "Registrar", "sec", "guardar")}</div><div class="nota mt-s">Anota en trader/portfolio.json lo que el broker ejecutó (efectivo y acciones).</div>`)}
    </div>
    <div class="mt">${consola("broker")}</div>
    <div id="vis-broker" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const v = $("#vis-broker");
    if (!v) return;
    const pf = A("portfolio"), b = A("broker"), o = listaOrdenes(A("orders"));
    const pos = (pf && pf.positions) || [];
    const regs = ((b && b.orders) || []).slice(-40).reverse();
    v.innerHTML = `<div class="rejilla r2">
      ${tarjeta("Cartera", pf ? `<div class="cifras">${cifra("Efectivo", usd(pf.cash))}${cifra("Posiciones", pos.length)}</div>${pos.length ? `<div id="bro-pos" class="mt-s"></div><div class="tabla-caja mt-s"><table class="tabla"><thead><tr><th>Ticker</th><th class="der">Acciones</th><th class="der">Costo medio</th></tr></thead><tbody>${pos.map((p) => { const lots = p.lots || []; const sh = lots.reduce((a, l) => a + (+l.qty || +l.shares || 0), 0) || p.shares; const cost = lots.reduce((a, l) => a + (+l.qty || +l.shares || 0) * (+l.price || 0), 0); return `<tr class="clic" data-ticker="${esc(p.ticker)}"><td><b>${esc(p.ticker)}</b></td><td class="der">${n2(sh, 0)}</td><td class="der">${sh && cost ? n2(cost / sh) : "—"}</td></tr>`; }).join("")}</tbody></table></div>` : ""}` : `<div class="vacio">Sin cartera registrada (trader/portfolio.json).</div>`)}
      ${tarjeta("Orden en espera", o.length ? o.map(tarjetaOrden).join("") : `<div class="vacio">No hay orden propuesta.</div>`)}
    </div>
    <div class="mt">${tarjeta("Decisiones registradas", regs.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Cuándo (NY)</th><th>Ticker</th><th>Lado</th><th class="der">Acciones</th><th>Estado</th><th>Respuesta</th></tr></thead><tbody>${regs.map((r) => `<tr><td>${esc((r.at || r.date || "").replace("T", " ").slice(0, 16))}</td><td><b>${esc(r.symbol || "")}</b></td><td>${esc(r.side || "")}</td><td class="der">${esc(r.qty ?? "")}</td><td>${etiqueta(r.status || "", r.status === "placed" ? "verde" : /declin|denied|failed/.test(r.status || "") ? "rojo" : "ambar")}</td><td class="envolver">${esc(r.reply || r.note || "")}</td></tr>`).join("")}</tbody></table></div>` : `<div class="vacio">Sin decisiones todavía.</div>`)}</div>`;
    if (pos.length && $("#bro-pos")) {
      G.barrasH($("#bro-pos"), pos.map((p) => { const lots = p.lots || []; const val = lots.reduce((a, l) => a + (+l.qty || +l.shares || 0) * (+l.price || 0), 0); return { etiqueta: p.ticker, valor: Math.round(val), color: C.violeta }; }), { formato: (v) => usd(v, 0), izq: 80 });
    }
  },
};
HACER["broker.show"] = async () => { await ejecutar("broker", "show", {}); pintarVisual("broker"); };
HACER["broker.log"] = async () => { await ejecutar("broker", "log", {}); pintarVisual("broker"); };
HACER["broker.logall"] = async () => { await ejecutar("broker", "log", { all: true }); pintarVisual("broker"); };
HACER["broker.flatten"] = async () => { const f = leer("broker"); await ejecutar("broker", "flatten", { symbol: f.flat_symbol || S.ticker, qty: f.flat_qty }); pintarVisual("broker"); };
HACER["broker.fill"] = async () => {
  const f = leer("broker");
  if (!confirm(`¿Registrar ${f.fill_side === "sell" ? "una venta" : "una compra"} de ${f.fill_qty} ${f.fill_symbol} a ${f.fill_price} en trader/portfolio.json? Esto solo anota; no envía nada al broker.`)) return;
  await ejecutar("broker", "fill", { symbol: f.fill_symbol, side: f.fill_side, qty: f.fill_qty, price: f.fill_price });
  pintarVisual("broker");
};

/* ============ ALERTAS ============ */
VISTAS.alerts = {
  html() {
    const vig = localStorage.getItem("mesa.vigilar") === "1";
    return `<div class="rejilla r3">
      ${tarjeta("Reloj de la NYSE", `<div id="al-reloj"></div>`)}
      ${tarjeta("Vigilar", `<label class="check"><input type="checkbox" id="al-vigilar" ${vig ? "checked" : ""}> Comprobar mis alertas cada minuto mientras la bolsa esté abierta y esta ventana siga abierta</label>
        <div class="acciones">${boton("alerts", "alerts.check", "Comprobar ahora", "", "campana")}${boton("alerts", "alerts.plan", "Alertas desde mi plan", "sec", "bandera", "Stop, objetivo y cierre a la hora de flat-by del plan")}${boton("alerts", "alerts.list", "Ver reglas", "sec", "ojo")}</div>
        <div class="nota mt-s">Cada alerta suena una sola vez (salvo que la rearmes). Con sonido y notificación del navegador.</div>`)}
      ${tarjeta("Cotizar", formulario("alerts", [
        { k: "symbols", etq: "Tickers", tipo: "tickers", def: () => S.ticker, ph: "TSLA, KO", ancho: 2 },
      ]) + `<div class="acciones">${boton("alerts", "alerts.quote", "Cotizar", "sec")}${boton("alerts", "alerts.holdings", "Mi cartera y plan", "sec")}</div><div class="nota mt-s">Precios gratis y con retraso: sirven para alertas y para el tamaño, nunca para cronometrar una orden.</div>`)}
    </div>
    ${tarjeta("Nueva alerta", formulario("alerts", [
      { k: "kind", etq: "Tipo", tipo: "sel", def: "above", ops: [["above", "Precio sube a…"], ["below", "Precio baja a…"], ["stop", "Mi stop"], ["target", "Mi objetivo"], ["pct", "Se mueve un % desde el cierre"], ["at", "A una hora (NY)"], ["opening_bell", "Campana de apertura"]] },
      { k: "symbol", etq: "Ticker", tipo: "ticker", def: () => S.ticker },
      { k: "value", etq: "Precio · % · HH:MM", tipo: "texto", ph: "370.04 · 3 · 15:55" },
      { k: "direction", etq: "Dirección (%)", tipo: "sel", def: "", ops: [["", "Cualquiera"], ["up", "Solo sube"], ["down", "Solo baja"]] },
      { k: "label", etq: "Texto (alerta de hora)", tipo: "texto", ph: "cerrar posición" },
      { k: "before_close", etq: "Adelantar en cierre anticipado", tipo: "check" },
      { k: "rearm", etq: "Rearmar al cruzar de vuelta", tipo: "check" },
    ]) + `<div class="acciones">${boton("alerts", "alerts.add", "Agregar alerta", "", "campana")}</div>`, "", "mt")}
    <div class="mt">${consola("alerts")}</div>
    <div id="vis-alerts" class="mt"></div>`;
  },
  despues() {
    $("#al-vigilar").onchange = (e) => {
      localStorage.setItem("mesa.vigilar", e.target.checked ? "1" : "0");
      if (e.target.checked && "Notification" in window && Notification.permission === "default") Notification.requestPermission();
      configurarVigilancia();
      aviso(e.target.checked ? "Vigilancia activada: revisaré tus alertas cada minuto con la bolsa abierta." : "Vigilancia desactivada.", "ok");
    };
    this.visual();
  },
  visual() {
    const r = S.reloj, rel = $("#al-reloj");
    if (rel) rel.innerHTML = !r ? `<div class="vacio">Consultando…</div>` : `<div class="fila"><span class="pastilla"><span class="luz ${r.open ? "abierto" : "cerrado"}"></span><b>${r.open ? "Abierta" : "Cerrada"}</b></span><span class="nota">${esc(r.weekday || "")} ${esc(r.now_new_york || "")} NY</span></div>
      <div class="cifras mt-s">${cifra("Motivo", esc(r.open ? "sesión normal" : r.reason || ""))}${cifra("Próxima apertura", esc(r.next_open || "—"))}${r.early_close ? cifra("Cierre anticipado", esc(r.early_close)) : ""}</div>`;
    const v = $("#vis-alerts");
    if (!v) return;
    const reglas = (A("alerts") && A("alerts").rules) || [], pr = A("prices") || {};
    const precios = pr.prices || {}, det = pr.detail || {};
    v.innerHTML = `<div class="rejilla r2">
      ${tarjeta(`Reglas <span class="nota">(${reglas.length})</span>`, reglas.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Tipo</th><th>Ticker</th><th class="der">Valor</th><th>Fecha</th><th>Id</th><th></th></tr></thead><tbody>${reglas.map((x) => `<tr><td>${etiqueta(ES_REGLA[x.type] || x.type, x.type === "stop" || x.type === "below" ? "rojo" : x.type === "target" || x.type === "above" ? "verde" : "")}</td><td><b>${esc(x.symbol || "")}</b></td><td class="der">${esc(x.price ?? (x.pct != null ? x.pct + " %" : x.at || ""))}</td><td>${esc(x.date || "cada día")}</td><td class="nota">${esc(x.id || "")}</td><td><button class="boton mini sec" data-reset="${esc(x.id || "")}" title="Rearmar si ya sonó">Rearmar</button></td></tr>`).join("")}</tbody></table></div>` : `<div class="vacio">Sin alertas. Crea una arriba o desde tu plan.</div>`)}
      ${tarjeta(`Precios guardados <span class="nota">${pr.as_of ? "· " + esc(pr.as_of.replace("T", " ").replace("Z", " UTC")) : ""}</span>`, Object.keys(precios).length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Ticker</th><th class="der">Precio</th><th class="der">Cierre previo</th><th class="der">Cambio</th></tr></thead><tbody>${Object.entries(precios).map(([s, p]) => { const pc = (det[s] || {}).prev_close; const ch = pc ? (p / pc - 1) * 100 : null; return `<tr class="clic" data-ticker="${esc(s)}"><td><b>${esc(s)}</b></td><td class="der">${n2(p)}</td><td class="der">${n2(pc)}</td><td class="der ${ch >= 0 ? "sube" : "baja"}">${signo(ch, 2, " %")}</td></tr>`; }).join("")}</tbody></table></div>` : `<div class="vacio">Sin precios guardados.</div>`)}
    </div>`;
  },
};
HACER["alerts.check"] = async () => { const s = await ejecutar("alerts", "check", {}); if (s.codigo === 0) sonar(s.texto); pintarVisual("alerts"); };
HACER["alerts.plan"] = async () => { if (!A("plan")) { aviso("No hay plan: créalo en Salida.", "mal"); return; } await ejecutar("alerts", "add_plan", {}); pintarVisual("alerts"); };
HACER["alerts.list"] = async () => { await ejecutar("alerts", "list", {}); pintarVisual("alerts"); };
HACER["alerts.quote"] = async () => { const f = leer("alerts"); if (!(f.symbols || S.ticker)) { aviso("Escribe un ticker.", "mal"); return; } await ejecutar("alerts", "quote", { symbols: f.symbols || S.ticker }); pintarVisual("alerts"); };
HACER["alerts.holdings"] = async () => { await ejecutar("alerts", "quote", { holdings: true }); pintarVisual("alerts"); };
HACER["alerts.add"] = async () => {
  const f = leer("alerts");
  await ejecutar("alerts", "add", { kind: f.kind, symbol: f.symbol || S.ticker, value: f.value, direction: f.direction, label: f.label, before_close: f.before_close, rearm: f.rearm });
  pintarVisual("alerts");
};
let vigilancia = null;
function configurarVigilancia() {
  clearInterval(vigilancia);
  vigilancia = localStorage.getItem("mesa.vigilar") === "1" ? setInterval(revisarAlertas, 60000) : null;
}
async function revisarAlertas() {
  if (!S.reloj || !S.reloj.open || corriendo("alerts")) return;
  const s = await ejecutar("alerts", "check", {}, { silencioso: true });
  if (s.codigo === 0) { sonar(s.texto); pintarVisual("alerts"); }
}
function sonar(texto) {
  const lineas = String(texto || "").split("\n").filter((l) => l.trim()).slice(0, 6);
  aviso(`<b>Alerta</b><br>${lineas.map(esc).join("<br>")}`, "ok");
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    [0, 0.22].forEach((t0) => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = 880; o.connect(g); g.connect(ctx.destination);
      g.gain.setValueAtTime(0.0001, ctx.currentTime + t0);
      g.gain.exponentialRampToValueAtTime(0.18, ctx.currentTime + t0 + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + t0 + 0.18);
      o.start(ctx.currentTime + t0); o.stop(ctx.currentTime + t0 + 0.2);
    });
  } catch { /* sin sonido */ }
  if ("Notification" in window && Notification.permission === "granted") new Notification("Mesa de trading", { body: lineas.join("\n") });
}

/* ============ ANALISTA ============ */
VISTAS.analyst = {
  html() {
    const ua = String(cfg().sec_user_agent || "");
    const sinUA = !ua || /you@example\.com/.test(ua);
    return `<div class="rejilla r-21">
      ${tarjeta("Resultados de la SEC", formulario("analyst", [
        { k: "tickers", etq: "Tickers", tipo: "tickers", def: () => S.ticker, ph: "AAPL, KO", ancho: 2, ayuda: "Hasta 5 empresas que reportan a la SEC." },
        { k: "quarters", etq: "Trimestres", tipo: "num", def: "6" },
        { k: "no_filings", etq: "Sin enlaces a 8-K y 10-Q", tipo: "check" },
      ]) + `<div class="acciones">${boton("analyst", "analyst.facts", "Analizar resultados", "", "grafico")}</div>`)}
      ${tarjeta("Qué lee", `<div class="texto-2">Ingresos, márgenes bruto, operativo y neto, utilidad neta y EPS diluido de los 10-Q y 10-K (XBRL de SEC EDGAR), cada trimestre contra el mismo trimestre del año anterior.</div>
        ${sinUA ? `<div class="aviso mt-s">La SEC exige un nombre y correo de contacto. Ponlos en <a href="#reglas" data-ir="reglas">Mis reglas</a> antes de analizar.</div>` : ""}`)}
    </div>
    <div class="mt">${consola("analyst")}</div><div id="vis-analyst" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const v = $("#vis-analyst"), d = S.json.analyst;
    if (!v) return;
    if (!Array.isArray(d) || !d.length) { v.innerHTML = ""; return; }
    v.innerHTML = d.map((emp, i) => {
      const r = emp.result || {}, rows = (r.rows || []).slice().reverse(), ttm = r.ttm || {}, rep = (emp.filings || {}).report, e8 = (emp.filings || {}).earnings_8k;
      return `<div class="tarjeta vidrio ${i ? "mt" : ""}"><div class="tarjeta-cab"><h3>${esc(r.entity || emp.ticker)} <span class="nota">${esc(emp.ticker)} · CIK ${esc(r.cik || "")}</span></h3><div class="der">${rep ? `<a href="${esc(rep.url)}" target="_blank" rel="noopener noreferrer">${esc(rep.form)} ${esc(rep.period || "")}</a>` : ""}${e8 ? ` · <a href="${esc(e8.url)}" target="_blank" rel="noopener noreferrer">8-K de resultados ${esc(e8.filed || "")}</a>` : ""}</div></div>
        <div class="cifras">${cifra("Ingresos 12 meses", "US$" + compacto(ttm.revenue))}${cifra("Utilidad neta 12 meses", "US$" + compacto(ttm.net_income), ttm.net_income < 0 ? "baja" : "")}${cifra("EPS 12 meses", n2(ttm.eps_diluted))}${rows.length ? cifra("Último trimestre", esc(rows[rows.length - 1].fiscal || rows[rows.length - 1].end)) : ""}</div>
        ${(emp.changes || []).length ? `<ul class="texto-2" style="margin:12px 0 0;padding-left:18px">${emp.changes.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}
        ${emp.note ? `<div class="aviso mt-s">${esc(emp.note)}</div>` : ""}
        <div class="rejilla r3 mt">
          <div><div class="nota">Ingresos por trimestre (y cambio anual)</div><div id="an-ing-${i}"></div></div>
          <div><div class="nota">Márgenes (%)</div><div id="an-mar-${i}"></div><div class="leyenda"><span><i style="background:${C.cian}"></i>Bruto</span><span><i style="background:${C.violeta}"></i>Operativo</span><span><i style="background:${C.verde}"></i>Neto</span></div></div>
          <div><div class="nota">EPS diluido</div><div id="an-eps-${i}"></div></div>
        </div>
        <div class="tabla-caja mt"><table class="tabla"><thead><tr><th>Trimestre</th><th>Cierre</th><th class="der">Ingresos</th><th class="der">vs año ant.</th><th class="der">Margen op.</th><th class="der">Utilidad neta</th><th class="der">EPS</th><th class="der">EPS vs año ant.</th><th>Formulario</th></tr></thead><tbody>
        ${(r.rows || []).map((x) => `<tr><td>${esc(x.fiscal || "")}${x.derived ? ' <span class="nota" title="Calculado: el 10-K trae el año completo">*</span>' : ""}</td><td>${esc(x.end || "")}</td><td class="der">${compacto(x.revenue)}</td><td class="der ${x.revenue_yoy >= 0 ? "sube" : "baja"}">${signo(x.revenue_yoy, 1, " %")}</td><td class="der">${fin(x.operating_margin) ? n2(x.operating_margin, 1) + " %" : "—"}</td><td class="der ${x.net_income < 0 ? "baja" : ""}">${compacto(x.net_income)}</td><td class="der">${n2(x.eps_diluted)}</td><td class="der ${x.eps_yoy >= 0 ? "sube" : "baja"}">${signo(x.eps_yoy, 1, " %")}</td><td>${esc(x.form || "")}</td></tr>`).join("")}
        </tbody></table></div></div>`;
    }).join("");
    d.forEach((emp, i) => {
      const rows = ((emp.result || {}).rows || []).slice().reverse();
      const et = rows.map((x) => (x.fiscal || x.end || "").trim());
      G.barras($(`#an-ing-${i}`), rows.map((x, j) => ({ etiqueta: et[j], valor: x.revenue || 0, color: C.azul, sub: fin(x.revenue_yoy) ? signo(x.revenue_yoy, 1, "%") : "", subColor: x.revenue_yoy >= 0 ? C.verde : C.rojo, tip: `US$${compacto(x.revenue)} · ${signo(x.revenue_yoy, 1, " %")} vs año anterior` })), { alto: 210, formato: (v) => compacto(v) });
      G.lineas($(`#an-mar-${i}`), et, [
        { nombre: "Bruto", color: C.cian, valores: rows.map((x) => x.gross_margin) },
        { nombre: "Operativo", color: C.violeta, valores: rows.map((x) => x.operating_margin) },
        { nombre: "Neto", color: C.verde, valores: rows.map((x) => x.net_margin) },
      ], { formato: (v) => n2(v, 1) + " %", alto: 210 });
      G.barras($(`#an-eps-${i}`), rows.map((x, j) => ({ etiqueta: et[j], valor: x.eps_diluted || 0, color: (x.eps_diluted || 0) >= 0 ? C.verde : C.rojo, tip: `EPS ${n2(x.eps_diluted)} · ${signo(x.eps_yoy, 1, " %")} vs año anterior` })), { alto: 210, formato: (v) => n2(v) });
    });
  },
};
HACER["analyst.facts"] = async () => {
  const f = leer("analyst"), t = f.tickers || S.ticker;
  if (!t) { aviso("Escribe uno o más tickers.", "mal"); return; }
  const s = await ejecutar("analyst", "facts", { tickers: t, quarters: f.quarters || 6, no_filings: f.no_filings }, { json: true });
  S.json.analyst = s.datos;
  pintarVisual("analyst");
};

/* ============ CONGRESO ============ */
VISTAS.pelosi = {
  html() {
    return `<div class="rejilla r-21">
      ${tarjeta("Declaraciones de la Cámara (PTR)", formulario("pelosi", [
        { k: "member", etq: "Miembro(s)", tipo: "texto", def: "Pelosi", ph: "Pelosi, Crenshaw", ancho: 2, ayuda: "Apellido o Nombre Apellido. Vacío = todos." },
        { k: "year", etq: "Año", tipo: "num", def: String(new Date().getFullYear()) },
        { k: "since", etq: "Desde (AAAA-MM-DD)", tipo: "fecha", ph: "opcional" },
        { k: "limit", etq: "Máximo", tipo: "num", def: "50" },
        { k: "dry_run", etq: "No marcarlas como vistas", tipo: "check" },
      ]) + `<div class="acciones">${boton("pelosi", "pelosi.index", "Ver declaraciones", "", "capitolio")}${boton("pelosi", "pelosi.new", "Solo las nuevas", "sec")}</div>`)}
      ${tarjeta("Qué es", `<div class="texto-2">Los miembros del Congreso deben declarar sus operaciones bajo la STOCK Act en un Periodic Transaction Report (PTR). Aquí ves el índice público de la Cámara. "Leer" descarga el PDF y lo convierte en filas (necesita pdftotext instalado).</div>
        <div class="nota mt-s">Las declaraciones llegan con días o semanas de retraso respecto de la operación.</div>`)}
    </div>
    <div class="mt">${consola("pelosi")}</div><div id="vis-pelosi" class="mt"></div>`;
  },
  despues() { this.visual(); },
  visual() {
    const v = $("#vis-pelosi"), d = S.json.pelosi;
    if (!v) return;
    if (!d) { v.innerHTML = ""; return; }
    if (d.rows && !Array.isArray(d)) {
      v.innerHTML = tarjeta(`${esc(d.name || "")} <span class="nota">${esc(d.district || "")} · doc ${esc(d.doc_id || "")} · presentado ${esc(d.filed || "")}</span>`,
        d.rows.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Titular</th><th>Activo</th><th>Ticker</th><th>Tipo</th><th>Fecha</th><th>Monto</th><th class="der">Días en declarar</th></tr></thead><tbody>${d.rows.map((x) => `<tr><td>${esc(x.owner || "")}</td><td class="envolver">${esc(x.asset || "")}</td><td><b>${esc(x.ticker || "")}</b></td><td>${etiqueta(x.type || x.transaction || "", /P|buy|purchase/i.test(x.type || x.transaction || "") ? "verde" : "rojo")}</td><td>${esc(x.date || x.trade_date || "")}</td><td>${esc(x.amount || "")}</td><td class="der">${esc(x.days_to_disclose ?? x.lag_days ?? "")}</td></tr>`).join("")}</tbody></table></div>` : `<div class="vacio">El PDF no tiene filas legibles.</div>`);
      return;
    }
    const filas = Array.isArray(d) ? d : (d.new || []);
    v.innerHTML = tarjeta(`Declaraciones <span class="nota">(${filas.length})</span>`, filas.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Presentada</th><th>Miembro</th><th>Distrito</th><th>Tipo</th><th>Doc</th><th></th></tr></thead><tbody>${filas.map((x) => `<tr><td>${esc(x.filed || "")}</td><td><b>${esc(x.name || ((x.first || "") + " " + (x.last || "")))}</b></td><td>${esc(x.district || "")}</td><td>${esc(x.type_name || x.type || "")}</td><td><a href="${esc(x.url || "#")}" target="_blank" rel="noopener noreferrer">${esc(x.doc_id || "")}</a></td><td>${x.type === "P" ? `<button class="boton mini sec" data-leer-ptr="${esc(x.doc_id)}" data-anio="${esc(x.year || "")}" data-skill="pelosi">Leer</button>` : ""}</td></tr>`).join("")}</tbody></table></div>` : `<div class="vacio">Nada con esos filtros.</div>`);
  },
};
const paramsPelosi = (f) => ({ member: f.member, year: f.year, since: f.since, limit: f.limit || 50, dry_run: f.dry_run });
HACER["pelosi.index"] = async () => { const s = await ejecutar("pelosi", "index", paramsPelosi(leer("pelosi")), { json: true }); S.json.pelosi = s.datos; pintarVisual("pelosi"); };
HACER["pelosi.new"] = async () => { const s = await ejecutar("pelosi", "new", paramsPelosi(leer("pelosi")), { json: true }); S.json.pelosi = s.datos; pintarVisual("pelosi"); };
async function leerPTR(doc, anio) {
  const s = await ejecutar("pelosi", "fetch", { doc_id: doc, year: anio || (FORM.pelosi || {}).year }, { json: true });
  if (s.datos) { S.json.pelosi = s.datos; pintarVisual("pelosi"); }
}

/* ============ MIS REGLAS ============ */
const CAMPOS_CFG = [
  ["budget", "Presupuesto (US$)", "Solo dinero que puedas perder"], ["cash_buffer_pct", "Siempre en efectivo (%)", ""],
  ["max_loss_per_trade_usd", "Pérdida máx. por operación (US$)", "Si el stop se ejecuta en el stop"], ["max_daily_loss_usd", "Pérdida máx. por día (US$)", "Bloquea entradas nuevas"],
  ["max_position_pct", "Posición máx. (% del presupuesto)", ""], ["max_order_usd", "Orden máx. (US$)", ""], ["min_order_usd", "Orden mín. (US$)", ""],
  ["max_trades_per_day", "Operaciones por día", ""], ["max_orders_per_day", "Órdenes por día", ""], ["min_reward_risk", "Recompensa:riesgo mínimo", ""],
  ["no_entries_before", "Sin entradas antes de (NY)", "HH:MM"], ["no_entries_after", "Sin entradas después de (NY)", "HH:MM"], ["flat_by", "Cerrar todo a las (NY)", "HH:MM"],
];
VISTAS.reglas = {
  html() {
    const c = cfg();
    const campoCfg = ([k, etq, ayuda]) => `<div class="campo"><label>${esc(etq)}</label><input class="entrada" data-cfg="${k}" value="${esc(c[k] ?? "")}" spellcheck="false" autocomplete="off">${ayuda ? `<span class="ayuda">${esc(ayuda)}</span>` : ""}</div>`;
    const fija = (k, etq) => `<div class="cifra"><div class="e">${esc(etq)}</div><div class="v" style="font-size:14px">${c[k] ? '<span class="baja">sí</span>' : '<span class="sube">no</span>'}</div></div>`;
    return `${tarjeta("Límites", `<div class="form">${CAMPOS_CFG.map(campoCfg).join("")}
        <div class="campo" style="grid-column: span 2"><label>Tickers bloqueados</label><input class="entrada mayus" data-cfg="blocked" value="${esc((c.blocked || []).join(", "))}" placeholder="ninguno"><span class="ayuda">Separados por coma: nunca se operan.</span></div>
        <label class="check"><input type="checkbox" data-cfg="require_stop" ${c.require_stop !== false ? "checked" : ""}> Exigir stop</label>
        <label class="check"><input type="checkbox" data-cfg="pdt_guard" ${c.pdt_guard ? "checked" : ""}> Guardia de day trader (PDT)</label>
        <div class="campo" style="grid-column: span 3"><label>Contacto para la SEC (nombre y correo)</label><input class="entrada" data-cfg="sec_user_agent" value="${esc(/you@example\.com/.test(c.sec_user_agent || "") ? "" : c.sec_user_agent || "")}" placeholder="Nombre Apellido correo@ejemplo.com"><span class="ayuda">Lo usan Noticias (8-K) y Analista. Se envía solo a sec.gov como User-Agent, como exige la SEC.</span></div>
      </div><div class="acciones"><button class="boton" data-hacer="reglas.guardar">${icono("guardar")}Guardar reglas</button><span class="nota">${archivoInfo("config", rutaReglas())}</span></div>`)}
      ${tarjeta("Fijos a propósito", `<div class="cifras">${fija("allow_margin", "Margen")}${fija("allow_short", "Ventas en corto")}${fija("allow_options", "Opciones")}${fija("fractional", "Fracciones")}<div class="cifra"><div class="e">Modo</div><div class="v" style="font-size:14px">${c.paper === false ? '<span class="baja">REAL</span>' : '<span class="sube">paper (prueba)</span>'}</div></div></div>
        <div class="nota mt-s">La app no cambia estos interruptores. Pasar a dinero real es una decisión tuya que se toma fuera de aquí, con <code class="cmd">python instalar.py real</code> (ver INSTALACION.md). El bot no usa margen, cortos ni opciones.</div>`, "", "mt")}`;
  },
};
HACER["reglas.guardar"] = async () => {
  const cambios = {};
  for (const inp of $$("[data-cfg]")) {
    const k = inp.dataset.cfg;
    if (inp.type === "checkbox") cambios[k] = inp.checked;
    else if (k === "blocked") cambios[k] = inp.value.split(/[\s,;]+/).map((x) => x.trim().toUpperCase()).filter(Boolean);
    else if (k === "sec_user_agent") cambios[k] = inp.value.trim();
    else if (inp.value.trim() !== "") cambios[k] = inp.value.trim();
  }
  try {
    await api("/api/config", { cambios });
    await cargarEstado();
    refrescarCabecera();
    renderVista();
    aviso(`Reglas guardadas en ${rutaReglas()}.`, "ok");
  } catch (e) { aviso(esc(e.message), "mal"); }
};

/* ------------------------------------------------------------ eventos */
document.addEventListener("click", (ev) => {
  const t = ev.target;
  const hacer = t.closest("[data-hacer]");
  if (hacer) {
    ev.preventDefault();
    if (hacer.disabled) return;
    const sk = hacer.dataset.skill;
    if (sk && corriendo(sk)) { aviso("Esta skill ya está en marcha.", "mal"); return; }
    const fn = HACER[hacer.dataset.hacer];
    if (fn) fn(hacer);
    return;
  }
  const ptr = t.closest("[data-leer-ptr]");
  if (ptr) { leerPTR(ptr.dataset.leerPtr, ptr.dataset.anio); return; }
  const reset = t.closest("[data-reset]");
  if (reset) { ejecutar("alerts", "reset", { id: reset.dataset.reset }).then(() => pintarVisual("alerts")); return; }
  const det = t.closest("[data-detener]");
  if (det) { detener(det.dataset.detener); return; }
  const rango = t.closest("[data-rango]");
  if (rango) {
    const caja = rango.closest("[data-graf]"), id = caja.dataset.graf;
    S.graf[id] = S.graf[id] || {};
    S.graf[id].rango = rango.dataset.rango;
    for (const b of caja.querySelectorAll("button")) b.classList.toggle("activo", b === rango);
    dibujarGrafico(id, S.graf[id].simbolo);
    return;
  }
  const copiar = t.closest("[data-copiar]");
  if (copiar) {
    navigator.clipboard.writeText(copiar.dataset.copiar).then(() => aviso(`Copiado: <b>${esc(copiar.dataset.copiar)}</b>. Pégalo en Claude.`, "ok"), () => aviso("No pude copiar: escríbelo a mano.", "mal"));
    return;
  }
  const tk = t.closest("[data-ticker]");
  if (tk) { ponerTicker(tk.dataset.ticker, true); return; }
  const ir = t.closest("[data-ir]");
  if (ir) { ev.preventDefault(); irA(ir.dataset.ir); }
});
document.addEventListener("change", (ev) => {
  const f = ev.target.closest("[data-form]");
  if (f && ev.target.dataset.k) leer(f.dataset.form);
});
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && ev.target.matches("[data-form] input")) {
    const tarjetaEl = ev.target.closest(".tarjeta");
    const b = tarjetaEl && tarjetaEl.querySelector("[data-hacer]");
    if (b && !b.disabled) { ev.preventDefault(); leer(ev.target.closest("[data-form]").dataset.form); b.click(); }
  }
});
window.addEventListener("hashchange", () => irA(location.hash.slice(1)));

/* ------------------------------------------------------------ arranque */
(async function arrancar() {
  pintarNav();
  const tk = $("#ticker");
  tk.value = S.ticker;
  tk.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); tk.blur(); } });
  tk.addEventListener("change", () => ponerTicker(tk.value, true));
  await cargarEstado();
  try { S.piloto = await api("/api/piloto"); } catch { /* el sondeo lo reintenta */ }
  refrescarCabecera();
  irA(location.hash.slice(1) || "inicio");
  actualizarReloj();
  setInterval(actualizarReloj, 60000);
  configurarVigilancia();
  document.addEventListener("pointerdown", despertarAudio, { once: true });
  sondearPiloto();
  setInterval(sondearPiloto, 4000);
})();
