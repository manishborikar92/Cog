/* render/brand/captions.js: the one kinetic caption component (docs/creative/creative-bible.md#captions-and-safe-zones).
   It is identity (legibility, safe zones), so its layout is fixed. Its look follows the episode: the backing
   plate (none | paper | glass) and the colours --cap-text, --cap-hi-a and --cap-hi-b (set them in the
   episode's stylesheet; they fall back to chalk, brass and cyan).

     CC.captions(tl, host, words, { beats, plate: "none", offset: 0 })
       words: [{word, start, end}] in seconds on this composition's clock (voice_timeline.json words,
              or CC.wordsFromBeats(beats) for an animatic / wordless timing)
       beats: [{id, start, end}] - the spoken-word highlight alternates --cap-hi-a / --cap-hi-b by beat

   Layout: at most 2 lines and 18 characters per line, 64 px Inter 700, centred in the horizontal safe area,
   block centre at y 1250 (inside 1100-1400). The spoken word takes a highlight colour; the rest stay --cap-text.
   Paging respects phrases: a sentence end or a 0.6 s pause starts a new cue, and inside a sentence the breaks
   fall at punctuation, pauses and phrase starts, never inside "minus fifteen degrees" or "as strong as" when
   the phrase fits one cue (see group() below; tests/unit/test_captions_paging.py). */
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

  /* Phrase-aware paging. A sentence end (. ! ?) or a pause over GAP_BREAK always starts a new cue. Inside such a
     run, the cue and line breaks are chosen together by a small dynamic programme that minimises the cost of the
     places it breaks: punctuation and pauses are cheap; breaking after an article, preposition, intensifier or
     number (so "minus | fifteen | degrees", "nearly | as | strong") or between two content words ("plain | ice")
     is dear; breaking before a phrase starter ("but", "of", "that") is cheap. A cue break costs the full price,
     a line break inside a cue half of it, so a phrase that must wrap keeps to one cue. Fewer cues and no
     one-word orphans are preferred. Deterministic: same words, same pages. */
  const W_ = (s) => new Set(s.split(" "));
  const DET = W_("a an the this that these those my your his her its our their some any each every no");
  const PREP = W_("of in on at to for with from by into onto over under above below about around across " +
    "after before between through during against without within than as like per via near past");
  const CONJ = W_("and but or so yet nor because while when whereas although though if unless until then " +
    "which who whom whose where");
  const INTENS = W_("very so too more most less least nearly almost about around just only not even quite " +
    "minus plus roughly barely over under");
  const PRON = W_("i you he she it we they me him us them");
  const AUX = W_("is are was were be been being am has have had do does did will would can could shall should " +
    "may might must it's that's");
  const NUM = W_("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen " +
    "fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety " +
    "hundred thousand million billion trillion dozen half");
  const norm = (w) => String(w).toLowerCase().replace(/[^a-z0-9'\-]/g, "");
  const isNum = (n) => /\d/.test(n) || n.split("-").every((p) => NUM.has(p));
  const isFunc = (n) => DET.has(n) || PREP.has(n) || CONJ.has(n) || PRON.has(n) || INTENS.has(n) || AUX.has(n);

  // the price of breaking between words[i-1] and words[i]
  function breakCost(words, i) {
    const a = words[i - 1], b = words[i];
    const na = norm(a.word), nb = norm(b.word);
    if (/[,;:–—)\]]$/.test(a.word)) return 0; // punctuation is the best place to break
    let c = 4; // a neutral word boundary
    if (isNum(na)) c = 16; // a number keeps its unit / the rest of the number
    else if (DET.has(na) || PREP.has(na) || INTENS.has(na)) c = 14; // never strand "the", "of", "minus", "nearly"
    else if (nb === "as" && words.slice(Math.max(0, i - 3), i - 1).some((w) => norm(w.word) === "as")) c = 12; // "as strong as"
    else if (nb === "than") c = 9; // "stronger than"
    else if (DET.has(nb) || PREP.has(nb) || CONJ.has(nb)) c = 2; // a new phrase starts here
    else if (!isFunc(na) && !isFunc(nb)) c = 6; // two content words: adjective + noun, compound noun
    const gap = b.start - a.end; // a pause in the voice is a natural break
    if (gap >= 0.25) c -= 3;
    else if (gap >= 0.15) c -= 1.5;
    return Math.max(c, 0.5);
  }

  const textLen = (ws) => ws.reduce((n, w, k) => n + (k ? 1 : 0) + w.word.length, 0);
  const CUE_COST = 3, LINE_FACTOR = 0.5, ORPHAN = 6;

  // best layout of words[i..j) as one cue (1 or 2 lines), or null when it cannot fit
  function layout(words, i, j) {
    const all = words.slice(i, j);
    if (textLen(all) <= MAX_LINE || all.length === 1) return { cost: 0, lines: [all] };
    let best = null;
    for (let k = i + 1; k < j; k++) {
      const l1 = words.slice(i, k), l2 = words.slice(k, j);
      const n1 = textLen(l1), n2 = textLen(l2);
      if ((n1 > MAX_LINE && l1.length > 1) || (n2 > MAX_LINE && l2.length > 1)) continue;
      const cost = LINE_FACTOR * breakCost(words, k) + 0.05 * Math.abs(n1 - n2);
      if (!best || cost < best.cost) best = { cost, lines: [l1, l2] };
    }
    return best;
  }

  function pageRun(run) {
    const n = run.length;
    const best = new Array(n + 1).fill(Infinity), from = new Array(n + 1), lay = new Array(n + 1);
    best[0] = 0;
    for (let j = 1; j <= n; j++) {
      for (let i = j - 1; i >= 0; i--) {
        const L = layout(run, i, j);
        if (!L) break; // a longer cue starting earlier cannot fit either
        let cost = best[i] + CUE_COST + L.cost;
        if (j < n) cost += breakCost(run, j);
        if (n > 1 && (j - i === 1 || textLen(run.slice(i, j)) <= 6)) cost += ORPHAN;
        if (cost < best[j]) { best[j] = cost; from[j] = i; lay[j] = L.lines; }
      }
    }
    const out = [];
    for (let j = n; j > 0; j = from[j]) out.unshift(lay[j]);
    return out;
  }

  function group(words) {
    const cues = [];
    let run = [];
    words.forEach((w, i) => {
      const prev = words[i - 1];
      if (prev && (w.start - prev.end > GAP_BREAK || /[.!?]["')\]]?$/.test(prev.word))) {
        cues.push(...pageRun(run));
        run = [];
      }
      run.push(w);
    });
    if (run.length) cues.push(...pageRun(run));
    return cues;
  }
  CC.groupWords = group; // exposed for tests (tests/unit/test_captions_paging.py)

  CC.captions = function (tl, host, words, opts) {
    opts = opts || {};
    const beats = opts.beats || [];
    const off = opts.offset || 0;
    // GSAP cannot interpolate var() strings, so resolve the tokens to real colours once
    const css = getComputedStyle(document.documentElement);
    const tok = (n, fb) => (css.getPropertyValue(n) || "").trim() || fb;
    const CHALK = tok("--cap-text", tok("--chalk", "#f8fafc")), BRASS = tok("--cap-hi-a", tok("--brass", "#fbbf24")),
      CYAN = tok("--cap-hi-b", tok("--code-cyan", "#38bdf8"));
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
        fontSize: "var(--type-caption)", lineHeight: "1.1", color: CHALK, opacity: "0",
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
