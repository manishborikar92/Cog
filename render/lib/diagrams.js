/* render/lib/diagrams.js: explanatory linework.
     CC.drawOn(tl, pathEl, at, dur, ease)            stroke draws itself on (dash offset)
     CC.flowAlong(tl, pathEl, dots, at, dur, { loops: 2, stagger: 0.15 })   dots travel along a path
     CC.callout(tl, leaderEl, labelEl, at)          leader line draws, then the label lands (blur in)
     CC.labelIn(tl, el, at)                          per-word blur-in, then dead still (house text entrance) */
(function () {
  const CC = (window.CC = window.CC || {});

  CC.drawOn = function (tl, path, at, dur, ease) {
    const L = path.getTotalLength();
    path.style.strokeDasharray = L + " " + L;
    tl.fromTo(path, { strokeDashoffset: L }, { strokeDashoffset: 0, duration: dur ?? 0.8, ease: ease || "power2.inOut" }, at);
  };

  CC.flowAlong = function (tl, path, dots, at, dur, o) {
    o = o || {};
    const L = path.getTotalLength(), loops = o.loops ?? 1, stg = o.stagger ?? 0.12;
    const place = (dot, u) => {
      const pt = path.getPointAtLength(((u % 1) + 1) % 1 * L);
      dot.setAttribute("cx", pt.x.toFixed(1));
      dot.setAttribute("cy", pt.y.toFixed(1));
    };
    const proxy = { u: 0 };
    dots.forEach((d, i) => place(d, -i * stg));
    tl.fromTo(proxy, { u: 0 }, { u: loops, duration: dur, ease: o.ease || "none", immediateRender: false,
      onUpdate: () => dots.forEach((d, i) => place(d, proxy.u - i * stg)) }, at);
  };

  CC.labelIn = function (tl, el, at) {
    if (!el.dataset.split) {
      el.innerHTML = el.textContent.split(/(\s+)/).map((w) => (/\s/.test(w) ? w : `<span style="display:inline-block">${w}</span>`)).join("");
      el.dataset.split = "1";
    }
    tl.fromTo(el.querySelectorAll("span"), { opacity: 0, filter: "blur(6px)" },
      { opacity: 1, filter: "blur(0px)", duration: 0.13, stagger: 0.067, ease: "power2.out" }, at);
  };

  CC.callout = function (tl, leader, label, at) {
    CC.drawOn(tl, leader, at, 0.35, "power2.out");
    CC.labelIn(tl, label, at + 0.25);
  };
})();
