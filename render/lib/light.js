/* render/lib/light.js: lighting and depth helpers built from SVG filters and gradients (deterministic, no
   canvas readback). Every colour, angle and strength comes from the caller; defaults are neutral white/black.
   Angles are in degrees on screen: 0 = light from the right, -90 = from above, -45 = from the upper right.

   Filters (each returns "url(#id)"; host is any element, the filter goes in a hidden <svg> inside it)
     CC.glow(host, { id, radius: 14, strength: 1.4, color: null, spread: 2 })   bloom on emissive shapes
     CC.rimLight(host, { id, angle: -45, width: 4, color: "#fff", opacity: 0.85, soft: 1.2 })   lit edge
     CC.shade(host, { id, angle: -45, elevation: 40, color: "#fff", strength: 1, ambient: 0.45, bevel: 10 })
                       soft 3D key-light shading of a flat shape (pillow / bevel lighting)
     CC.dropShadow(host, { id, dx: -6, dy: 14, blur: 10, color: "#000", opacity: 0.5 })
     CC.haze(host, { id, color: "#888", amount: 0.4 })      mixes a shape toward a haze colour (aerial depth)
   Shapes (each returns an SVG string)
     CC.contactShadow(cx, cy, w, { h, color: "#000", opacity: 0.55 })   soft occlusion where an object meets a floor
     CC.lightPool(cx, cy, rx, ry, { color: "#fff", opacity: 0.5, falloff: 0.6 })   radial pool of light or halo
     CC.lightWash(host, { id, from: [x, y], to: [x, y], color: "#fff", opacity: 0.6 }) -> "url(#id)" linear key gradient
   Depth and impact
     CC.depthOfField(layers, { focus: 1, blur: 5, maxBlur: 16, haze: null, hazeAmount: 0.55, host })
       layers: [{ el, depth }] as for CC.parallax (smaller depth = farther). Blurs by distance from focus and
       hazes the layers behind it. Returns { set(focus) }.
     CC.focusPull(tl, dof, at, dur, from, to, ease)   racks focus on the timeline
     CC.glowPulse(tl, glowUrl, at, dur, { from: 0, to: 2, ease })   animates a CC.glow strength
     CC.flash(tl, host, at, { color: "#fff", peak: 0.85, dur: 0.28, blend: "screen" })   impact flash overlay */
