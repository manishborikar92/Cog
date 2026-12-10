/* render/lib/fracture.js: shatter and crack techniques. Geometry in, motion out; no colours of its own.
   Needs rand.js, geom.js, particles.js (CC.drive).

   Shards
     const sh = CC.shards(poly, { seed: 4, count: 24, mode: "voronoi" | "cuts", impact: [x, y], bias: 0.6 })
       -> [{ i, pts, local, c: [cx, cy], area, d }]   (d = distance from impact, 0..1; local = pts around c)
     svg += CC.shardSvg(sh, { fill: "#ccc" | [palette] | (s, i) => colour, stroke, strokeWidth, attrs, seed })
       -> one <g class="cc-shard" data-shard="i"> per shard, positioned at its centroid
     const sim = CC.shatter(tl, rootOrEls, sh, at, dur, {
         impact, force: 900, lift: 0.35, falloff: 0.6, spread: 0.35, spin: 300, gravity: 2400, drag: 0.8,
         floor: null, bounce: 0.3, friction: 0.55, pop: 0, stagger: 0.08, fade: null, reverse: false, seed })
       Shards rest until `at`, burst away from the impact, spin, fall, bounce on `floor` (a y in px) and settle.
       reverse: true plays it backwards (pieces fly together and assemble). fade: [t0, t1] in local seconds.
       sim.pose(i, t) -> { x, y, r, s, o }; sim.apply(els, t) poses every element at local time t.
     The motion is a fixed-step simulation computed once at build time and sampled per frame, so any frame
     is a pure function of seek time.

   Cracks
     const ck = CC.crack({ from: [x, y], angle: 80, length: 700, seed: 2, step: 22, jitter: 0.35, fork: 0.12,
                           forkAngle: 38, decay: 0.55, depth: 3, bounds: poly })
       -> { branches: [{ pts, cum, len, start, depth }], total }   (angle in degrees, 0 = right, 90 = down)
     svg += CC.crackSvg(ck, { stroke: "#fff", width: 5, taper: 0.62, under: null, underWidth: 2.2, cls })
     CC.crackSet(root, ck, u)                 shows the crack grown to progress u (0..1)
     CC.crackGrow(tl, root, ck, at, dur, ease) grows it on the timeline (forks open as the tip passes them)
     CC.crackTip(ck, u)                        -> [x, y] of the main tip at progress u (for a camera to follow) */
