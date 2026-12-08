/* render/lib/camera.js: a model-set camera. Moves are keyframes on a GSAP timeline; nothing reads the clock.
     CC.camera(tl, camEl, [{t:0, x:0, y:0, s:1, r:0}, {t:2.4, x:-40, s:1.12, ease:"power2.inOut"}])
     CC.parallax(tl, [{el, depth:0.4}, {el, depth:1}, {el, depth:1.4}], keys)  same keys; far moves less
     CC.kick(tl, el, at, { amp: 14, dur: 0.4, seed: 1 })  a deterministic impact shake that settles
   Keys: t (s, on this composition's clock), x/y (px), s (scale), r (deg), ease (into this key). */
(function () {
  const CC = (window.CC = window.CC || {});

  function run(tl, el, keys, depth) {
    const d = depth ?? 1;
    const k0 = keys[0];
    const val = (k, p) => ({
      x: (k.x || 0) * d, y: (k.y || 0) * d, scale: 1 + ((k.s ?? 1) - 1) * d, rotation: (k.r || 0) * Math.min(d, 1),
      transformOrigin: k.origin || "50% 50%",
    });
    tl.set(el, val(k0), k0.t || 0);
    for (let i = 1; i < keys.length; i++) {
      const a = keys[i - 1], b = keys[i];
      tl.to(el, { ...val(b), duration: b.t - a.t, ease: b.ease || "power2.inOut" }, a.t);
    }
  }

  CC.camera = (tl, el, keys) => run(tl, el, keys, 1);
  CC.parallax = (tl, layers, keys) => layers.forEach((l) => run(tl, l.el, keys, l.depth));

  // Apply kick to its own wrapper element (not the camera that carries the keyframes), so they don't fight.
  CC.kick = function (tl, el, at, o) {
    o = o || {};
    const amp = o.amp ?? 14, dur = o.dur ?? 0.4, r = CC.rand(o.seed ?? 1), n = 6;
    for (let i = 0; i < n; i++) {
      const fall = Math.pow(1 - i / n, 2);
      tl.to(el, { x: +(r.range(-0.4, 0.4) * amp * fall).toFixed(1), y: +(r.sign() * amp * fall).toFixed(1),
        duration: dur / n, ease: "sine.inOut" }, at + (i * dur) / n);
    }
    tl.to(el, { x: 0, y: 0, duration: dur / n, ease: "sine.out" }, at + dur);
  };
})();
