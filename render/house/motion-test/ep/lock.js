/* ep/lock.js: the motion test's own drawings (a padlock and its pin-tumbler cutaway), in the house style.
   An episode keeps its subject drawings here; the stage, light, labels and moves come from the kit. */
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const EP = (window.EP = window.EP || {});
  const el = (tag, a, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in a) n.setAttribute(k, a[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  EP.el = el;
  EP.svg = (host) => el("svg", { viewBox: "0 0 1080 1920", width: 1080, height: 1920, style: "position:absolute;inset:0" }, host);

  const METAL = "#7b8496", METAL_LIGHT = "#b4bcc9", METAL_DARK = "#545c6d";

  // the padlock, resting on the stage floor (y 1080)
  EP.padlock = function (host, svg) {
    // drawn at 1:1, shown 1.2x about its foot (540, 1074) so the hero fills the frame
    const g = el("g", { class: "lock" }, el("g", { transform: "matrix(1.2 0 0 1.2 -108 -214.8)" }, svg));
    g.insertAdjacentHTML("beforeend", CC.contactShadow(540, 1074, 470, { h: 34, color: "#000", opacity: 0.6 }));
    const lit = CC.lit(host, { bevel: 16, strength: 1.05, ambient: 0.36 });
    const shackle = el("path", { d: "M 404 720 V 540 A 136 136 0 0 1 676 540 V 720", fill: "none", stroke: METAL_LIGHT,
      "stroke-width": 50, "stroke-linecap": "butt" }, el("g", { filter: lit }, g));
    const bodyG = el("g", { filter: lit }, g);
    el("rect", { x: 318, y: 690, width: 444, height: 384, rx: 52, fill: METAL }, bodyG);
    el("rect", { x: 318, y: 760, width: 444, height: 6, fill: METAL_DARK, opacity: 0.55 }, bodyG);
    el("rect", { x: 318, y: 1000, width: 444, height: 6, fill: METAL_DARK, opacity: 0.55 }, bodyG);
    const keyhole = el("path", { d: "M 540 838 m -32 0 a 32 32 0 1 1 64 0 a 32 32 0 0 1 -14 26 l 12 68 h -60 l 12 -68 a 32 32 0 0 1 -14 -26 z",
      fill: "#06090f" }, g);
    return { g, shackle, keyhole };
  };

  // the pin-tumbler cutaway: housing, plug, five pin stacks, springs, the shear line and the key
  EP.PINS = [260, 400, 540, 680, 820];
  EP.KEYPIN = [90, 130, 70, 110, 100];   // key-pin lengths (px)
  EP.SHEAR = 790;
  EP.cutaway = function (host, svg) {
    const g = el("g", { class: "cut" }, svg);
    const lit = CC.lit(host, { bevel: 6, strength: 0.7 });
    el("rect", { x: 120, y: 560, width: 840, height: 440, rx: 30, fill: "#151c2b", stroke: "#6f7789", "stroke-width": 3 }, g);
    el("rect", { x: 160, y: 790, width: 760, height: 196, rx: 18, fill: "#1b2336", stroke: "#6f7789", "stroke-width": 3 }, g);
    const pins = EP.PINS.map((x, i) => {
      el("rect", { x: x - 34, y: 596, width: 68, height: 388, rx: 8, fill: "#06090f", opacity: 0.85 }, g);
      const L = EP.KEYPIN[i], top = 960 - L;
      const stack = el("g", {}, g);
      const spring = el("path", { class: "cc-line", d: springPath(x, 604, top - 90), "stroke-width": 3 }, stack);
      const driver = el("rect", { x: x - 26, y: top - 90, width: 52, height: 90, rx: 10, fill: METAL_DARK }, el("g", { filter: lit }, stack));
      const keyPin = el("path", { d: `M ${x - 26} ${top + 8} q 0 -8 8 -8 h 36 q 8 0 8 8 V ${960 - 16} L ${x} 960 L ${x - 26} ${960 - 16} z`,
        fill: METAL_LIGHT }, el("g", { filter: lit }, stack));
      return { x, L, rise: top - EP.SHEAR, stack, spring, driver, keyPin };
    });
    const shear = el("line", { x1: 140, y1: EP.SHEAR, x2: 940, y2: EP.SHEAR, stroke: "#6f7789", "stroke-width": 4,
      "stroke-dasharray": "18 12" }, g);
    // the key: a blade whose cuts lift each pin exactly to the shear line
    let d = "M -760 984 L -760 972 ";
    EP.PINS.forEach((x, i) => { const yTop = 960 - pins[i].rise; d += `L ${x - 40} 972 L ${x} ${yTop} L ${x + 40} 972 `; });
    d += "L 900 972 L 930 978 L 900 984 Z";
    const key = el("path", { d, fill: "#d8cdb8" }, el("g", { filter: lit }, g));
    return { g, pins, shear, key };
  };

  function springPath(x, y0, y1) {
    const n = 7, h = (y1 - y0) / n;
    let d = `M ${x} ${y0}`;
    for (let i = 0; i < n; i++) d += ` L ${x + (i % 2 ? -18 : 18)} ${y0 + h * (i + 0.5)}`;
    return d + ` L ${x} ${y1}`;
  }
  EP.springPath = springPath;
})();
