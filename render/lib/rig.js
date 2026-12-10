/* render/lib/rig.js: character rig toolkit for SVG puppets (paper cut-outs, blueprint figures, editorial
   prints). Mark parts in the SVG, then drive them on the timeline. Everything is keyed to timeline time.

   Markup convention (inside one <g class="cc-char" id="...">):
     .b-torso .b-head .b-arm-l .b-arm-r ...   bones; set a pivot with data-pivot="x y" (SVG user units)
     .eye (scaled for blinks), .pupil (moved for look-at)
     .mouth > .m-rest, .m-open, .m-round      mouth shapes; one visible at a time (add any .m-<name>, e.g. .m-smile)
     .brow-l .brow-r, .lid-l .lid-r, .cheek   optional face parts for expressions (lids: upper eyelids drawn over
                                              the eyes, closed at scaleY 1, open at 0; cheeks: blush, opacity)

     const c = CC.rig(charEl)                       applies pivots
     c.pose(tl, { ".b-arm-r": -35, ".b-head": 6 }, at, dur, ease)   bone rotations (deg)
     c.blink(tl, at)  /  c.autoBlink(tl, start, end, seed)   blink every 2.5-4 s
     c.look(tl, dx, dy, at, dur)                    pupils shift (px)
     c.breathe(tl, start, end, { amp: 0.015, period: 3.2 })   idle torso breath
     c.talk(tl, words)                              mouth shapes follow word times (round for o/u words)
     c.squash(tl, at, { amt: 0.12, dur: 0.4, part: ".b-torso" })   anticipation -> squash -> settle
     c.hop(tl, at, { height: 40, dur: 0.5 })

   Expressions (a technique, not a look: the episode draws the face and may define its own expressions):
     c.expressions({ awed: { ".brow-l": { y: -10, rotation: 6 }, ".brow-r": { y: -10, rotation: -6 },
                             ".lid-l": { scaleY: 0 }, mouth: "round", pupils: [0, -3] } })   add or override
     c.express(tl, "surprised", at, dur, ease)      tween every face part to the expression (parts it doesn't name
                                                    go back to rest); the mouth switches to .m-<mouth> if drawn
     c.react(tl, "surprised", at, { hold: 0.8, back: "neutral" })   anticipation, overshoot, hold, return
   Built in, as relative offsets on the markup above: neutral, happy, surprised, worried, angry, sceptical,
   determined. Call express/react in time order, and before talk(), so the mouth rests in the expression's
   shape between words. Everything is scheduled with explicit from/to values, so seeking stays deterministic. */
