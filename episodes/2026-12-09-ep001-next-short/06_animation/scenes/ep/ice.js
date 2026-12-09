/* ep/ice.js: drawing helpers for 2026-12-09-ep001 ("This Ice Won't Shatter"), illustrated-diorama family.
   Everything is drawn in code (SVG strings and DOM). Pure functions of their inputs; no clock, no network,
   randomness only through CC.rand(seed). Loaded once by index.html after the kit. */
(function () {
  const EP = (window.EP = window.EP || {});
  const NS = "http://www.w3.org/2000/svg";

  const C = (EP.C = {
    sky: "#0a0f1d", far: "#111b31", mid: "#15233f", mid2: "#1e3354", near: "#0d1527", shadow: "#03060d",
    iceTop: "#d9f4ff", iceL: "#93d3ef", iceR: "#62b6dd", iceEdge: "#f0fbff",
    deep1: "#123b5c", deep2: "#1d5c86", deep3: "#2f7fae",
    pulp: "#b47c3f", pulpD: "#8a5a2b", pulpL: "#dba468",
    steel: "#64748b", steelD: "#475569", steelL: "#a3b1c4", rod: "#2b3a4e",
    conc: "#8d96a3", concD: "#6b7482", concL: "#b9c1cb",
    chalk: "#F8FAFC", slate: "#CBD5E1", brass: "#FBBF24", brassD: "#F59E0B", cyan: "#38BDF8",
    emerald: "#22C55E", key: "#ffc861", rim: "#7dd3fc", red: "#ef4444",
  });
  EP.ICE = [C.iceTop, C.iceL, C.iceR];
  EP.STEEL = [C.steelL, C.steel, C.steelD];
  EP.CONC = [C.concL, C.conc, C.concD];
  EP.FLOOR = ["#1e3354", "#16284a", "#101d36"];

  const f1 = (v) => (+v).toFixed(1);
  EP.P = (arr) => arr.map((p) => f1(p[0]) + "," + f1(p[1])).join(" ");
  EP.d = (arr) => "M" + arr.map((p) => f1(p[0]) + " " + f1(p[1])).join(" L");
  EP.lerp = (a, b, u) => a + (b - a) * u;
  EP.clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  EP.seg = (t, a, b) => EP.clamp((t - a) / (b - a), 0, 1);           // 0..1 progress of t through [a, b]
  EP.ease = {
    out: (u) => 1 - Math.pow(1 - u, 3), in: (u) => u * u * u, inOut: (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2),
    out2: (u) => 1 - (1 - u) * (1 - u), in2: (u) => u * u,
    back: (u) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); },
  };

  EP.div = function (parent, css, id) {
    const d = document.createElement("div");
    if (id) d.id = id;
    Object.assign(d.style, { position: "absolute" }, css || {});
    parent.appendChild(d);
    return d;
  };

  /* A full-frame plane: a div (for camera/parallax transforms and depth-of-field blur) holding one SVG. */
  EP.layer = function (parent, o) {
    o = o || {};
    const d = EP.div(parent, { left: "0", top: "0", width: "1080px", height: "1920px", transformOrigin: "540px 960px" }, o.id);
    if (o.blur) d.style.filter = `blur(${o.blur}px)`;
    const s = document.createElementNS(NS, "svg");
    s.setAttribute("viewBox", "0 0 1080 1920");
    s.setAttribute("width", "1080");
    s.setAttribute("height", "1920");
    Object.assign(s.style, { position: "absolute", left: "0", top: "0", overflow: "visible" });
    s.innerHTML = o.html || "";
    d.appendChild(s);
    return { el: d, svg: s, depth: o.depth ?? 1 };
  };

  /* Camera transform for a plane at depth d, keyed like CC.camera (x, y in px, s scale). */
  EP.camSet = function (el, x, y, s, d) {
    d = d ?? 1;
    el.style.transform = `translate(${f1(x * d)}px, ${f1(y * d)}px) scale(${(1 + (s - 1) * d).toFixed(4)})`;
  };
  /* Camera offset that puts world point P at screen point T for scale s (origin 540, 960). */
  EP.follow = (P, T, s) => ({ x: T[0] - 540 - s * (P[0] - 540), y: T[1] - 960 - s * (P[1] - 960) });

  /* Arctic-night backdrop planes: sky + stars, far ice ridges, mid ice shelf. Returns parallax layers. */
  EP.backdrop = function (parent, p, o) {
    o = o || {};
    const r = CC.rand(o.seed || 7);
    let stars = "";
    for (let i = 0; i < 64; i++)
      stars += `<circle cx="${r.range(-220, 1300).toFixed(0)}" cy="${r.range(-260, o.horizon ? o.horizon - 80 : 860).toFixed(0)}" r="${r.range(1, 2.6).toFixed(1)}" fill="#cfe8ff" opacity="${r.range(0.25, 0.75).toFixed(2)}"/>`;
    const sky = EP.layer(parent, { depth: 0.2, blur: 2.5, html: `<rect x="-500" y="-500" width="2080" height="2920" fill="${C.sky}"/>${stars}${o.skyExtra || ""}` });
    const hz = o.horizon || 1000;
    let far = `M-420 ${hz}`, x = -420;
    while (x < 1500) {
      x += r.range(70, 160);
      far += ` L${x.toFixed(0)} ${(hz - r.range(70, 250)).toFixed(0)}`;
      x += r.range(50, 130);
      far += ` L${x.toFixed(0)} ${(hz - r.range(0, 50)).toFixed(0)}`;
    }
    far += " L1500 2500 L-420 2500 Z";
    const farL = EP.layer(parent, { depth: 0.4, blur: 2, html: `<path d="${far}" fill="${C.far}" filter="url(#${p}-paper)"/>` });
    const m = hz + 110;
    const mid = EP.layer(parent, { depth: 0.75, blur: 1.2,
      html: `<path d="M-420 ${m} C 60 ${m - 50}, 380 ${m + 30}, 700 ${m - 20} S 1220 ${m - 30}, 1500 ${m} L1500 2500 L-420 2500 Z" fill="${C.mid}" filter="url(#${p}-paper)"/>` });
    return [sky, farL, mid];
  };
  EP.nearDrift = function (parent, y) {
    y = y || 1700;
    return EP.layer(parent, { depth: 1.4, blur: 6,
      html: `<path d="M-420 ${y} C -40 ${y - 110}, 300 ${y - 40}, 560 ${y - 60} S 1020 ${y - 120}, 1500 ${y - 40} L1500 2600 L-420 2600 Z" fill="${C.near}"/>` });
  };

  /* Isometric box. cy is the centre of the top face, a the edge, h the height. */
  EP.boxPts = function (cx, cy, a, h) {
    const w = a * 0.866, q = a / 2;
    const T = [cx, cy - q], R = [cx + w, cy], B = [cx, cy + q], L = [cx - w, cy];
    const dn = (P) => [P[0], P[1] + h];
    return { top: [T, R, B, L], left: [L, B, dn(B), dn(L)], right: [B, R, dn(R), dn(B)], T, R, B, L, a, h };
  };
  EP.box = function (cx, cy, a, h, col, o) {
    o = o || {};
    const f = EP.boxPts(cx, cy, a, h);
    let s = `<polygon points="${EP.P(f.left)}" fill="${col[1]}"/><polygon points="${EP.P(f.right)}" fill="${col[2]}"/><polygon points="${EP.P(f.top)}" fill="${col[0]}"/>`;
    if (o.edge)
      s += `<polyline points="${EP.P([f.L, f.B, f.R])}" fill="none" stroke="${o.edge}" stroke-width="3" stroke-opacity=".85"/>` +
        `<line x1="${f1(f.B[0])}" y1="${f1(f.B[1])}" x2="${f1(f.B[0])}" y2="${f1(f.B[1] + h)}" stroke="${o.edge}" stroke-width="2" stroke-opacity=".55"/>`;
    return s;
  };
  /* Bilinear point inside a quad [q0, q1, q2, q3] (u along q0->q1, v along q0->q3). */
  EP.quadPt = function (q, u, v) {
    const a = [EP.lerp(q[0][0], q[1][0], u), EP.lerp(q[0][1], q[1][1], u)];
    const b = [EP.lerp(q[3][0], q[2][0], u), EP.lerp(q[3][1], q[2][1], u)];
    return [EP.lerp(a[0], b[0], v), EP.lerp(a[1], b[1], v)];
  };

  /* Fibre strokes frozen inside the two visible side faces of a box. */
  EP.fibres = function (f, seed, n, o) {
    o = o || {};
    const r = CC.rand(seed);
    let s = "";
    for (let i = 0; i < n; i++) {
      const q = r() < 0.5 ? f.left : f.right;
      const u = r.range(0.08, 0.82), v = r.range(0.08, 0.86);
      const du = r.range(0.06, 0.18) * r.sign(), dv = r.range(-0.08, 0.08);
      const A = EP.quadPt(q, u, v), B = EP.quadPt(q, EP.clamp(u + du, 0.03, 0.97), EP.clamp(v + dv, 0.03, 0.97));
      const M = [(A[0] + B[0]) / 2 + r.range(-10, 10), (A[1] + B[1]) / 2 + r.range(-10, 10)];
      const w = r.range(o.w0 || 2.5, o.w1 || 4.5);
      s += `<path d="M${f1(A[0])} ${f1(A[1])} Q${f1(M[0])} ${f1(M[1])} ${f1(B[0])} ${f1(B[1])}" fill="none" stroke="${r() < 0.35 ? C.pulpD : C.pulp}" stroke-width="${w.toFixed(1)}" stroke-linecap="round" opacity="${(o.op || 0.9).toFixed(2)}"/>`;
    }
    return s;
  };

  /* A translucent ice cube (flat paper facets + refraction streaks), optionally with frozen fibres. */
  EP.iceCube = function (cx, cy, a, o) {
    o = o || {};
    const f = EP.boxPts(cx, cy, a, a);
    const w = a * 0.866;
    let s = EP.box(cx, cy, a, a, o.col || EP.ICE, { edge: C.iceEdge });
    s += `<path d="M${f1(cx - w * 0.72)} ${f1(cy + a * 0.38)} L${f1(cx - w * 0.28)} ${f1(cy + a * 0.64)}" stroke="#fff" stroke-opacity=".45" stroke-width="${f1(a * 0.016)}" stroke-linecap="round"/>`;
    s += `<path d="M${f1(cx - w * 0.6)} ${f1(cy + a * 0.62)} L${f1(cx - w * 0.42)} ${f1(cy + a * 0.72)}" stroke="#fff" stroke-opacity=".3" stroke-width="${f1(a * 0.012)}" stroke-linecap="round"/>`;
    s += `<path d="M${f1(cx + w * 0.18)} ${f1(cy + a * 0.94)} L${f1(cx + w * 0.64)} ${f1(cy + a * 0.7)}" stroke="#fff" stroke-opacity=".25" stroke-width="${f1(a * 0.012)}" stroke-linecap="round"/>`;
    if (o.fibres) s += EP.fibres(f, o.fibres, o.nf || 16, o.fo);
    return s;
  };
  /* Soft cast shadow of a cube onto the floor (key light upper right, so it falls lower left). */
  EP.cubeShadow = function (cx, cy, a) {
    const f = EP.boxPts(cx, cy + a, a, 0);
    const k = a * 0.42;
    const pts = [f.T, f.R, f.B, [f.B[0] - k, f.B[1] + k * 0.35], [f.L[0] - k, f.L[1] + k * 0.35], f.L];
    return `<polygon points="${EP.P(pts)}" fill="${C.shadow}" opacity=".45"/>`;
  };
  /* Isometric floor slab whose top face meets the cube's bottom face. */
  EP.floor = function (cx, cyTop, a, p) {
    return `<g filter="url(#${p}-paper)">${EP.box(cx, cyTop, a, 60, EP.FLOOR)}</g>`;
  };

  /* Press: steel platen (isometric slab, bottom face centred at (cx, contactY)) with a rod going up off-frame. */
  EP.press = function (cx, contactY, A, t) {
    t = t || 64;
    const top = contactY - t;
    return `<rect x="${f1(cx - 30)}" y="${f1(top - 1600)}" width="60" height="1600" fill="${C.rod}"/>` +
      `<rect x="${f1(cx - 30)}" y="${f1(top - 1600)}" width="14" height="1600" fill="#3b4d64"/>` +
      EP.box(cx, top, A, t, EP.STEEL, { edge: "#cbd5e1" });
  };

  /* Jagged crack polyline through the given waypoints. */
  EP.crackPts = function (seed, way, jitter, sub) {
    const r = CC.rand(seed);
    const out = [way[0]];
    for (let i = 1; i < way.length; i++) {
      const A = way[i - 1], B = way[i];
      const dx = B[0] - A[0], dy = B[1] - A[1], L = Math.hypot(dx, dy) || 1;
      const nx = -dy / L, ny = dx / L;
      for (let k = 1; k <= sub; k++) {
        const u = k / sub;
        const j = k === sub ? 0 : r.range(-jitter, jitter);
        out.push([A[0] + dx * u + nx * j, A[1] + dy * u + ny * j]);
      }
    }
    return out;
  };
  EP.polyLen = function (pts) {
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    return cum;
  };
  EP.pointAt = function (pts, cum, len) {
    const L = cum[cum.length - 1];
    len = EP.clamp(len, 0, L);
    let i = 1;
    while (i < cum.length - 1 && cum[i] < len) i++;
    const u = (len - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1);
    return [EP.lerp(pts[i - 1][0], pts[i][0], u), EP.lerp(pts[i - 1][1], pts[i][1], u)];
  };
  /* A crack element pair (dark underlay + white line) whose visible length is set with EP.crackDraw. */
  EP.crackSvg = function (id, pts, w) {
    w = w || 5;
    const d = EP.d(pts);
    return `<path id="${id}-u" d="${d}" fill="none" stroke="#0b2a44" stroke-opacity=".55" stroke-width="${w * 2.2}" stroke-linecap="round" stroke-linejoin="round"/>` +
      `<path id="${id}" d="${d}" fill="none" stroke="#ffffff" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  };
  EP.crackDraw = function (root, id, total, len) {
    for (const el of [root.querySelector("#" + id + "-u"), root.querySelector("#" + id)]) {
      if (!el) continue;
      el.setAttribute("stroke-dasharray", `${total.toFixed(1)} ${(total + 10).toFixed(1)}`);
      el.setAttribute("stroke-dashoffset", (total - EP.clamp(len, 0, total)).toFixed(1));
    }
  };

  /* House labels (display or mono), always inside the safe area (x 60..940). */
  EP.label = function (parent, text, o) {
    o = o || {};
    const mono = o.mono;
    const d = EP.div(parent, {
      left: (o.x ?? 60) + "px", top: (o.y ?? 240) + "px", width: (o.w ?? 880) + "px", textAlign: o.align || "center",
      font: mono ? `500 ${o.size || 36}px/1.15 var(--font-mono)` : `700 ${o.size || 80}px/1.04 var(--font-display)`,
      color: o.color || "var(--chalk)", textShadow: "0 5px 18px rgba(3,6,13,.9)", letterSpacing: mono ? "0" : "-0.015em",
      whiteSpace: "pre-line",
    });
    if (o.html) d.innerHTML = text;
    else d.textContent = text;
    return d;
  };

  /* Side view of the ice carrier. x0 = bow, wl = waterline, len = length, sag = droop of the deck midline. */
  EP.ship = function (x0, wl, len, sag, o) {
    o = o || {};
    const N = 28, deckH = 116, hullTop = (x) => wl - deckH + sag * Math.sin(Math.PI * EP.clamp((x - x0) / len, 0, 1));
    const top = [], deck = [];
    for (let i = 0; i <= N; i++) {
      const x = x0 + (len * i) / N;
      top.push([x, hullTop(x)]);
      deck.push([x, hullTop(x) - 16]);
    }
    const bow = [[x0 - 60, wl - deckH - 6], [x0, wl + 30]];
    const hull = [bow[0], ...top, [x0 + len + 20, wl - deckH * 0.6 + sag * 0], [x0 + len, wl + 30], bow[1]];
    let s = "";
    if (o.outline) {
      return `<polyline points="${EP.P([bow[0], ...top, [x0 + len + 20, wl - deckH * 0.6], [x0 + len, wl + 30], bow[1], bow[0]])}" fill="none" stroke="${C.chalk}" stroke-width="3" stroke-linejoin="round"/>` +
        `<polyline points="${EP.P([[x0 - 60, wl - deckH - 22], ...deck.map((p) => [p[0], p[1] - 6])])}" fill="none" stroke="${C.chalk}" stroke-width="2" stroke-dasharray="10 8"/>`;
    }
    s += `<polygon points="${EP.P(hull)}" fill="${C.iceR}"/>`;
    // paper-cut hull panels
    const r = CC.rand(o.seed || 5);
    for (let i = 0; i < 9; i++) {
      const xa = x0 + len * (0.04 + i * 0.105), xb = xa + len * r.range(0.03, 0.06);
      s += `<polygon points="${EP.P([[xa, hullTop(xa) + 10], [xb, hullTop(xb) + 10], [xb - 18, wl + 10], [xa - 30, wl + 10]])}" fill="${C.iceL}" opacity=".55"/>`;
    }
    s += `<polygon points="${EP.P([[x0 - 60, wl - deckH - 22], ...deck.map((p) => [p[0], p[1] - 6]), [x0 + len + 20, wl - deckH * 0.6 - 10], ...top.slice().reverse()])}" fill="${C.iceTop}"/>`;
    // island superstructure
    const xi = x0 + len * 0.7, yi = hullTop(xi) - 16;
    s += `<polygon points="${EP.P([[xi, yi], [xi + 74, yi], [xi + 64, yi - 92], [xi + 10, yi - 92]])}" fill="${C.iceL}"/>`;
    s += `<rect x="${f1(xi + 30)}" y="${f1(yi - 150)}" width="8" height="60" fill="${C.iceTop}"/>`;
    s += `<rect x="${f1(xi + 16)}" y="${f1(yi - 80)}" width="44" height="10" fill="${C.iceR}"/>`;
    // tiny aircraft on deck for scale
    for (let i = 0; i < (o.planes ?? 9); i++) {
      const xp = x0 + len * (0.08 + i * 0.065);
      if (xp > xi - 30 && xp < xi + 90) continue;
      const yp = hullTop(xp) - 24;
      s += `<path d="M${f1(xp)} ${f1(yp)} l26 0 l-4 -5 l-8 0 l-3 -9 l-4 0 l1 9 l-8 0 l-3 -4 l-3 0 l1 6 z" fill="${C.slate}" opacity=".9"/>`;
    }
    return s;
  };

  /* Sea band path: a sine wave surface at y with amplitude amp and phase ph, filled to the bottom. */
  EP.wave = function (y, amp, len, ph) {
    let d = `M-420 ${y}`;
    for (let x = -420; x <= 1500; x += 40) d += ` L${x} ${f1(y + amp * Math.sin((x / len) * Math.PI * 2 + ph))}`;
    return d + " L1500 2600 L-420 2600 Z";
  };

  /* The opening frame (B01 at t = 0): backdrop, floor, the cube and the raised press. B10 rebuilds it for the loop seam. */
  EP.OPEN = { cx: 540, cy: 650, a: 300, pressA: 390, raise: -300 };
  EP.openingScene = function (world, p) {
    const O = EP.OPEN;
    const layers = EP.backdrop(world, p, { seed: 7 });
    const floor = EP.layer(world, { depth: 0.92, html: EP.floor(O.cx, O.cy + O.a, 620, p) + EP.cubeShadow(O.cx, O.cy, O.a) });
    const cube = EP.layer(world, { depth: 1, html: `<g filter="url(#${p}-hero)">${EP.iceCube(O.cx, O.cy, O.a)}</g><g id="${p}-crk"></g>` });
    const press = EP.layer(world, { depth: 1, html: `<g id="${p}-press" transform="translate(0 ${O.raise})">${EP.press(O.cx, O.cy, O.pressA)}</g>` });
    const near = EP.nearDrift(world, 1760);
    return { layers: [...layers, floor, cube, press, near], cube, press, floor };
  };
})();
