/* render/lib/gear-iris.js: the signature transition (docs/creative/brand-core.md#signature-transition-the-gear-iris).
   Once per Short, at the twist. An eight-tooth gear-shaped aperture closes onto a point, holds, and opens on
   the reveal. It is a movement, never a logo. Pair it with the reveal_hit cue in 05_audio/cues.json: the
   impact lands at `at` (the moment the iris is fully closed).

     CC.gearIris(tl, hostEl, at, { cx: 540, cy: 960, close: 0.35, hold: 0.08, open: 0.5,
                                   fill: "var(--navy)", rim: "var(--brass)", teeth: 8 })
   `at` is the impact time on this composition's clock; the close starts at at - close. */
(function () {
  const CC = (window.CC = window.CC || {});
  const NS = "http://www.w3.org/2000/svg";
  let n = 0;

  CC.gearIris = function (tl, host, at, o) {
    o = o || {};
    const cx = o.cx ?? 540, cy = o.cy ?? 960, teeth = o.teeth ?? 8;
    const close = o.close ?? 0.35, hold = o.hold ?? 0.08, open = o.open ?? 0.5;
    const id = "cc-iris-" + n++;
    const R = 2300; // large enough that the open aperture clears every corner of 1080x1920 from any centre
    const d = CC.gearPath(0, 0, teeth, 100, 78, 0.46);
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 1080 1920");
    Object.assign(svg.style, { position: "absolute", inset: "0", width: "1080px", height: "1920px",
      pointerEvents: "none", zIndex: 940, opacity: "0" });
    svg.innerHTML = `<defs><mask id="${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="1080" height="1920">
        <rect width="1080" height="1920" fill="#fff"/>
        <g transform="translate(${cx} ${cy})"><path class="ap" d="${d}" fill="#000"/></g></mask></defs>
      <rect width="1080" height="1920" style="fill:${o.fill || "var(--navy)"}" mask="url(#${id})"/>
      <g transform="translate(${cx} ${cy})"><path class="rim" d="${d}" fill="none"
        style="stroke:${o.rim || "var(--brass)"}" stroke-width="3" vector-effect="non-scaling-stroke"/></g>`;
    host.appendChild(svg);
    const parts = svg.querySelectorAll(".ap, .rim");
    const big = R / 100;
    const t0 = at - close;
    tl.set(svg, { opacity: 1 }, t0);
    tl.fromTo(parts, { scale: big, rotation: 0, svgOrigin: "0 0" },
      { scale: 0.001, rotation: 120, svgOrigin: "0 0", duration: close, ease: "power3.in", immediateRender: false }, t0);
    tl.to(parts, { scale: big, rotation: 240, svgOrigin: "0 0", duration: open, ease: "power3.out" }, at + hold);
    tl.set(svg, { opacity: 0 }, at + hold + open);
    return svg;
  };
})();
