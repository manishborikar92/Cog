/* render/lib/generators.js: procedural shape generators (pure geometry in, points or SVG strings out).
   No colours of their own beyond neutral greys; the episode passes its palette. Needs rand.js, geom.js.

     CC.waveLine(x0, x1, { y, amp: 30, wavelength: 300, phase: 0, harmonics: 3, seed, step: 8 })  -> points
     CC.wavePath(x0, x1, { ...same, fillTo })    -> "d" (open line, or closed down to y = fillTo)
         animate by passing phase = t * speed from a CC.drive callback
     CC.ridge(x0, x1, { base: 1200, height: 300, feature: 420, octaves: 4, rough: 0.5, sharp: 0, seed, step: 10 })
         -> points of a terrain silhouette (sharp 0 = rolling hills / dunes, 1 = jagged ridged peaks)
     CC.ridgePath(x0, x1, { ...same, fillTo })   -> closed "d"
     CC.skyline(x0, x1, { base: 1400, w: [40, 140], h: [120, 520], gap: [0, 14], roofs: 0.35, spires: 0.12, seed,
                          windows: { w: 8, h: 12, gx: 10, gy: 16, lit: 0.35 } })
         -> { d, buildings: [{ x, w, h, top }], windows: [[x, y, w, h, lit]] }
     CC.scatter([x, y, w, h], n, { seed, minDist: 0, poly })   -> well-spaced points (dart throwing)
     CC.crowd({ seed, count: 60, area: [x, y, w, h], size: 140, perspective: 0.55, variety: 0.25 })
         -> figures sorted far to near: [{ i, x, y, s, w, h, head, lean, kind, phase }]
     CC.figureSvg(f, { fill: "#555", head })   one simple figure silhouette (feet at f.x, f.y), in a data-fig group
     CC.crowdSvg(figs, { fill: colour | [palette] | (f) => colour, seed })
     CC.crowdPose(f, t, { bob: 4, sway: 2, wave: null })   -> SVG transform at time t
         wave: { speed: 600, width: 120, height: 40, start: -200 } sends a stadium wave across the crowd
     CC.crowdDrive(tl, root, figs, at, dur, opts)   poses every [data-fig] on each seek
     CC.mix(colourA, colourB, u)   -> "rgb(..)" blend (for depth tinting a crowd or a skyline) */
