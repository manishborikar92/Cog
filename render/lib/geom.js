/* render/lib/geom.js: small, pure 2D geometry shared by the technique modules (no DOM, no clock).
     CC.lerp(a, b, u)  CC.clamp(v, a, b)  CC.seg(t, a, b) -> 0..1 progress of t through [a, b]
     CC.svgPts(pts)    -> "x,y x,y ..." for <polygon points>      CC.svgPath(pts, closed) -> "M.. L.. [Z]"
     CC.polyArea(pts)  CC.polyCentroid(pts)  CC.polyBounds(pts) -> {x, y, w, h}
     CC.clipHalf(pts, p, n)  -> the part of a polygon on the side of the line through p where dot(q - p, n) <= 0
     CC.pointInPoly(q, pts)  CC.polyLen(pts) -> cumulative lengths   CC.pointAt(pts, cum, len) -> [x, y]
     CC.uid(prefix)    -> a unique id, deterministic because scripts run in a fixed order
   Points are [x, y] arrays; polygons are arrays of points (no repeated closing point). */
(function () {
  const CC = (window.CC = window.CC || {});
  const f1 = (v) => (+v).toFixed(1);

  CC.lerp = (a, b, u) => a + (b - a) * u;
  CC.clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  CC.seg = (t, a, b) => CC.clamp((t - a) / ((b - a) || 1e-9), 0, 1);
  CC.svgPts = (pts) => pts.map((p) => f1(p[0]) + "," + f1(p[1])).join(" ");
  CC.svgPath = (pts, closed) => (pts.length ? "M" + pts.map((p) => f1(p[0]) + " " + f1(p[1])).join(" L") + (closed ? " Z" : "") : "");

  CC.polyArea = function (pts) {
    let a = 0;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) a += pts[j][0] * pts[i][1] - pts[i][0] * pts[j][1];
    return a / 2;
  };
  CC.polyCentroid = function (pts) {
    let a = 0, x = 0, y = 0;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const c = pts[j][0] * pts[i][1] - pts[i][0] * pts[j][1];
      a += c; x += (pts[j][0] + pts[i][0]) * c; y += (pts[j][1] + pts[i][1]) * c;
    }
    if (Math.abs(a) < 1e-9) {   // degenerate: fall back to the vertex mean
      const n = pts.length || 1;
      return [pts.reduce((s, p) => s + p[0], 0) / n, pts.reduce((s, p) => s + p[1], 0) / n];
    }
    return [x / (3 * a), y / (3 * a)];
  };
  CC.polyBounds = function (pts) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of pts) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  };

  // Sutherland-Hodgman against one half-plane. Works for any subject polygon (concave ones may keep thin seams).
  CC.clipHalf = function (pts, p, n) {
    const out = [], side = (q) => (q[0] - p[0]) * n[0] + (q[1] - p[1]) * n[1];
    for (let i = 0; i < pts.length; i++) {
      const A = pts[i], B = pts[(i + 1) % pts.length], sa = side(A), sb = side(B);
      if (sa <= 0) out.push(A);
      if ((sa < 0 && sb > 0) || (sa > 0 && sb < 0)) {
        const u = sa / (sa - sb);
        out.push([A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u]);
      }
    }
    return out;
  };

  CC.pointInPoly = function (q, pts) {
    let inside = false;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const a = pts[i], b = pts[j];
      if ((a[1] > q[1]) !== (b[1] > q[1]) && q[0] < ((b[0] - a[0]) * (q[1] - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
    }
    return inside;
  };

  CC.polyLen = function (pts) {
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    return cum;
  };
  CC.pointAt = function (pts, cum, len) {
    const L = cum[cum.length - 1];
    len = CC.clamp(len, 0, L);
    let i = 1;
    while (i < cum.length - 1 && cum[i] < len) i++;
    const u = (len - cum[i - 1]) / ((cum[i] - cum[i - 1]) || 1);
    return [CC.lerp(pts[i - 1][0], pts[i][0], u), CC.lerp(pts[i - 1][1], pts[i][1], u)];
  };

  const ids = {};
  CC.uid = (prefix) => { const k = prefix || "cc"; ids[k] = (ids[k] || 0) + 1; return k + "-" + ids[k]; };
})();
