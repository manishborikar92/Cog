/* render/lib/rig.js: character rig toolkit for SVG puppets (paper cut-outs, blueprint figures, editorial
   prints). Mark parts in the SVG, then drive them on the timeline. Everything is keyed to timeline time.

   Markup convention (inside one <g class="cc-char" id="...">):
     .b-torso .b-head .b-arm-l .b-arm-r ...   bones; set a pivot with data-pivot="x y" (SVG user units)
     .eye (scaled for blinks), .pupil (moved for look-at)
     .mouth > .m-rest, .m-open, .m-round      mouth shapes; one visible at a time

     const c = CC.rig(charEl)                       applies pivots
     c.pose(tl, { ".b-arm-r": -35, ".b-head": 6 }, at, dur, ease)   bone rotations (deg)
     c.blink(tl, at)  /  c.autoBlink(tl, start, end, seed)   blink every 2.5-4 s
     c.look(tl, dx, dy, at, dur)                    pupils shift (px)
     c.breathe(tl, start, end, { amp: 0.015, period: 3.2 })   idle torso breath
     c.talk(tl, words)                              mouth shapes follow word times (round for o/u words)
     c.squash(tl, at, { amt: 0.12, dur: 0.4, part: ".b-torso" })   anticipation -> squash -> settle
     c.hop(tl, at, { height: 40, dur: 0.5 }) */
(function () {
  const CC = (window.CC = window.CC || {});

  CC.rig = function (root) {
    const q = (s) => root.querySelectorAll(s);
    root.querySelectorAll("[data-pivot]").forEach((el) => gsap.set(el, { svgOrigin: el.dataset.pivot }));
    const pivotOf = (el) => (el.dataset && el.dataset.pivot ? { svgOrigin: el.dataset.pivot } : { transformOrigin: "50% 50%" });
    const api = {
      pose(tl, map, at, dur, ease) {
        for (const [sel, deg] of Object.entries(map))
          q(sel).forEach((el) => tl.to(el, { rotation: deg, ...pivotOf(el), duration: dur ?? 0.35, ease: ease || "power2.inOut" }, at));
        return api;
      },
      blink(tl, at) {
        q(".eye").forEach((e) => {
          tl.to(e, { scaleY: 0.08, transformOrigin: "50% 50%", duration: 0.06, ease: "power2.in" }, at);
          tl.to(e, { scaleY: 1, transformOrigin: "50% 50%", duration: 0.09, ease: "power2.out" }, at + 0.07);
        });
        return api;
      },
      autoBlink(tl, start, end, seed) {
        const r = CC.rand(seed ?? CC.hash(root.id || "char"));
        for (let t = start + r.range(0.6, 1.6); t < end - 0.2; t += r.range(2.5, 4)) api.blink(tl, t);
        return api;
      },
      look(tl, dx, dy, at, dur) {
        const p = q(".pupil");
        if (p.length) tl.to(p, { x: dx, y: dy, duration: dur ?? 0.25, ease: "power2.out" }, at);
        return api;
      },
      breathe(tl, start, end, o) {
        o = o || {};
        const amp = o.amp ?? 0.015, per = o.period ?? 3.2, reps = Math.max(Math.floor((end - start) / per) * 2 - 1, 0);
        const el = q(o.part || ".b-torso");
        if (!el.length || reps < 1) return api;
        tl.fromTo(el, { scaleY: 1, transformOrigin: "50% 100%" },
          { scaleY: 1 + amp, transformOrigin: "50% 100%", duration: per / 2, ease: "sine.inOut", repeat: reps, yoyo: true }, start);
        return api;
      },
      talk(tl, words) {
        const shapes = { rest: q(".m-rest"), open: q(".m-open"), round: q(".m-round") };
        const show = (k, t) => {
          for (const [name, els] of Object.entries(shapes)) if (els.length) tl.set(els, { opacity: name === k ? 1 : 0 }, t);
        };
        show("rest", 0);
        words.forEach((w) => {
          show(/[ouw]/i.test(w.word) && shapes.round.length ? "round" : "open", w.start);
          show("rest", Math.max(w.end - 0.03, w.start + 0.06));
        });
        return api;
      },
      squash(tl, at, o) {
        o = o || {};
        const a = o.amt ?? 0.12, d = o.dur ?? 0.4, el = q(o.part || ".b-torso");
        if (!el.length) return api;
        tl.to(el, { scaleX: 1 - a * 0.5, scaleY: 1 + a * 0.6, transformOrigin: "50% 100%", duration: d * 0.25, ease: "power2.out" }, at);
        tl.to(el, { scaleX: 1 + a, scaleY: 1 - a, transformOrigin: "50% 100%", duration: d * 0.2, ease: "power2.in" }, at + d * 0.25);
        tl.to(el, { scaleX: 1, scaleY: 1, transformOrigin: "50% 100%", duration: d * 0.55, ease: CC.springEase({ zeta: 0.35, cycles: 2 }) }, at + d * 0.45);
        return api;
      },
      hop(tl, at, o) {
        o = o || {};
        const h = o.height ?? 40, d = o.dur ?? 0.5;
        api.squash(tl, at - 0.12, { amt: 0.08, dur: 0.3 });
        tl.to(root, { y: -h, duration: d / 2, ease: "power2.out" }, at);
        tl.to(root, { y: 0, duration: d / 2, ease: "power2.in" }, at + d / 2);
        api.squash(tl, at + d, { amt: 0.1, dur: 0.35 });
        return api;
      },
    };
    return api;
  };
})();
