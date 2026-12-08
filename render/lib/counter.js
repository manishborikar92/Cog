/* render/lib/counter.js: a number that counts on the timeline.
     CC.counter(tl, el, { from: 0, to: 120, at: 1.2, dur: 1.4, decimals: 0, prefix: "", suffix: " psi",
                          ease: "power2.out", sep: "," })
   The value is written on every seek from a tweened proxy, so any frame shows the right number. */
(function () {
  const CC = (window.CC = window.CC || {});
  CC.counter = function (tl, el, o) {
    const d = o.decimals ?? 0, proxy = { v: o.from ?? 0 };
    const fmt = (v) => {
      let s = Number(v).toFixed(d);
      if (o.sep !== "") s = s.replace(/\B(?=(\d{3})+(?!\d))/g, o.sep ?? ",");
      return (o.prefix || "") + s + (o.suffix || "");
    };
    el.textContent = fmt(proxy.v);
    tl.fromTo(proxy, { v: o.from ?? 0 }, { v: o.to, duration: o.dur ?? 1, ease: o.ease || "power2.out",
      immediateRender: false, onUpdate: () => (el.textContent = fmt(proxy.v)) }, o.at ?? 0);
  };
})();
