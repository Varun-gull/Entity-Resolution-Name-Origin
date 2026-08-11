import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin";
const OUT = `${ROOT}/deck_build/concepts`;
const LOGO = `${ROOT}/assets/logo.png`;
const W = 1280;
const H = 720;

function T(slide, value, x, y, w, h, s = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = value;
  const st = {
    fontSize: s.size ?? 15,
    bold: s.bold ?? false,
    color: s.color ?? "#333333",
    alignment: s.align ?? "left",
  };
  if (s.spacing !== undefined) st.characterSpacing = s.spacing;
  if (s.leading !== undefined) st.lineSpacing = s.leading;
  shape.text.style = st;
  return shape;
}

function R(slide, x, y, w, h, fill, line = "none", radius = "rounded-none") {
  return slide.shapes.add({
    geometry: "roundRect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: line === "none" ? 0 : 1 },
    borderRadius: radius,
  });
}

async function LOGOIMG(slide, x, y, size) {
  const bytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: bytes,
    contentType: "image/png",
    alt: "ManTech",
    fit: "contain",
    position: { left: x, top: y, width: size, height: size },
  });
}

// =====================================================================
// CONCEPT A — "Graphite Keynote": dark throughout, gold accent,
// elevated surfaces. Premium product-keynote energy.
// =====================================================================
const A = {
  bg: "#14161A",
  card: "#1D2026",
  edge: "#2C313B",
  white: "#FFFFFF",
  dim: "#9AA2B1",
  gold: "#F0B429",
  goldDim: "#8A6A1E",
  track: "#2C313B",
  base: "#525A6B",
};

async function conceptA() {
  const p = Presentation.create({ slideSize: { width: W, height: H } });

  // -- A1 title
  {
    const s = p.slides.add();
    s.background.fill = A.bg;
    await LOGOIMG(s, 72, 56, 48);
    T(s, "SUMMER RESEARCH PROJECT", 72, 168, 600, 22, { size: 12, bold: true, color: A.gold, spacing: 2.6 });
    T(s, "Name Origin\nIntelligence", 72, 202, 780, 200, {
      size: 74,
      bold: true,
      color: A.white,
      spacing: -2.4,
      leading: 1.0,
    });
    T(s, "Convention-aware entity resolution for personal names", 72, 400, 700, 32, { size: 20, color: A.dim });
    T(s, "Varun Gullanki", 72, 452, 500, 32, { size: 22, bold: true, color: A.white });

    const stats = [
      ["12,000", "pairs benchmarked"],
      ["+0.18", "F1 lift"],
      ["70%", "fewer missed matches"],
    ];
    stats.forEach(([v, l], i) => {
      const x = 72 + i * 380;
      R(s, x, 540, 356, 116, A.card, A.edge, "rounded-lg");
      T(s, v, x + 28, 560, 300, 48, { size: 38, bold: true, color: A.gold, spacing: -1 });
      T(s, l.toUpperCase(), x + 28, 612, 300, 22, { size: 10.5, bold: true, color: A.dim, spacing: 1.6 });
    });
  }

  // -- A2 results
  {
    const s = p.slides.add();
    s.background.fill = A.bg;
    T(s, "RESULTS", 72, 56, 400, 22, { size: 12, bold: true, color: A.gold, spacing: 2.6 });
    T(s, "Baseline vs convention-aware", 72, 82, 900, 54, { size: 40, bold: true, color: A.white, spacing: -1.2 });

    R(s, 72, 168, 680, 452, A.card, A.edge, "rounded-lg");
    T(s, "PERFORMANCE", 104, 198, 400, 20, { size: 11, bold: true, color: A.dim, spacing: 2.2 });
    const bars = [
      ["Scaled synthetic · F1", 0.63, 0.81],
      ["Scaled synthetic · recall", 0.8, 0.94],
      ["Independent holdout · F1", 0.72, 0.83],
      ["Real Wikidata slice · F1", 0.77, 0.95],
    ];
    bars.forEach(([label, b, a], i) => {
      const y = 240 + i * 92;
      T(s, label, 104, y, 400, 24, { size: 15, bold: true, color: A.white });
      T(s, `${Math.round(b * 100)} → ${Math.round(a * 100)}`, 520, y, 200, 24, {
        size: 15,
        bold: true,
        color: A.gold,
        align: "right",
      });
      R(s, 104, y + 34, 616, 10, A.track, "none", "rounded-full");
      R(s, 104, y + 34, 616 * b, 10, A.base, "none", "rounded-full");
      R(s, 104 + 616 * b, y + 34, 616 * (a - b), 10, A.gold, "none", "rounded-full");
    });

    R(s, 776, 168, 432, 452, A.card, A.edge, "rounded-lg");
    T(s, "TOP PER-FAMILY LIFT", 808, 198, 400, 20, { size: 11, bold: true, color: A.dim, spacing: 2.2 });
    const lifts = [
      ["Western given + surname", "+0.50"],
      ["South Indian initials", "+0.44"],
      ["Nicknames & diminutives", "+0.41"],
      ["Slavic patronymic", "+0.37"],
      ["Particles", "+0.26"],
      ["Chinese romanization", "+0.18"],
    ];
    lifts.forEach(([f, l], i) => {
      const y = 246 + i * 58;
      T(s, f, 808, y, 280, 24, { size: 14.5, color: A.white });
      T(s, l, 1060, y, 116, 24, { size: 14.5, bold: true, color: A.gold, align: "right" });
      if (i < lifts.length - 1) R(s, 808, y + 38, 368, 1, A.edge);
    });
  }
  return p;
}

