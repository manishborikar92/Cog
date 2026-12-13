// character.js: a cast member as lit, shadow-casting cards in a Three.js world. Browser only.
//
// actor (acting/perform.js) says where every joint is; this file only draws: it builds each part's drawings for
// every view once (parts/), shades them (shade.js), then each frame places the cards on the projected joints,
// swaps drawings when the view changes, orders the cards by depth and redraws the face when it changes.
import * as THREE from "three";
import { drawTorso, drawSkirt, drawUpper, drawFore, drawThigh, drawShin, drawFoot, drawNeck } from "./parts/body.js";
import { drawHeadCard, headGeom, HEAD_CANVAS } from "./parts/head.js";
import { resolveLook } from "./parts/index.js";
import { drawHand, drawProp } from "./hands.js";
import { gradientMap, normalCanvas, canvasTexture, celMaterial, mirrorCanvas } from "./shade.js";
import { limbClass, VIEW_ANGLE } from "./views.js";
import { silhouetteW } from "./rig.js";
import { v3 } from "./util.js";

const PPM = 560;                     // body drawings, pixels a metre
const HEAD_S = 560;                  // head canvas width, pixels

const DRAWINGS = new Map(), PROP_DRAWINGS = new Map();
// a drawing: { tex, nrm, w, h, ax, ay } in metres (anchor from the top-left)
function mkFor(ppm) {
  return (d, mirror = false) => {
    if (!d) return null;
    const cv = mirror ? mirrorCanvas(d.cv) : d.cv, ax = mirror ? d.cv.width - d.ax : d.ax, sc = d.ppm || ppm;
    return { tex: canvasTexture(cv), nrm: canvasTexture(normalCanvas(cv), { srgb: false }), w: cv.width / sc, h: cv.height / sc, ax: ax / sc, ay: d.ay / sc, cv };
  };
}
function buildDrawings(look, P, ppm, S) {
  const mk = mkFor(ppm);
  const VIEWS = ["front", "tq", "profile", "back"];
  const lib = { torso: {}, skirt: {}, foot: {}, hand: {}, handFront: {} };
  for (const v of VIEWS) {
    const t = drawTorso(look, P, v, ppm), sk = drawSkirt(look, P, v, ppm);
    lib.torso[v + "+"] = mk(t); lib.skirt[v + "+"] = mk(sk);
    lib.torso[v + "-"] = v === "front" || v === "back" ? lib.torso[v + "+"] : mk(t, true);
    lib.skirt[v + "-"] = v === "front" || v === "back" ? lib.skirt[v + "+"] : mk(sk, true);
  }
  const upper = mk(drawUpper(look, P, "front", ppm)), fore = mk(drawFore(look, P, "front", ppm));
  const thigh = mk(drawThigh(look, P, "front", ppm)), shin = mk(drawShin(look, P, "front", ppm)), neck = mk(drawNeck(look, P, ppm));
  { const f = drawFoot(look, P, "front", ppm), s = drawFoot(look, P, "side", ppm); lib.foot["front+"] = lib.foot["front-"] = mk(f); lib.foot["side+"] = mk(s); lib.foot["side-"] = mk(s, true); }
  for (const sh of ["relaxed", "open", "fist", "point", "grip"]) { const h = drawHand(sh, look, P, ppm); lib.hand[sh + "+"] = mk(h); lib.hand[sh + "-"] = mk(h, true); }
  { const h = drawHand("grip", look, P, ppm, "front"); lib.handFront["+"] = mk(h); lib.handFront["-"] = mk(h, true); }
  // a normal map per drawn head view (the head's colour canvas is live, per instance)
  const H = Math.round(S * HEAD_CANVAS.h), headPPM = (HEAD_CANVAS.chin - HEAD_CANVAS.crown) * S / P.head, headNrm = {};
  for (const v of VIEWS) for (const dir of [1, -1]) {
    if ((v === "front" || v === "back") && dir < 0) continue;
    const tmp = document.createElement("canvas"); tmp.width = S; tmp.height = H;
    drawHeadCard(tmp.getContext("2d"), S, look, { browY: 0, tilt: 0, browAsym: 0, eye: 1, cheek: 0, px: 0, py: 0, curve: 0, mAsym: 0, open: 0, round: 0, wide: 0, teeth: 0, press: 0, sweat: 0, blink: 0, fv: 0 }, { view: v, dir }, 0);
    headNrm[v + (dir > 0 ? "+" : "-")] = canvasTexture(normalCanvas(tmp, { radius: 0.05 }), { srgb: false });
  }
  headNrm["front-"] = headNrm["front+"]; headNrm["back-"] = headNrm["back+"];
  return { lib, upper, fore, thigh, shin, neck, headNrm, headPPM, mk };
}

