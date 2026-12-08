/* render/lib/springs.js: physical motion without simulation state (every value is a function of time).
     ease: CC.springEase({ zeta: 0.45, cycles: 2.5 })  -> GSAP ease: overshoots and settles at 1
     CC.spring(t, { zeta, omega })                     -> damped step response at time t (s)
     CC.gearPath(cx, cy, teeth, rOuter, rInner, tooth) -> SVG path "d" for a gear outline
     CC.gearTrain(tl, [{el, teeth}], at, dur, turns, ease) rotates meshed gears with correct ratios */
(function () {
  const CC = (window.CC = window.CC || {});

  CC.spring = function (t, o) {
    const z = (o && o.zeta) ?? 0.4, w = (o && o.omega) ?? 14;
    if (t <= 0) return 0;
    if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t);
    const wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + ((z * w) / wd) * Math.sin(wd * t));
  };

  CC.springEase = function (o) {
    const z = (o && o.zeta) ?? 0.45, cycles = (o && o.cycles) ?? 2.5;
    const w = (2 * Math.PI * cycles) / Math.sqrt(Math.max(1 - z * z, 0.05));
    const end = CC.spring(1, { zeta: z, omega: w });
    return (p) => (p >= 1 ? 1 : CC.spring(p, { zeta: z, omega: w }) / end);
  };

  CC.gearPath = function (cx, cy, teeth, rOut, rIn, tooth) {
    tooth = tooth ?? 0.5; // fraction of each pitch taken by the tooth top
    const step = (2 * Math.PI) / teeth, pts = [];
    for (let i = 0; i < teeth; i++) {
      const a0 = i * step, top = step * tooth, flank = step * (1 - tooth) * 0.25;
      const seq = [[a0, rIn], [a0 + flank, rOut], [a0 + flank + top, rOut], [a0 + 2 * flank + top, rIn]];
      for (const [a, r] of seq) pts.push([cx + r * Math.cos(a - Math.PI / 2), cy + r * Math.sin(a - Math.PI / 2)]);
    }
    return "M" + pts.map((p) => p[0].toFixed(2) + " " + p[1].toFixed(2)).join(" L") + " Z";
  };

  CC.gearTrain = function (tl, gears, at, dur, turns, ease) {
    const base = gears[0].teeth;
    gears.forEach((g, i) => {
      const dir = i % 2 ? -1 : 1;
      tl.to(g.el, { rotation: "+=" + dir * 360 * turns * (base / g.teeth), duration: dur, ease: ease || "none",
        svgOrigin: g.origin || undefined, transformOrigin: g.origin ? undefined : "50% 50%" }, at);
    });
  };
})();
