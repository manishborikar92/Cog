/* render/lib/atmosphere.js: fog, smoke, sparks, light rays, water and rain/snow drawn on a canvas as pure
   functions of time (seek-safe). Every effect takes its palette and `scale` from the caller; the defaults are
   neutral greys and white. Needs rand.js, geom.js, particles.js (CC.drive).

     const cv = CC.canvas(host, { z: 5, blend: "screen" })        a full-frame 1080x1920 canvas
     const fx = CC.fog(cv,    { seed, color, opacity: 0.35, y: 1200, height: 500, count: 14, size: [260, 560],
                                speed: 30, stretch: 2.2, scale: 1 })
                CC.smoke(cv,  { seed, origin: [x, y], colors: [..], opacity: 0.5, count: 24, size: [30, 90],
                                grow: 2.5, rise: 140, wind: [30, 0], spread: 24, life: 3, burst: false, curl: 40 })
                CC.sparks(cv, { seed, origin, colors, count: 40, angle: -90, cone: 70, speed: [400, 1100],
                                gravity: 1800, drag: 1.4, life: [0.4, 1.1], width: 2.5, trail: 0.05, burst: true,
                                glow: true })
                CC.rays(cv,   { seed, origin: [x, y], angle: 100, spread: 40, count: 7, length: 2000,
                                width: [40, 160], color, opacity: 0.22, flicker: 0.35, speed: 0.25, sway: 2 })
                CC.water(cv,  { seed, y: 1300, colors: [back .. front], amp: 18, wavelength: 260, speed: 1,
                                layers: 3, depthStep: 46, chop: 0.35, foam: null, glint: null })
                CC.precip(cv, { seed, kind: "rain" | "snow", color, opacity: 0.6, count: 260, angle: 12,
                                speed, length: [24, 56], size: [2, 5], sway: 30, area: [x, y, w, h] })
     fx.draw(t)  clears its canvas and paints at local time t;  fx.paint(t) paints without clearing.
     fx.surface(x, t, layer)  (water only) the surface y at x, so objects can float on it.
     CC.fxDrive(tl, at, dur, [fx, ...], { t0: 0 })  draws them all on every seek (each canvas cleared once).
   Continuous effects are already in their steady state at t = 0; burst effects start at t = 0.
   Colours must be literal CSS colours or var(--token) (resolved once from the document). */
