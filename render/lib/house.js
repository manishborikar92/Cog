/* render/lib/house.js: the house style's building blocks (docs/creative/creative-bible.md, section 4).
   Every Short is built from these, so the channel looks like one channel. They read the house tokens from
   tokens.css (--ink-*, --paper*, --key, --rim, --signal, --accent) and draw nothing that depends on the clock.
   Needs rand.js, particles.js (CC.drive, CC.particles), light.js, diagrams.js, camera.js.

     const st = CC.stage(host, { pool: [540, 880, 560, 700], floor: 1250, dust: 36, seed: 3 })
         the lit set: an ink ground, a warm key-light pool behind the subject, a floor plane with its own
         pool of light, and slow dust in the key light. st.drive(tl, 0, dur) animates the dust.
     el.style.filter = CC.lit(host, { bevel: 12 })
         house lighting on a flat SVG shape: warm key from the upper left, cool rim on the right edge
     CC.drift(tl, camWrap, dur, { push: 0.03, amp: 7, seed: 1 })
         the living camera: a slow push plus a seeded handheld drift. Use its own wrapper element.
     CC.flag(tl, svg, { cx, cy, r, at, off })
         the accent ring that flags the part being named, on the word: draws on, throws a ghost ring, breathes
     CC.tag(tl, el, at, { off })      <div class="cc-tag"><i></i><span>SHACKLE</span></div>
         the house label: an accent tick grows, then the words blur in
     CC.isolate(tl, els, at, { to: 0.22, dur: 0.4, back })
         everything but the subject steps back (dims), so the eye and any label land on the subject
     CC.fault(tl, { host, cam, at })
         what goes wrong: a signal-red flash and a hit on the camera
     CC.tok("--accent")               a house token's value (filters need literal colours) */
