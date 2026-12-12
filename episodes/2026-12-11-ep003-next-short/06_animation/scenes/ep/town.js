/* ep/town.js: ep003's own drawing and traffic model, in the house style.
   The town is a tabletop model: a diamond of four roads (two narrow streets that slow as they fill, two highways
   that always take the same time) and the gold zero-minute bridge between the narrow streets. Every function
   here is a pure function of time: the car stream is analytic (each spawn time picks its route and speeds from
   the story phase), so any frame can be seeked in any order. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const EP = (window.EP = window.EP || {});
  const el = (tag, a, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in a) n.setAttribute(k, a[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  EP.el = el;
  EP.svg = (host, cls) => el("svg", { viewBox: "0 0 1080 1920", width: 1080, height: 1920, class: cls || "",
    style: "position:absolute;inset:0;overflow:visible" }, host);

  // ---------------------------------------------------------------- geometry
  const S = [540, 400], A = [230, 730], B = [850, 730], H = [540, 1060];
  EP.N = { S, A, B, H };
  const seg = (p, q) => ({ p, q, len: Math.hypot(q[0] - p[0], q[1] - p[1]) });
  EP.R = {
    n1: seg(S, A),   // narrow street 1 (START -> A)
    h1: seg(A, H),   // highway 1 (A -> HOME)
    h2: seg(S, B),   // highway 2 (START -> B)
    n2: seg(B, H),   // narrow street 2 (B -> HOME)
    br: seg(A, B),   // the bridge
  };
  EP.at = (s, u) => [s.p[0] + (s.q[0] - s.p[0]) * u, s.p[1] + (s.q[1] - s.p[1]) * u];
  EP.ang = (s) => Math.atan2(s.q[1] - s.p[1], s.q[0] - s.p[0]);
  const C = CC.clamp, L = CC.lerp;
  const ease = (u) => u * u * (3 - 2 * u);
  const eOut = (u) => 1 - Math.pow(1 - u, 3);
  EP.ramp = (t, a, b, v0, v1, fn) => L(v0, v1, (fn || ease)(C((t - a) / (b - a), 0, 1)));

  // ---------------------------------------------------------------- story clock (real voice times)
  const T = (EP.T = {
    slam: 0.06, stakes: 2.82, snap: 2.55, whipOut: 6.74, r1: 8.36, r2: 10.66, demo: 11.6, hwyLit: 13.9, tag45: 15.17,
    split: 18.02, settle: 22.7, lower: 25.15, lock: 27.47, preview: 28.0, you: 29.95, arrive: 32.98, cascade: 33.1,
    ratchet: 34.62, callout: 37.1, payoff: 41.05, hit: 45.4, freeze: 46.98, defect: 49.9, buzz: 51.76,
    ny: 54.15, back: 61.09, lift: 63.62, end: 65.71,
  });

  // the load on each narrow street (0 empty, 0.25 an ordinary day, 1 jammed solid)
  EP.load = function (t) {
    if (t < T.slam) return 0.25;
    if (t < T.whipOut) return EP.ramp(t, T.slam, 1.8, 0.25, 1, eOut);
    if (t < T.split) return 0;
    if (t < T.cascade) return EP.ramp(t, T.split, 19.2, 0, 0.25);
    if (t < T.lift) return EP.ramp(t, T.cascade, 37.0, 0.25, 1);
    return EP.ramp(t, T.lift, 65.3, 1, 0.25);
  };
  // minutes shown on a narrow street's tag: 20 on an ordinary day, 40 jammed (numbers table)
  EP.narrowMin = (t) => Math.round(20 + 20 * C((EP.load(t) - 0.25) / 0.75, 0, 1));
  // the bridge's height above the board (0 = in place); > 900 is out of frame above
  EP.bridgeH = function (t) {
    if (t < T.slam) return 110;
    if (t < T.whipOut) { const u = t - T.slam; return u < 0.5 ? Math.abs(Math.sin(u * 18)) * 14 * Math.exp(-u * 9) : 0; }
    if (t < 24.6) return 2000;
    if (t < T.lock) return EP.ramp(t, 24.6, T.lock, 1500, 0, (u) => 1 - Math.pow(1 - u, 2.4));
    if (t < T.lift) { const u = t - T.lock; return u < 0.5 ? Math.abs(Math.sin(u * 20)) * 8 * Math.exp(-u * 10) : 0; }
    return EP.ramp(t, T.lift, 64.9, 0, 110);
  };

  // ---------------------------------------------------------------- the car stream
  const DT = 0.05, TN_FREE = 1.2, TN_JAM = 3.5, TH = 2.25, TB = 0.3;
  const frac3 = (s) => (s < T.cascade ? 0 : s < T.lift ? EP.ramp(s, T.cascade, 36.4, 0, 1, (u) => u) : 0);
  const hash = (k) => { const x = Math.sin(k * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  // a car spawned at START at time s: its legs as [segment, duration]
  EP.route = function (k) {
    const s = k * DT;
    const tn = L(TN_FREE, TN_JAM, C((EP.load(s + 1.0) - 0.25) / 0.75, 0, 1));
    if (hash(k) < frac3(s)) {
      if (s + tn > T.lift) return { s, legs: [["n1", tn], ["h1", TH]] };  // bridge is lifting: take the highway
      return { s, legs: [["n1", tn], ["br", TB], ["n2", tn]], zig: true };
    }
    return k % 2 ? { s, legs: [["n1", tn], ["h1", TH]] } : { s, legs: [["h2", TH], ["n2", tn]] };
  };
  // every stream car on the road at time t: {x, y, a, on}
  EP.stream = function (t) {
    const out = [];
    const k0 = Math.ceil((t - 9) / DT), k1 = Math.floor(t / DT);
    for (let k = k0; k <= k1; k++) {
      const s = k * DT;
      if (s >= T.whipOut - 0.0001 && s < T.split) continue;           // no stream while the town is rebuilt
      const r = EP.route(k);
      let u = t - s;
      for (let i = 0; i < r.legs.length; i++) {
        const [id, d] = r.legs[i];
        if (u < d) {
          const sg = EP.R[id], f = u / d, [x, y] = EP.at(sg, f);
          const lane = id[0] === "h" ? (k % 4 < 2 ? -13 : 13) : 0;
          const a = EP.ang(sg);
          out.push({ x: x - Math.sin(a) * lane, y: y + Math.cos(a) * lane, a, on: id, k });
          break;
        }
        u -= d;
      }
    }
    return out;
  };
  // the hook's jam: cars packed along the zig-zag behind a front that races from START to HOME
  const ZIG = [EP.R.n1, EP.R.br, EP.R.n2], ZL = ZIG.reduce((a, s) => a + s.len, 0);
  EP.zigAt = function (d) {
    for (const sg of ZIG) { if (d <= sg.len) return { pt: EP.at(sg, d / sg.len), a: EP.ang(sg), sg }; d -= sg.len; }
    return null;
  };
  EP.hookJam = function (t) {
    if (t < T.slam || t >= T.whipOut) return [];
    const front = ZL * eOut(C((t - T.slam) / 1.7, 0, 1)), crawl = 16 * (t - T.slam), out = [];
    for (let j = 0; j < 130; j++) {
      const d = front - j * 12.5 + (crawl % 12.5) - 4;
      if (d < 0) break;
      const z = EP.zigAt(Math.min(d, ZL - 2));
      if (z) out.push({ x: z.pt[0], y: z.pt[1], a: z.a, on: z.sg === EP.R.br ? "br" : "n", d });
    }
    return out;
  };
  EP.ZL = ZL;
  // the S3 demo: a clump pours into narrow street 1 and queues
  EP.demo = function (t) {
    const out = [];
    for (let j = 0; j < 20; j++) {
      const s0 = T.demo + j * 0.07; if (t < s0) break;
      const d = Math.min(EP.R.n1.len - 18 - j * 18, 420 * (t - s0));
      const [x, y] = EP.at(EP.R.n1, d / EP.R.n1.len);
      out.push({ x, y, a: EP.ang(EP.R.n1), on: "n1" });
    }
    return out;
  };
  EP.demoLoad = (t) => (t < T.demo || t > 14.3 ? 0 : t < 13.6 ? EP.ramp(t, T.demo, 13.4, 0, 0.9) : EP.ramp(t, 13.7, 14.3, 0.9, 0));

  // ---------------------------------------------------------------- drawing
  EP.drawCar = function (g, c, col, glow, len, wid, rim) {
    len = len || 18; wid = wid || 9;
    g.save(); g.translate(c.x, c.y); g.rotate(c.a);
    g.shadowColor = col; g.shadowBlur = glow;
    g.fillStyle = col;
    const r = wid / 2;
    g.beginPath(); g.moveTo(-len / 2 + r, -r); g.lineTo(len / 2 - r, -r); g.arc(len / 2 - r, 0, r, -Math.PI / 2, Math.PI / 2);
    g.lineTo(-len / 2 + r, r); g.arc(-len / 2 + r, 0, r, Math.PI / 2, -Math.PI / 2); g.closePath(); g.fill();
    g.shadowBlur = 0; g.strokeStyle = rim || "rgba(6,9,15,0.85)"; g.lineWidth = rim ? 3 : 2; g.stroke();
    g.restore();
  };

  // the board and the roads, drawn once; returns the parts render() animates
  EP.town = function (host, svg) {
    const lit = CC.lit(host, { bevel: 10, strength: 0.85, ambient: 0.45 });
    const litSoft = CC.lit(host, { bevel: 5, strength: 0.6, ambient: 0.55 });
    const g = el("g", { class: "town" }, svg);
    g.insertAdjacentHTML("beforeend", CC.contactShadow(540, 1150, 900, { h: 46, color: "#000", opacity: 0.55 }));
    el("rect", { x: 100, y: 300, width: 880, height: 850, rx: 46, fill: "#121a29", stroke: "#2a3447", "stroke-width": 3, filter: lit }, g);
    // faint block grid on the board (the town between the roads)
    const grid = el("g", { opacity: 0.22 }, g);
    for (let x = 160; x <= 920; x += 76) el("line", { x1: x, y1: 340, x2: x, y2: 1110, stroke: "#2c3850", "stroke-width": 2 }, grid);
    for (let y = 340; y <= 1110; y += 77) el("line", { x1: 140, y1: y, x2: 940, y2: y, stroke: "#2c3850", "stroke-width": 2 }, grid);
    const line = (sg, attrs, parent) => el("line", { x1: sg.p[0], y1: sg.p[1], x2: sg.q[0], y2: sg.q[1], "stroke-linecap": "round", ...attrs }, parent);
    const roads = {}, sweep = {};
    // highways: wide lit steel with lane dashes
    ["h1", "h2"].forEach((id) => {
      const sg = EP.R[id], rg = el("g", {}, g);
      const bed = line(sg, { stroke: "#3a4458", "stroke-width": 78, filter: lit }, rg);
      const lane = line(sg, { stroke: "#9aa3b3", "stroke-width": 3, "stroke-dasharray": "22 18", opacity: 0.7 }, rg);
      const glow = line(sg, { stroke: "#f3eee4", "stroke-width": 78, opacity: 0.0 }, rg);
      roads[id] = { g: rg, strokes: [bed, lane, glow], glow, len: sg.len };
      sweep[id] = line(sg, { stroke: "#fff4dc", "stroke-width": 60, "stroke-dasharray": `120 ${sg.len + 400}`, opacity: 0, style: "filter:blur(6px)" }, rg);
    });
    // narrow streets: a slim steel bed with a load overlay that thickens and warms
    ["n1", "n2"].forEach((id) => {
      const sg = EP.R[id], rg = el("g", {}, g);
      const bed = line(sg, { stroke: "#2b3346", "stroke-width": 34, filter: litSoft }, rg);
      const load = line(sg, { stroke: "#6f7789", "stroke-width": 12, opacity: 0.9 }, rg);
      roads[id] = { g: rg, strokes: [bed, load], load, len: sg.len };
    });
    // the zig-zag preview path (S5)
    const prev = null;
    // nodes
    const nodes = {};
    [["S", S], ["H", H], ["A", A], ["B", B]].forEach(([k, p]) => {
      const ng = el("g", {}, g);
      el("circle", { cx: p[0], cy: p[1], r: k === "S" || k === "H" ? 30 : 24, fill: "#b9c0cc", filter: lit }, ng);
      el("circle", { cx: p[0], cy: p[1], r: k === "S" || k === "H" ? 13 : 9, fill: "#0c111c" }, ng);
      nodes[k] = ng;
    });
    const label = (txt, x, y, cls, anchor) => {
      const t = el("text", { x, y, class: cls, "text-anchor": anchor || "start" }, g);
      t.textContent = txt; return t;
    };
    const lab = { S: label("START", 588, 414, "tw-label"), H: label("HOME", 588, 1074, "tw-label") };
    // leg tags (minutes), set by render()
    const tags = {
      n1: label("20", 318, 548, "tw-min", "end"), n2: label("20", 770, 952, "tw-min", "start"),
      h1: label("45", 318, 952, "tw-min", "end"), h2: label("45", 770, 548, "tw-min", "start"),
    };
    // canvas for the cars sits on the roads, under the bridge
    return { g, roads, sweep, prev, nodes, lab, tags, lit };
  };

  // the bridge: a gold deck hung on two cables, lowered from above
  EP.bridge = function (host, svg, lit) {
    const sg = EP.R.br, y = sg.p[1];
    const defs = el("defs", {}, svg);
    defs.innerHTML = `<linearGradient id="ep-cable" gradientUnits="userSpaceOnUse" x1="0" y1="${y}" x2="0" y2="${y - 520}">
      <stop offset="0" stop-color="#b9c0cc" stop-opacity="0.95"/><stop offset="1" stop-color="#b9c0cc" stop-opacity="0"/></linearGradient>`;
    const ghost = el("rect", { x: 236, y: y - 24, width: 608, height: 48, rx: 12, fill: "none", stroke: "var(--accent)", "stroke-width": 4,
      "stroke-dasharray": "14 12", opacity: 0 }, svg);
    const prev = el("path", { d: `M ${EP.N.S} L ${EP.N.A} L ${EP.N.B} L ${EP.N.H}`, fill: "none", stroke: "var(--accent)", "stroke-width": 11,
      "stroke-dasharray": "1 24", "stroke-linecap": "round", opacity: 0, style: "filter:drop-shadow(0 0 8px rgba(255,178,63,0.8))" }, svg);
    const shadow = el("ellipse", { cx: 540, cy: y + 26, rx: 330, ry: 22, fill: "#000", opacity: 0.5 }, svg);
    const g = el("g", { class: "bridge" }, svg);
    const cables = el("g", {}, g);
    el("line", { x1: 300, y1: y - 6, x2: 300.01, y2: y - 2600, stroke: "url(#ep-cable)", "stroke-width": 4 }, cables);
    el("line", { x1: 780, y1: y - 6, x2: 780.01, y2: y - 2600, stroke: "url(#ep-cable)", "stroke-width": 4 }, cables);
    const deck = el("g", { filter: lit }, g);
    el("rect", { x: 236, y: y - 24, width: 608, height: 48, rx: 12, fill: "var(--accent)" }, deck);
    el("rect", { x: 236, y: y - 30, width: 608, height: 8, rx: 4, fill: "#ffd58a" }, deck);
    el("rect", { x: 236, y: y + 22, width: 608, height: 8, rx: 4, fill: "#c9852a" }, deck);
    for (let x = 270; x < 830; x += 48) el("rect", { x, y: y - 4, width: 22, height: 8, rx: 3, fill: "#7a4d12", opacity: 0.55 }, deck);
    const tag = el("text", { x: 540, y: y - 52, class: "tw-min tw-accent", "text-anchor": "middle" }, g);
    tag.textContent = "0 MIN";
    return { g, shadow, cables, tag, ghost, prev };
  };
})();
