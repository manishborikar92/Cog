/* render/lib/paper.js: SVG material filters (cut paper, grain, rim light, soft shadow).
     CC.paperDefs(hostEl, { prefix: "cc", seed: 11, key: "#ffc861", rim: "#7dd3fc", shadow: "#03060d" })
   Adds a hidden <svg><defs> with these filters (reference them as url(#<prefix>-<name>)):
     paper  background cut paper: seeded fibre grain, lit cut edge, soft shadow onto the plane behind
     hero   hero plane: grain, warm key rim (upper right), cool fill rim (left), deeper shadow
     part   small cast shadow between puppet parts (joints read as layered paper)
     grain  grain only (for flat fills in other families)
     ink    slight ink bleed for line art (editorial paper, blueprint linework)
   and a 45-degree hatch pattern <prefix>-hatch for cut faces in cutaways. */
(function () {
  const CC = (window.CC = window.CC || {});
  const NS = "http://www.w3.org/2000/svg";

  function grain(seed, id) {
    return `<feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="3" seed="${seed}" result="n${id}"/>
      <feColorMatrix in="n${id}" type="saturate" values="0" result="ng${id}"/>
      <feComponentTransfer in="ng${id}" result="nc${id}">
        <feFuncR type="linear" slope="0.3" intercept="0.35"/><feFuncG type="linear" slope="0.3" intercept="0.35"/>
        <feFuncB type="linear" slope="0.3" intercept="0.35"/><feFuncA type="linear" slope="0" intercept="1"/>
      </feComponentTransfer>
      <feBlend in="nc${id}" in2="SourceGraphic" mode="soft-light" result="gb${id}"/>
      <feComposite in="gb${id}" in2="SourceAlpha" operator="in" result="grainIn"/>`;
  }

  CC.paperDefs = function (host, o) {
    o = o || {};
    const p = o.prefix || "cc", s = o.seed ?? 11, key = o.key || "#ffc861", rim = o.rim || "#7dd3fc",
      sh = o.shadow || "#03060d", hatchA = o.hatchA || "#c6ced9", hatchB = o.hatchB || "#a9b4c4";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("width", "0");
    svg.setAttribute("height", "0");
    svg.style.position = "absolute";
    svg.innerHTML = `<defs>
      <filter id="${p}-paper" x="-6%" y="-6%" width="112%" height="118%" color-interpolation-filters="sRGB">
        <feGaussianBlur in="SourceAlpha" stdDeviation="6" result="sb"/><feOffset in="sb" dy="8" result="so"/>
        <feFlood flood-color="${sh}" flood-opacity="0.5"/><feComposite in2="so" operator="in" result="shadow"/>
        ${grain(s, "a")}
        <feOffset in="SourceAlpha" dy="3" result="off"/><feComposite in="SourceAlpha" in2="off" operator="out" result="edge"/>
        <feFlood flood-color="${key}" flood-opacity="0.5"/><feComposite in2="edge" operator="in" result="edgeC"/>
        <feMerge><feMergeNode in="shadow"/><feMergeNode in="grainIn"/><feMergeNode in="edgeC"/></feMerge>
      </filter>
      <filter id="${p}-hero" x="-8%" y="-6%" width="116%" height="118%" color-interpolation-filters="sRGB">
        <feGaussianBlur in="SourceAlpha" stdDeviation="9" result="sb"/><feOffset in="sb" dx="-4" dy="12" result="so"/>
        <feFlood flood-color="${sh}" flood-opacity="0.6"/><feComposite in2="so" operator="in" result="shadow"/>
        ${grain(s + 1, "b")}
        <feOffset in="SourceAlpha" dx="-2.5" dy="2.5" result="offW"/><feComposite in="SourceAlpha" in2="offW" operator="out" result="edgeW"/>
        <feFlood flood-color="${key}" flood-opacity="0.8"/><feComposite in2="edgeW" operator="in" result="warm"/>
        <feOffset in="SourceAlpha" dx="3" result="offC"/><feComposite in="SourceAlpha" in2="offC" operator="out" result="edgeC"/>
        <feFlood flood-color="${rim}" flood-opacity="0.5"/><feComposite in2="edgeC" operator="in" result="cool"/>
        <feMerge><feMergeNode in="shadow"/><feMergeNode in="grainIn"/><feMergeNode in="cool"/><feMergeNode in="warm"/></feMerge>
      </filter>
      <filter id="${p}-part" x="-20%" y="-20%" width="140%" height="140%">
        <feDropShadow dx="-2" dy="4" stdDeviation="3" flood-color="${sh}" flood-opacity="0.5"/>
      </filter>
      <filter id="${p}-grain" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
        ${grain(s + 2, "c")}<feMerge><feMergeNode in="grainIn"/></feMerge>
      </filter>
      <filter id="${p}-ink" x="-2%" y="-2%" width="104%" height="104%">
        <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="${s + 3}" result="w"/>
        <feDisplacementMap in="SourceGraphic" in2="w" scale="2.2" xChannelSelector="R" yChannelSelector="G"/>
      </filter>
      <pattern id="${p}-hatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
        <rect width="12" height="12" fill="${hatchA}"/><line x1="0" y1="0" x2="0" y2="12" stroke="${hatchB}" stroke-width="3"/>
      </pattern>
    </defs>`;
    host.insertBefore(svg, host.firstChild);
    return svg;
  };
})();
