// parts/index.js: the parts grammar. A cast member is data (cast/*.json); this file fills the defaults and lists
// every style the drawings know, so a period cast can be assembled without new code.
export const GRAMMAR = {
  body: { build: "-1 thin .. 0 average .. 1 heavy", heads: "4.6 adult, 4.0-4.3 teen, 3.4-3.8 child", stoop: "0..1 (the elderly)", sex: ["m", "f"] },
  hair: ["short", "parted", "curly", "bun", "long", "balding", "bald"],
  beard: ["none", "full", "moustache", "goatee", "mutton", "stubble"],
  hat: ["none", "bowler", "top", "flatcap", "boater", "bonnet"],
  clothes: { layers: ["shirt", "vest", "coat (jacket | frock | buttoned)", "overalls", "apron", "dress + skirt", "suspenders", "belt", "tie | bowtie", "rolled sleeves", "shorts"],
    colours: ["shirt", "vest", "coatColor", "trousers", "overalls", "apron", "dress", "skirt", "stockings", "shoes", "belt", "buttons", "chain", "collar", "cuff", "tie", "bowtie", "suspenders"] },
  face: { nose: ["round", "long", "button"], extras: ["lines (age)", "rosy", "eyeK (eye size)", "brows", "iris", "browK"] },
};

// period palettes (early 1900s, muted and warm); used as defaults, a cast file can name any colour
export const PALETTE = {
  ink: "#3a2418", skin: ["#f0c19a", "#e3a77c", "#c98a5e", "#9c6644", "#6e4630", "#f5d2b5"],
  hair: { ginger: "#c4602b", brown: "#5a3a24", black: "#2a201c", blond: "#d8b36a", grey: "#a9a6a0", white: "#e6e2da" },
  cloth: { linen: "#f4efe6", red: "#c7392b", navy: "#3a4f7a", charcoal: "#2a2a33", brown: "#6b4a32", olive: "#6b6a3a", denim: "#4c5f86", canvas: "#c9b38a", plum: "#6a4a7a", green: "#3f6650", mustard: "#c99a3a" },
};

export function resolveLook(c) {
  const skin = c.skin || PALETTE.skin[0];
  return {
    id: c.id, name: c.name, sex: c.body?.sex || "m", child: (c.body?.heads ?? 4.6) < 4.0,
    ink: c.ink || PALETTE.ink, skin, skinShade: c.skinShade,
    brows: c.face?.brows || c.hair?.color || PALETTE.hair.brown, iris: c.face?.iris || "#2b1d16", browK: c.face?.browK,
    nose: c.face?.nose || "round", lines: c.face?.lines || 0, rosy: c.face?.rosy || 0, eyeK: c.face?.eyeK, headW: c.face?.headW,
    mouth: c.face?.mouth,
    hair: { style: "short", color: PALETTE.hair.brown, ...(c.hair || {}) },
    beard: { style: "none", ...(c.beard || {}) },
    hat: { style: "none", ...(c.hat || {}) },
    clothes: { shirt: PALETTE.cloth.linen, trousers: PALETTE.cloth.navy, shoes: "#3b2a20", ...(c.clothes || {}) },
  };
}
