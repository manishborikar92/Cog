/* Cog & Code 2.5D editorial/silhouette character kit (non-speaking only — no lip-sync or visemes).
   Deterministic, seek-safe SVG rig helpers driven by GSAP timelines and CC.rand().
   Narrator is always voice-only; characters illustrate concepts, actions, scale, and reactions silently. */
(function () {
  const CC = (window.CC = window.CC || {});
  const NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    const node = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      node.setAttribute(k, String(v));
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  // Non-speaking brow + eye presets (subtle editorial readability, zero mouth animation).
  const EXPRESSIONS = {
    neutral: { browL: 0, browR: 0, browLY: 0, browRY: 0, eyeScaleY: 1.0 },
    curious: { browL: -9, browR: 4, browLY: -3, browRY: 0, eyeScaleY: 1.08 },
    surprised: { browL: -12, browR: 12, browLY: -5, browRY: -5, eyeScaleY: 1.28 },
    focused: { browL: 10, browR: -10, browLY: 2, browRY: 2, eyeScaleY: 0.78 },
    skeptical: { browL: 7, browR: -10, browLY: 2, browRY: -3, eyeScaleY: 0.88 },
    aha: { browL: -10, browR: 10, browLY: -4, browRY: -4, eyeScaleY: 1.22 },
  };

  // Joint rotations (degrees relative to downward-hanging limb/neutral upright torso).
  const POSES = {
    stand: { torso: 0, head: 0, uArmL: 12, fArmL: -10, uArmR: -12, fArmR: 10, thighL: 4, shinL: 0, thighR: -4, shinR: 0, bobY: 0 },
    point: { torso: 5, head: -3, uArmL: 16, fArmL: -14, uArmR: -78, fArmR: -12, thighL: 6, shinL: 0, thighR: -6, shinR: 4, bobY: 0 },
    reach: { torso: 10, head: -6, uArmL: -24, fArmL: -18, uArmR: -102, fArmR: -14, thighL: 14, shinL: -6, thighR: -12, shinR: 10, bobY: 4 },
    think: { torso: -2, head: 9, uArmL: 10, fArmL: -6, uArmR: -46, fArmR: -92, thighL: 4, shinL: 0, thighR: -4, shinR: 0, bobY: 0 },
    shrug: { torso: -2, head: 6, uArmL: 46, fArmL: -68, uArmR: -46, fArmR: 68, thighL: 5, shinL: 0, thighR: -5, shinR: 0, bobY: -4 },
    hold: { torso: 4, head: 4, uArmL: -32, fArmL: -58, uArmR: -38, fArmR: -52, thighL: 4, shinL: 0, thighR: -4, shinR: 0, bobY: 2 },
    lean: { torso: 14, head: -8, uArmL: 24, fArmL: -18, uArmR: -28, fArmR: -22, thighL: -10, shinL: 14, thighR: 18, shinR: -4, bobY: 6 },
    stepA: { torso: 7, head: -4, uArmL: -24, fArmL: -20, uArmR: 26, fArmR: -16, thighL: -24, shinL: 14, thighR: 22, shinR: 18, bobY: -4 },
    stepB: { torso: 7, head: -4, uArmL: 26, fArmL: -16, uArmR: -24, fArmR: -20, thighL: 22, shinL: 18, thighR: -24, shinR: 14, bobY: -4 },
  };

  function createCharacter(parent, opts) {
    const o = opts || {};
    const id = o.id || "char_" + CC.hash(String(o.seed || o.x || 1)).toString(36).slice(0, 6);
    const scale = Number(o.scale ?? 1);
    const facing = o.facing === "left" ? -1 : 1;
    const coat = o.coat || "var(--paper-2, #b9c0cc)";
    const trousers = o.trousers || "var(--ink-3, #242d41)";
    const skin = o.skin || "var(--paper, #f3eee4)";
    const accent = o.accent || "var(--accent, #ffb23f)";
    const rim = o.rim || "var(--rim, #93c6ff)";
    const ink = o.ink || "var(--ink-0, #06090f)";

    const root = el("g", { id }, parent);
    const flip = el("g", { id: `${id}-flip` }, root);
    const body = el("g", { id: `${id}-body` }, flip);
    const breath = el("g", { id: `${id}-breath` }, body);
    let posX = Number(o.x || 0);
    let eyeScaleY = 1.0;
    if (window.gsap) {
      window.gsap.set(root, { x: posX, y: Number(o.y || 0), scale });
      window.gsap.set(flip, { scaleX: facing, scaleY: 1 });
    }

    // Subtle ground contact shadow
    el("ellipse", { cx: 0, cy: 118, rx: 38, ry: 8, fill: ink, opacity: 0.42 }, body);

    // Legs (behind torso)
    const hipL = el("g", { id: `${id}-hipL` }, body);
    el("rect", { x: -16, y: 12, width: 15, height: 56, rx: 7, fill: trousers }, hipL);
    const shinL = el("g", { id: `${id}-shinL` }, hipL);
    el("rect", { x: -15, y: 62, width: 13, height: 52, rx: 6, fill: trousers }, shinL);
    el("rect", { x: -16, y: 108, width: 22, height: 9, rx: 4, fill: ink }, shinL);

    const hipR = el("g", { id: `${id}-hipR` }, body);
    el("rect", { x: 2, y: 12, width: 15, height: 56, rx: 7, fill: trousers }, hipR);
    const shinR = el("g", { id: `${id}-shinR` }, hipR);
    el("rect", { x: 3, y: 62, width: 13, height: 52, rx: 6, fill: trousers }, shinR);
    el("rect", { x: 2, y: 108, width: 22, height: 9, rx: 4, fill: ink }, shinR);

    // Back arm
    const torso = el("g", { id: `${id}-torso` }, breath);
    const uArmL = el("g", { id: `${id}-uArmL` }, torso);
    el("rect", { x: -29, y: -66, width: 13, height: 48, rx: 6, fill: coat, opacity: 0.86 }, uArmL);
    const fArmL = el("g", { id: `${id}-fArmL` }, uArmL);
    el("rect", { x: -28, y: -24, width: 11, height: 42, rx: 5, fill: coat, opacity: 0.86 }, fArmL);
    el("circle", { cx: -22.5, cy: 21, r: 6.5, fill: skin }, fArmL);

    // Torso coat + subtle rim highlight + accent lapel badge/stripe
    el("path", { d: "M -24 -70 Q 0 -78 24 -70 L 20 18 Q 0 24 -20 18 Z", fill: coat }, torso);
    el("path", { d: "M 18 -69 L 24 -70 L 20 18 L 15 19 Z", fill: rim, opacity: 0.25 }, torso);
    el("rect", { x: -5, y: -68, width: 10, height: 22, rx: 3, fill: accent }, torso);

    // Neck + Head (no mouth visemes)
    el("rect", { x: -7, y: -86, width: 14, height: 18, rx: 5, fill: skin }, torso);
    const head = el("g", { id: `${id}-head` }, torso);
    el("ellipse", { cx: 0, cy: -112, rx: 24, ry: 27, fill: skin }, head);
    el("path", { d: "M -23 -114 C -24 -144, 24 -144, 23 -114 C 14 -126, -6 -128, -23 -114 Z", fill: ink }, head);

    // Eyes + gaze + brows
    const gaze = el("g", { id: `${id}-gaze` }, head);
    const eyeL = el("ellipse", { id: `${id}-eyeL`, cx: 5, cy: -110, rx: 2.8, ry: 3.4, fill: ink }, gaze);
    const eyeR = el("ellipse", { id: `${id}-eyeR`, cx: 15, cy: -110, rx: 2.8, ry: 3.4, fill: ink }, gaze);
    const browL = el("line", { id: `${id}-browL`, x1: 1, y1: -118, x2: 9, y2: -118, stroke: ink, "stroke-width": 2.4, "stroke-linecap": "round" }, gaze);
    const browR = el("line", { id: `${id}-browR`, x1: 11, y1: -118, x2: 19, y2: -118, stroke: ink, "stroke-width": 2.4, "stroke-linecap": "round" }, gaze);

    // Front arm
    const uArmR = el("g", { id: `${id}-uArmR` }, torso);
    el("rect", { x: 15, y: -66, width: 14, height: 48, rx: 7, fill: coat }, uArmR);
    const fArmR = el("g", { id: `${id}-fArmR` }, uArmR);
    el("rect", { x: 16, y: -24, width: 12, height: 42, rx: 6, fill: coat }, fArmR);
    const handR = el("circle", { cx: 22, cy: 21, r: 6.8, fill: skin }, fArmR);

    // Pivot registrations
    const pivots = {
      torso: [torso, "0px 14px"],
      head: [head, "0px -86px"],
      uArmL: [uArmL, "-22px -62px"],
      fArmL: [fArmL, "-22px -22px"],
      uArmR: [uArmR, "22px -62px"],
      fArmR: [fArmR, "22px -22px"],
      hipL: [hipL, "-8px 14px"],
      shinL: [shinL, "-8px 64px"],
      hipR: [hipR, "9px 14px"],
      shinR: [shinR, "9px 64px"],
      eyeL: [eyeL, "5px -110px"],
      eyeR: [eyeR, "15px -110px"],
      browL: [browL, "5px -118px"],
      browR: [browR, "15px -118px"],
    };
    if (window.gsap) {
      for (const [node, origin] of Object.values(pivots)) {
        window.gsap.set(node, { svgOrigin: origin });
      }
    }

    const rig = {
      id,
      root,
      flip,
      body,
      torso,
      head,
      gaze,
      eyes: [eyeL, eyeR],
      brows: [browL, browR],
      handAnchorR: handR,
      facing,
      parts: { torso, head, uArmL, fArmL, uArmR, fArmR, hipL, shinL, hipR, shinR },
      setPose(tl, at, poseName, pOpts) {
        const pose = typeof poseName === "string" ? POSES[poseName] || POSES.stand : poseName;
        const dur = (pOpts && pOpts.duration) ?? 0.38;
        const ease = (pOpts && pOpts.ease) ?? "power2.out";
        tl.to(body, { y: pose.bobY || 0, duration: dur, ease }, at);
        for (const [k, part] of Object.entries(rig.parts)) {
          tl.to(part, { rotation: pose[k] || 0, duration: dur, ease }, at);
        }
        return rig;
      },
      gesture(tl, at, poseName, gOpts) {
        // Subtle anticipation + settle into target pose.
        const dur = (gOpts && gOpts.duration) ?? 0.42;
        tl.to(torso, { y: 3, duration: 0.08, ease: "power1.in" }, at);
        rig.setPose(tl, at + 0.08, poseName, { duration: dur, ease: (gOpts && gOpts.ease) || "back.out(1.4)" });
        tl.to(torso, { y: 0, duration: 0.22, ease: "power2.out" }, at + 0.08 + dur * 0.6);
        return rig;
      },
      setExpression(tl, at, exprName, eOpts) {
        const ex = EXPRESSIONS[exprName] || EXPRESSIONS.neutral;
        const dur = (eOpts && eOpts.duration) ?? 0.22;
        eyeScaleY = ex.eyeScaleY;
        tl.to(browL, { rotation: ex.browL, y: ex.browLY, duration: dur, ease: "power2.out" }, at);
        tl.to(browR, { rotation: ex.browR, y: ex.browRY, duration: dur, ease: "power2.out" }, at);
        tl.to(rig.eyes, { scaleY: ex.eyeScaleY, duration: dur, ease: "power2.out" }, at);
        return rig;
      },
      lookAt(tl, at, dx, dy, lOpts) {
        const dur = (lOpts && lOpts.duration) ?? 0.28;
        const cx = Math.max(-4, Math.min(4, dx || 0));
        const cy = Math.max(-3, Math.min(3, dy || 0));
        tl.to(gaze, { x: cx, y: cy, duration: dur, ease: "power2.out" }, at);
        return rig;
      },
      face(tl, at, dir) {
        rig.facing = dir === "left" ? -1 : 1;
        tl.to(flip, { scaleX: rig.facing, duration: 0.22, ease: "power2.inOut" }, at);
        return rig;
      },
      idleBreath(tl, start, end, bOpts) {
        const period = (bOpts && bOpts.period) ?? 2.8;
        const amp = (bOpts && bOpts.amp) ?? 2.2;
        let t = start;
        let phase = 0;
        while (t < end - 0.1) {
          const half = Math.min(period / 2, end - t);
          tl.to(breath, { y: phase ? 0 : -amp, scaleY: phase ? 1 : 1.012, duration: half, ease: "sine.inOut", svgOrigin: "0px 14px" }, t);
          t += half;
          phase = 1 - phase;
        }
        return rig;
      },
      blinkLoop(tl, start, end, seed) {
        const r = CC.rand(seed ?? `${id}-blink`);
        let t = start + r.range(1.1, 2.6);
        while (t < end - 0.2) {
          const targetEye = eyeScaleY;
          tl.to(rig.eyes, { scaleY: 0.08, duration: 0.05, ease: "power1.in" }, t);
          tl.to(rig.eyes, { scaleY: targetEye, duration: 0.07, ease: "power1.out" }, t + 0.06);
          t += r.range(2.4, 4.6);
        }
        return rig;
      },
      walk(tl, at, dx, steps, wOpts) {
        const count = Math.max(1, steps || 4);
        const stepDur = ((wOpts && wOpts.duration) ?? count * 0.34) / count;
        posX += dx;
        tl.to(root, { x: posX, duration: stepDur * count, ease: "none" }, at);
        for (let i = 0; i < count; i++) {
          rig.setPose(tl, at + i * stepDur, i % 2 === 0 ? "stepA" : "stepB", { duration: stepDur * 0.9, ease: "sine.inOut" });
        }
        rig.setPose(tl, at + count * stepDur, "stand", { duration: 0.25, ease: "power2.out" });
        return rig;
      },
    };
    return rig;
  }

  CC.character = { create: createCharacter, POSES, EXPRESSIONS };
})();