export function buildCharacter(scene, castData, actor, opts = {}) {
  const look = resolveLook(castData), P = actor.P;
  const ppm = opts.ppm || PPM, S = opts.headS || HEAD_S;
  const grad = opts.gradient || gradientMap();
  const group = new THREE.Group(); group.name = "cast:" + castData.id; scene.add(group);

  // ---------------------------------------------------------------- drawings, built once per cast member (shared by every instance)
  const key = castData.id + "|" + ppm + "|" + S;
  const cached = DRAWINGS.get(key) || buildDrawings(look, P, ppm, S);
  DRAWINGS.set(key, cached);
  const { lib, upper, fore, thigh, shin, neck, headNrm, headPPM, mk } = cached;
  // the head: one live canvas per instance (redrawn when the face changes)
  const headCv = document.createElement("canvas"); headCv.width = S; headCv.height = Math.round(S * HEAD_CANVAS.h);
  const hg = headCv.getContext("2d"), headTex = canvasTexture(headCv);
  const head = { tex: headTex, nrm: headNrm["front+"], w: S / headPPM, h: headCv.height / headPPM, ax: S * 0.5 / headPPM, ay: S * HEAD_CANVAS.chin / headPPM };

  // ---------------------------------------------------------------- the cards
  // each slot: a pivot (at its joint, rotated along its bone) holding a unit plane offset so the anchor sits on the pivot
  const slots = {};
  function slot(name) {
    const pivot = new THREE.Object3D(), mat = celMaterial({ map: null, normalMap: null, gradient: grad, emissive: opts.emissive ?? 0.16 });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat); mesh.castShadow = true; mesh.receiveShadow = false;
    pivot.add(mesh); group.add(pivot);
    const s = { name, pivot, mesh, mat, d: null };
    s.set = (d, nrm) => {
      if (!d) { pivot.visible = false; return; }
      pivot.visible = true;
      if (s.d !== d) { mat.map = d.tex; mat.emissiveMap = d.tex; mat.normalMap = nrm || d.nrm; mat.needsUpdate = true; s.d = d; }
      else if (nrm && mat.normalMap !== nrm) { mat.normalMap = nrm; }
      mesh.scale.set(d.w, d.h, 1);
      mesh.position.set(d.w / 2 - d.ax, -(d.h / 2 - d.ay), 0);
    };
    slots[name] = s; return s;
  }
  for (const n of ["torso", "skirt", "neck", "head", "upperR", "foreR", "handR", "gripR", "upperL", "foreL", "handL", "gripL", "thighR", "shinR", "footR", "thighL", "shinL", "footL"]) slot(n);
  // props: one card each, placed in this group while held, in the world while resting
  const props = {};
  for (const pr of (actor.perf.props || [])) {
    const pk = pr.kind + "|" + ppm + "|" + JSON.stringify(pr.opts || {});
    if (!PROP_DRAWINGS.has(pk)) { const d0 = drawProp(pr.kind, ppm, pr.opts || {}); PROP_DRAWINGS.set(pk, { d: d0, dd: mk(d0), ddm: mk(d0, true) }); }
    const { d, dd, ddm } = PROP_DRAWINGS.get(pk);
    const pivot = new THREE.Object3D(), mat = celMaterial({ map: dd.tex, normalMap: dd.nrm, gradient: grad, emissive: pr.kind === "lantern" ? 0.35 : 0.16 });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat); mesh.castShadow = true; pivot.add(mesh); scene.add(pivot);
    props[pr.id] = { pr, d, dd, ddm, pivot, mesh, mat, mode: d.mode, light: d.light };
  }

  // ---------------------------------------------------------------- per frame
  let lastFaceKey = "";
  const place2 = (s, A, B, kind, extra = {}) => {          // put a card on the bone A -> B (card coordinates)
    const dx = B.x - A.x, dy = B.y - A.y, len = Math.hypot(dx, dy) || 1e-6, ang = Math.atan2(dy, dx);
    s.pivot.position.set(A.x, A.y, 0);
    s.pivot.rotation.set(0, 0, kind === "up" ? ang - Math.PI / 2 : ang + Math.PI / 2);
    const L = extra.len ? Math.max(extra.min ?? 0.3, len / extra.len) : 1;
    s.pivot.scale.set(extra.sx ?? 1, L, 1);
  };

  // opts { fov, H }: the camera's vertical fov and the frame height in pixels. From them, the face's height on screen
  // (about 0.3 m skull to chin, scaled by the cast's height); under about 110 px the eyes are drawn simpler and bolder
  // (face.js p.small), in quarter steps so a moving camera changes them gradually and seldom.
  function update(t, cam, e = actor.at(t, cam), opts = {}) {
    const J = e.proj.joints, F = e.proj.frame, v = e.view, hv = e.hview;
    group.position.set(...e.sol.W.root); group.rotation.set(0, F.yaw, 0);
    const key = v.view === "front" || v.view === "back" ? "+" : v.dir > 0 ? "+" : "-";
    const lc = limbClass(v.view);
    // which drawing for each slot
    slots.torso.set(lib.torso[v.view + key]); slots.skirt.set(lib.skirt[v.view + key]);
    slots.neck.set(neck);
    for (const s of ["R", "L"]) {
      slots["upper" + s].set(upper); slots["fore" + s].set(fore); slots["thigh" + s].set(thigh); slots["shin" + s].set(shin);
      slots["foot" + s].set(lib.foot[lc + (lc === "front" ? "+" : key)]);
      // thumbs toward the midline in front, toward the facing direction in the side views
      const hk = v.view === "front" ? (s === "R" ? "+" : "-") : v.view === "back" ? (s === "R" ? "-" : "+") : key;
      slots["hand" + s].set(lib.hand[e.hands[s] + hk]);
      slots["grip" + s].set(e.hands[s] === "grip" ? lib.handFront[hk] : null);
      slots["hand" + s].hk = hk;
    }
    // the face: redraw only when it changed
    let small = 0;
    if (opts.fov && opts.H && cam) {
      const r = e.sol.W.root, h = (P.H || 1.75), d = Math.max(0.3, Math.hypot(r[0] - cam[0], r[1] + 0.88 * h - cam[1], r[2] - cam[2]));
      const facePx = ((0.17 * h) / (2 * d * Math.tan((opts.fov * Math.PI) / 360))) * opts.H;
      small = Math.round(4 * Math.min(1, Math.max(0, (110 - facePx) / 60))) / 4;
    }
    const fp = { ...e.face.params, small }, hkey = hv.view === "front" || hv.view === "back" ? "+" : hv.dir > 0 ? "+" : "-";
    const fk = hv.view + hkey + Object.values(fp).map((x) => x.toFixed(3)).join(",") + e.turn.toFixed(2);
    if (fk !== lastFaceKey) { drawHeadCard(hg, S, look, fp, hv, e.turn); headTex.needsUpdate = true; lastFaceKey = fk; }
    slots.head.set(head, headNrm[hv.view + hkey]);

    // bones
    const th = e.proj.theta, drawn = VIEW_ANGLE[v.view];
    const sx = silhouetteW(P.shW * 2, P.chestD, th) / (silhouetteW(P.shW * 2, P.chestD, drawn) || 1);
    place2(slots.torso, J.pelvis, J.neckBase, "up", { len: P.torso, sx: Math.min(1.25, Math.max(0.8, sx)), min: 0.6 });
    place2(slots.skirt, J.pelvis, { x: J.pelvis.x, y: J.pelvis.y + 1 }, "up", { sx: Math.min(1.2, Math.max(0.85, sx)) });      // a skirt hangs plumb from the waist
    place2(slots.neck, J.neckBase, J.headBase, "up");
    place2(slots.head, J.headBase, J.headTop, "up");
    for (const s of ["R", "L"]) {
      place2(slots["upper" + s], J["sh" + s], J["el" + s], "down", { len: P.upper, min: 0.3 });
      place2(slots["fore" + s], J["el" + s], J["wr" + s], "down", { len: P.fore, min: 0.3 });
      place2(slots["hand" + s], J["wr" + s], J["tip" + s], "down", { len: P.hand, min: 0.65 });
      place2(slots["grip" + s], J["wr" + s], J["tip" + s], "down", { len: P.hand, min: 0.65 });
      place2(slots["thigh" + s], J["hip" + s], J["kn" + s], "down", { len: P.thigh, min: 0.3 });
      place2(slots["shin" + s], J["kn" + s], J["an" + s], "down", { len: P.shin, min: 0.3 });
      const fs = slots["foot" + s]; fs.pivot.position.set(J["an" + s].x, J["an" + s].y, 0);
      fs.pivot.rotation.set(0, 0, lc === "side" ? -v.dir * (e.pitch[s] || 0) : 0); fs.pivot.scale.set(1, 1, 1);
    }
    // depth order: joint depth toward the camera plus a bias per part (arms in front of the head in front views)
    const dep = (a, b) => (J[a].depth + J[b].depth) / 2;
    const order = [
      ["torso", J.pelvis.depth * 0.3, 0], ["skirt", J.pelvis.depth * 0.3 + 0.002, 0], ["neck", -0.012, 0], ["head", J.headBase.depth * 0.5 + 0.006, 0],
    ];
    for (const s of ["R", "L"]) {
      const da = dep("sh" + s, "el" + s), df = dep("el" + s, "wr" + s);
      order.push(["upper" + s, da + 0.03, da], ["fore" + s, df + 0.032, df], ["hand" + s, df + 0.034, df], ["grip" + s, df + 0.04, df]);
      const dt = dep("hip" + s, "kn" + s);
      // thighs and shins stay behind the torso card (its hem covers the hip joints in every view)
      const tk = J.pelvis.depth * 0.3 - 0.001;
      order.push(["thigh" + s, Math.min(dt - 0.03, tk), dt], ["shin" + s, Math.min(dep("kn" + s, "an" + s) - 0.03, tk), dt], ["foot" + s, Math.min(J["an" + s].depth - 0.028, tk), dt]);
    }
    order.sort((a, b) => a[1] - b[1]);
    order.forEach(([n, , d], i) => {
      const sl = slots[n]; sl.pivot.position.z = i * 0.0035;
      const far = d < -0.06 ? 0.8 : 1; sl.mat.color.setScalar(far);         // the far limbs sit a little in shadow
    });
    // props
    const zHand = {}; order.forEach(([n], i) => { if (n.startsWith("hand")) zHand[n.slice(4)] = i * 0.0035; });
    const propOut = {};
    for (const id in props) {
      const p = props[id], st = actor.propAt(p.pr, t);
      propOut[id] = st;
      if (st.held) {
        if (p.pivot.parent !== group) group.add(p.pivot);
        const q = projectPoint(st.pos, e.sol.W.root, cam, F);
        const hk = slots["hand" + st.held].hk, d = hk === "-" ? p.ddm : p.dd;
        p.mat.map = d.tex; p.mat.emissiveMap = d.tex; p.mat.normalMap = d.nrm;
        p.mesh.scale.set(d.w, d.h, 1); p.mesh.position.set(d.w / 2 - d.ax, -(d.h / 2 - d.ay), 0);
        const W = J["wr" + st.held], T = J["tip" + st.held], ha = Math.atan2(T.y - W.y, T.x - W.x) + Math.PI / 2;
        const rot = p.mode === "hang" ? st.swing : ha + (p.pr.kind === "cane" ? 0 : (hk === "+" ? 1 : -1) * Math.PI / 2);
        p.pivot.position.set(q.x, q.y, (zHand[st.held] ?? 0) + 0.0018); p.pivot.rotation.set(0, 0, rot); p.pivot.scale.set(1, 1, 1);
      } else {
        if (p.pivot.parent !== scene) scene.add(p.pivot);
        const R = st.pos, Fp = cardFrameAt(R, cam);
        p.mat.map = p.dd.tex; p.mat.emissiveMap = p.dd.tex; p.mat.normalMap = p.dd.nrm;
        p.mesh.scale.set(p.dd.w, p.dd.h, 1); p.mesh.position.set(p.dd.w / 2 - p.dd.ax, -(p.dd.h / 2 - p.dd.ay), 0);
        p.pivot.position.set(R[0], R[1], R[2]); p.pivot.rotation.set(0, Fp.yaw, 0); p.pivot.scale.set(1, 1, 1);
      }
    }
    return { e, props: propOut };
  }
  return { group, update, look, slots, props, P };
}

// helpers: a world point projected onto a character's card (as rig.project does for joints)
function cardFrameAt(root, cam) {
  let n = [cam[0] - root[0], 0, cam[2] - root[2]]; const l = Math.hypot(n[0], n[2]) || 1; n = [n[0] / l, 0, n[2] / l];
  return { n, ex: [n[2], 0, -n[0]], yaw: Math.atan2(n[0], n[2]) };
}
function projectPoint(Pw, R, cam, F) {
  const d = v3.sub(Pw, cam), den = v3.dot(d, F.n), den0 = v3.dot(v3.sub(R, cam), F.n), t = Math.abs(den) > 1e-6 ? den0 / den : 1;
  const Q = v3.add(cam, v3.mul(d, t));
  return { x: v3.dot(v3.sub(Q, R), F.ex), y: Q[1] - R[1] };
}
export { headGeom };