(function () {
  const CC = (window.CC = window.CC || {});

  // ------------------------------------------------------------------ shards
  function samplePoints(poly, n, r, impact, bias) {
    const b = CC.polyBounds(poly), R = Math.hypot(b.w, b.h) * 0.5, out = [];
    let guard = 0;
    while (out.length < n && guard++ < n * 400) {
      let q;
      if (impact && r() < bias) {
        const rr = R * Math.pow(r(), 1.6), a = r() * Math.PI * 2;
        q = [impact[0] + rr * Math.cos(a), impact[1] + rr * Math.sin(a)];
      } else q = [b.x + r() * b.w, b.y + r() * b.h];
      if (CC.pointInPoly(q, poly)) out.push(q);
    }
    return out;
  }

  function voronoi(poly, seeds) {
    return seeds.map((s, i) => {
      let cell = poly.slice();
      for (let j = 0; j < seeds.length && cell.length > 2; j++) {
        if (j === i) continue;
        const t = seeds[j], m = [(s[0] + t[0]) / 2, (s[1] + t[1]) / 2];
        cell = CC.clipHalf(cell, m, [t[0] - s[0], t[1] - s[1]]);
      }
      return cell;
    });
  }

  function cuts(poly, n, r) {
    let pieces = [poly.slice()];
    let guard = 0;
    while (pieces.length < n && guard++ < n * 6) {
      let k = 0;
      for (let i = 1; i < pieces.length; i++) if (Math.abs(CC.polyArea(pieces[i])) > Math.abs(CC.polyArea(pieces[k]))) k = i;
      const P = pieces[k], c = CC.polyCentroid(P), b = CC.polyBounds(P);
      const p = [c[0] + r.range(-0.2, 0.2) * b.w, c[1] + r.range(-0.2, 0.2) * b.h], a = r() * Math.PI;
      const nrm = [Math.cos(a), Math.sin(a)];
      const A = CC.clipHalf(P, p, nrm), B = CC.clipHalf(P, p, [-nrm[0], -nrm[1]]);
      if (A.length > 2 && B.length > 2) pieces.splice(k, 1, A, B);
    }
    return pieces;
  }

  CC.shards = function (poly, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 1), n = o.count ?? 18;
    const b = CC.polyBounds(poly);
    const impact = o.impact || [b.x + b.w / 2, b.y + b.h / 2];
    const cells = o.mode === "cuts" ? cuts(poly, n, r) : voronoi(poly, samplePoints(poly, n, r, impact, o.bias ?? 0.5));
    const R = Math.hypot(b.w, b.h) || 1;
    return cells.filter((c) => c.length > 2 && Math.abs(CC.polyArea(c)) > 0.5).map((pts, i) => {
      const c = CC.polyCentroid(pts);
      return { i, pts, c, area: Math.abs(CC.polyArea(pts)), local: pts.map((p) => [p[0] - c[0], p[1] - c[1]]),
        d: CC.clamp(Math.hypot(c[0] - impact[0], c[1] - impact[1]) / (R * 0.5), 0, 1) };
    });
  };

  const pickFill = (fill, s, i, r) => (typeof fill === "function" ? fill(s, i) : Array.isArray(fill) ? fill[Math.floor(r() * fill.length)] : fill);

  CC.shardSvg = function (shards, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 7), fill = o.fill ?? "#c8c8c8";
    return shards.map((s, i) => {
      const f = pickFill(fill, s, i, r);
      const st = o.stroke ? ` stroke="${o.stroke}" stroke-width="${o.strokeWidth ?? 1.5}" stroke-linejoin="round"` : "";
      return `<g class="cc-shard" data-shard="${i}" transform="translate(${s.c[0].toFixed(1)} ${s.c[1].toFixed(1)})">` +
        `<polygon points="${CC.svgPts(s.local)}" fill="${f}"${st} ${o.attrs || ""}/></g>`;
    }).join("");
  };

  const asEls = (x) => (x && x.querySelectorAll && !x.length ? Array.from(x.querySelectorAll("[data-shard]")) : Array.from(x || []));

  CC.fracture = function (shards, o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 3), dur = o.dur ?? 3, dt = 1 / 240;
    const steps = Math.ceil(dur / dt) + 1;
    const force = o.force ?? 900, lift = o.lift ?? 0.35, fall = o.falloff ?? 0.6, spread = o.spread ?? 0.35;
    const spin = o.spin ?? 300, g = o.gravity ?? 2400, drag = o.drag ?? 0.8, floor = o.floor ?? null;
    const bounce = o.bounce ?? 0.3, fric = o.friction ?? 0.55, pop = o.pop ?? 0, stagger = o.stagger ?? 0.08;
    const b = CC.polyBounds(shards.flatMap((s) => s.pts));
    const impact = o.impact || [b.x + b.w / 2, b.y + b.h / 2];
    const tracks = shards.map((s) => {
      let dx = s.c[0] - impact[0], dy = s.c[1] - impact[1];
      const L = Math.hypot(dx, dy) || 1;
      const a = Math.atan2(dy / L, dx / L) + r.range(-spread, spread);
      const v0 = force * (1 - fall * s.d) * r.range(0.6, 1.25);
      let vx = Math.cos(a) * v0, vy = Math.sin(a) * v0 - lift * force * r.range(0.5, 1.1);
      let w = r.range(-1, 1) * spin * (0.5 + 0.8 * (1 - Math.min(s.area / 40000, 1))), x = 0, y = 0, ang = 0;
      const rad = Math.sqrt(s.area / Math.PI) * 0.55, zs = pop * r.range(0.3, 1);
      const xs = new Float32Array(steps), ys = new Float32Array(steps), as = new Float32Array(steps);
      for (let k = 0; k < steps; k++) {
        xs[k] = x; ys[k] = y; as[k] = ang;
        vy += g * dt;
        const damp = Math.max(0, 1 - drag * dt);
        vx *= damp; vy *= damp; w *= damp;
        x += vx * dt; y += vy * dt; ang += w * dt;
        if (floor !== null && s.c[1] + y + rad > floor) {
          y = floor - rad - s.c[1];
          if (vy > 0) vy = Math.abs(vy) > 60 ? -vy * bounce : 0;
          vx *= fric; w *= fric;
        }
      }
      return { xs, ys, as, delay: stagger * s.d, zs };
    });
    const fade = o.fade || null;
    const sim = {
      dur,
      pose(i, t) {
        const T = tracks[i];
        let lt = (o.reverse ? dur - t : t) - T.delay;
        lt = CC.clamp(lt, 0, dur);
        const f = lt / dt, k = Math.min(Math.floor(f), steps - 2), u = f - k;
        const x = CC.lerp(T.xs[k], T.xs[k + 1], u), y = CC.lerp(T.ys[k], T.ys[k + 1], u);
        const a = CC.lerp(T.as[k], T.as[k + 1], u);
        const s = 1 + T.zs * (1 - Math.exp(-3 * lt));
        const op = fade ? 1 - CC.seg(o.reverse ? dur - t : t, fade[0], fade[1]) : 1;
        return { x, y, r: a, s, o: op };
      },
      apply(els, t) {
        asEls(els).forEach((el, n) => {
          const i = el.dataset && el.dataset.shard !== undefined ? +el.dataset.shard : n, s = shards[i];
          if (!s) return;
          const p = sim.pose(i, t);
          el.setAttribute("transform", `translate(${(s.c[0] + p.x).toFixed(2)} ${(s.c[1] + p.y).toFixed(2)}) rotate(${p.r.toFixed(2)}) scale(${p.s.toFixed(4)})`);
          el.setAttribute("opacity", p.o.toFixed(3));
        });
      },
    };
    return sim;
  };

  CC.shatter = function (tl, els, shards, at, dur, o) {
    const sim = CC.fracture(shards, { ...(o || {}), dur });
    const list = asEls(els);
    sim.apply(list, 0);
    CC.drive(tl, at, dur, (t) => sim.apply(list, t));
    return sim;
  };

  // ------------------------------------------------------------------ cracks
  CC.crack = function (o) {
    o = o || {};
    const r = CC.rand(o.seed ?? 2), step = o.step ?? 22, jit = o.jitter ?? 0.35, forkP = o.fork ?? 0.12;
    const forkA = ((o.forkAngle ?? 38) * Math.PI) / 180, decay = o.decay ?? 0.55, maxD = o.depth ?? 3;
    const branches = [], queue = [{ p: o.from || [540, 960], a: ((o.angle ?? 90) * Math.PI) / 180, len: o.length ?? 600, start: 0, depth: 0 }];
    while (queue.length && branches.length < 200) {
      const q = queue.shift(), pts = [q.p];
      let p = q.p, a = q.a, walked = 0;
      while (walked < q.len) {
        a += r.range(-jit, jit) + (q.a - a) * 0.25;       // wander, pulled back toward the branch heading
        const s = Math.min(step * r.range(0.6, 1.3), q.len - walked);
        const np = [p[0] + Math.cos(a) * s, p[1] + Math.sin(a) * s];
        if (o.bounds && !CC.pointInPoly(np, o.bounds)) break;
        pts.push(np); p = np; walked += s;
        if (q.depth < maxD && walked < q.len * 0.85 && r() < forkP)
          queue.push({ p, a: a + r.sign() * forkA * r.range(0.6, 1.25), len: (q.len - walked) * decay + q.len * 0.1 * r(), start: q.start + walked, depth: q.depth + 1 });
      }
      if (pts.length > 1) {
        const cum = CC.polyLen(pts);
        branches.push({ pts, cum, len: cum[cum.length - 1], start: q.start, depth: q.depth });
      }
    }
    const total = branches.reduce((m, b) => Math.max(m, b.start + b.len), 0) || 1;
    return { branches, total };
  };

  CC.crackSvg = function (ck, o) {
    o = o || {};
    const w = o.width ?? 5, taper = o.taper ?? 0.62, cls = o.cls || "cc-crack";
    let s = "";
    ck.branches.forEach((b, i) => {
      const bw = w * Math.pow(taper, b.depth), d = CC.svgPath(b.pts), L = b.len.toFixed(1), gap = (b.len + 20).toFixed(1);
      const dash = `stroke-dasharray="${L} ${gap}" stroke-dashoffset="${L}"`;
      if (o.under) s += `<path class="${cls}-u" data-b="${i}" d="${d}" fill="none" stroke="${o.under}" stroke-width="${(bw * (o.underWidth ?? 2.2)).toFixed(2)}" stroke-linecap="round" stroke-linejoin="round" ${dash}/>`;
      s += `<path class="${cls}" data-b="${i}" d="${d}" fill="none" stroke="${o.stroke || "#ffffff"}" stroke-width="${bw.toFixed(2)}" stroke-linecap="round" stroke-linejoin="round" ${dash}/>`;
    });
    return s;
  };

  CC.crackSet = function (root, ck, u) {
    const lam = CC.clamp(u, 0, 1) * ck.total;
    root.querySelectorAll("[data-b]").forEach((el) => {
      const b = ck.branches[+el.dataset.b];
      if (!b) return;
      el.setAttribute("stroke-dashoffset", (b.len - CC.clamp(lam - b.start, 0, b.len)).toFixed(2));
    });
  };

  CC.crackGrow = function (tl, root, ck, at, dur, ease) {
    const proxy = { u: 0 };
    CC.crackSet(root, ck, 0);
    tl.fromTo(proxy, { u: 0 }, { u: 1, duration: dur ?? 0.8, ease: ease || "power2.in", immediateRender: false,
      onUpdate: () => CC.crackSet(root, ck, proxy.u) }, at);
  };

  CC.crackTip = function (ck, u) {
    const b = ck.branches[0];
    return CC.pointAt(b.pts, b.cum, CC.clamp(u, 0, 1) * ck.total);
  };
})();