(function () {
  const CC = (window.CC = window.CC || {});

  // Relative offsets on the face markup; the episode's drawing decides how they look. Units: SVG px and degrees.
  const EXPRESSIONS = {
    neutral: {},
    happy: { ".brow-l": { y: -3 }, ".brow-r": { y: -3 }, ".lid-l": { scaleY: 0.25 }, ".lid-r": { scaleY: 0.25 },
             ".cheek": { opacity: 1 }, mouth: "smile", ".b-head": { rotation: 3 } },
    surprised: { ".brow-l": { y: -9 }, ".brow-r": { y: -9 }, mouth: "round", pupils: [0, -2], ".b-head": { y: -4 } },
    worried: { ".brow-l": { y: -4, rotation: -14 }, ".brow-r": { y: -4, rotation: 14 }, ".lid-l": { scaleY: 0.15 },
               ".lid-r": { scaleY: 0.15 }, mouth: "frown", pupils: [0, 1], ".b-head": { rotation: -4 } },
    angry: { ".brow-l": { y: 3, rotation: 16 }, ".brow-r": { y: 3, rotation: -16 }, ".lid-l": { scaleY: 0.35 },
             ".lid-r": { scaleY: 0.35 }, mouth: "frown", ".b-head": { y: 3 } },
    sceptical: { ".brow-l": { y: -7, rotation: -6 }, ".brow-r": { y: 2, rotation: 8 }, ".lid-r": { scaleY: 0.3 },
                 mouth: "flat", pupils: [-2, 0], ".b-head": { rotation: -6 } },
    determined: { ".brow-l": { y: 2, rotation: 8 }, ".brow-r": { y: 2, rotation: -8 }, ".lid-l": { scaleY: 0.2 },
                  ".lid-r": { scaleY: 0.2 }, mouth: "flat", ".b-head": { rotation: 2, y: 2 } },
  };
  const REST = { x: 0, y: 0, rotation: 0, scaleX: 1, scaleY: 1 };

  CC.rig = function (root) {
    const q = (s) => root.querySelectorAll(s);
    const table = Object.assign({}, EXPRESSIONS);
    const mouthTimes = []; // [{ at, shape }] in call order, read by talk()
    let current = "neutral";
    const restOf = (sel, prop) => (prop === "opacity" ? (/cheek/.test(sel) ? 0 : 1) : prop === "scaleY" && /lid/.test(sel) ? 0 : REST[prop] ?? 0);
    const partsOf = () => {
      const sels = new Set();
      for (const ex of Object.values(table)) for (const k of Object.keys(ex)) if (k !== "mouth" && k !== "pupils") sels.add(k);
      return [...sels];
    };
    const propsOf = (sel) => {
      const props = new Set();
      for (const ex of Object.values(table)) if (ex[sel]) Object.keys(ex[sel]).forEach((k) => props.add(k));
      return [...props];
    };
    const stateOf = (name, sel) => {
      const ex = table[name] || {}, out = {};
      for (const prop of propsOf(sel)) out[prop] = ex[sel] && prop in ex[sel] ? ex[sel][prop] : restOf(sel, prop);
      return out;
    };
    root.querySelectorAll("[data-pivot]").forEach((el) => gsap.set(el, { svgOrigin: el.dataset.pivot }));
    const pivotOf = (el) => (el.dataset && el.dataset.pivot ? { svgOrigin: el.dataset.pivot } : { transformOrigin: "50% 50%" });
    const mouthShapes = () => {
      const out = {};
      q(".mouth > *").forEach((el) => {
        for (const c of el.classList) if (c.startsWith("m-")) (out[c.slice(2)] = out[c.slice(2)] || []).push(el);
      });
      return out;
    };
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
        const shapes = mouthShapes();
        const restAt = (t) => {
          let r = "rest";
          for (const m of mouthTimes) if (m.at <= t && shapes[m.shape]) r = m.shape;
          return r;
        };
        const show = (k, t) => {
          for (const [name, els] of Object.entries(shapes)) if (els.length) tl.set(els, { opacity: name === k ? 1 : 0 }, t);
        };
        show(restAt(0), 0);
        words.forEach((w) => {
          show(/[ouw]/i.test(w.word) && shapes.round ? "round" : "open", w.start);
          const back = Math.max(w.end - 0.03, w.start + 0.06);
          show(restAt(back), back);
        });
        return api;
      },
      expressions(map) {
        Object.assign(table, map || {});
        return api;
      },
      express(tl, name, at, dur, ease) {
        if (!table[name]) throw new Error(`CC.rig: unknown expression '${name}' (define it with c.expressions)`);
        const d = dur ?? 0.25, e = ease || "power2.out", from = current;
        for (const sel of partsOf()) {
          const els = q(sel);
          if (!els.length) continue;
          const origin = /lid/.test(sel) ? "50% 0%" : "50% 50%";
          const pivot = els[0].dataset && els[0].dataset.pivot ? { svgOrigin: els[0].dataset.pivot } : { transformOrigin: origin };
          tl.fromTo(els, { ...stateOf(from, sel), ...pivot }, { ...stateOf(name, sel), ...pivot, duration: d, ease: e, immediateRender: false }, at);
        }
        const pf = (table[from] || {}).pupils || [0, 0], pt = (table[name] || {}).pupils || [0, 0], p = q(".pupil");
        if (p.length && (pf[0] !== pt[0] || pf[1] !== pt[1]))
          tl.fromTo(p, { x: pf[0], y: pf[1] }, { x: pt[0], y: pt[1], duration: d, ease: e, immediateRender: false }, at);
        const shapes = mouthShapes(), want = table[name].mouth && shapes[table[name].mouth] ? table[name].mouth : "rest";
        for (const [k, els] of Object.entries(shapes)) if (els.length) tl.set(els, { opacity: k === want ? 1 : 0 }, at + d * 0.4);
        mouthTimes.push({ at: at + d * 0.4, shape: want });
        current = name;
        return api;
      },
      react(tl, name, at, o) {
        o = o || {};
        const back = o.back ?? "neutral", hold = o.hold ?? 0.8;
        if (q(".b-head").length) api.squash(tl, at - 0.08, { amt: 0.05, dur: 0.3, part: ".b-head" });
        api.express(tl, name, at, o.dur ?? 0.16, "back.out(2.2)");
        if (back) api.express(tl, back, at + (o.dur ?? 0.16) + hold, 0.35, "power2.inOut");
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