// =====================================================================
// CONCEPT B — "Color Block": bold split fields, oxblood + warm sand.
// Agency/editorial confidence, heavy type, flat color.
// =====================================================================
const B = {
  deep: "#1F2A56",
  deepSoft: "#E9EBF3",
  paper: "#FAFAF7",
  ink: "#161A24",
  body: "#4A5163",
  accent: "#E2603C",
  accentSoft: "#FCEAE4",
  white: "#FFFFFF",
  dim: "#A9B2CC",
  line: "#DCDFE8",
};

async function conceptB() {
  const p = Presentation.create({ slideSize: { width: W, height: H } });

  // -- B1 title
  {
    const s = p.slides.add();
    s.background.fill = B.paper;
    R(s, 0, 0, 512, H, B.deep);
    await LOGOIMG(s, 64, 56, 48);
    T(s, "SUMMER RESEARCH\nPROJECT · MANTECH", 64, 168, 400, 60, {
      size: 12,
      bold: true,
      color: B.accent,
      spacing: 2.4,
      leading: 1.5,
    });
    const stats = [
      ["12,000", "pairs benchmarked"],
      ["+0.18", "F1 lift over baseline"],
      ["70%", "fewer missed matches"],
    ];
    stats.forEach(([v, l], i) => {
      const y = 292 + i * 116;
      T(s, v, 64, y, 380, 52, { size: 42, bold: true, color: B.white, spacing: -1.4 });
      T(s, l.toUpperCase(), 64, y + 54, 380, 22, { size: 10.5, bold: true, color: B.dim, spacing: 1.6 });
    });

    T(s, "Name Origin\nIntelligence", 576, 196, 660, 210, {
      size: 68,
      bold: true,
      color: B.ink,
      spacing: -2.2,
      leading: 1.0,
    });
    R(s, 576, 428, 96, 5, B.accent);
    T(s, "Convention-aware entity resolution\nfor personal names", 576, 458, 620, 70, {
      size: 20,
      color: B.body,
      leading: 1.3,
    });
    T(s, "Varun Gullanki", 576, 552, 500, 32, { size: 22, bold: true, color: B.ink });
  }

  // -- B2 results
  {
    const s = p.slides.add();
    s.background.fill = B.paper;
    R(s, 0, 0, W, 148, B.deep);
    T(s, "RESULTS", 64, 44, 400, 22, { size: 12, bold: true, color: B.accent, spacing: 2.6 });
    T(s, "Baseline vs convention-aware", 64, 70, 900, 52, { size: 38, bold: true, color: B.white, spacing: -1.2 });

    const bars = [
      ["Scaled synthetic · F1", 0.63, 0.81],
      ["Scaled synthetic · recall", 0.8, 0.94],
      ["Independent holdout · F1", 0.72, 0.83],
      ["Real Wikidata slice · F1", 0.77, 0.95],
    ];
    bars.forEach(([label, b, a], i) => {
      const y = 200 + i * 96;
      T(s, label, 64, y, 400, 24, { size: 15, bold: true, color: B.ink });
      T(s, `${Math.round(b * 100)} → ${Math.round(a * 100)}`, 420, y, 200, 24, {
        size: 15,
        bold: true,
        color: B.accent,
        align: "right",
      });
      R(s, 64, y + 34, 556, 12, B.deepSoft, "none", "rounded-none");
      R(s, 64, y + 34, 556 * b, 12, B.deep, "none", "rounded-none");
      R(s, 64 + 556 * b, y + 34, 556 * (a - b), 12, B.accent, "none", "rounded-none");
    });

    R(s, 668, 196, 548, 396, B.deepSoft);
    T(s, "TOP PER-FAMILY LIFT", 708, 228, 400, 20, { size: 11, bold: true, color: B.deep, spacing: 2.2 });
    const lifts = [
      ["Western given + surname", "+0.50"],
      ["South Indian initials", "+0.44"],
      ["Nicknames & diminutives", "+0.41"],
      ["Slavic patronymic", "+0.37"],
      ["Particles", "+0.26"],
      ["Chinese romanization", "+0.18"],
    ];
    lifts.forEach(([f, l], i) => {
      const y = 274 + i * 52;
      T(s, f, 708, y, 300, 24, { size: 14.5, color: B.ink });
      T(s, l, 1040, y, 136, 24, { size: 14.5, bold: true, color: B.accent, align: "right" });
    });
  }
  return p;
}

