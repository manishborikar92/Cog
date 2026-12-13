// views.js: which drawing to show. Pure math: no DOM, no THREE.
//
// theta is the camera's angle to the character's facing (rig.project): 0 = facing the lens, +90 = facing
// screen right, 180 = facing away. The drawn views are front, three-quarter, profile and back; a view that
// faces left is the mirror of the one that faces right. The joints never depend on the view (rig.js projects
// them exactly), so a switch only swaps drawings, and the torso width follows the true silhouette width, which
// makes a turn read as a turn rather than a pop.
import { PI } from "./util.js";

const DEG = PI / 180;
export const VIEW_EDGES = { front: 22.5 * DEG, tq: 67.5 * DEG, profile: 140 * DEG };   // |theta| upper bounds
export const VIEW_ANGLE = { front: 0, tq: 45 * DEG, profile: 90 * DEG, back: PI };     // the angle each drawing shows

// -> { view: "front" | "tq" | "profile" | "back", dir: +1 (faces screen right) | -1, angle (the drawn angle, signed) }
export function chooseView(theta) {
  const a = Math.abs(theta), dir = theta >= 0 ? 1 : -1;
  const view = a < VIEW_EDGES.front ? "front" : a < VIEW_EDGES.tq ? "tq" : a < VIEW_EDGES.profile ? "profile" : "back";
  return { view, dir, angle: dir * VIEW_ANGLE[view] };
}

// the head turns further than the body: its view comes from the head's own facing (rig.project headTheta)
export const chooseHeadView = (headTheta) => chooseView(headTheta);

// drawing classes for limbs: front and back limbs show the boot from the front, the others from the side
export const limbClass = (view) => (view === "front" || view === "back" ? "front" : "side");

// which side is near the camera: facing screen right shows the character's right side
export const nearSide = (v) => (v.view === "front" || v.view === "back" ? null : v.dir > 0 ? "R" : "L");

// the face's horizontal turn inside a drawing (-1..1), from the residual between the true and the drawn angle
export function faceTurn(theta, v) {
  if (v.view === "back") return 0;
  const r = (theta - v.angle) / (45 * DEG);
  return Math.max(-1, Math.min(1, r * (v.view === "profile" ? 0.4 : 1)));
}
