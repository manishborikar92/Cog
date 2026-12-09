/* render/brand/captions.js: the one kinetic caption component (docs/creative/brand-core.md#kinetic-captions).
   Every family uses it; a family may change only the backing plate (none | paper | glass).

     CC.captions(tl, host, words, { beats, plate: "none", offset: 0 })
       words: [{word, start, end}] in seconds on this composition's clock (voice_timeline.json words,
              or CC.wordsFromBeats(beats) for an animatic / wordless timing)
       beats: [{id, start, end}] - the spoken-word highlight alternates brass / cyan by beat

   Layout: at most 2 lines and 18 characters per line, 64 px Inter 700, centred in the horizontal safe area,
   block centre at y 1250 (inside 1100-1400). The spoken word turns brass or cyan; the rest stay chalk. */
(function () {
  const CC = (window.CC = window.CC || {});
  const MAX_LINE = 18;
  const GAP_BREAK = 0.6; // a pause this long starts a new caption
  const SAFE_L = 60, SAFE_R = 140, W = 1080;

  CC.wordsFromBeats = function (beats) {
    const out = [];
    for (const b of beats) {
      const ws = String(b.text || "").replace(/\[[^\]]*\]/g, " ").split(/\s+/).filter(Boolean);
      if (!ws.length) continue;
      const span = Math.max(b.end - b.start - 0.3, 0.4);
      const per = span / ws.length;
      ws.forEach((w, i) => out.push({ word: w, start: b.start + 0.1 + i * per, end: b.start + 0.1 + (i + 0.85) * per }));
    }
    return out;
  };

  function group(words) {
    const cues = [];
    let lines = [[]], len = [0];
    const flush = () => {
      if (lines[0].length) cues.push(lines.filter((l) => l.length));
      lines = [[]];
      len = [0];
    };
    words.forEach((w, i) => {
      const prev = words[i - 1];
      if (prev && (w.start - prev.end > GAP_BREAK || /[.!?]$/.test(prev.word))) flush();
      const li = lines.length - 1;
      const add = (lines[li].length ? 1 : 0) + w.word.length;
      if (len[li] + add > MAX_LINE) {
        if (lines.length === 2) flush();
        else { lines.push([]); len.push(0); }
      }
      const lj = lines.length - 1;
      len[lj] += (lines[lj].length ? 1 : 0) + w.word.length;
      lines[lj].push(w);
    });
    flush();
    return cues;
  }

  CC.captions = function (tl, host, words, opts) {
    opts = opts || {};
    const beats = opts.beats || [];
    const off = opts.offset || 0;
    // GSAP cannot interpolate var() strings, so resolve the tokens to real colours once
    const css = getComputedStyle(document.documentElement);
    const tok = (n, fb) => (css.getPropertyValue(n) || "").trim() || fb;
    const CHALK = tok("--chalk", "#f8fafc"), BRASS = tok("--brass", "#fbbf24"), CYAN = tok("--code-cyan", "#38bdf8");
    const safeL = parseFloat(tok("--safe-left", "")) || SAFE_L;
    const safeR = parseFloat(tok("--safe-right", "")) || SAFE_R;
    const capY = tok("--caption-center-y", "1250px");
    const accent = (t) => {
      const k = beats.findIndex((b) => t >= b.start && t < b.end);
      return (k < 0 ? 0 : k) % 2 ? CYAN : BRASS;
    };
    const cues = group(words);
    const wrap = document.createElement("div");
    wrap.className = "cc-captions";
    Object.assign(wrap.style, { position: "absolute", left: safeL + "px", width: W - safeL - safeR + "px",
      top: "0", height: "1920px", pointerEvents: "none", zIndex: 950 });
    host.appendChild(wrap);
    cues.forEach((lines, ci) => {
      const first = lines[0][0], lastLine = lines[lines.length - 1], last = lastLine[lastLine.length - 1];
      const next = cues[ci + 1] ? cues[ci + 1][0][0].start : Infinity;
      const tIn = Math.max(first.start - 0.08, 0) + off;
      const tOut = Math.min(last.end + 0.35, next - 0.08 - 0.12) + off; // fully gone before the next cue starts
      const el = document.createElement("div");
      el.className = "cc-cap cc-plate-" + (opts.plate || "none");
      Object.assign(el.style, { position: "absolute", left: "0", width: "100%", top: capY,
        transform: "translateY(-50%)", textAlign: "center", fontFamily: "var(--font-text)", fontWeight: "700",
        fontSize: "var(--type-caption)", lineHeight: "1.1", color: "var(--chalk)", opacity: "0",
        textShadow: "0 4px 18px rgba(11,17,32,0.85), 0 1px 3px rgba(11,17,32,0.9)" });
      lines.forEach((line) => {
        const row = document.createElement("div");
        line.forEach((w, wi) => {
          const s = document.createElement("span");
          s.textContent = w.word;
          s.style.display = "inline-block";
          s.style.margin = "0 0.15em"; // fixed word gap: the highlight scale never closes it up
          row.appendChild(s);
          w._el = s;
        });
        el.appendChild(row);
      });
      wrap.appendChild(el);
      tl.fromTo(el, { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.12, ease: "power2.out" }, tIn);
      tl.to(el, { opacity: 0, duration: 0.1, ease: "power1.in" }, tOut);
      lines.flat().forEach((w) => {
        const c = accent(w.start);
        tl.fromTo(w._el, { color: CHALK, scale: 1 },
          { color: c, scale: 1.06, duration: 0.06, ease: "power2.out", immediateRender: false }, w.start + off);
        tl.to(w._el, { color: CHALK, scale: 1, duration: 0.12, ease: "power1.out" }, Math.max(w.end, w.start + 0.08) + off);
      });
    });
    return { cues: cues.length };
  };
})();
