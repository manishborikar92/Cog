/* 2026-12-10-ep002 drawing code: an original, code-drawn logic-analyzer treatment of the Pinky targeting bug.
   No game sprites or maze are reproduced: the maze is an abstract 28x36 tile grid with an original block layout,
   the hero is an angular octagon wedge, the ghosts are plain capsules with eyes, and targets are vector crosshairs.
   Everything visible is a pure function of composition time (EP.run drives it through CC.drive). */
(function () {
  const EP = (window.EP = window.EP || {});
  const NS = "http://www.w3.org/2000/svg";
  const P = (EP.P = {
    ground: "#0B0D14", grid: "#1C2438", wall: "#334466", wallFill: "#0F1526", amber: "#FFD13B", pink: "#FF4FA3",
    coral: "#FF3B30", hot: "#FFF7E8", blinky: "#FF5A36", inky: "#3BE8FF", chalk: "#F8FAFC", dim: "#5A6A94",
    cell: "#10182A", wallGlow: "#CFE0FF", lampOn: "#E8F1FF", lampOff: "#22304A",
  });

  EP.el = function (tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  const el = EP.el;
  const easeCache = {};
  EP.ease = (n) => easeCache[n || "power2.inOut"] || (easeCache[n || "power2.inOut"] = gsap.parseEase(n || "power2.inOut"));
  EP.clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  EP.prog = (t, a, b, e) => EP.ease(e || "none")(EP.clamp((t - a) / (b - a), 0, 1));
  EP.lerp = (a, b, p) => a + (b - a) * p;
  EP.mix = function (a, b, p) {
    const h = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
    const x = h(a), y = h(b);
    return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * EP.clamp(p, 0, 1)).toString(16).padStart(2, "0")).join("");
  };

  /* Keyframes: [{t, ...numbers, e}] (e = ease into this key). Two keys at the same t make a cut. */
  EP.K = function (keys) {
    for (let i = 1; i < keys.length; i++) for (const k in keys[i - 1]) if (k !== "e" && !(k in keys[i])) keys[i][k] = keys[i - 1][k];
    return function (t) {
      let i = 0;
      while (i + 1 < keys.length && keys[i + 1].t <= t) i++;
      const a = keys[i], b = keys[i + 1];
      const o = {};
      for (const k in a) if (k !== "t" && k !== "e") o[k] = a[k];
      if (!b || t < a.t) return o;
      const p = EP.ease(b.e)((t - a.t) / (b.t - a.t));
      for (const k in b) {
        if (k === "t" || k === "e") continue;
        if (typeof a[k] === "number" && typeof b[k] === "number") o[k] = a[k] + (b[k] - a[k]) * p;
      }
      return o;
    };
  };

  EP.shake = function (t, at, amp, dur, seed) {
    if (t < at || t > at + dur) return [0, 0, 0];
    const u = (t - at) / dur, d = Math.pow(1 - u, 2) * amp, x = (t - at) * 38;
    return [d * CC.noise1(x, seed), d * CC.noise1(x, seed + 7), d * 0.05 * CC.noise1(x, seed + 13)];
  };
  EP.flash = (t, at, up, down) => (t < at - up || t > at + down ? 0 : t < at ? (t - at + up) / up : 1 - (t - at) / down);

  /* ---------- sets: one full-frame svg per world, with its own camera ---------- */
  EP.set = function (host, id) {
    const svg = el("svg", { class: "ep-set", id, viewBox: "0 0 1080 1920", width: 1080, height: 1920 }, host);
    const defs = el("defs", {}, svg);
    const glow = (name, s1, s2) => {
      const f = el("filter", { id: id + "-" + name, x: "-60%", y: "-60%", width: "220%", height: "220%" }, defs);
      el("feGaussianBlur", { in: "SourceGraphic", stdDeviation: s1, result: "a" }, f);
      el("feGaussianBlur", { in: "SourceGraphic", stdDeviation: s2, result: "b" }, f);
      const m = el("feMerge", {}, f);
      el("feMergeNode", { in: "b" }, m); el("feMergeNode", { in: "a" }, m); el("feMergeNode", { in: "SourceGraphic" }, m);
    };
    glow("glow", 3, 10);
    glow("bloom", 6, 22);
    const back = el("g", {}, svg);
    const bg = el("rect", { x: -200, y: -200, width: 1480, height: 2320, fill: P.ground }, back);
    const rg = el("radialGradient", { id: id + "-bloomg", cx: "50%", cy: "50%", r: "50%" }, defs);
    el("stop", { offset: "0%", "stop-color": P.coral, "stop-opacity": 0.85 }, rg);
    el("stop", { offset: "45%", "stop-color": P.coral, "stop-opacity": 0.28 }, rg);
    el("stop", { offset: "100%", "stop-color": P.coral, "stop-opacity": 0 }, rg);
    const bloomC = el("ellipse", { cx: 500, cy: 700, rx: 900, ry: 1100, fill: "url(#" + id + "-bloomg)", opacity: 0 }, back);
    const bus = el("g", { stroke: "#1D3557", "stroke-width": 6, "stroke-linecap": "round", opacity: 0 }, back);
    const rb = CC.rand(CC.hash(id) % 1000 + 3);
    for (let k = 0; k < 22; k++) {
      const y = 120 + k * 80 + rb.range(-20, 20), x0 = rb.range(-300, 400), len = rb.range(400, 1100);
      el("path", { d: `M${x0} ${y}H${x0 + len}l40 40H${x0 + len + 600}` }, bus);
    }
    // graticule (screen space): drifts slowly, the phosphor-scan secondary motion of every shot
    const grat = el("g", { stroke: "#131A2B", "stroke-width": 2, opacity: 0.9 }, back);
    for (let x = -120; x <= 1200; x += 120) el("line", { x1: x, y1: -120, x2: x, y2: 2040 }, grat);
    for (let y = -120; y <= 2040; y += 120) el("line", { x1: -120, y1: y, x2: 1200, y2: y }, grat);
    const cam = el("g", {}, svg);
    const world = el("g", {}, cam);
    const fx = el("g", {}, svg);
    const flash = el("rect", { x: 0, y: 0, width: 1080, height: 1920, fill: P.hot, opacity: 0 }, svg);
    const S = { svg, id, defs, cam, world, fx, grat, flash, bg, bus, bloomC, actors: [], f: (n) => "url(#" + id + "-" + n + ")" };
    /* the episode's colour script: ground, graticule, steel bus lines, coral bloom */
    S.ground = function (fill, o) {
      o = o || {};
      bg.setAttribute("fill", fill);
      grat.setAttribute("stroke", o.grat || "#131A2B");
      bus.setAttribute("opacity", o.bus || 0);
      bus.setAttribute("stroke", o.busColor || "#1D3557");
      bloomC.setAttribute("opacity", o.bloom || 0);
      if (o.bloomAt) { bloomC.setAttribute("cx", o.bloomAt[0]); bloomC.setAttribute("cy", o.bloomAt[1]); }
    };
    S.view = function (c, t, extra, gt) {
      extra = extra || [0, 0, 0];
      const dx = 5 * CC.noise1(t * 0.55, 11) + extra[0], dy = 5 * CC.noise1(t * 0.5, 23) + extra[1];
      const r = (c.r || 0) + 0.25 * CC.noise1(t * 0.4, 31) + (extra[2] || 0);
      const sx = c.sx ?? 500, sy = c.sy ?? 960;
      cam.setAttribute("transform", `translate(${sx + dx} ${sy + dy}) rotate(${r}) scale(${c.z}) translate(${-c.cx} ${-c.cy})`);
      const g = gt ?? t;
      grat.setAttribute("transform", `translate(${(((g * 14) % 120) + 120) % 120} ${(((g * 22) % 120) + 120) % 120})`);
      bus.setAttribute("transform", `translate(${-((((g * 30) % 600) + 600) % 600)} 0)`);
      // actors stay readable in wide shots: markers grow as the camera pulls out (and get a light pool)
      // world text that would land in the caption band (y 1130-1460, captions centre 1250) fades out instead of colliding
      (S.capGuard || []).forEach((q) => {
        const top = sy + dy + (q.y - q.h - c.cy) * c.z, bot = sy + dy + (q.y + 8 - c.cy) * c.z;
        const gap = Math.max(1130 - bot, top - 1460);
        q.g.setAttribute("opacity", EP.clamp(gap / 40, 0, 1));
      });
      // actors stay big on a phone: the wedge and ghosts are about 100 px in wides and 150 px in mediums,
      // crosshairs about 130 px (c.k / c.kx override for a hero close-up)
      const tgt = EP.lerp(100, 150, EP.clamp((c.z - 0.8) / 1.2, 0, 1));
      S.actors.forEach((a) => {
        if (!a._tr) return;
        const k = a.kind === "x" ? (c.kx ?? Math.max(1, 130 / (68 * c.z))) : (c.k ?? Math.max(1, tgt / (36 * c.z)));
        a.g.setAttribute("transform", `translate(${a._tr[0]} ${a._tr[1]}) scale(${k}) ${a._tr[2]}`);
        if (a.halo) a.halo.setAttribute("opacity", 0.22 * EP.clamp((k - 1) / 1.6, 0, 1));
      });
      S.guard(c, sx + dx, sy + dy, r);
    };
    /* clipping guard: world text shows only when it sits wholly inside the safe area (x 60-940, y 200-1500)
       and clear of the caption band (y 1100-1400); otherwise it is hidden, never shown as a cropped fragment.
       Analytic (no layout reads), so it holds on every seek: box = chars x 0.6 em, from the text's anchor. */
    const trOf = (n) => { const m = /translate\(\s*([-\d.e]+)[ ,]+([-\d.e]+)/.exec(n.getAttribute("transform") || ""); return m ? [+m[1], +m[2]] : [0, 0]; };
    S.guard = function (c, ox, oy, rot) {
      S._texts = S._texts || Array.from(world.querySelectorAll("text"));
      const cs = Math.cos((rot * Math.PI) / 180), sn = Math.sin((rot * Math.PI) / 180), tol = 10;
      S._texts.forEach((e) => {
        const txt = e.textContent || "";
        if (!txt.trim()) { e.style.visibility = ""; return; }
        let ax = +e.getAttribute("x") || 0, ay = +e.getAttribute("y") || 0;
        for (let n = e.parentNode; n && n !== world; n = n.parentNode) { const [tx, ty] = trOf(n); ax += tx; ay += ty; }
        const fs = +e.getAttribute("font-size") || 40, w = txt.length * fs * 0.6, an = e.getAttribute("text-anchor") || "start";
        const x0 = an === "middle" ? ax - w / 2 : an === "end" ? ax - w : ax, x1 = x0 + w, y0 = ay - 0.78 * fs, y1 = ay + 0.2 * fs;
        let X0 = 1e9, X1 = -1e9, Y0 = 1e9, Y1 = -1e9;
        [[x0, y0], [x1, y0], [x0, y1], [x1, y1]].forEach(([x, y]) => {
          const u = (x - c.cx) * c.z, v = (y - c.cy) * c.z, X = ox + u * cs - v * sn, Y = oy + u * sn + v * cs;
          X0 = Math.min(X0, X); X1 = Math.max(X1, X); Y0 = Math.min(Y0, Y); Y1 = Math.max(Y1, Y);
        });
        const ok = X0 >= 60 - tol && X1 <= 940 + tol && Y0 >= 200 - tol && Y1 <= 1500 + tol && (Y1 <= 1100 + tol || Y0 >= 1400 - tol);
        e.style.visibility = ok ? "" : "hidden";
      });
    };
    S.show = (on) => { svg.style.display = on ? "" : "none"; };
    return S;
  };

  /* ---------- the maze: an original 28x36 block layout ---------- */
  const T = (EP.T = 36), OX = 36, OY = 312;
  EP.tile = (c, r) => [OX + (c + 0.5) * T, OY + (r + 0.5) * T];
  const CR = [1, 5, 9, 14, 19, 24, 29, 34], CCOL = [1, 5, 10, 17, 22, 26];
  function blocks() {
    const out = [];
    for (let i = 0; i + 1 < CCOL.length; i++)
      for (let j = 0; j + 1 < CR.length; j++) out.push([CCOL[i] + 1, CR[j] + 1, CCOL[i + 1] - 1, CR[j + 1] - 1]);
    const merged = [[2, 10, 9, 13], [18, 25, 25, 28], [11, 25, 16, 33], [23, 6, 25, 13], [2, 20, 4, 28]];
    const inside = (b, m) => b[0] >= m[0] && b[2] <= m[2] && b[1] >= m[1] && b[3] <= m[3];
    return out.filter((b) => !merged.some((m) => inside(b, m))).concat(merged);
  }
  EP.blocks = blocks();

  EP.buildMaze = function (S) {
    const w = S.world, M = { S };
    const W = 28 * T, H = 36 * T;
    M.floor = el("rect", { x: OX, y: OY, width: W, height: H, fill: "#0D111C" }, w);
    const grid = (M.grid = el("g", { stroke: P.grid, "stroke-width": 1.6 }, w));
    for (let c = 0; c <= 28; c++) el("line", { x1: OX + c * T, y1: OY, x2: OX + c * T, y2: OY + H }, grid);
    for (let r = 0; r <= 36; r++) el("line", { x1: OX, y1: OY + r * T, x2: OX + W, y2: OY + r * T }, grid);
    const ticks = (M.ticks = el("g", { stroke: "#2B395C", "stroke-width": 2 }, w));
    const isWall = (c, r) => c < 1 || c > 26 || r < 1 || r > 34 || EP.blocks.some((b) => c >= b[0] && c <= b[2] && r >= b[1] && r <= b[3]);
    EP.isWall = isWall;
    for (let c = 0; c < 28; c++)
      for (let r = 0; r < 36; r++)
        if (!isWall(c, r)) {
          const [x, y] = EP.tile(c, r);
          el("path", { d: `M${x - 4} ${y}H${x + 4}M${x} ${y - 4}V${y + 4}` }, ticks);
        }
    const walls = (M.walls = el("g", { fill: P.wallFill, stroke: P.wall, "stroke-width": 4 }, w));
    M.wallRects = EP.blocks.map((b) => el("rect", {
      x: OX + b[0] * T + 6, y: OY + b[1] * T + 6, width: (b[2] - b[0] + 1) * T - 12, height: (b[3] - b[1] + 1) * T - 12, rx: 9,
    }, walls));
    el("rect", { x: OX + 8, y: OY + 8, width: W - 16, height: H - 16, rx: 14, fill: "none", stroke: P.wall, "stroke-width": 5 }, w);
    el("rect", { x: OX + T - 8, y: OY + T - 8, width: W - 2 * T + 16, height: H - 2 * T + 16, rx: 10, fill: "none", stroke: "#26324F", "stroke-width": 3 }, w);
    // layers above the floor
    M.lane = el("rect", { x: 0, y: 0, width: T - 10, height: 0, rx: 6, fill: P.amber, opacity: 0.0, filter: S.f("bloom") }, w);
    M.marks = el("g", {}, w);
    M.vec = el("g", {}, w);
    M.actors = el("g", {}, w);
    M.top = el("g", {}, w);
    // in-world counters on the maze edges
    M.cnt28 = el("text", { x: OX + W / 2, y: OY - 26, "text-anchor": "middle", fill: P.chalk, "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 44, opacity: 0 }, w);
    M.cnt36 = el("text", { x: OX - 2, y: OY + H / 2, "text-anchor": "middle", fill: P.chalk, "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 44, opacity: 0, transform: `rotate(-90 ${OX - 2} ${OY + H / 2})` }, w);
    return M;
  };

  EP.tileRect = function (parent, color, S) {
    return el("rect", { x: 0, y: 0, width: T - 6, height: T - 6, rx: 5, fill: color, opacity: 0, filter: S ? S.f("glow") : null }, parent);
  };
  EP.placeTile = (r, c, row) => { const [x, y] = EP.tile(c, row); r.setAttribute("x", x - (T - 6) / 2); r.setAttribute("y", y - (T - 6) / 2); };

  /* hero: an angular octagon wedge (not a round sprite) */
  EP.pac = function (parent, S) {
    const g = el("g", {}, parent);
    const halo = el("circle", { cx: 0, cy: 0, r: 30, fill: P.amber, opacity: 0, filter: S.f("bloom") }, g);
    const body = el("path", { fill: P.amber, stroke: P.hot, "stroke-width": 2, "stroke-linejoin": "round", filter: S.f("glow") }, g);
    const o = { g, body, halo }; S.actors.push(o); return o;
  };
  function octR(a) { const k = Math.PI / 4; const m = ((a % k) + k) % k; return Math.cos(Math.PI / 8) / Math.cos(m - Math.PI / 8); }
  EP.pacDraw = function (p, x, y, faceDeg, mouthDeg, sq) {
    const R = 16.5, half = (mouthDeg * Math.PI) / 360, pts = ["0 0"];
    for (let a = half; a <= 2 * Math.PI - half + 1e-6; a += Math.PI / 60) {
      const rr = R * octR(a + Math.PI / 8);
      pts.push((Math.cos(a) * rr).toFixed(2) + " " + (Math.sin(a) * rr).toFixed(2));
    }
    p.body.setAttribute("d", "M" + pts.join("L") + "Z");
    const s = sq || [1, 1];
    p._tr = [x, y, `rotate(${faceDeg}) scale(${s[0]} ${s[1]})`];
    p.g.setAttribute("transform", `translate(${x} ${y}) ${p._tr[2]}`);
  };

  /* ghosts: plain capsules with directional eyes */
  EP.ghost = function (parent, color, S) {
    const g = el("g", {}, parent);
    const halo = el("circle", { cx: 0, cy: 0, r: 30, fill: color, opacity: 0, filter: S.f("bloom") }, g);
    const trail = el("rect", { x: -15, y: -19, width: 30, height: 38, rx: 15, fill: color, opacity: 0 }, g);
    const body = el("rect", { x: -15, y: -19, width: 30, height: 38, rx: 15, fill: color, filter: S.f("glow") }, g);
    const eyes = [-6.5, 6.5].map((ex) => {
      el("circle", { cx: ex, cy: -5, r: 5.4, fill: P.hot }, g);
      return el("circle", { cx: ex, cy: -5, r: 2.8, fill: "#101426" }, g);
    });
    const o = { g, body, trail, eyes, color, halo }; S.actors.push(o); return o;
  };
  EP.ghostDraw = function (G, x, y, lx, ly, op) {
    G._tr = [x, y, ""];
    G.g.setAttribute("transform", `translate(${x} ${y})`);
    G.g.setAttribute("opacity", op ?? 1);
    G.eyes.forEach((e, i) => { e.setAttribute("cx", (i ? 6.5 : -6.5) + 2.6 * lx); e.setAttribute("cy", -5 + 2.6 * ly); });
  };

  /* target crosshair */
  EP.cross = function (parent, color, S) {
    const g = el("g", { stroke: color, "stroke-width": 4, fill: "none", filter: S.f("glow") }, parent);
    el("circle", { cx: 0, cy: 0, r: 22 }, g);
    el("circle", { cx: 0, cy: 0, r: 4, fill: color, stroke: "none" }, g);
    el("path", { d: "M-34 0H-12M12 0H34M0 -34V-12M0 12V34" }, g);
    const o = { g, kind: "x" }; S.actors.push(o); return o;
  };
  EP.crossDraw = (C, x, y, s, op, rot) => {
    C._tr = [x, y, `rotate(${rot || 0}) scale(${s || 1})`];
    C.g.setAttribute("transform", `translate(${x} ${y}) rotate(${rot || 0}) scale(${s || 1})`);
    C.g.setAttribute("opacity", op ?? 1);
  };

  /* ---------- the 16-bit HL register ---------- */
  const CELL = 54, PITCH = 60, X0 = 48, CY0 = 600, CH = 190;
  EP.cellX = (i) => X0 + i * PITCH + (i >= 8 ? 30 : 0);           // left edge of cell i (i = 0 is bit 15)
  EP.cellC = (i) => EP.cellX(i) + CELL / 2;
  EP.REG = { CY0, CH, WALLX: 540 };
  EP.buildRegister = function (S) {
    const w = S.world, R = { S };
    R.big = el("text", { x: 540, y: 410, "text-anchor": "middle", fill: P.chalk, "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 92, opacity: 0 }, w);
    R.bigOld = el("text", { x: 540, y: 300, "text-anchor": "middle", fill: "#6B7899", "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 60, opacity: 0, "text-decoration": "line-through" }, w);
    R.instr = el("text", { x: 540, y: 494, "text-anchor": "middle", fill: P.chalk, "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 46, opacity: 0 }, w);
    R.grpH = el("g", {}, w);
    R.grpL = el("g", {}, w);
    R.cells = []; R.bits = [];
    for (let i = 0; i < 16; i++) {
      const g = i < 8 ? R.grpH : R.grpL;
      R.cells.push(el("rect", { x: EP.cellX(i), y: CY0, width: CELL, height: CH, rx: 6, fill: P.cell, stroke: P.wall, "stroke-width": 3 }, g));
      // a lamp, not a digit: lit = 1, dark = 0
      R.bits.push(el("rect", { x: EP.cellX(i) + 7, y: CY0 + 9, width: CELL - 14, height: CH - 18, rx: 6, fill: P.lampOff }, g));
    }
    const lab = (g, x, txt) => el("text", { x, y: CY0 - 34, "text-anchor": "middle", fill: P.chalk, "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 52 }, g);
    R.labH = lab(R.grpH, (EP.cellX(0) + EP.cellX(7) + CELL) / 2);
    R.labL = lab(R.grpL, (EP.cellX(8) + EP.cellX(15) + CELL) / 2);
    const sub = (g, x) => el("text", { x, y: CY0 + CH + 58, "text-anchor": "middle", fill: "#8796BA", "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 44 }, g);
    R.subH = sub(R.grpH, (EP.cellX(0) + EP.cellX(7) + CELL) / 2);
    R.subL = sub(R.grpL, (EP.cellX(8) + EP.cellX(15) + CELL) / 2);
    // logic-analyzer trace of the 16 bits under the register (the episode's oscilloscope readout)
    R.wave = el("polyline", { fill: "none", stroke: P.amber, "stroke-width": 5, "stroke-linejoin": "round", opacity: 0.85, filter: S.f("glow") }, w);
    R.waveBase = el("line", { x1: 30, x2: 1050, y1: 1010, y2: 1010, stroke: "#26324F", "stroke-width": 3 }, w);
    // the trace label sits in its own group so the camera can fade it out of the caption band on push-ins
    R.waveLabG = el("g", {}, w);
    R.waveLab = el("text", { x: 48, y: 1070, fill: "#8796BA", "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 38 }, R.waveLabG);
    (S.capGuard = S.capGuard || []).push({ g: R.waveLabG, y: 1070, h: 40 });
    R.waveLab.textContent = ""; // no trace label (and no timebase number)
    R.wave.setAttribute("opacity", 0); R.waveBase.setAttribute("opacity", 0);
    R.wallH = el("text", { x: 498, y: CY0 - 26, "text-anchor": "end", fill: P.chalk, "font-family": "Space Grotesk", "font-weight": 700, "font-size": 58, opacity: 0 }, w);
    R.wallL = el("text", { x: 608, y: CY0 - 26, "text-anchor": "start", fill: P.chalk, "font-family": "Space Grotesk", "font-weight": 700, "font-size": 58, opacity: 0 }, w);
    R.wallH.textContent = "H"; R.wallL.textContent = "L";
    R.wallG = el("g", {}, w);
    R.wall = el("rect", { x: 529, y: CY0 - 40, width: 22, height: CH + 80, rx: 4, fill: P.wallGlow, filter: S.f("bloom") }, R.wallG);
    R.cracks = el("g", { stroke: P.hot, "stroke-width": 3, fill: "none", opacity: 0, filter: S.f("glow") }, R.wallG);
    const rr = CC.rand(41);
    R.crackPaths = [];
    for (let k = 0; k < 7; k++) {
      let x = 540 + rr.range(-4, 4), y = CY0 - 30 + rr() * (CH + 60), d = `M${x} ${y}`;
      const dir = rr() < 0.5 ? -1 : 1;
      for (let s = 0; s < 4; s++) { x = EP.clamp(x + dir * rr.range(1, 5), 530, 550); y += rr.range(-26, 26); d += `L${x.toFixed(1)} ${y.toFixed(1)}`; }
      const p = el("path", { d, "stroke-dasharray": 200, "stroke-dashoffset": 200 }, R.cracks);
      R.crackPaths.push(p);
    }
    R.sweep = el("rect", { x: 0, y: CY0 - 10, width: 70, height: CH + 20, rx: 10, fill: P.coral, opacity: 0, filter: S.f("bloom") }, w);
    R.carry = el("g", { opacity: 0 }, w);
    el("circle", { cx: 0, cy: 0, r: 30, fill: P.coral, filter: S.f("bloom") }, R.carry);
    el("circle", { cx: 0, cy: 0, r: 24, fill: P.hot }, R.carry);
    R.carryTxt = el("text", { x: 0, y: 12, "text-anchor": "middle", fill: "#3A0A08", "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 34 }, R.carry);
    R.carryTxt.textContent = "1";
    R.trail = el("path", { fill: "none", stroke: P.coral, "stroke-width": 6, "stroke-linecap": "round", opacity: 0, filter: S.f("glow") }, w);
    R.sparks = el("g", { fill: P.hot }, w);
    R.sparkDots = Array.from({ length: 18 }, () => el("circle", { cx: 0, cy: 0, r: 4, opacity: 0 }, R.sparks));
    return R;
  };

  const hex2 = (v) => v.toString(16).toUpperCase().padStart(2, "0");
  EP.hex2 = hex2;
  /* write a register value. o.coral: bit mask drawn in the overflow accent; o.dimAll: 0..1; o.blank: mask of empty cells */
  EP.regSet = function (R, v, o) {
    o = o || {};
    for (let i = 0; i < 16; i++) {
      const bit = 15 - i, on = (v >> bit) & 1, t = R.bits[i];
      const blank = o.blank && (o.blank >> bit) & 1;
      const coral = o.coral && (o.coral >> bit) & 1;
      t.setAttribute("fill", blank ? P.lampOff : coral ? P.coral : on ? P.lampOn : P.lampOff);
      t.setAttribute("filter", !blank && (on || coral) ? R.S.f("glow") : "");
      t.setAttribute("opacity", o.dim != null && !coral ? o.dim : 1);
      t.setAttribute("transform", "");
      R.cells[i].setAttribute("stroke", coral || blank ? P.coral : P.wall);
    }
    const px = o.px ?? "";
    R.labH.textContent = o.labH ?? "";
    R.labL.textContent = o.labL ?? "";
    const st = o.stretch ?? 1, sx = (x) => (540 + (x - 540) * st).toFixed(1);
    let pts = `${sx(30)},1010`;
    for (let i = 0; i < 16; i++) {
      const on = (v >> (15 - i)) & 1, y = on ? 920 : 1000, x0 = EP.cellX(i) - 3, x1 = EP.cellX(i) + CELL + 3;
      pts += ` ${sx(x0)},${y} ${sx(x1)},${y}`;
    }
    R.wave.setAttribute("points", pts + ` ${sx(1050)},1010`);
    R.labH.setAttribute("fill", o.coralH ? P.coral : P.chalk);
    R.subH.textContent = o.subH ?? "";
    R.subL.textContent = o.subL ?? "";
  };
  /* bits sliding one place left during ADD HL, HL (p 0..1); bit 7 is hidden while the carry dot crosses */
  EP.regSlide = function (R, p, hideCrosser) {
    for (let i = 0; i < 16; i++) {
      const dx = -p * (PITCH + (i === 8 ? 30 : 0));
      R.bits[i].setAttribute("transform", `translate(${dx} 0)`);
      if (i === 0) R.bits[i].setAttribute("opacity", 1 - p);
      if (i === 8 && hideCrosser) R.bits[i].setAttribute("opacity", 0);
    }
  };
  /* carry dot along the arc from bit 7 (L) over the wall to bit 8 (H); p 0..1 */
  EP.carryAt = function (p, hh) {
    const a = [EP.cellC(8), CY0 + 80], b = [EP.cellC(7), CY0 + 80], h = hh ?? 170;
    const x = EP.lerp(a[0], b[0], p), y = EP.lerp(a[1], b[1], p) - h * 4 * p * (1 - p);
    return [x, y];
  };
  EP.carryDraw = function (R, p, op, scale, hh) {
    const [x, y] = EP.carryAt(p, hh);
    R.carry.setAttribute("transform", `translate(${x} ${y}) scale(${scale || 1})`);
    R.carry.setAttribute("opacity", op);
    R.carry.style.display = op > 0.01 ? "" : "none";
    let d = "";
    for (let q = Math.max(0, p - 0.25); q <= p + 1e-6; q += 0.025) { const [qx, qy] = EP.carryAt(q, hh); d += (d ? "L" : "M") + qx.toFixed(1) + " " + qy.toFixed(1); }
    R.trail.setAttribute("d", d);
    R.trail.setAttribute("opacity", op * 0.8);
  };
  /* seeded spark burst from (x, y) at time `at` (a pure function of t) */
  EP.sparks = function (R, t, at, x, y, power, seed) {
    const r = CC.rand(seed || 5), age = t - at;
    R.sparkDots.forEach((d) => {
      const a = r.range(-Math.PI, 0.2), sp = r.range(320, 760) * (power || 1), life = r.range(0.35, 0.8);
      if (age < 0 || age > life) { d.setAttribute("opacity", 0); return; }
      const px = x + Math.cos(a) * (14 + sp * age), py = y + Math.sin(a) * (14 + sp * age) + 900 * age * age;
      d.setAttribute("cx", px); d.setAttribute("cy", py); d.setAttribute("r", 1.5 + 2 * (1 - age / life));
      d.setAttribute("opacity", 1 - age / life);
    });
  };

  /* ---------- the Z80 schematic (original register-file diagram) ---------- */
  EP.buildChip = function (S) {
    const w = S.world, C = { S };
    el("rect", { x: 150, y: 300, width: 780, height: 760, rx: 26, fill: "#0E1424", stroke: P.wall, "stroke-width": 6 }, w);
    const pins = el("g", { stroke: "#4A5C88", "stroke-width": 8, "stroke-linecap": "round" }, w);
    for (let k = 0; k < 14; k++) {
      const y = 340 + k * 50;
      el("line", { x1: 100, y1: y, x2: 150, y2: y }, pins); el("line", { x1: 930, y1: y, x2: 980, y2: y }, pins);
    }
    C.label = el("text", { x: 200, y: 392, fill: P.chalk, "font-family": "Space Grotesk", "font-weight": 700, "font-size": 64 }, w);
    C.label.textContent = "Z80";
    const names = [["A", "F"], ["B", "C"], ["D", "E"], ["H", "L"]];
    C.pairs = names.map((pair, k) => {
      const y = 470 + k * 130, g = el("g", {}, w);
      const rects = pair.map((n, j) => {
        const x = 330 + j * 220;
        const r = el("rect", { x, y, width: 200, height: 100, rx: 10, fill: P.cell, stroke: P.wall, "stroke-width": 4 }, g);
        el("text", { x: x + 100, y: y + 70, "text-anchor": "middle", fill: P.chalk, "font-family": "JetBrains Mono", "font-weight": 700, "font-size": 56 }, g).textContent = n;
        return r;
      });
      return { g, rects };
    });
    C.traces = [];
    const tr = el("g", { fill: "none", stroke: P.amber, "stroke-width": 5, "stroke-linecap": "round", filter: S.f("glow") }, w);
    [[100, 390, 250, 390, 250, 920, 330, 920], [100, 540, 280, 540, 280, 905, 330, 905], [980, 690, 830, 690, 830, 920, 750, 920], [980, 840, 860, 840, 860, 905, 750, 905]].forEach((q) => {
      const d = `M${q[0]} ${q[1]}L${q[2]} ${q[3]}L${q[4]} ${q[5]}L${q[6]} ${q[7]}`;
      C.traces.push(el("path", { d, "stroke-dasharray": 1200, "stroke-dashoffset": 1200 }, tr));
    });
    return C;
  };

  /* ---------- screen-space streaks for dives ---------- */
  EP.streaks = function (S, color, seed) {
    const g = el("g", { stroke: color, "stroke-width": 4, "stroke-linecap": "round", opacity: 0 }, S.fx);
    const r = CC.rand(seed || 3);
    const L = Array.from({ length: 64 }, () => ({ a: r() * Math.PI * 2, d: r.range(0, 1), k: r.range(0.6, 1.4), e: el("line", {}, g) }));
    return {
      g,
      draw(t, op, cx, cy) {
        g.setAttribute("opacity", op);
        L.forEach((s) => {
          const ph = (s.d + t * 1.6 * s.k) % 1, r0 = 40 + ph * ph * 1300, r1 = r0 + 30 + ph * 260;
          s.e.setAttribute("x1", cx + Math.cos(s.a) * r0); s.e.setAttribute("y1", cy + Math.sin(s.a) * r0);
          s.e.setAttribute("x2", cx + Math.cos(s.a) * r1); s.e.setAttribute("y2", cy + Math.sin(s.a) * r1);
        });
      },
    };
  };

  /* ---------- HUD tags (screen space, never narration text) ---------- */
  EP.tag = function (tl, hud, text, at, dur, o) {
    o = o || {};
    const d = document.createElement("div");
    d.className = o.callout ? "ep-callout" : "ep-tag";
    d.innerHTML = text;
    if (o.color) d.style.color = o.color;
    if (o.top != null) d.style.top = o.top + "px";
    if (o.left != null) d.style.left = o.left + "px";
    if (o.size) d.style.fontSize = o.size + "px";
    hud.appendChild(d);
    if (o.callout) {
      tl.fromTo(d, { opacity: 0, scale: 1.35 }, { opacity: 1, scale: 1, duration: 0.18, ease: "back.out(2.4)", immediateRender: false }, at);
    } else {
      tl.fromTo(d, { opacity: 0, x: -28, clipPath: "inset(0 100% 0 0)" }, { opacity: 1, x: 0, clipPath: "inset(0 0% 0 0)", duration: 0.28, ease: "power3.out", immediateRender: false }, at);
    }
    tl.to(d, { x: o.callout ? 0 : 10, duration: Math.max(0.1, dur - 0.45), ease: "none" }, at + 0.28);
    tl.to(d, { opacity: 0, duration: 0.16, ease: "power1.in" }, at + dur - 0.16);
    return d;
  };

  /* the hook carry (frame 1) and its loop twin (the last 0.25 s): one shared arc, so the seam matches */
  EP.HOOK_H = 200;
  EP.hookP = (t) => EP.ease("sine.inOut")(EP.clamp((t + 0.25) / 1.78, 0, 1));
  EP.HOOK_CAM = { cx: 540, cy: 660, z: 2.6, r: -3, sy: 700, kx: 0.6 };

  /* actor scale at camera zoom z (the same rule S.view applies), for marks that hug an actor */
  EP.actorK = (z) => Math.max(1, EP.lerp(100, 150, EP.clamp((z - 0.8) / 1.2, 0, 1)) / (36 * z));
  /* the wedge's glide up the open lane (b06 S45 to b07 S48): row as a function of episode time */
  EP.glideR = EP.K([{ t: 52.1, r: 24 }, { t: 52.6, r: 23.3, e: "power1.in" }, { t: 54.4, r: 15, e: "none" }, { t: 55.06, r: 12, e: "none" }, { t: 55.9, r: 10.6, e: "power2.out" }]);

  /* drive: fn(t) on every seek, across the whole composition */
  EP.run = function (tl, dur, fn) { CC.drive(tl, 0, dur, fn); fn(0); };
  /* the same, but fn receives episode time (composition start T0 + local time) */
  EP.runG = function (tl, T0, dur, fn) { const g = (t) => fn(T0 + t); CC.drive(tl, 0, dur, g); g(0); };
})();