(function () {
  const CC = (window.CC = window.CC || {});
  const TAU = Math.PI * 2;
  const f1 = (v) => (+v).toFixed(1);

  // ------------------------------------------------------------------ waves
  CC.waveLine = function (x0, x1, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 21), y = o.y ?? 960, amp = o.amp ?? 30, wl = o.wavelength ?? 300, ph = o.phase ?? 0;
    const hs = Array.from({ length: o.harmonics ?? 3 }, (_, i) => ({ k: (TAU / wl) * (i === 0 ? 1 : r.range(1.6, 3.2) * i), a: i === 0 ? 1 : r.range(0.15, 0.4) / i, p: r() * TAU, s: i === 0 ? 1 : r.range(0.6, 1.8) }));
    const step = o.step ?? 8, pts = [];
    for (let x = x0; x <= x1 + 1e-6; x += step) {
      let v = 0;
      for (const h of hs) v += h.a * Math.sin(h.k * x + h.p + ph * h.s);
      pts.push([x, y + amp * v]);
    }
    return pts;
  };
  const closeDown = (pts, fillTo) => CC.svgPath([...pts, [pts[pts.length - 1][0], fillTo], [pts[0][0], fillTo]], true);
  CC.wavePath = (x0, x1, o) => { const p = CC.waveLine(x0, x1, o); return o && o.fillTo !== undefined ? closeDown(p, o.fillTo) : CC.svgPath(p); };

  // ------------------------------------------------------------------ terrain
  CC.ridge = function (x0, x1, o) {
    o = o || {};
    const seed = CC.hash("ridge" + (o.seed ?? 22)), base = o.base ?? 1200, h = o.height ?? 300, feat = o.feature ?? 420;
    const oct = o.octaves ?? 4, rough = o.rough ?? 0.5, sharp = o.sharp ?? 0, step = o.step ?? 10, pts = [];
    let norm = 0;
    for (let i = 0; i < oct; i++) norm += Math.pow(rough, i);
    for (let x = x0; x <= x1 + 1e-6; x += step) {
      let v = 0;
      for (let i = 0; i < oct; i++) {
        const n = CC.noise1((x / feat) * Math.pow(2, i), seed + i * 101);
        v += Math.pow(rough, i) * CC.lerp(n * 0.5 + 0.5, 1 - Math.abs(n), sharp);
      }
      pts.push([x, base - h * (v / norm)]);
    }
    return pts;
  };
  CC.ridgePath = (x0, x1, o) => closeDown(CC.ridge(x0, x1, o), (o && o.fillTo) ?? 2200);

  CC.skyline = function (x0, x1, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 23), base = o.base ?? 1400, [w0, w1] = o.w || [40, 140], [h0, h1] = o.h || [120, 520];
    const [g0, g1] = o.gap || [0, 14], win = o.windows === undefined ? { w: 8, h: 12, gx: 10, gy: 16, lit: 0.35 } : o.windows;
    const buildings = [], windows = [], top = [[x0, base]];
    let x = x0;
    while (x < x1) {
      const w = r.range(w0, w1), h = r.range(h0, h1), y = base - h, b = { x, w, h, top: y };
      const roll = r();
      top.push([x, base], [x, y]);
      if (roll < (o.spires ?? 0.12)) {                      // spire / antenna
        const m = x + w / 2, sh = r.range(0.15, 0.4) * h;
        top.push([m - w * 0.12, y], [m - 2, y - sh * 0.3], [m - 1, y - sh], [m + 1, y - sh], [m + 2, y - sh * 0.3], [m + w * 0.12, y]);
      } else if (roll < (o.spires ?? 0.12) + (o.roofs ?? 0.35)) {
        if (r() < 0.5) { const s = r.range(0.15, 0.3) * h * 0.3; top.push([x + w * 0.2, y], [x + w * 0.2, y - s], [x + w * 0.8, y - s], [x + w * 0.8, y]); }   // stepped
        else top.push([x + w, y - r.range(0.08, 0.2) * w * r.sign()]);   // slanted
      }
      top.push([x + w, y], [x + w, base]);
      if (win) {
        const cols = Math.floor((w - win.gx) / (win.w + win.gx)), rows = Math.floor((h - win.gy * 1.5) / (win.h + win.gy));
        const ox = x + (w - (cols * (win.w + win.gx) - win.gx)) / 2;
        for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++)
          windows.push([ox + j * (win.w + win.gx), y + win.gy + i * (win.h + win.gy), win.w, win.h, r() < (win.lit ?? 0.35) ? 1 : 0]);
      }
      buildings.push(b);
      x += w + r.range(g0, g1);
    }
    top.push([x, base]);
    const fillTo = o.fillTo ?? 2200;
    const d = CC.svgPath([...top, [x, fillTo], [x0, fillTo]], true);
    return { d, buildings, windows };
  };

  // ------------------------------------------------------------------ scatter
  CC.scatter = function (area, n, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 24), [ax, ay, aw, ah] = area, md = o.minDist ?? 0, pts = [];
    let guard = 0;
    while (pts.length < n && guard++ < n * 60) {
      const q = [ax + r() * aw, ay + r() * ah];
      if (o.poly && !CC.pointInPoly(q, o.poly)) continue;
      if (md > 0 && pts.some((p) => (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < md * md)) continue;
      pts.push(q);
    }
    return pts;
  };

  // ------------------------------------------------------------------ crowds
  CC.crowd = function (o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 25), [ax, ay, aw, ah] = o.area || [0, 1300, 1080, 500], size = o.size ?? 140;
    const persp = o.perspective ?? 0.55, vary = o.variety ?? 0.25;
    const figs = Array.from({ length: o.count ?? 60 }, (_, i) => {
      const y = ay + r() * ah, depth = ah ? (y - ay) / ah : 1, s = (1 - persp) + persp * depth;
      const h = size * s * r.range(1 - vary, 1 + vary * 0.6);
      return { i, x: ax + r() * aw, y, s, h, w: h * r.range(0.26, 0.36), head: h * r.range(0.11, 0.14), lean: r.range(-4, 4),
        kind: r.int(0, 2), phase: r() * TAU, depth };
    });
    figs.sort((a, b) => a.y - b.y || a.i - b.i);
    return figs;
  };

  CC.figureSvg = function (f, o) {
    o = o || {};
    const h = f.h, w = f.w, hr = f.head, sh = w / 2, waist = w * (f.kind === 1 ? 0.62 : 0.4);
    const neck = h - hr * 2.1, hip = h * 0.45;
    // body: rounded shoulders, tapering to the hips, two legs (kind 1 is a long coat: no leg gap)
    const legGap = f.kind === 1 ? 0 : w * 0.08;
    let d = `M${f1(-sh)} ${f1(-neck + sh * 0.7)} Q${f1(-sh)} ${f1(-neck)} ${f1(-sh * 0.45)} ${f1(-neck)} L${f1(sh * 0.45)} ${f1(-neck)} Q${f1(sh)} ${f1(-neck)} ${f1(sh)} ${f1(-neck + sh * 0.7)}`;
    d += ` L${f1(waist / 2 + w * 0.06)} ${f1(-hip)} L${f1(waist / 2)} 0 L${f1(legGap / 2)} 0 L${f1(legGap / 2)} ${f1(-hip * 0.55)} L${f1(-legGap / 2)} ${f1(-hip * 0.55)} L${f1(-legGap / 2)} 0 L${f1(-waist / 2)} 0 L${f1(-waist / 2 - w * 0.06)} ${f1(-hip)} Z`;
    let arm = "";
    if (f.kind === 2) arm = `<path d="M${f1(sh * 0.7)} ${f1(-neck + sh * 0.3)} L${f1(sh * 1.1)} ${f1(-h * 1.08)}" stroke="${o.fill || "#555555"}" stroke-width="${f1(w * 0.2)}" stroke-linecap="round" fill="none"/>`;
    const tf = `translate(${f1(f.x)} ${f1(f.y)}) rotate(${f1(f.lean)})`;
    return `<g data-fig="${f.i}" transform="${tf}"><path d="${d}" fill="${o.fill || "#555555"}"/>${arm}` +
      `<circle cx="0" cy="${f1(-neck - hr * 0.95)}" r="${f1(hr)}" fill="${o.head || o.fill || "#555555"}"/></g>`;
  };

  CC.crowdSvg = function (figs, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 26), fill = o.fill ?? "#555555";
    return figs.map((f) => {
      const c = typeof fill === "function" ? fill(f) : Array.isArray(fill) ? fill[Math.floor(r() * fill.length)] : fill;
      return CC.figureSvg(f, { fill: c, head: o.head });
    }).join("");
  };

  CC.crowdPose = function (f, t, o) {
    o = o || {};
    const bob = (o.bob ?? 4) * f.s, sway = o.sway ?? 2;
    let dy = -bob * Math.abs(Math.sin(t * 2.4 + f.phase)), sc = 1;
    if (o.wave) {
      const wx = (o.wave.start ?? -200) + (o.wave.speed ?? 600) * t, wd = o.wave.width ?? 120;
      const k = Math.exp(-(((f.x - wx) / wd) ** 2));
      dy -= (o.wave.height ?? 40) * f.s * k;
      sc = 1 + 0.06 * k;
    }
    const rot = f.lean + sway * Math.sin(t * 1.3 + f.phase * 1.7);
    return `translate(${f1(f.x)} ${f1(f.y + dy)}) rotate(${rot.toFixed(2)}) scale(1 ${sc.toFixed(3)})`;
  };

  CC.crowdDrive = function (tl, root, figs, at, dur, o) {
    const els = Array.from(root.querySelectorAll("[data-fig]")), byI = {};
    figs.forEach((f) => (byI[f.i] = f));
    const apply = (t) => els.forEach((el) => { const f = byI[+el.dataset.fig]; if (f) el.setAttribute("transform", CC.crowdPose(f, t, o)); });
    apply(0);
    CC.drive(tl, at, dur, apply);
  };

  CC.mix = function (a, b, u) {
    const p = (c) => (CC.rgba ? CC.rgba(c, 1).match(/[\d.]+/g).slice(0, 3).map(Number) : [128, 128, 128]);
    const A = p(a), B = p(b);
    return `rgb(${A.map((v, i) => Math.round(CC.lerp(v, B[i], CC.clamp(u, 0, 1)))).join(",")})`;
  };
})();
