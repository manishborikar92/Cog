/* Deterministic runtime helpers for bespoke HyperFrames compositions (seek-safe, no Math.random()). */
(function () {
  const CC = (window.CC = window.CC || {});

  CC.hash = function (value) {
    const text = String(value);
    let h = 2166136261 >>> 0;
    for (let i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  };

  CC.rand = function (seed) {
    let state = (typeof seed === "string" ? CC.hash(seed) : seed >>> 0) || 1;
    const next = function () {
      state = (state + 0x6d2b79f5) >>> 0;
      let t = state;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    next.range = (lo, hi) => lo + (hi - lo) * next();
    next.int = (lo, hi) => Math.floor(lo + (hi - lo + 1) * next());
    next.pick = (items) => items[Math.floor(next() * items.length)];
    next.sign = () => (next() < 0.5 ? -1 : 1);
    return next;
  };

  function lattice(i, seed) {
    let h = Math.imul((i | 0) ^ (seed | 0), 2654435761) >>> 0;
    h ^= h >>> 13;
    h = Math.imul(h, 1274126177) >>> 0;
    return ((h ^ (h >>> 16)) >>> 0) / 2147483648 - 1;
  }

  CC.noise1 = function (x, seed) {
    const i = Math.floor(x);
    const f = x - i;
    const u = f * f * (3 - 2 * f);
    return lattice(i, seed || 0) * (1 - u) + lattice(i + 1, seed || 0) * u;
  };

  CC.spring = function (t, opts) {
    const z = (opts && opts.zeta) ?? 0.45;
    const w = (opts && opts.omega) ?? 14;
    if (t <= 0) return 0;
    if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t);
    const wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + ((z * w) / wd) * Math.sin(wd * t));
  };

  CC.springEase = function (opts) {
    const z = (opts && opts.zeta) ?? 0.45;
    const cycles = (opts && opts.cycles) ?? 2.2;
    const w = (2 * Math.PI * cycles) / Math.sqrt(Math.max(1 - z * z, 0.05));
    const end = CC.spring(1, { zeta: z, omega: w }) || 1;
    return (p) => (p >= 1 ? 1 : CC.spring(p, { zeta: z, omega: w }) / end);
  };

  // Primes the GSAP timeline once (end -> 0) so every seek starts from clean recorded state.
  CC.register = function (id, tl) {
    tl.progress(1, true).progress(0, true);
    window.__timelines = window.__timelines || {};
    window.__timelines[id] = tl;
    return tl;
  };

  CC.beat = function (id) {
    const beats = (window.CC_DATA && window.CC_DATA.beats) || [];
    return beats.find((b) => b.id === id) || null;
  };

  CC.wordsForBeat = function (id) {
    const beat = CC.beat(id);
    const words = (window.CC_DATA && window.CC_DATA.words) || [];
    if (!beat) return words;
    return words.filter((w) => w.start >= beat.start - 0.05 && w.end <= beat.end + 0.05);
  };

  // Lightweight 2.5D parallax camera helpers (layers = [{ el, depth: 0.2..1.4 }]).
  CC.camera = {
    move(tl, layers, state, at, opts) {
      const dur = (opts && opts.duration) ?? 0.9;
      const ease = (opts && opts.ease) ?? "power2.inOut";
      const tx = (state && state.x) || 0;
      const ty = (state && state.y) || 0;
      const zoom = (state && state.zoom) ?? 1;
      (layers || []).forEach((layer) => {
        if (!layer || !layer.el) return;
        const d = Number(layer.depth ?? 1);
        tl.to(
          layer.el,
          {
            x: tx * d,
            y: ty * d,
            scale: 1 + (zoom - 1) * d,
            duration: dur,
            ease,
            transformOrigin: (opts && opts.origin) || "50% 42%",
          },
          at
        );
      });
      return tl;
    },
    push(tl, layers, zoom, at, opts) {
      return CC.camera.move(tl, layers, { zoom: zoom ?? 1.08 }, at, opts);
    },
    pan(tl, layers, dx, dy, at, opts) {
      return CC.camera.move(tl, layers, { x: dx || 0, y: dy || 0, zoom: (opts && opts.zoom) ?? 1.02 }, at, opts);
    },
  };
})();
