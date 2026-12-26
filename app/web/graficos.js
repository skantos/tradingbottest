"use strict";
/* Gráficos SVG sin librerías: velas, abanico, histograma, dona, barras y líneas. */
const G = (() => {
  const C = {
    verde: "#34d399", rojo: "#fb7185", ambar: "#fbbf24", cian: "#67e8f9", violeta: "#a78bfa",
    azul: "#60a5fa", rosa: "#f0abfc", texto: "rgba(255,255,255,.92)", texto2: "rgba(255,255,255,.62)",
    texto3: "rgba(255,255,255,.42)", rejilla: "rgba(255,255,255,.07)",
  };
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const n2 = (x, d = 2) => (x == null || !isFinite(x)) ? "—"
    : Number(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const compacto = (x) => {
    if (x == null || !isFinite(x)) return "—";
    const a = Math.abs(x), s = x < 0 ? "-" : "";
    if (a >= 1e12) return s + (a / 1e12).toFixed(2) + " B";
    if (a >= 1e9) return s + (a / 1e9).toFixed(1) + " mil M";
    if (a >= 1e6) return s + (a / 1e6).toFixed(1) + " M";
    if (a >= 1e3) return s + (a / 1e3).toFixed(1) + " k";
    return s + a.toFixed(0);
  };
  const fHora = new Intl.DateTimeFormat("es", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit", hour12: false });
  const fDia = new Intl.DateTimeFormat("es", { timeZone: "America/New_York", day: "numeric", month: "short" });
  const fDiaLargo = new Intl.DateTimeFormat("es", { timeZone: "America/New_York", weekday: "short", day: "numeric", month: "short", year: "numeric" });
  const fClave = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit" });
  const hora = (t) => fHora.format(new Date(t * 1000));
  const dia = (t) => fDia.format(new Date(t * 1000));
  const diaLargo = (t) => fDiaLargo.format(new Date(t * 1000));
  const claveDia = (t) => fClave.format(new Date(t * 1000));

  function ticks(min, max, n = 5) {
    const span = (max - min) || Math.abs(max) || 1;
    const bruto = span / n;
    const mag = Math.pow(10, Math.floor(Math.log10(bruto)));
    const e = bruto / mag;
    const paso = (e >= 7.5 ? 10 : e >= 3.5 ? 5 : e >= 1.5 ? 2 : 1) * mag;
    const out = [];
    for (let v = Math.ceil(min / paso) * paso; v <= max + paso * 1e-9; v += paso) out.push(+v.toFixed(10));
    return { ticks: out, paso };
  }
  const decimalesPaso = (p) => (p >= 5 ? 0 : p >= 0.5 ? 1 : p >= 0.05 ? 2 : 3);

  /* Dibuja con el ancho real del contenedor y vuelve a dibujar al cambiar de tamaño. */
  function montar(el, dibujar) {
    el.classList.add("grafico");
    if (el._ro) el._ro.disconnect();
    el._w = 0;
    const render = () => {
      const w = Math.max(260, Math.floor(el.clientWidth || 0));
      if (w === el._w) return;
      el._w = w;
      dibujar(w);
    };
    el._ro = new ResizeObserver(() => render());
    el._ro.observe(el);
    render();
  }

  function tipEn(el, svg, W, html, xSvg, ySvg) {
    const tip = el.querySelector(".tip");
    if (!tip) return;
    tip.innerHTML = html;
    tip.style.display = "block";
    const r = svg.getBoundingClientRect(), escala = r.width / W;
    let left = xSvg * escala + 16, top = ySvg * escala - 10;
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    if (left + tw > r.width - 4) left = xSvg * escala - tw - 16;
    if (top + th > r.height) top = r.height - th - 4;
    tip.style.left = Math.max(0, left) + "px";
    tip.style.top = Math.max(0, top) + "px";
  }
  function ocultarTip(el) { const t = el.querySelector(".tip"); if (t) t.style.display = "none"; }
  const pos = (svg, W, H, ev) => {
    const r = svg.getBoundingClientRect();
    return [(ev.clientX - r.left) * (W / r.width), (ev.clientY - r.top) * (H / r.height)];
  };

  function etiquetaPrecio(x, y, texto, color, ancho) {
    return `<g><rect x="${x}" y="${y - 10}" width="${ancho}" height="20" rx="7" fill="${color}" opacity=".92"/>` +
      `<text x="${x + ancho / 2}" y="${y + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="#0b1020">${esc(texto)}</text></g>`;
  }

  /* ------------------------------------------------ velas */
  function velas(el, d, o = {}) {
    const barras = (d && d.barras) || [];
    if (!barras.length) { el.innerHTML = '<div class="vacio">Yahoo no envió velas para este rango.</div>'; return; }
    const diario = /d|wk|mo$/.test(d.intervalo || "") && !/m$/.test(d.intervalo || "");
    const dias = new Set(barras.map((b) => claveDia(b.t)));
    const variosDias = !diario && dias.size > 1;
    montar(el, (W) => {
      const H = o.alto || 380, pl = 8, pr = 74, pt = 16, pb = 26;
      const pw = W - pl - pr, ph = H - pt - pb, hv = Math.round(ph * 0.17), hp = ph - hv - 10;
      const n = barras.length, paso = pw / n, cw = Math.max(1, Math.min(13, paso * 0.64));
      const lineas = (o.lineas || []).filter((l) => l && isFinite(l.v));
      let lo = Infinity, hi = -Infinity;
      for (const b of barras) { if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; }
      const rangoVelas = hi - lo;
      for (const l of lineas) {
        // una línea muy lejana no aplasta el gráfico: solo entra si está a menos de 3 rangos
        if (Math.abs(l.v - (hi + lo) / 2) < rangoVelas * 3 + 1e-9) { lo = Math.min(lo, l.v); hi = Math.max(hi, l.v); }
      }
      if (o.caja && isFinite(o.caja.alto) && isFinite(o.caja.bajo)) { lo = Math.min(lo, o.caja.bajo); hi = Math.max(hi, o.caja.alto); }
      const m = (hi - lo) * 0.06 || hi * 0.01 || 1; lo -= m; hi += m;
      const y = (v) => pt + (hi - v) / (hi - lo) * hp;
      const x = (i) => pl + (i + 0.5) * paso;
      const vmax = Math.max(1, ...barras.map((b) => b.v || 0));
      const base = pt + hp + 10 + hv;
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Gráfico de velas de ${esc(d.simbolo)}">`;
      s += `<defs><clipPath id="clip-${el.id || "v"}"><rect x="${pl}" y="${pt}" width="${pw}" height="${hp}"/></clipPath></defs>`;
      const tk = ticks(lo, hi, 6), dp = Math.max(decimalesPaso(tk.paso), hi < 20 ? 2 : 0);
      for (const t of tk.ticks) {
        s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(t)}" y2="${y(t)}" stroke="${C.rejilla}"/>`;
        s += `<text x="${pl + pw + 8}" y="${y(t) + 4}" fill="${C.texto3}" font-size="11" class="num">${n2(t, dp)}</text>`;
      }
      // eje x
      const marcas = [];
      if (variosDias) {
        let prev = null;
        barras.forEach((b, i) => { const k = claveDia(b.t); if (k !== prev) { marcas.push([i, dia(b.t), true]); prev = k; } });
      } else {
        const cada = Math.max(1, Math.ceil(n / Math.max(2, pw / 86)));
        for (let i = 0; i < n; i += cada) marcas.push([i, diario ? dia(barras[i].t) : hora(barras[i].t), false]);
      }
      for (const [i, txt, sep] of marcas) {
        if (sep && i > 0) s += `<line x1="${x(i) - paso / 2}" x2="${x(i) - paso / 2}" y1="${pt}" y2="${base}" stroke="rgba(255,255,255,.10)" stroke-dasharray="3 4"/>`;
        s += `<text x="${x(i)}" y="${H - 8}" fill="${C.texto3}" font-size="11" text-anchor="${i === 0 ? "start" : "middle"}">${esc(txt)}</text>`;
      }
      // caja del rango de apertura
      if (o.caja && isFinite(o.caja.alto)) {
        let i0 = 0, i1 = n - 1;
        if (o.caja.desde) { i0 = barras.findIndex((b) => b.t >= o.caja.desde); if (i0 < 0) i0 = 0; }
        if (o.caja.hasta) { let k = -1; barras.forEach((b, i) => { if (b.t < o.caja.hasta) k = i; }); if (k >= 0) i1 = k; }
        const xa = x(i0) - paso / 2, xb = x(i1) + paso / 2;
        s += `<rect x="${xa}" y="${y(o.caja.alto)}" width="${Math.max(2, xb - xa)}" height="${Math.max(1, y(o.caja.bajo) - y(o.caja.alto))}" fill="rgba(167,139,250,.16)" stroke="rgba(167,139,250,.55)" stroke-dasharray="4 3" rx="3"/>`;
        s += `<line x1="${xb}" x2="${pl + pw}" y1="${y(o.caja.alto)}" y2="${y(o.caja.alto)}" stroke="rgba(167,139,250,.45)" stroke-dasharray="2 4"/>`;
        s += `<line x1="${xb}" x2="${pl + pw}" y1="${y(o.caja.bajo)}" y2="${y(o.caja.bajo)}" stroke="rgba(167,139,250,.30)" stroke-dasharray="2 4"/>`;
        if (o.caja.etiqueta) s += `<text x="${xa + 4}" y="${y(o.caja.bajo) + 14}" fill="${C.violeta}" font-size="11" font-weight="600" paint-order="stroke" stroke="rgba(8,12,28,.7)" stroke-width="3">${esc(o.caja.etiqueta)}</text>`;
      }
      // volumen
      for (let i = 0; i < n; i++) {
        const b = barras[i], h = (b.v || 0) / vmax * hv;
        s += `<rect x="${x(i) - cw / 2}" y="${base - h}" width="${cw}" height="${h}" fill="${b.c >= b.o ? "rgba(52,211,153,.30)" : "rgba(251,113,133,.30)"}"/>`;
      }
      // velas
      s += `<g clip-path="url(#clip-${el.id || "v"})">`;
      for (let i = 0; i < n; i++) {
        const b = barras[i], sube = b.c >= b.o, col = sube ? C.verde : C.rojo;
        const y1 = y(Math.max(b.o, b.c)), y2 = y(Math.min(b.o, b.c));
        s += `<line x1="${x(i)}" x2="${x(i)}" y1="${y(b.h)}" y2="${y(b.l)}" stroke="${col}" stroke-width="1"/>`;
        s += `<rect x="${x(i) - cw / 2}" y="${y1}" width="${cw}" height="${Math.max(1, y2 - y1)}" fill="${sube ? col : col}" fill-opacity="${sube ? 0.85 : 0.9}" rx="${cw > 5 ? 1.5 : 0}"/>`;
      }
      s += "</g>";
      // líneas del plan
      for (const l of lineas) {
        if (l.v < lo || l.v > hi) {
          const arriba = l.v > hi, yy = arriba ? pt + 10 : pt + hp - 10;
          s += etiquetaPrecio(pl + pw + 2, yy, (arriba ? "▲ " : "▼ ") + n2(l.v), l.color || C.ambar, pr - 4);
          continue;
        }
        s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(l.v)}" y2="${y(l.v)}" stroke="${l.color || C.ambar}" stroke-width="1.4" stroke-dasharray="${l.trazo || "6 4"}"/>`;
        if (l.etiqueta) s += `<text x="${pl + pw - 8}" y="${y(l.v) - 5}" text-anchor="end" fill="${l.color || C.ambar}" font-size="11" font-weight="650" paint-order="stroke" stroke="rgba(8,12,28,.7)" stroke-width="3">${esc(l.etiqueta)}</text>`;
        s += etiquetaPrecio(pl + pw + 2, y(l.v), n2(l.v), l.color || C.ambar, pr - 4);
      }
      // marcadores
      for (const mk of o.marcas || []) {
        let i = barras.findIndex((b) => b.t >= mk.t);
        if (i < 0) continue;
        const cy = y(mk.v);
        s += `<circle cx="${x(i)}" cy="${cy}" r="6" fill="${mk.color || C.ambar}" stroke="#fff" stroke-width="2"/>`;
        if (mk.etiqueta) s += `<text x="${x(i)}" y="${cy - 12}" text-anchor="middle" fill="${mk.color || C.ambar}" font-size="11.5" font-weight="700">${esc(mk.etiqueta)}</text>`;
      }
      // último precio
      const ult = barras[n - 1];
      if (ult.c >= lo && ult.c <= hi) s += etiquetaPrecio(pl + pw + 2, y(ult.c), n2(ult.c), "rgba(255,255,255,.88)", pr - 4);
      s += `<g class="cruz" style="display:none"><line stroke="rgba(255,255,255,.35)" stroke-dasharray="3 3"/><line stroke="rgba(255,255,255,.25)" stroke-dasharray="3 3"/></g>`;
      s += `<rect class="captura" x="${pl}" y="${pt}" width="${pw}" height="${ph + 10}" fill="transparent"/>`;
      s += `</svg><div class="tip"></div>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg"), cruz = el.querySelector(".cruz"), [lv, lh] = cruz.children;
      svg.addEventListener("mousemove", (ev) => {
        const [sx, sy] = pos(svg, W, H, ev);
        if (sx < pl || sx > pl + pw) return;
        const i = Math.max(0, Math.min(n - 1, Math.floor((sx - pl) / paso))), b = barras[i];
        cruz.style.display = "";
        lv.setAttribute("x1", x(i)); lv.setAttribute("x2", x(i)); lv.setAttribute("y1", pt); lv.setAttribute("y2", base);
        const yy = Math.max(pt, Math.min(pt + hp, sy));
        lh.setAttribute("x1", pl); lh.setAttribute("x2", pl + pw); lh.setAttribute("y1", yy); lh.setAttribute("y2", yy);
        const cambio = b.o ? (b.c - b.o) / b.o * 100 : 0;
        tipEn(el, svg, W, `<b>${esc(diario ? diaLargo(b.t) : diaLargo(b.t) + " · " + hora(b.t))}</b><br>` +
          `Apertura ${n2(b.o)} · Máx ${n2(b.h)}<br>Mín ${n2(b.l)} · Cierre <b class="${cambio >= 0 ? "sube" : "baja"}">${n2(b.c)}</b><br>` +
          `Volumen ${compacto(b.v)}${diario ? "" : " · hora NY"}`, x(i), sy);
      });
      svg.addEventListener("mouseleave", () => { cruz.style.display = "none"; ocultarTip(el); });
    });
  }

  /* ------------------------------------------------ abanico de la Máquina del tiempo */
  function abanico(el, d) {
    const bandas = d.bandas || [];
    if (bandas.length < 2) { el.innerHTML = '<div class="vacio">Sin bandas para dibujar.</div>'; return; }
    montar(el, (W) => {
      const H = d.alto || 320, pl = 8, pr = 74, pt = 14, pb = 26, pw = W - pl - pr, ph = H - pt - pb;
      const n = bandas.length;
      let lo = Infinity, hi = -Infinity;
      for (const b of bandas) { lo = Math.min(lo, b[0]); hi = Math.max(hi, b[4]); }
      for (const v of [d.entrada, d.stop, d.objetivo]) if (isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
      const m = (hi - lo) * 0.08 || 1; lo -= m; hi += m;
      const x = (j) => pl + j / (n - 1) * pw, y = (v) => pt + (hi - v) / (hi - lo) * ph;
      const minutos = (j) => (d.inicio || 0) + j * (d.paso || 5);
      const reloj = (mins) => { const h = Math.floor(mins / 60), mm = mins % 60; return `${h}:${String(mm).padStart(2, "0")}`; };
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Abanico de simulaciones">`;
      s += `<defs><clipPath id="clip-ab"><rect x="${pl}" y="${pt}" width="${pw}" height="${ph}"/></clipPath>` +
        `<linearGradient id="gr-ab" x1="0" x2="1"><stop offset="0" stop-color="${C.violeta}" stop-opacity=".10"/><stop offset="1" stop-color="${C.cian}" stop-opacity=".22"/></linearGradient></defs>`;
      const tk = ticks(lo, hi, 5), dp = Math.max(decimalesPaso(tk.paso), 2);
      for (const t of tk.ticks) {
        s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(t)}" y2="${y(t)}" stroke="${C.rejilla}"/>`;
        s += `<text x="${pl + pw + 8}" y="${y(t) + 4}" fill="${C.texto3}" font-size="11">${n2(t, dp)}</text>`;
      }
      if (d.inicio) {
        for (let j = 0; j < n; j++) {
          const mm = minutos(j);
          if (j === 0 || (mm % 60 === 0 && x(j) - x(0) > 44)) s += `<text x="${x(j)}" y="${H - 8}" fill="${C.texto3}" font-size="11" text-anchor="${j === 0 ? "start" : "middle"}">${reloj(mm)}</text>`;
        }
      }
      s += `<g clip-path="url(#clip-ab)">`;
      for (const c of (d.caminos || []).slice(0, 90)) {
        const fin = c[c.length - 1], col = fin >= d.entrada ? C.verde : C.rojo;
        s += `<polyline fill="none" stroke="${col}" stroke-opacity=".10" stroke-width="1" points="${c.map((v, j) => `${x(j).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}"/>`;
      }
      const poligono = (a, b) => bandas.map((v, j) => `${x(j).toFixed(1)},${y(v[a]).toFixed(1)}`).join(" ") + " " +
        bandas.map((v, j) => [j, v]).reverse().map(([j, v]) => `${x(j).toFixed(1)},${y(v[b]).toFixed(1)}`).join(" ");
      s += `<polygon points="${poligono(0, 4)}" fill="url(#gr-ab)" stroke="rgba(167,139,250,.25)"/>`;
      s += `<polygon points="${poligono(1, 3)}" fill="rgba(167,139,250,.28)" stroke="rgba(167,139,250,.35)"/>`;
      s += `<polyline fill="none" stroke="${C.cian}" stroke-width="2.2" points="${bandas.map((v, j) => `${x(j).toFixed(1)},${y(v[2]).toFixed(1)}`).join(" ")}"/>`;
      s += `</g>`;
      for (const [v, col, txt] of [[d.objetivo, C.verde, "Objetivo"], [d.entrada, C.ambar, "Entrada"], [d.stop, C.rojo, "Stop"]]) {
        if (!isFinite(v)) continue;
        s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(v)}" y2="${y(v)}" stroke="${col}" stroke-width="1.4" stroke-dasharray="6 4"/>`;
        s += `<text x="${pl + 6}" y="${y(v) - 5}" fill="${col}" font-size="11" font-weight="650">${txt}</text>`;
        s += etiquetaPrecio(pl + pw + 2, y(v), n2(v), col, pr - 4);
      }
      s += `<line class="cursor" y1="${pt}" y2="${pt + ph}" stroke="rgba(255,255,255,.35)" stroke-dasharray="3 3" style="display:none"/>`;
      s += `</svg><div class="tip"></div>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg"), cur = el.querySelector(".cursor");
      svg.addEventListener("mousemove", (ev) => {
        const [sx, sy] = pos(svg, W, H, ev);
        const j = Math.max(0, Math.min(n - 1, Math.round((sx - pl) / pw * (n - 1)))), b = bandas[j];
        cur.style.display = ""; cur.setAttribute("x1", x(j)); cur.setAttribute("x2", x(j));
        tipEn(el, svg, W, `<b>${d.inicio ? reloj(minutos(j)) + " NY" : "Barra " + j}</b><br>95 %: ${n2(b[4])}<br>75 %: ${n2(b[3])}<br>` +
          `<b style="color:${C.cian}">Mediana: ${n2(b[2])}</b><br>25 %: ${n2(b[1])}<br>5 %: ${n2(b[0])}`, x(j), sy);
      });
      svg.addEventListener("mouseleave", () => { cur.style.display = "none"; ocultarTip(el); });
    });
  }

  /* ------------------------------------------------ histograma */
  function histograma(el, d) {
    const bins = d.bins || [];
    if (!bins.length) { el.innerHTML = '<div class="vacio">Sin datos.</div>'; return; }
    montar(el, (W) => {
      const H = d.alto || 220, pl = 8, pr = 8, pt = 10, pb = 28, pw = W - pl - pr, ph = H - pt - pb;
      const n = bins.length, ancho = (d.hi - d.lo) / n, max = Math.max(1, ...bins), total = bins.reduce((a, b) => a + b, 0) || 1;
      const x = (v) => pl + (v - d.lo) / (d.hi - d.lo) * pw, bw = pw / n;
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Histograma de precios al cierre">`;
      bins.forEach((c, i) => {
        const centro = d.lo + (i + 0.5) * ancho, h = c / max * ph;
        const col = centro >= d.entrada ? C.verde : C.rojo;
        s += `<rect class="bin" data-i="${i}" x="${pl + i * bw + 1}" y="${pt + ph - h}" width="${Math.max(1, bw - 2)}" height="${h}" rx="3" fill="${col}" fill-opacity=".62"/>`;
      });
      let fila = 0, ultimaX = -Infinity;
      for (const mk of (d.marcas || []).slice().sort((a, b) => a.v - b.v)) {
        if (!isFinite(mk.v) || mk.v < d.lo || mk.v > d.hi) continue;
        const xx = x(mk.v);
        fila = xx - ultimaX < 70 ? fila + 1 : 0;   // etiquetas cercanas bajan una fila
        ultimaX = xx;
        s += `<line x1="${xx}" x2="${xx}" y1="${pt}" y2="${pt + ph}" stroke="${mk.color}" stroke-width="1.5" stroke-dasharray="5 4"/>`;
        s += `<text x="${xx + 4}" y="${pt + 12 + fila * 14}" fill="${mk.color}" font-size="11" font-weight="650">${esc(mk.etiqueta)}</text>`;
      }
      s += `<text x="${pl}" y="${H - 8}" fill="${C.texto3}" font-size="11">${n2(d.lo)}</text>`;
      s += `<text x="${pl + pw / 2}" y="${H - 8}" fill="${C.texto3}" font-size="11" text-anchor="middle">${n2((d.lo + d.hi) / 2)}</text>`;
      s += `<text x="${pl + pw}" y="${H - 8}" fill="${C.texto3}" font-size="11" text-anchor="end">${n2(d.hi)}</text>`;
      s += `</svg><div class="tip"></div>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg");
      svg.addEventListener("mousemove", (ev) => {
        const [sx, sy] = pos(svg, W, H, ev);
        const i = Math.max(0, Math.min(n - 1, Math.floor((sx - pl) / bw)));
        const a = d.lo + i * ancho;
        tipEn(el, svg, W, `<b>${n2(a)} a ${n2(a + ancho)}</b><br>${bins[i].toLocaleString("en-US")} simulaciones (${(bins[i] / total * 100).toFixed(1)} %)`, sx, sy);
      });
      svg.addEventListener("mouseleave", () => ocultarTip(el));
    });
  }

  /* ------------------------------------------------ dona */
  function dona(el, partes, o = {}) {
    const total = partes.reduce((a, p) => a + (p.valor || 0), 0) || 1;
    const R = 70, Cc = 2 * Math.PI * R;
    let acc = 0, arcos = "";
    for (const p of partes) {
      const largo = (p.valor || 0) / total * Cc;
      if (largo > 0) arcos += `<circle cx="90" cy="90" r="${R}" fill="none" stroke="${p.color}" stroke-width="20" stroke-dasharray="${Math.max(0, largo - 2)} ${Cc}" stroke-dashoffset="${-acc}" transform="rotate(-90 90 90)" stroke-linecap="butt"><title>${esc(p.etiqueta)}: ${(p.valor / total * 100).toFixed(1)} %</title></circle>`;
      acc += largo;
    }
    const ley = partes.map((p) => `<span><i style="background:${p.color}"></i>${esc(p.etiqueta)} <b class="num">${(p.valor / total * 100).toFixed(1)} %</b></span>`).join("");
    el.innerHTML = `<div class="fila" style="gap:18px;align-items:center">` +
      `<svg viewBox="0 0 180 180" width="170" height="170" role="img" aria-label="${esc(o.titulo || "Reparto")}">` +
      `<circle cx="90" cy="90" r="${R}" fill="none" stroke="rgba(255,255,255,.06)" stroke-width="20"/>${arcos}` +
      `<text x="90" y="88" text-anchor="middle" font-size="24" font-weight="700" fill="${C.texto}">${esc(o.centro ?? "")}</text>` +
      `<text x="90" y="108" text-anchor="middle" font-size="11" fill="${C.texto3}">${esc(o.sub ?? "")}</text></svg>` +
      `<div class="leyenda" style="flex-direction:column;gap:8px;margin:0">${ley}</div></div>`;
  }

  /* ------------------------------------------------ barras verticales */
  function barras(el, items, o = {}) {
    if (!items.length) { el.innerHTML = '<div class="vacio">Sin datos.</div>'; return; }
    const fmt = o.formato || ((v) => compacto(v));
    montar(el, (W) => {
      const vals = items.map((i) => i.valor || 0), max = Math.max(0, ...vals), min = Math.min(0, ...vals);
      // con valores negativos, espacio para que su número no pise la etiqueta de abajo
      const H = o.alto || 230, pl = 8, pr = 8, pt = 22, pb = min < 0 ? 50 : 34, pw = W - pl - pr, ph = H - pt - pb;
      const span = (max - min) || 1, y = (v) => pt + (max - v) / span * ph, n = items.length, paso = pw / n;
      const bw = Math.min(64, paso * 0.62);
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(o.titulo || "Barras")}">`;
      s += `<defs>${items.map((it, i) => `<linearGradient id="gb-${el.id}-${i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${it.color || C.violeta}" stop-opacity=".95"/><stop offset="1" stop-color="${it.color || C.violeta}" stop-opacity=".45"/></linearGradient>`).join("")}</defs>`;
      s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(0)}" y2="${y(0)}" stroke="rgba(255,255,255,.18)"/>`;
      items.forEach((it, i) => {
        const v = it.valor || 0, cx = pl + (i + 0.5) * paso, y0 = y(Math.max(0, v)), h = Math.abs(y(v) - y(0));
        s += `<rect class="b" data-i="${i}" x="${cx - bw / 2}" y="${y0}" width="${bw}" height="${Math.max(1, h)}" rx="6" fill="url(#gb-${el.id}-${i})"/>`;
        s += `<text x="${cx}" y="${v >= 0 ? y0 - 6 : y0 + h + 14}" text-anchor="middle" font-size="12" font-weight="650" fill="${C.texto}">${esc(fmt(v))}</text>`;
        s += `<text x="${cx}" y="${H - 14}" text-anchor="middle" font-size="11.5" fill="${C.texto2}">${esc(it.etiqueta)}</text>`;
        if (it.sub) s += `<text x="${cx}" y="${H - 1}" text-anchor="middle" font-size="10.5" fill="${it.subColor || C.texto3}">${esc(it.sub)}</text>`;
      });
      s += `</svg><div class="tip"></div>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg");
      svg.addEventListener("mousemove", (ev) => {
        const [sx, sy] = pos(svg, W, H, ev);
        const i = Math.max(0, Math.min(n - 1, Math.floor((sx - pl) / paso)));
        const it = items[i];
        tipEn(el, svg, W, `<b>${esc(it.etiqueta)}</b><br>${esc(it.tip || fmt(it.valor))}`, sx, sy);
        if (o.alClic) svg.style.cursor = "pointer";
      });
      svg.addEventListener("mouseleave", () => ocultarTip(el));
      if (o.alClic) svg.addEventListener("click", (ev) => {
        const [sx] = pos(svg, W, H, ev);
        o.alClic(items[Math.max(0, Math.min(n - 1, Math.floor((sx - pl) / paso)))]);
      });
    });
  }

  /* ------------------------------------------------ barras horizontales */
  function barrasH(el, items, o = {}) {
    if (!items.length) { el.innerHTML = '<div class="vacio">Sin datos.</div>'; return; }
    const fmt = o.formato || ((v) => String(v));
    montar(el, (W) => {
      const fila = 40, H = items.length * fila + 8, pl = o.izq || 150, pr = 150, pw = Math.max(40, W - pl - pr);
      const max = Math.max(1e-9, ...items.map((i) => i.valor || 0));
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(o.titulo || "Barras")}">`;
      items.forEach((it, i) => {
        const yy = 4 + i * fila, w = Math.max(3, (it.valor || 0) / max * pw), col = it.color || C.violeta;
        s += `<text x="${pl - 12}" y="${yy + 23}" text-anchor="end" font-size="13" fill="${it.resaltar ? C.texto : C.texto2}" font-weight="${it.resaltar ? 700 : 500}">${esc(it.etiqueta)}</text>`;
        s += `<rect x="${pl}" y="${yy + 8}" width="${pw}" height="22" rx="8" fill="rgba(255,255,255,.05)"/>`;
        s += `<rect x="${pl}" y="${yy + 8}" width="${w}" height="22" rx="8" fill="${col}" fill-opacity="${it.resaltar ? 0.95 : 0.42}"${it.resaltar ? ` style="filter:drop-shadow(0 0 8px ${col})"` : ""}/>`;
        s += `<text x="${pl + pw + 12}" y="${yy + 23}" font-size="13" font-weight="${it.resaltar ? 700 : 500}" fill="${it.resaltar ? C.texto : C.texto2}">${esc(fmt(it.valor))}${it.nota ? "  " + esc(it.nota) : ""}</text>`;
      });
      s += `</svg>`;
      el.innerHTML = s;
    });
  }

  /* ------------------------------------------------ barras de R (historial) */
  function barrasR(el, trades) {
    if (!trades.length) { el.innerHTML = '<div class="vacio">El setup no se activó en el historial.</div>'; return; }
    montar(el, (W) => {
      const H = 200, pl = 8, pr = 40, pt = 12, pb = 24, pw = W - pl - pr, ph = H - pt - pb;
      const vals = trades.map((t) => t.R), max = Math.max(1, ...vals), min = Math.min(-1, ...vals);
      const y = (v) => pt + (max - v) / (max - min) * ph, n = trades.length, paso = pw / n, bw = Math.max(2, Math.min(18, paso * 0.7));
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Resultado en R de cada sesión pasada">`;
      for (const v of [max, 1, 0, -1, min].filter((v, i, a) => a.indexOf(v) === i)) {
        s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(v)}" y2="${y(v)}" stroke="${v === 0 ? "rgba(255,255,255,.25)" : C.rejilla}"/>`;
        s += `<text x="${pl + pw + 6}" y="${y(v) + 4}" font-size="11" fill="${C.texto3}">${v > 0 ? "+" : ""}${n2(v, 1)}R</text>`;
      }
      trades.forEach((t, i) => {
        const cx = pl + (i + 0.5) * paso, top = y(Math.max(0, t.R)), h = Math.abs(y(t.R) - y(0));
        const col = t.R > 0 ? C.verde : C.rojo, op = t.outcome === "close" ? 0.45 : 0.9;
        s += `<rect x="${cx - bw / 2}" y="${top}" width="${bw}" height="${Math.max(1, h)}" rx="3" fill="${col}" fill-opacity="${op}"/>`;
      });
      s += `</svg><div class="tip"></div>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg");
      const nombre = { target: "objetivo", stop: "stop", close: "ni uno ni otro (cierre)" };
      svg.addEventListener("mousemove", (ev) => {
        const [sx, sy] = pos(svg, W, H, ev);
        const i = Math.max(0, Math.min(n - 1, Math.floor((sx - pl) / paso))), t = trades[i];
        tipEn(el, svg, W, `<b>${esc(t.date || "")}</b> ${esc(t.time || "")}<br>Primero: ${esc(nombre[t.outcome] || t.outcome)}<br>Resultado: <b class="${t.R > 0 ? "sube" : "baja"}">${t.R > 0 ? "+" : ""}${n2(t.R)}R</b>`, sx, sy);
      });
      svg.addEventListener("mouseleave", () => ocultarTip(el));
    });
  }

  /* ------------------------------------------------ líneas */
  function lineas(el, etiquetas, series, o = {}) {
    const validas = series.filter((s) => s.valores.some((v) => v != null && isFinite(v)));
    if (!etiquetas.length || !validas.length) { el.innerHTML = '<div class="vacio">Sin datos.</div>'; return; }
    const fmt = o.formato || ((v) => n2(v));
    montar(el, (W) => {
      const H = o.alto || 230, pl = 8, pr = 56, pt = 14, pb = 26, pw = W - pl - pr, ph = H - pt - pb;
      const todos = validas.flatMap((s) => s.valores.filter((v) => v != null && isFinite(v)));
      let lo = Math.min(...todos, o.cero ? 0 : Infinity), hi = Math.max(...todos, o.cero ? 0 : -Infinity);
      const m = (hi - lo) * 0.1 || 1; lo -= m; hi += m;
      const n = etiquetas.length, x = (i) => pl + (n === 1 ? pw / 2 : i / (n - 1) * pw), y = (v) => pt + (hi - v) / (hi - lo) * ph;
      let s = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="${esc(o.titulo || "Líneas")}">`;
      const tk = ticks(lo, hi, 4);
      for (const t of tk.ticks) {
        s += `<line x1="${pl}" x2="${pl + pw}" y1="${y(t)}" y2="${y(t)}" stroke="${t === 0 ? "rgba(255,255,255,.22)" : C.rejilla}"/>`;
        s += `<text x="${pl + pw + 8}" y="${y(t) + 4}" fill="${C.texto3}" font-size="11">${esc(fmt(t))}</text>`;
      }
      etiquetas.forEach((e, i) => { s += `<text x="${x(i)}" y="${H - 8}" fill="${C.texto3}" font-size="11" text-anchor="middle">${esc(e)}</text>`; });
      for (const se of validas) {
        const pts = se.valores.map((v, i) => (v == null || !isFinite(v)) ? null : [x(i), y(v)]).filter(Boolean);
        s += `<polyline fill="none" stroke="${se.color}" stroke-width="2.2" stroke-linejoin="round" points="${pts.map((p) => p.join(",")).join(" ")}"/>`;
        for (const p of pts) s += `<circle cx="${p[0]}" cy="${p[1]}" r="3.5" fill="${se.color}" stroke="#0b1020" stroke-width="1.5"/>`;
      }
      s += `<line class="cursor" y1="${pt}" y2="${pt + ph}" stroke="rgba(255,255,255,.3)" stroke-dasharray="3 3" style="display:none"/>`;
      s += `</svg><div class="tip"></div>`;
      el.innerHTML = s;
      const svg = el.querySelector("svg"), cur = el.querySelector(".cursor");
      svg.addEventListener("mousemove", (ev) => {
        const [sx, sy] = pos(svg, W, H, ev);
        const i = Math.max(0, Math.min(n - 1, Math.round((sx - pl) / pw * (n - 1))));
        cur.style.display = ""; cur.setAttribute("x1", x(i)); cur.setAttribute("x2", x(i));
        tipEn(el, svg, W, `<b>${esc(etiquetas[i])}</b><br>` + validas.map((se) => `<span style="color:${se.color}">●</span> ${esc(se.nombre)}: <b>${esc(se.valores[i] == null ? "—" : fmt(se.valores[i]))}</b>`).join("<br>"), x(i), sy);
      });
      svg.addEventListener("mouseleave", () => { cur.style.display = "none"; ocultarTip(el); });
    });
  }

  return { C, esc, n2, compacto, hora, dia, diaLargo, claveDia, velas, abanico, histograma, dona, barras, barrasH, barrasR, lineas };
})();
