/* 2026-12-10-ep002: shared maze-set helpers (actors, lane, vectors, bracket). Pure functions of time. */
(function () {
  const EP = window.EP, P = EP.P, el = EP.el, T = EP.T;
  EP.mazeScene = function (host, id) {
    const S = EP.set(host, id), M = EP.buildMaze(S);
    M.pac = EP.pac(M.actors, S);
    M.pinky = EP.ghost(M.actors, P.pink, S);
    M.blinky = EP.ghost(M.actors, P.blinky, S);
    M.inky = EP.ghost(M.actors, P.inky, S);
    [M.pinky, M.blinky, M.inky].forEach((g) => g.g.setAttribute("opacity", 0));
    M.xPink = EP.cross(M.top, P.pink, S);
    M.xInky = EP.cross(M.top, P.inky, S);
    M.xGhostA = EP.cross(M.top, P.hot, S);
    M.xGhostB = EP.cross(M.top, P.coral, S);
    [M.xPink, M.xInky, M.xGhostA, M.xGhostB].forEach((c) => c.g.setAttribute("opacity", 0));
    S.actors = S.actors.filter((a) => a !== M.xGhostA && a !== M.xGhostB);
    M.line = (color, w, dash) => el("line", { stroke: color, "stroke-width": w || 4, "stroke-dasharray": dash || "12 9", "stroke-linecap": "round", opacity: 0 }, M.vec);
    return { S, M };
  };
  /* colour script for the maze: carbon (B01-B03), steel (B04-B05), warm amber lift (B07) */
  EP.MAZE_TINTS = {
    carbon: { ground: "#0B0D14", floor: "#0D111C", grid: "#1C2438", wall: "#334466", wallFill: "#0F1526", ticks: "#2B395C", grat: "#131A2B" },
    steel: { ground: "#0F1A2E", floor: "#11203A", grid: "#1D3557", wall: "#3A5C8C", wallFill: "#122340", ticks: "#2E4D7A", grat: "#16263F" },
    warm: { ground: "#1B160B", floor: "#221B0C", grid: "#4A3A14", wall: "#7A6030", wallFill: "#2A2110", ticks: "#6B5420", grat: "#2A2210" },
  };
  EP.mazeTint = function (S, M, a, b, p) {
    const A = EP.MAZE_TINTS[a], B = EP.MAZE_TINTS[b || a], q = p || 0, m = (k) => EP.mix(A[k], B[k], q);
    S.ground(m("ground"), { grat: m("grat") });
    M.floor.setAttribute("fill", m("floor"));
    M.grid.setAttribute("stroke", m("grid"));
    M.walls.setAttribute("stroke", m("wall"));
    M.walls.setAttribute("fill", m("wallFill"));
    M.ticks.setAttribute("stroke", m("ticks"));
  };
  EP.lineDraw = (ln, a, b, op) => {
    ln.setAttribute("x1", a[0]); ln.setAttribute("y1", a[1]); ln.setAttribute("x2", b[0]); ln.setAttribute("y2", b[1]);
    ln.setAttribute("opacity", op);
  };
  /* the amber escape lane up column 17, from row 24 toward row 5; p 0..1 */
  EP.laneDraw = function (M, p, op) {
    const [x, yb] = EP.tile(17, 24), bottom = yb + T / 2 - 4, len = 20 * T - 8;
    M.lane.setAttribute("x", x - (T - 10) / 2);
    M.lane.setAttribute("y", bottom - len * p);
    M.lane.setAttribute("height", Math.max(0, len * p));
    M.lane.setAttribute("opacity", (op ?? 0.55) * (p > 0 ? 1 : 0));
  };
  EP.pacAt = function (M, c, r, face, t, moving, sq) {
    const [x, y] = EP.tile(c, r);
    EP.pacDraw(M.pac, x, y, face, moving === false ? 44 : 34 + 40 * Math.abs(Math.sin(t * 13)), sq);
    return [x, y];
  };
  EP.ghostAt = function (G, c, r, lx, ly, op) { const [x, y] = EP.tile(c, r); EP.ghostDraw(G, x, y, lx, ly, op ?? 1); return [x, y]; };
  /* a path of tile keys [{t, c, r}] -> position + facing unit vector */
  EP.path = function (keys) {
    const k = EP.K(keys.map((q) => ({ t: q.t, c: q.c, r: q.r, e: q.e || "none" })));
    return (t) => {
      const a = k(t), b = k(t + 0.05), dx = b.c - a.c, dy = b.r - a.r, n = Math.hypot(dx, dy);
      return { c: a.c, r: a.r, lx: n > 1e-4 ? dx / n : 0, ly: n > 1e-4 ? dy / n : 0, moving: n > 1e-4 };
    };
  };
  /* L-bracket from Pac's tile: up 4, then left 4. pu, pl 0..1 */
  EP.bracket = function (M, S) {
    const g = el("g", { fill: "none", stroke: P.coral, "stroke-width": 9, "stroke-linecap": "round", "stroke-linejoin": "round", filter: S.f("bloom") }, M.marks);
    const up = el("path", {}, g), left = el("path", {}, g);
    const tk = el("g", { stroke: P.hot, "stroke-width": 4 }, g);
    const ticks = [1, 2, 3].map(() => el("line", {}, tk)).concat([1, 2, 3].map(() => el("line", {}, tk)));
    return {
      g,
      draw(pu, pl, op) {
        const [x0, y0] = EP.tile(17, 24), [x1, y1] = EP.tile(17, 20), [x2] = EP.tile(13, 20);
        up.setAttribute("d", `M${x0} ${y0}L${x0} ${EP.lerp(y0, y1, pu)}`);
        left.setAttribute("d", pl > 0 ? `M${x1} ${y1}L${EP.lerp(x1, x2, pl)} ${y1}` : "");
        ticks.forEach((l, i) => {
          const k = (i % 3) + 1, isUp = i < 3, show = isUp ? pu >= k / 4 : pl >= k / 4;
          const x = isUp ? x0 : x1 - k * T, y = isUp ? y0 - k * T : y1;
          if (isUp) { l.setAttribute("x1", x - 12); l.setAttribute("x2", x + 12); l.setAttribute("y1", y); l.setAttribute("y2", y); }
          else { l.setAttribute("x1", x); l.setAttribute("x2", x); l.setAttribute("y1", y - 12); l.setAttribute("y2", y + 12); }
          l.setAttribute("opacity", show ? 1 : 0);
        });
        g.setAttribute("opacity", op ?? 1);
      },
    };
  };
})();
