/* render/lib/camera.js: a model-set camera. Moves are keyframes on a GSAP timeline; nothing reads the clock.
     CC.camera(tl, camEl, [{t:0, x:0, y:0, s:1, r:0}, {t:2.4, x:-40, s:1.12, ease:"power2.inOut"}])
     CC.parallax(tl, [{el, depth:0.4}, {el, depth:1}, {el, depth:1.4}], keys)  same keys; far moves less
     CC.kick(tl, el, at, { amp: 14, dur: 0.4, seed: 1 })  a deterministic impact shake that settles
   Keys: t (s, on this composition's clock), x/y (px), s (scale), r (deg), ease (into this key).

   Moves (each adds tweens at `at` for `dur`; put each on its own wrapper element so moves never fight):
     CC.whip(tl, el, at, dur, { x: [0, -1300], y: [0, 0], blur: 48, ease: "expo.inOut" })
         fast pan with directional motion blur that peaks mid-move (SVG blur along the move)
     CC.whipCut(tl, outEl, inEl, at, dur, { dir: "left" | "right" | "up" | "down", dist: 1300, blur: 48 })
         whip pan from one shot to the next: both travel as one strip, blurred hardest mid-move
     CC.dollyZoom(tl, [{ el, z }], at, dur, { subject: 1, amount: 0.8, ease: "sine.inOut" })
         vertigo: the subject plane (z = subject) holds its size while nearer and farther planes stretch away
         (amount > 0 dollies back and zooms in, so the background looms; amount < 0 the opposite)
     CC.dive(tl, el, at, dur, { origin: [540, 960], scale: 7, blur: 12, fade: true, into: nextEl, intoFrom: 0.3 })
         push through a point in the frame and, optionally, land inside the next shot
     CC.stage3d(container, [{ el, z }], { perspective: 1400 })  places planes at CSS depth (size-compensated)
     CC.orbit(tl, container, at, dur, { from: -18, to: 18, tiltFrom: 0, tiltTo: 0, pivotZ: 0, ease: "sine.inOut" })
         swings the 3D stage around its pivot, so planes slide past each other with true perspective */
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

  // ------------------------------------------------------------------ moves
  const NS = "http://www.w3.org/2000/svg";
  let nf = 0;
  function blurFilter(el) {
    const host = el.parentNode || document.body, id = "cc-mblur-" + nf++;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("width", "0");
    svg.setAttribute("height", "0");
    svg.style.position = "absolute";
    svg.innerHTML = `<defs><filter id="${id}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="0 0"/></filter></defs>`;
    host.insertBefore(svg, host.firstChild);
    return { id, blur: svg.querySelector("feGaussianBlur") };
  }

  CC.whip = function (tl, el, at, dur, o) {
    o = o || {};
    const [x0, x1] = o.x || [0, -1300], [y0, y1] = o.y || [0, 0], b = o.blur ?? 48;
    const L = Math.hypot(x1 - x0, y1 - y0) || 1, bx = (Math.abs(x1 - x0) / L) * b, by = (Math.abs(y1 - y0) / L) * b;
    tl.fromTo(el, { x: x0, y: y0 }, { x: x1, y: y1, duration: dur, ease: o.ease || "expo.inOut", immediateRender: false }, at);
    if (b > 0) {
      const f = blurFilter(el);
      tl.set(el, { filter: `url(#${f.id})` }, at);
      tl.fromTo(f.blur, { attr: { stdDeviation: "0 0" } }, { attr: { stdDeviation: `${bx.toFixed(1)} ${by.toFixed(1)}` }, duration: dur / 2, ease: "power2.in", immediateRender: false }, at);
      tl.to(f.blur, { attr: { stdDeviation: "0 0" }, duration: dur / 2, ease: "power2.out" }, at + dur / 2);
      tl.set(el, { filter: "none" }, at + dur);
    }
  };

  CC.whipCut = function (tl, outEl, inEl, at, dur, o) {
    o = o || {};
    const d = o.dist ?? 1300, dir = o.dir || "left", ease = o.ease || "expo.inOut";
    const v = { left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] }[dir] || [-1, 0];
    // one continuous strip: both shots travel together, blurred hardest at the fast middle of the move
    tl.set(inEl, { autoAlpha: 0 }, 0);
    tl.set(inEl, { autoAlpha: 1 }, at);
    tl.set(outEl, { autoAlpha: 0 }, at + dur);
    CC.whip(tl, outEl, at, dur, { x: [0, v[0] * d], y: [0, v[1] * d], blur: o.blur, ease });
    CC.whip(tl, inEl, at, dur, { x: [-v[0] * d, 0], y: [-v[1] * d, 0], blur: o.blur, ease });
  };

  CC.dollyZoom = function (tl, layers, at, dur, o) {
    o = o || {};
    const zs = o.subject ?? 1, D = (o.amount ?? 0.8) * zs, ease = gsap.parseEase(o.ease || "sine.inOut");
    layers.forEach((l) => gsap.set(l.el, { transformOrigin: o.origin || "50% 50%" }));
    const apply = (u) => {
      const d = D * ease(u);
      layers.forEach((l) => gsap.set(l.el, { scale: ((zs + d) / zs) * (l.z / Math.max(l.z + d, 0.05)) }));
    };
    apply(0);
    const proxy = { u: 0 };
    tl.fromTo(proxy, { u: 0 }, { u: 1, duration: dur, ease: "none", immediateRender: false, onUpdate: () => apply(proxy.u) }, at);
  };

  CC.dive = function (tl, el, at, dur, o) {
    o = o || {};
    const [ox, oy] = o.origin || [540, 960], s = o.scale ?? 7, b = o.blur ?? 12, origin = `${ox}px ${oy}px`;
    const outDur = o.into ? dur * 0.6 : dur;
    tl.fromTo(el, { scale: 1, transformOrigin: origin, filter: "blur(0px)" },
      { scale: s, filter: `blur(${b}px)`, duration: outDur, ease: o.ease || "power3.in", immediateRender: false }, at);
    if (o.fade !== false) tl.fromTo(el, { opacity: 1 }, { opacity: 0, duration: outDur * 0.35, ease: "none", immediateRender: false }, at + outDur * 0.65);
    if (o.into) {
      const t1 = at + dur * 0.4;
      tl.set(o.into, { opacity: 0 }, 0);
      tl.fromTo(o.into, { scale: o.intoFrom ?? 0.3, opacity: 0, transformOrigin: origin, filter: `blur(${b}px)` },
        { scale: 1, opacity: 1, filter: "blur(0px)", duration: dur - dur * 0.4, ease: o.intoEase || "power3.out", immediateRender: false }, t1);
    }
  };

  CC.stage3d = function (container, layers, o) {
    o = o || {};
    const p = o.perspective ?? 1400, parent = container.parentNode;
    if (parent) Object.assign(parent.style, { perspective: p + "px", perspectiveOrigin: o.perspectiveOrigin || "50% 50%" });
    container.style.transformStyle = "preserve-3d";
    layers.forEach((l) => gsap.set(l.el, { z: l.z, scale: o.compensate === false ? 1 : (p - l.z) / p, transformOrigin: "50% 50%" }));
    return { perspective: p, layers };
  };

  CC.orbit = function (tl, container, at, dur, o) {
    o = o || {};
    const origin = `50% 50% ${o.pivotZ ?? 0}`;
    tl.fromTo(container, { rotationY: o.from ?? -18, rotationX: o.tiltFrom ?? 0, transformOrigin: origin },
      { rotationY: o.to ?? 18, rotationX: o.tiltTo ?? 0, transformOrigin: origin, duration: dur, ease: o.ease || "sine.inOut", immediateRender: false }, at);
  };
})();
