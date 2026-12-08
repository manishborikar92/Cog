/* render/lib/particles.js: seeded particles drawn as a pure function of time (seek-safe).
     const p = CC.particles(canvas, { seed: 3, count: 60, area: [x, y, w, h], vel: [vx, vy], spread: 40,
                                      gravity: 0, size: [2, 5], color: "#38bdf8", life: 1.6, wrap: true });
     CC.drive(tl, at, dur, (t) => p.draw(t));    // draws at local time t on every seek
   Each particle's position is p0 + v*t + g*t^2/2 (wrapping inside the area), so any frame can be drawn
   without the frames before it. Use particles only where they carry meaning (air, fuel, signal). */
(function () {
  const CC = (window.CC = window.CC || {});

  CC.drive = function (tl, at, dur, fn) {
    const proxy = { t: 0 };
    tl.fromTo(proxy, { t: 0 }, { t: dur, duration: dur, ease: "none", immediateRender: false,
      onUpdate: () => fn(proxy.t) }, at);
  };

  CC.particles = function (canvas, o) {
    o = o || {};
    const ctx = canvas.getContext("2d");
    const r = CC.rand(o.seed ?? 1);
    const [ax, ay, aw, ah] = o.area || [0, 0, canvas.width, canvas.height];
    const [vx, vy] = o.vel || [0, -60];
    const spread = o.spread ?? 30, g = o.gravity ?? 0, life = o.life ?? 0;
    const [s0, s1] = o.size || [2, 5];
    const ps = Array.from({ length: o.count ?? 50 }, () => ({
      x: ax + r() * aw, y: ay + r() * ah, vx: vx + r.range(-spread, spread), vy: vy + r.range(-spread, spread),
      s: r.range(s0, s1), ph: r() * (life || 1), a: r.range(0.55, 1),
    }));
    const mod = (v, a, w) => a + ((((v - a) % w) + w) % w);
    return {
      draw(t) {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = o.color || "#f8fafc";
        for (const p of ps) {
          const tt = life ? (t + p.ph) % life : t;
          let x = p.x + p.vx * tt, y = p.y + p.vy * tt + 0.5 * g * tt * tt;
          if (o.wrap !== false) { x = mod(x, ax, aw); y = mod(y, ay, ah); }
          const fade = life ? Math.sin(Math.PI * (tt / life)) : 1;
          ctx.globalAlpha = p.a * fade;
          ctx.beginPath();
          ctx.arc(x, y, p.s, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      },
    };
  };
})();