(function () {
  const CC = (window.CC = window.CC || {});
  const NS = "http://www.w3.org/2000/svg";
  const rad = (d) => (d * Math.PI) / 180;

  CC.defs = function (host) {
    let svg = host.querySelector(":scope > svg.cc-defs");
    if (!svg) {
      svg = document.createElementNS(NS, "svg");
      svg.setAttribute("class", "cc-defs");
      svg.setAttribute("width", "0");
      svg.setAttribute("height", "0");
      svg.style.position = "absolute";
      svg.innerHTML = "<defs></defs>";
      host.insertBefore(svg, host.firstChild);
    }
    return svg.querySelector("defs");
  };
  function addDef(host, markup) {
    const defs = CC.defs(host);
    defs.insertAdjacentHTML("beforeend", markup);
    return defs.lastElementChild;
  }
  const region = 'x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB"';

  CC.glow = function (host, o) {
    o = o || {};
    const id = o.id || CC.uid("cc-glow"), r = o.radius ?? 14, k = o.strength ?? 1.4, n = Math.max(1, o.spread ?? 2);
    const src = o.color ? `<feFlood flood-color="${o.color}"/><feComposite in2="SourceAlpha" operator="in" result="gc"/>` : "";
    const inName = o.color ? "gc" : "SourceGraphic";
    let blurs = "", merge = "";
    for (let i = 0; i < n; i++) {
      blurs += `<feGaussianBlur in="${inName}" stdDeviation="${(r * Math.pow(2.2, i)).toFixed(1)}" result="b${i}"/>`;
      merge += `<feMergeNode in="b${i}"/>`;
    }
    addDef(host, `<filter id="${id}" ${region}>${src}${blurs}<feMerge result="bl">${merge}</feMerge>
      <feComponentTransfer in="bl" result="bloom"><feFuncA class="cc-glow-k" type="linear" slope="${k}"/></feComponentTransfer>
      <feMerge><feMergeNode in="bloom"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`);
    return `url(#${id})`;
  };

  CC.rimLight = function (host, o) {
    o = o || {};
    const id = o.id || CC.uid("cc-rim"), a = rad(o.angle ?? -45), w = o.width ?? 4;
    const dx = (-Math.cos(a) * w).toFixed(2), dy = (-Math.sin(a) * w).toFixed(2);
    addDef(host, `<filter id="${id}" ${region}>
      <feOffset in="SourceAlpha" dx="${dx}" dy="${dy}" result="off"/>
      <feComposite in="SourceAlpha" in2="off" operator="out" result="edge"/>
      <feGaussianBlur in="edge" stdDeviation="${o.soft ?? 1.2}" result="eb"/>
      <feFlood flood-color="${o.color || "#ffffff"}" flood-opacity="${o.opacity ?? 0.85}"/>
      <feComposite in2="eb" operator="in" result="rc"/>
      <feComposite in="rc" in2="SourceAlpha" operator="in" result="rim"/>
      <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="rim"/></feMerge></filter>`);
    return `url(#${id})`;
  };

  CC.shade = function (host, o) {
    o = o || {};
    const id = o.id || CC.uid("cc-shade"), bevel = o.bevel ?? 10;
    addDef(host, `<filter id="${id}" ${region}>
      <feGaussianBlur in="SourceAlpha" stdDeviation="${bevel}" result="h"/>
      <feDiffuseLighting in="h" surfaceScale="${(bevel * 0.6).toFixed(1)}" diffuseConstant="1" lighting-color="${o.color || "#ffffff"}" result="lit">
        <feDistantLight azimuth="${o.angle ?? -45}" elevation="${o.elevation ?? 40}"/></feDiffuseLighting>
      <feComposite in="SourceGraphic" in2="lit" operator="arithmetic" k1="${o.strength ?? 1}" k2="${o.ambient ?? 0.45}" k3="0" k4="0" result="sh"/>
      <feComposite in="sh" in2="SourceAlpha" operator="in"/></filter>`);
    return `url(#${id})`;
  };

  CC.dropShadow = function (host, o) {
    o = o || {};
    const id = o.id || CC.uid("cc-drop");
    addDef(host, `<filter id="${id}" ${region}><feDropShadow dx="${o.dx ?? -6}" dy="${o.dy ?? 14}" stdDeviation="${o.blur ?? 10}"
      flood-color="${o.color || "#000000"}" flood-opacity="${o.opacity ?? 0.5}"/></filter>`);
    return `url(#${id})`;
  };

  CC.haze = function (host, o) {
    o = o || {};
    const id = o.id || CC.uid("cc-haze"), a = CC.clamp(o.amount ?? 0.4, 0, 1);
    addDef(host, `<filter id="${id}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
      <feFlood flood-color="${o.color || "#888888"}"/><feComposite in2="SourceAlpha" operator="in" result="hc"/>
      <feComposite in="SourceGraphic" in2="hc" operator="arithmetic" k1="0" k2="${(1 - a).toFixed(3)}" k3="${a.toFixed(3)}" k4="0"/></filter>`);
    return `url(#${id})`;
  };

  function radial(id, color, stops) {
    return `<radialGradient id="${id}" cx="0.5" cy="0.5" r="0.5">` +
      stops.map(([o, a]) => `<stop offset="${o}" stop-color="${color}" stop-opacity="${a.toFixed(3)}"/>`).join("") + `</radialGradient>`;
  }

  CC.contactShadow = function (cx, cy, w, o) {
    o = o || {};
    const id = CC.uid("cc-cs"), h = o.h ?? w * 0.16, c = o.color || "#000000", op = o.opacity ?? 0.55;
    return `<defs>${radial(id, c, [[0, op], [0.55, op * 0.45], [1, 0]])}${radial(id + "c", c, [[0, op * 1.2], [1, 0]])}</defs>` +
      `<ellipse cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" rx="${(w * 0.62).toFixed(1)}" ry="${(h * 0.9).toFixed(1)}" fill="url(#${id})"/>` +
      `<ellipse cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" rx="${(w * 0.4).toFixed(1)}" ry="${(h * 0.3).toFixed(1)}" fill="url(#${id}c)"/>`;
  };

  CC.lightPool = function (cx, cy, rx, ry, o) {
    o = o || {};
    const id = CC.uid("cc-pool"), op = o.opacity ?? 0.5, f = o.falloff ?? 0.6;
    return `<defs>${radial(id, o.color || "#ffffff", [[0, op], [f, op * 0.3], [1, 0]])}</defs>` +
      `<ellipse cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" rx="${rx.toFixed(1)}" ry="${(ry ?? rx).toFixed(1)}" fill="url(#${id})"/>`;
  };

  CC.lightWash = function (host, o) {
    o = o || {};
    const id = o.id || CC.uid("cc-wash"), [x1, y1] = o.from || [1080, 0], [x2, y2] = o.to || [0, 1920], c = o.color || "#ffffff";
    addDef(host, `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}">
      <stop offset="0" stop-color="${c}" stop-opacity="${o.opacity ?? 0.6}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></linearGradient>`);
    return `url(#${id})`;
  };

  CC.depthOfField = function (layers, o) {
    o = o || {};
    const per = o.blur ?? 5, maxB = o.maxBlur ?? 16;
    const hazes = layers.map((l) => {
      if (!o.haze) return "";
      const back = CC.clamp(((o.focus ?? 1) - l.depth) / (o.focus ?? 1), 0, 1);
      return back > 0.01 ? CC.haze(o.host || l.el.parentNode, { color: o.haze, amount: back * (o.hazeAmount ?? 0.55) }) + " " : "";
    });
    const api = {
      set(focus) {
        layers.forEach((l, i) => {
          const b = Math.min(maxB, Math.abs(l.depth - focus) * per);
          l.el.style.filter = (hazes[i] + (b > 0.05 ? `blur(${b.toFixed(2)}px)` : "")).trim() || "none";
        });
      },
    };
    api.set(o.focus ?? 1);
    return api;
  };

  CC.focusPull = function (tl, dof, at, dur, from, to, ease) {
    const proxy = { f: from };
    dof.set(from);
    tl.fromTo(proxy, { f: from }, { f: to, duration: dur, ease: ease || "power2.inOut", immediateRender: false,
      onUpdate: () => dof.set(proxy.f) }, at);
  };

  CC.glowPulse = function (tl, url, at, dur, o) {
    o = o || {};
    const id = String(url).replace(/^url\(#|\)$/g, "");
    const f = document.getElementById(id), k = f && f.querySelector(".cc-glow-k");
    if (!k) return;
    tl.fromTo(k, { attr: { slope: o.from ?? 0 } }, { attr: { slope: o.to ?? 2 }, duration: dur, ease: o.ease || "power2.out", immediateRender: false }, at);
  };

  CC.flash = function (tl, host, at, o) {
    o = o || {};
    const d = document.createElement("div");
    Object.assign(d.style, { position: "absolute", inset: "0", background: o.color || "#ffffff", opacity: "0",
      mixBlendMode: o.blend || "screen", pointerEvents: "none", zIndex: o.z ?? 900 });
    host.appendChild(d);
    const dur = o.dur ?? 0.28;
    tl.fromTo(d, { opacity: 0 }, { opacity: o.peak ?? 0.85, duration: 0.03, ease: "none", immediateRender: false }, at);
    tl.to(d, { opacity: 0, duration: dur, ease: "power2.out" }, at + 0.03);
    return d;
  };
})();
