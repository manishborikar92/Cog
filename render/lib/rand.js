/* render/lib/rand.js: seeded randomness. Never use Math.random() in a scene (seek determinism).
     const r = CC.rand(42);  r()          -> float in [0, 1)
     r.range(a, b), r.int(a, b), r.pick(arr), r.sign()
     CC.hash("B04")                       -> stable 32-bit seed from a string
     CC.noise1(x, seed)                   -> smooth value noise in [-1, 1], a pure function of x */
(function () {
  const CC = (window.CC = window.CC || {});

  CC.hash = function (s) {
    let h = 2166136261 >>> 0;
    for (let i = 0; i < String(s).length; i++) {
      h ^= String(s).charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  };

  CC.rand = function (seed) {
    let a = (typeof seed === "string" ? CC.hash(seed) : seed >>> 0) || 1;
    const r = function () {
      a = (a + 0x6d2b79f5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    r.range = (lo, hi) => lo + (hi - lo) * r();
    r.int = (lo, hi) => Math.floor(lo + (hi - lo + 1) * r());
    r.pick = (arr) => arr[Math.floor(r() * arr.length)];
    r.sign = () => (r() < 0.5 ? -1 : 1);
    return r;
  };

  // Register a composition's timeline. Every scene ends with CC.register("<composition-id>", tl).
  // It primes the timeline first (render to the end, then back to 0) so every tween has recorded its start
  // values and every element carries its tweened styles before the first seek; otherwise a frame's pixels
  // can depend on which frames were rendered before it (tests/test_seek_determinism.py).
  CC.register = function (id, tl) {
    tl.progress(1, true).progress(0, true);
    window.__timelines = window.__timelines || {};
    window.__timelines[id] = tl;
    return tl;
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
})();