// =====================================================================
// CONCEPT C — "Soft Product UI": warm light canvas, white rounded
// panels, indigo accent. Contemporary SaaS / product-doc feel.
// =====================================================================
const Cx = {
  canvas: "#F1F3F7",
  panel: "#FFFFFF",
  edge: "#E4E8EF",
  ink: "#141A2A",
  body: "#5A6478",
  dim: "#8C97AB",
  accent: "#4338CA",
  accentSoft: "#EEEBFF",
  gain: "#0E9F6E",
  gainSoft: "#E6F7F0",
  track: "#E9EDF3",
  base: "#B4BECD",
};

async function conceptC() {
  const p = Presentation.create({ slideSize: { width: W, height: H } });

  // -- C1 title
  {
    const s = p.slides.add();
    s.background.fill = Cx.canvas;
    R(s, 48, 48, 1184, 624, Cx.panel, Cx.edge, "rounded-lg");
    await LOGOIMG(s, 96, 96, 46);

    R(s, 96, 194, 268, 34, Cx.accentSoft, "none", "rounded-full");
    T(s, "SUMMER RESEARCH PROJECT", 110, 201, 240, 20, { size: 10.5, bold: true, color: Cx.accent, spacing: 1.8 });

    T(s, "Name Origin\nIntelligence", 96, 246, 760, 190, {
      size: 68,
      bold: true,
      color: Cx.ink,
      spacing: -2.2,
      leading: 1.0,
    });
    T(s, "Convention-aware entity resolution for personal names", 96, 448, 700, 32, { size: 19, color: Cx.body });
    T(s, "Varun Gullanki", 96, 500, 500, 30, { size: 20, bold: true, color: Cx.ink });

    const stats = [
      ["12,000", "pairs benchmarked"],
      ["+0.18", "F1 lift"],
      ["70%", "fewer missed"],
    ];
    stats.forEach(([v, l], i) => {
      const x = 900 + 0;
      const y = 220 + i * 132;
      R(s, x, y, 284, 108, Cx.canvas, "none", "rounded-lg");
      T(s, v, x + 24, y + 20, 240, 42, { size: 32, bold: true, color: Cx.accent, spacing: -1 });
      T(s, l.toUpperCase(), x + 24, y + 66, 240, 20, { size: 10, bold: true, color: Cx.dim, spacing: 1.6 });
    });
  }

  // -- C2 results
  {
    const s = p.slides.add();
    s.background.fill = Cx.canvas;
    R(s, 48, 48, 268, 34, Cx.accentSoft, "none", "rounded-full");
    T(s, "RESULTS", 62, 55, 240, 20, { size: 10.5, bold: true, color: Cx.accent, spacing: 1.8 });
    T(s, "Baseline vs convention-aware", 48, 96, 900, 50, { size: 36, bold: true, color: Cx.ink, spacing: -1 });

    R(s, 48, 168, 700, 456, Cx.panel, Cx.edge, "rounded-lg");
    T(s, "PERFORMANCE", 80, 196, 400, 20, { size: 10.5, bold: true, color: Cx.dim, spacing: 1.8 });
    const bars = [
      ["Scaled synthetic · F1", 0.63, 0.81],
      ["Scaled synthetic · recall", 0.8, 0.94],
      ["Independent holdout · F1", 0.72, 0.83],
      ["Real Wikidata slice · F1", 0.77, 0.95],
    ];
    bars.forEach(([label, b, a], i) => {
      const y = 246 + i * 92;
      T(s, label, 80, y, 400, 24, { size: 15, bold: true, color: Cx.ink });
      R(s, 596, y - 2, 92, 28, Cx.gainSoft, "none", "rounded-full");
      T(s, `+${Math.round((a - b) * 100)}`, 596, y + 3, 92, 22, { size: 13, bold: true, color: Cx.gain, align: "center" });
      T(s, `${Math.round(b * 100)} → ${Math.round(a * 100)}`, 400, y, 180, 24, {
        size: 15,
        bold: true,
        color: Cx.body,
        align: "right",
      });
      R(s, 80, y + 36, 608, 10, Cx.track, "none", "rounded-full");
      R(s, 80, y + 36, 608 * b, 10, Cx.base, "none", "rounded-full");
      R(s, 80 + 608 * b, y + 36, 608 * (a - b), 10, Cx.gain, "none", "rounded-full");
    });

    R(s, 772, 168, 460, 456, Cx.panel, Cx.edge, "rounded-lg");
    T(s, "TOP PER-FAMILY LIFT", 804, 196, 400, 20, { size: 10.5, bold: true, color: Cx.dim, spacing: 1.8 });
    const lifts = [
      ["Western given + surname", "+0.50"],
      ["South Indian initials", "+0.44"],
      ["Nicknames & diminutives", "+0.41"],
      ["Slavic patronymic", "+0.37"],
      ["Particles", "+0.26"],
      ["Chinese romanization", "+0.18"],
    ];
    lifts.forEach(([f, l], i) => {
      const y = 248 + i * 58;
      T(s, f, 804, y + 4, 292, 24, { size: 14.5, color: Cx.ink });
      R(s, 1108, y, 92, 30, Cx.accentSoft, "none", "rounded-full");
      T(s, l, 1108, y + 6, 92, 22, { size: 13, bold: true, color: Cx.accent, align: "center" });
    });
  }
  return p;
}

async function main() {
  await fs.mkdir(OUT, { recursive: true });
  try {
    const files = await fs.readdir(OUT);
    await Promise.all(files.map((f) => fs.rm(`${OUT}/${f}`, { force: true })));
  } catch {}

  const concepts = [
    ["A-graphite", await conceptA()],
    ["B-colorblock", await conceptB()],
    ["C-softpanel", await conceptC()],
  ];

  for (const [name, p] of concepts) {
    for (const [i, slide] of p.slides.items.entries()) {
      const png = await p.export({ slide, format: "png", scale: 1 });
      await fs.writeFile(`${OUT}/${name}-${i + 1}.png`, new Uint8Array(await png.arrayBuffer()));
    }
    const pptx = await PresentationFile.exportPptx(p);
    await pptx.save(`${OUT}/${name}.pptx`);
  }
  console.log("concepts written to", OUT);
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
