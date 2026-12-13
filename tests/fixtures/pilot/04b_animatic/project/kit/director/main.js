// main.js: the director engine's page. Draws the compiled plan (kit/plan_data.js) as a pure function of the seek
// time: the set and its world-state timeline, the light states, the sky and VFX, the 2D cast as lit cards, the
// camera path of each scene, the transitions between scenes and the temp text. No scene code per episode.
import * as THREE from "three";
import { PLAN, CASTDATA, CAPTIONS, META } from "../plan_data.js";
import { makeStage, lightStates, mixState } from "./stage.js";
import { buildSet, practical } from "./sets/pieces.js";
import { makeSky, buildVfx } from "./vfx.js";
import { makeCamera, projectPoint } from "./camera.js";
import { buildPerformances, isVisible } from "./performances.js";
import { buildCharacter } from "../cast/character.js";
import { gradientMap } from "../cast/shade.js";
import { todBlend, stateAt, mergeEvents, popScale, smooth, clamp } from "./timeline.js";

const W = META.width, H = META.height;
const SET = PLAN.set || {};
const st = makeStage(document.getElementById("gl"), W, H, { shadowCentre: SET.shadow_centre ? [SET.shadow_centre[0], 0, SET.shadow_centre[1]] : [0, 0, 0], ...(PLAN.render || {}) });
const LS = lightStates(PLAN.light_states || {});
const CAM = makeCamera(PLAN);
const roles = buildPerformances(PLAN, CASTDATA, CAM.camAt);
const world = { lamp: 0 };
let setBuilt = null, sky = null, vfx = null;
const cast = [];

// ------------------------------------------------------------------ the cast as lit cards, and their props
function buildCast() {
  const grad = gradientMap();
  for (const r of roles) {
    const ch = buildCharacter(st.scene, r.cast, r.actor, { gradient: grad });
    const props = (r.perf.props || []).map((pr) => {
      const ev = pr.show ? mergeEvents([{ t0: pr.show[0], t1: pr.show[0] + 0.3, do: "enter", how: "scale" }, { t0: pr.show[1], t1: pr.show[1] + 0.3, do: "exit", how: "scale" }]) : null;
      let light = null;
      if (pr.lit) { const g = new THREE.Group(); st.scene.add(g); light = { g, pr: practical(g, { intensity: pr.light?.intensity ?? 1.1, range: pr.light?.range ?? 10, glow: pr.light?.glow ?? 0.32 }) }; }
      return { pr, ev, light, node: ch.props[pr.id] };
    });
    cast.push({ r, ch, props });
  }
}
const _w = new THREE.Vector3();
function castAt(t, camPos, fov = 45) {
  for (const c of cast) {
    const vis = isVisible(c.r, t);
    c.ch.group.visible = vis;
    if (vis) c.ch.update(t, camPos, undefined, { fov, H });
    for (const p of c.props) {
      const s = p.ev ? popScale(stateAt(p.ev, false, t)) : 1;
      const held = vis ? c.r.actor.propAt(p.pr, t).held : null;
      const show = s > 0.001 && (vis || !held);
      p.node.pivot.visible = show;
      if (show) p.node.pivot.scale.setScalar(Math.max(0.001, s));
      if (p.light) {
        const lit = p.pr.lit, k = show ? clamp(s, 0, 1) * smooth(t, lit[0], lit[0] + 0.4) * (1 - smooth(t, lit[1] - 0.4, lit[1])) : 0;
        // the halo sits on the lantern; the light itself stands a little in front of the card (toward the camera)
        // and above the lantern, so it washes the figure instead of burning a hot spot into the flat card
        p.node.pivot.getWorldPosition(_w);
        const dx = camPos[0] - _w.x, dz = camPos[2] - _w.z, dl = Math.hypot(dx, dz) || 1;
        p.light.g.position.set(_w.x, _w.y - 0.25 * Math.max(s, 0.001), _w.z);
        p.light.pr.light.position.set((dx / dl) * 0.9, 0.5, (dz / dl) * 0.9);
        p.light.pr.set(k, world.lamp);
      }
    }
  }
}

// ------------------------------------------------------------------ text: temp captions, on-screen text, projected labels, the slate
const elOst = document.getElementById("ost"), elCap = document.getElementById("cap"), elSlate = document.getElementById("slate");
const fade = (t, a, b, d = 0.2) => smooth(t, a - d, a) * (1 - smooth(t, b, b + d));
function textAt(t, shot) {
  const o = (PLAN.world.ost || []).find((x) => t >= x.t0 - 0.2 && t < x.t1 + 0.2);
  elOst.textContent = o ? o.text : ""; elOst.style.opacity = o ? String(fade(t, o.t0, o.t1)) : "0";
  const c = CAPTIONS.find((x) => t >= x.t0 && t < x.t1 + 0.3);
  elCap.textContent = c ? c.text : "";
  elSlate.textContent = `${META.slate} · ${shot.scene}`;
  for (const g of PLAN.world.tags || []) {
    const el = document.getElementById(g.id); if (!el) continue;
    const k = smooth(t, g.t0, g.t0 + 0.3) * (1 - smooth(t, g.t1 - 0.3, g.t1));
    el.style.opacity = String(k); if (k <= 0) continue;
    const q = projectPoint(shot, g.at, W / H);
    if (!q) { el.style.opacity = "0"; continue; }
    const x = clamp(q[0] * W, 0.22 * W, 0.78 * W), y = clamp(q[1] * H, 0.1 * H, 0.62 * H);
    el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%)`;
  }
}

// ------------------------------------------------------------------ the frame
function renderShot(shot, t) { st.setCamera(shot); castAt(t, shot.pos, shot.fov); st.draw(t); }
function renderAt(t) {
  const lb = todBlend(PLAN.world.tod, t), light = mixState(LS[lb.a], LS[lb.b], lb.u);
  st.applyLight(light); world.lamp = light.lamp;
  setBuilt.update(t, world); sky.update(t, light); vfx.update(t);
  const shot = CAM.camAt(t), tr = shot.tr;
  st.setWipe(0, false);
  if (tr && tr.type === "dissolve") { renderShot(tr.from, t); st.grab(); renderShot(tr.to, t); st.overlay(1 - smooth(tr.u, 0, 1)); }
  else if (tr && tr.type === "wipe") { st.setWipe(tr.u, true); renderShot(shot, t); }
  else if (tr && tr.type === "push_through") { renderShot(shot, t); st.overlay(1, tr.spec.texture || "#efe6cf"); }
  else renderShot(shot, t);
  textAt(t, shot);
}

(async () => {
  try {
    setBuilt = await buildSet(SET, { scene: st.scene, renderer: st.renderer });
    const races = PLAN.scenes.flatMap((sc) => sc.time_changes || []);
    sky = makeSky(st.scene, { centre: SET.shadow_centre || [0, 0], races });
    vfx = buildVfx(st.scene, PLAN.vfx || []);
    buildCast();
    renderAt(0);
    await st.renderer.compileAsync(st.scene, st.camera);
    window.__director = { camAt: CAM.camAt, roles, renderAt };
    window.addEventListener("hf-seek", (e) => renderAt(e.detail.time));
    window.__sceneDone(true);
  } catch (err) { console.error("director build failed", err); document.body.dataset.error = String((err && err.stack) || err); window.__sceneDone(false); }
})();