(function () {
  const CC = (window.CC = window.CC || {});
  const TAU = Math.PI * 2;
  const W = 1080, H = 1920;

  // ------------------------------------------------------------------ colour helper
  let probe = null;
  const cache = {};
  CC.rgba = function (c, a) {
    let s = String(c).trim();
    if (s.startsWith("var(")) s = getComputedStyle(document.documentElement).getPropertyValue(s.slice(4, -1).split(",")[0].trim()).trim() || "#808080";
    if (!cache[s]) {
      let m = /^#([0-9a-f]{3,8})$/i.exec(s), rgb;
      if (m) {
        let h = m[1];
        if (h.length <= 4) h = h.split("").map((x) => x + x).join("");
        rgb = [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
      } else if ((m = /rgba?\(([^)]+)\)/i.exec(s))) {
        rgb = m[1].split(/[ ,/]+/).slice(0, 3).map(Number);
      } else {
        probe = probe || document.createElement("canvas").getContext("2d");
        probe.fillStyle = "#808080";
        probe.fillStyle = s;
        return CC.rgba(probe.fillStyle, a);
      }
      cache[s] = rgb;
    }
    const [r, g, b] = cache[s];
    return `rgba(${r},${g},${b},${(+a).toFixed(4)})`;
  };

  CC.canvas = function (host, o) {
    o = o || {};
    const c = document.createElement("canvas");
    c.width = o.w ?? W; c.height = o.h ?? H;
    if (o.id) c.id = o.id;
    Object.assign(c.style, { position: "absolute", left: (o.x ?? 0) + "px", top: (o.y ?? 0) + "px", width: c.width + "px",
      height: c.height + "px", pointerEvents: "none" });
    if (o.z !== undefined) c.style.zIndex = o.z;
    if (o.blend) c.style.mixBlendMode = o.blend;
    host.appendChild(c);
    return c;
  };

  function effect(canvas, paint, extra) {
    const ctx = canvas.getContext("2d");
    const fx = {
      canvas,
      paint: (t) => { ctx.save(); paint(ctx, t); ctx.restore(); },
      draw: (t) => { ctx.clearRect(0, 0, canvas.width, canvas.height); fx.paint(t); },
    };
    return Object.assign(fx, extra || {});
  }
  const pal = (o, key, dflt) => (o[key + "s"] ? o[key + "s"] : [o[key] ?? dflt]);
  const wrap = (v, a, w) => a + ((((v - a) % w) + w) % w);

  function blob(ctx, x, y, rx, ry, col, a) {
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, CC.rgba(col, a));
    g.addColorStop(0.55, CC.rgba(col, a * 0.45));
    g.addColorStop(1, CC.rgba(col, 0));
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(rx, ry);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, 1, 0, TAU);
    ctx.fill();
    ctx.restore();
  }

  // ------------------------------------------------------------------ fog
  CC.fog = function (canvas, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 11), sc = o.scale ?? 1, cols = pal(o, "color", "#ffffff");
    const y = o.y ?? 1200, h = o.height ?? 500, sp = (o.speed ?? 30) * sc, st = o.stretch ?? 2.2, op = o.opacity ?? 0.35;
    const [s0, s1] = (o.size || [260, 560]).map((v) => v * sc);
    const bs = Array.from({ length: o.count ?? 14 }, (_, i) => ({
      x: r.range(-200, canvas.width + 200), y: y + r.range(-h / 2, h / 2), r: r.range(s0, s1), k: r.range(0.5, 1.4),
      a: r.range(0.5, 1), c: cols[i % cols.length], n: r.range(0, 100),
    }));
    return effect(canvas, (ctx, t) => {
      for (const b of bs) {
        const span = canvas.width + b.r * st * 2;
        const x = wrap(b.x + sp * b.k * t, -b.r * st, span);
        const yy = b.y + 18 * sc * CC.noise1(t * 0.25 + b.n, 5);
        const a = op * b.a * (0.75 + 0.25 * CC.noise1(t * 0.3 + b.n, 9));
        blob(ctx, x, yy, b.r * st, b.r, b.c, a);
      }
    });
  };

  // ------------------------------------------------------------------ smoke
  CC.smoke = function (canvas, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 12), sc = o.scale ?? 1, cols = pal(o, "color", "#9a9a9a");
    const [ox, oy] = o.origin || [540, 1400], life = o.life ?? 3, op = o.opacity ?? 0.5, grow = o.grow ?? 2.5;
    const rise = (o.rise ?? 140) * sc, wind = (o.wind || [30, 0]).map((v) => v * sc), spread = (o.spread ?? 24) * sc;
    const curl = (o.curl ?? 40) * sc, [s0, s1] = (o.size || [30, 90]).map((v) => v * sc), burst = !!o.burst;
    const ps = Array.from({ length: o.count ?? 24 }, (_, i) => ({
      dx: r.range(-spread, spread), dy: r.range(-spread, spread) * 0.5, s: r.range(s0, s1), ph: burst ? r.range(0, 0.15) : (i / (o.count ?? 24)) * life + r.range(0, 0.1),
      k: r.range(0.7, 1.3), c: cols[Math.floor(r() * cols.length)], n: r.range(0, 100), a: r.range(0.6, 1),
      vx: burst ? r.range(-1, 1) * spread * 3 : 0, vy: burst ? r.range(-1, 0.2) * spread * 2 : 0,
    }));
    return effect(canvas, (ctx, t) => {
      for (const p of ps) {
        const age = burst ? t - p.ph : (t + p.ph) % life;
        if (age < 0 || age > life) continue;
        const u = age / life, ease = 1 - Math.exp(-3 * u);
        const x = ox + p.dx + wind[0] * age * p.k + p.vx * ease + curl * CC.noise1(age * 0.8 + p.n, 3) * u;
        const y = oy + p.dy + wind[1] * age - rise * age * p.k + p.vy * ease;
        const rad = p.s * (1 + grow * u);
        const a = op * p.a * Math.min(1, u * 8) * Math.pow(1 - u, 1.3);
        blob(ctx, x, y, rad, rad, p.c, a);
      }
    });
  };

  // ------------------------------------------------------------------ sparks
  CC.sparks = function (canvas, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 13), sc = o.scale ?? 1, cols = pal(o, "color", "#ffffff");
    const [ox, oy] = o.origin || [540, 960], g = (o.gravity ?? 1800) * sc, k = o.drag ?? 1.4, burst = o.burst !== false;
    const ang = ((o.angle ?? -90) * Math.PI) / 180, cone = ((o.cone ?? 70) * Math.PI) / 180;
    const [v0, v1] = (o.speed || [400, 1100]).map((v) => v * sc), [l0, l1] = o.life || [0.4, 1.1];
    const trail = o.trail ?? 0.05, wd = (o.width ?? 2.5) * sc;
    const ps = Array.from({ length: o.count ?? 40 }, () => {
      const a = ang + r.range(-cone / 2, cone / 2), v = r.range(v0, v1), life = r.range(l0, l1);
      return { vx: Math.cos(a) * v, vy: Math.sin(a) * v, life, per: life + r.range(0.05, 0.5), ph: r() * 3, c: cols[Math.floor(r() * cols.length)],
        delay: burst ? r.range(0, 0.06) : 0, w: r.range(0.6, 1.2) };
    });
    const pos = (p, t) => {
      const e = (1 - Math.exp(-k * t)) / k;
      return [ox + p.vx * e, oy + (p.vy + g / k) * e - (g / k) * t];
    };
    return effect(canvas, (ctx, t) => {
      ctx.lineCap = "round";
      if (o.glow !== false) ctx.globalCompositeOperation = "lighter";
      for (const p of ps) {
        const age = burst ? t - p.delay : (t + p.ph) % p.per;
        if (age <= 0 || age > p.life) continue;
        const A = pos(p, Math.max(0, age - trail)), B = pos(p, age), u = age / p.life;
        ctx.strokeStyle = CC.rgba(p.c, Math.pow(1 - u, 0.7));
        ctx.lineWidth = wd * p.w * (1 - 0.6 * u);
        ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke();
      }
    });
  };

  // ------------------------------------------------------------------ light rays (god rays)
  CC.rays = function (canvas, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 14), sc = o.scale ?? 1, cols = pal(o, "color", "#ffffff");
    const [ox, oy] = o.origin || [760, -80], base = ((o.angle ?? 100) * Math.PI) / 180, spread = ((o.spread ?? 40) * Math.PI) / 180;
    const len = (o.length ?? 2000) * sc, [w0, w1] = (o.width || [40, 160]).map((v) => v * sc), op = o.opacity ?? 0.22;
    const fl = o.flicker ?? 0.35, sp = o.speed ?? 0.25, sway = ((o.sway ?? 2) * Math.PI) / 180;
    const n = o.count ?? 7;
    const rs = Array.from({ length: n }, (_, i) => ({
      a: base + (n > 1 ? (i / (n - 1) - 0.5) * spread : 0) + r.range(-0.4, 0.4) * (spread / Math.max(n, 1)),
      w: r.range(w0, w1), l: len * r.range(0.7, 1), k: r.range(0.5, 1), c: cols[i % cols.length], nz: r.range(0, 100),
    }));
    return effect(canvas, (ctx, t) => {
      if (o.blend !== "normal") ctx.globalCompositeOperation = "lighter";
      for (const ray of rs) {
        const a = ray.a + sway * CC.noise1(t * sp + ray.nz, 21);
        const inten = op * ray.k * (1 - fl + fl * (0.5 + 0.5 * CC.noise1(t * sp * 2 + ray.nz, 22)));
        const dx = Math.cos(a), dy = Math.sin(a), nx = -dy, ny = dx;
        const ex = ox + dx * ray.l, ey = oy + dy * ray.l, hw = ray.w / 2, hw0 = hw * 0.12;
        const g = ctx.createLinearGradient(ox, oy, ex, ey);
        g.addColorStop(0, CC.rgba(ray.c, inten));
        g.addColorStop(0.6, CC.rgba(ray.c, inten * 0.45));
        g.addColorStop(1, CC.rgba(ray.c, 0));
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.moveTo(ox + nx * hw0, oy + ny * hw0); ctx.lineTo(ex + nx * hw, ey + ny * hw);
        ctx.lineTo(ex - nx * hw, ey - ny * hw); ctx.lineTo(ox - nx * hw0, oy - ny * hw0);
        ctx.closePath(); ctx.fill();
      }
    });
  };

  // ------------------------------------------------------------------ water surface and waves
  CC.water = function (canvas, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 15), sc = o.scale ?? 1;
    const nL = o.layers ?? 3, cols = o.colors || ["#5d6670", "#4a525b", "#383e45"].slice(-nL);
    const y0 = o.y ?? 1300, amp = (o.amp ?? 18) * sc, wl = (o.wavelength ?? 260) * sc, sp = o.speed ?? 1;
    const step = (o.depthStep ?? 46) * sc, chop = o.chop ?? 0.35;
    const layers = Array.from({ length: nL }, (_, i) => {
      const depth = (i + 1) / nL;                       // 0..1, back to front
      return {
        y: y0 + i * step, amp: amp * (0.45 + 0.55 * depth), c: cols[Math.min(i, cols.length - 1)],
        comps: [1, 0.53, 0.27].map((f, j) => ({ k: TAU / (wl * f * (0.6 + 0.4 * depth)), w: sp * (1.1 + j * 0.7) * r.range(0.8, 1.2),
          ph: r() * TAU, a: [1, 0.45, 0.2][j] * r.range(0.8, 1.2), dir: r.sign() })),
      };
    });
    const surface = (x, t, li) => {
      const L = layers[li ?? nL - 1];
      let y = 0;
      for (const c of L.comps) {
        const th = c.k * x - c.dir * c.w * t + c.ph;
        y += c.a * (Math.sin(th) - chop * Math.abs(Math.cos(th)) * 0.5);   // sharper crests, flatter troughs
      }
      return L.y + L.amp * y;
    };
    const glints = Array.from({ length: o.glintCount ?? 26 }, () => ({ x: r.range(0, canvas.width), d: r.range(0.1, 1), ph: r() * TAU, w: r.range(10, 36) * sc }));
    return effect(canvas, (ctx, t) => {
      const x0 = -20, x1 = canvas.width + 20, dx = 12;
      layers.forEach((L, li) => {
        ctx.beginPath();
        ctx.moveTo(x0, canvas.height + 10);
        for (let x = x0; x <= x1; x += dx) ctx.lineTo(x, surface(x, t, li));
        ctx.lineTo(x1, canvas.height + 10);
        ctx.closePath();
        ctx.fillStyle = L.c;
        ctx.fill();
        if (o.foam) {
          ctx.strokeStyle = CC.rgba(o.foam, 0.4 + 0.5 * ((li + 1) / nL));
          ctx.lineWidth = (o.foamWidth ?? 3) * sc;
          ctx.beginPath();
          for (let x = x0; x <= x1; x += dx) (x === x0 ? ctx.moveTo : ctx.lineTo).call(ctx, x, surface(x, t, li));
          ctx.stroke();
        }
      });
      if (o.glint) {
        const L = layers[nL - 1];
        for (const g of glints) {
          const yy = surface(g.x, t) + g.d * (canvas.height - L.y) * 0.6 + 14 * sc;
          const a = Math.max(0, Math.sin(t * 2.2 + g.ph)) * (1 - g.d) * 0.8;
          if (a <= 0.01) continue;
          ctx.fillStyle = CC.rgba(o.glint, a);
          ctx.fillRect(g.x - g.w / 2, yy, g.w * (1 - g.d * 0.5), 2.5 * sc);
        }
      }
    }, { surface });
  };

  // ------------------------------------------------------------------ rain and snow
  CC.precip = function (canvas, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 16), sc = o.scale ?? 1, snow = o.kind === "snow", cols = pal(o, "color", "#ffffff");
    const [ax, ay, aw, ah] = o.area || [-100, -100, canvas.width + 200, canvas.height + 200];
    const ang = ((o.angle ?? (snow ? 4 : 12)) * Math.PI) / 180, op = o.opacity ?? 0.6;
    const [v0, v1] = (o.speed || (snow ? [70, 150] : [1500, 2200])).map((v) => v * sc);
    const [l0, l1] = (o.length || [24, 56]).map((v) => v * sc), [s0, s1] = (o.size || [2, 5]).map((v) => v * sc);
    const sway = (o.sway ?? 30) * sc;
    const ps = Array.from({ length: o.count ?? 260 }, () => {
      const z = r.range(0.35, 1);                                  // depth: near drops are bigger, faster, brighter
      return { x: ax + r() * aw, y: ay + r() * ah, z, v: r.range(v0, v1) * z, l: r.range(l0, l1) * z, s: r.range(s0, s1) * z,
        ph: r() * TAU, f: r.range(0.4, 1.2), c: cols[Math.floor(r() * cols.length)] };
    });
    const sx = Math.sin(ang), sy = Math.cos(ang);
    return effect(canvas, (ctx, t) => {
      ctx.lineCap = "round";
      for (const p of ps) {
        let x = p.x + sx * p.v * t, y = p.y + sy * p.v * t;
        if (snow) x += sway * p.z * Math.sin(t * p.f + p.ph);
        x = wrap(x, ax, aw); y = wrap(y, ay, ah);
        const a = op * (0.35 + 0.65 * p.z);
        if (snow) {
          ctx.fillStyle = CC.rgba(p.c, a);
          ctx.beginPath(); ctx.arc(x, y, p.s, 0, TAU); ctx.fill();
        } else {
          ctx.strokeStyle = CC.rgba(p.c, a);
          ctx.lineWidth = Math.max(1, p.s * 0.5);
          ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - sx * p.l, y - sy * p.l); ctx.stroke();
        }
      }
    });
  };

  // ------------------------------------------------------------------ driving
  CC.drawAll = function (fxs, t) {
    const seen = new Set();
    for (const f of fxs) if (!seen.has(f.canvas)) { seen.add(f.canvas); f.canvas.getContext("2d").clearRect(0, 0, f.canvas.width, f.canvas.height); }
    for (const f of fxs) f.paint(t);
  };
  CC.fxDrive = function (tl, at, dur, fxs, o) {
    const t0 = (o && o.t0) || 0;
    CC.drawAll(fxs, t0);
    CC.drive(tl, at, dur, (t) => CC.drawAll(fxs, t0 + t));
  };
})();