(function () {
  const CC = (window.CC = window.CC || {});
  const NS = "http://www.w3.org/2000/svg";

  CC.tok = function (name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  };

  CC.stage = function (host, o) {
    o = o || {};
    const [px, py, prx, pry] = o.pool || [540, 880, 560, 700];
    const floor = o.floor ?? 1250;
    const key = CC.tok("--key", "#ffdca4");
    const wrap = document.createElement("div");
    wrap.className = "cc-stage";
    wrap.innerHTML = `
      <div class="cc-stage-ground" style="--pool-x:${px}px;--pool-y:${py}px;--pool-rx:${prx}px;--pool-ry:${pry}px"></div>
      <svg class="cc-stage-floor" viewBox="0 0 1080 1920" width="1080" height="1920">
        <defs><linearGradient id="cc-floor-g" x1="0" y1="${floor}" x2="0" y2="1920" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="${CC.tok("--ink-2", "#151c2b")}"/>
          <stop offset="1" stop-color="${CC.tok("--ink-0", "#06090f")}"/></linearGradient>
          <linearGradient id="cc-horizon-g" x1="0" x2="1080" y1="0" y2="0" gradientUnits="userSpaceOnUse">
          <stop offset="0" stop-color="${key}" stop-opacity="0"/><stop offset="0.5" stop-color="${key}" stop-opacity="0.22"/>
          <stop offset="1" stop-color="${key}" stop-opacity="0"/></linearGradient></defs>
        <rect x="0" y="${floor}" width="1080" height="${1920 - floor}" fill="url(#cc-floor-g)"/>
        <rect x="0" y="${floor - 1}" width="1080" height="2" fill="url(#cc-horizon-g)"/>
        ${CC.lightPool(px, floor + 60, prx * 0.8, 120, { color: key, opacity: 0.2, falloff: 0.7 })}
      </svg>
      <canvas class="cc-stage-dust" width="1080" height="1920"></canvas>`;
    host.insertBefore(wrap, host.firstChild);
    const cv = wrap.querySelector("canvas");
    const dust = o.dust === 0 ? null : CC.particles(cv, {
      seed: o.seed ?? 3, count: o.dust ?? 36, area: [px - prx, py - pry, prx * 2, pry * 2], vel: [5, -9], spread: 5,
      size: [1, 2.6], color: key, life: 7,
    });
    return {
      el: wrap,
      drive(tl, at, dur) { if (dust) CC.drive(tl, at, dur, (t) => dust.draw(t)); },
    };
  };

  CC.lit = function (host, o) {
    o = o || {};
    const shade = CC.shade(host, { angle: o.angle ?? -135, elevation: 42, color: CC.tok("--key", "#ffdca4"),
      strength: o.strength ?? 0.9, ambient: o.ambient ?? 0.5, bevel: o.bevel ?? 12 });
    const rim = CC.rimLight(host, { angle: o.rimAngle ?? -10, width: o.rimWidth ?? 3,
      color: CC.tok("--rim", "#93c6ff"), opacity: o.rimOpacity ?? 0.9, soft: 1.1 });
    return `${shade} ${rim}`;
  };

  CC.drift = function (tl, el, dur, o) {
    o = o || {};
    const amp = o.amp ?? 7, seed = o.seed ?? 1, s0 = o.from ?? 1, s1 = s0 + (o.push ?? 0.03);
    CC.drive(tl, o.at ?? 0, dur, (t) => {
      const u = t / dur;
      gsap.set(el, {
        x: +(CC.noise1(t * 0.35, seed) * amp).toFixed(2),
        y: +(CC.noise1(t * 0.28, seed + 17) * amp * 0.8).toFixed(2),
        rotation: +(CC.noise1(t * 0.2, seed + 41) * 0.25).toFixed(3),
        scale: +(s0 + (s1 - s0) * (u * u * (3 - 2 * u))).toFixed(4),
      });
    });
  };

  CC.flag = function (tl, svg, o) {
    const { cx, cy, r, at } = o;
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "cc-flag");
    g.innerHTML = `<circle class="cc-flag-ghost" cx="${cx}" cy="${cy}" r="${r}"/>
      <circle class="cc-flag-ring" cx="${cx}" cy="${cy}" r="${r}" transform="rotate(-90 ${cx} ${cy})"/>`;
    svg.appendChild(g);
    const ring = g.querySelector(".cc-flag-ring"), ghost = g.querySelector(".cc-flag-ghost");
    const len = 2 * Math.PI * r;
    ring.style.strokeDasharray = `${len}`;
    tl.fromTo(ring, { strokeDashoffset: len, opacity: 1 }, { strokeDashoffset: 0, duration: 0.34, ease: "power2.out", immediateRender: true }, at);
    tl.set(ghost, { opacity: 0 }, 0);
    tl.fromTo(ghost, { attr: { r }, opacity: 0.7 }, { attr: { r: r * 1.55 }, opacity: 0, duration: 0.6, ease: "power2.out",
      immediateRender: false }, at + 0.22);
    tl.to(g, { scale: 1.035, svgOrigin: `${cx} ${cy}`, duration: 0.6, ease: "sine.inOut", yoyo: true, repeat: 3 }, at + 0.4);
    if (o.off != null) tl.to(ring, { opacity: 0, duration: 0.22, ease: "power1.in" }, o.off);
    return g;
  };

  CC.tag = function (tl, el, at, o) {
    o = o || {};
    const tick = el.querySelector("i"), text = el.querySelector("span");
    if (tick) tl.fromTo(tick, { scaleY: 0 }, { scaleY: 1, duration: 0.22, ease: "power3.out", immediateRender: true }, at);
    if (text) CC.labelIn(tl, text, at + 0.12);
    if (o.off != null) tl.to(el, { opacity: 0, x: -12, duration: 0.2, ease: "power1.in" }, o.off);
  };

  CC.isolate = function (tl, els, at, o) {
    o = o || {};
    tl.to(els, { opacity: o.to ?? 0.22, duration: o.dur ?? 0.4, ease: "power2.inOut" }, at);
    if (o.back != null) tl.to(els, { opacity: 1, duration: o.dur ?? 0.4, ease: "power2.inOut" }, o.back);
  };

  CC.fault = function (tl, o) {
    CC.flash(tl, o.host, o.at, { color: CC.tok("--signal", "#ff5b4f"), peak: o.peak ?? 0.32, dur: o.dur ?? 0.5, blend: "screen" });
    if (o.cam) CC.kick(tl, o.cam, o.at, { amp: o.amp ?? 12, dur: 0.42, seed: o.seed ?? 5 });
  };
})();
