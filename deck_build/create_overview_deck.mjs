import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin";
const OUT = `${ROOT}/Name_Origin_Intelligence_Overview.pptx`;
const TMP = `${ROOT}/deck_build/overview`;
const LOGO = `${ROOT}/assets/logo.png`;

const W = 1280;
const H = 720;

const C = {
  canvas: "#F1F3F7",
  panel: "#FFFFFF",
  edge: "#E4E8EF",
  inner: "#F4F6FA",
  rule: "#EDF1F6",
  ink: "#141A2A",
  body: "#5A6478",
  dim: "#8C97AB",
  accent: "#4338CA",
  accentSoft: "#EEEBFF",
  accentDeep: "#312E81",
  accentPale: "#C7D2FE",
  gain: "#0E9F6E",
  gainSoft: "#E6F7F0",
  warn: "#DC2626",
  warnSoft: "#FEECEC",
  caution: "#B45309",
  cautionSoft: "#FDF0E3",
  track: "#E9EDF3",
  base: "#B4BECD",
};

const M = 48;
const RIGHT = W - M;
const CW = W - M * 2;

// Text boxes carry ~19px horizontal inset; rendered line height is
// fontSize x leading x 1.2. Both are accounted for in the measurements here.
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
    color: s.color ?? C.body,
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

const card = (slide, x, y, w, h) => R(slide, x, y, w, h, C.panel, C.edge, "rounded-lg");
const tile = (slide, x, y, w, h, fill = C.inner) => R(slide, x, y, w, h, fill, "none", "rounded-lg");
const rule = (slide, x, y, w, color = C.rule) => R(slide, x, y, w, 1, color);

const label = (slide, value, x, y, w, color = C.dim, size = 10.5) =>
  T(slide, value.toUpperCase(), x, y, w, size + 9, { size, bold: true, color, spacing: 1.8 });

// Auto-width pill.
function pill(slide, text, x, y, fill = C.accentSoft, color = C.accent, size = 10.5, h = 32) {
  const up = text.toUpperCase();
  const w = Math.round(up.length * (size * 0.58 + 1.8)) + 52;
  R(slide, x, y, w, h, fill, "none", "rounded-full");
  T(slide, up, x, y + (h - 20) / 2 - 1, w, 20, { size, bold: true, color, spacing: 1.8, align: "center" });
  return w;
}

// Fixed-width figure chip.
function chip(slide, text, x, y, w, fill, color, size = 13) {
  R(slide, x, y, w, 30, fill, "none", "rounded-full");
  T(slide, text, x, y + 6, w, 22, { size, bold: true, color, align: "center" });
}

async function logoImg(slide, x, y, size) {
  const bytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: bytes,
    contentType: "image/png",
    alt: "ManTech logo",
    fit: "contain",
    position: { left: x, top: y, width: size, height: size },
  });
}

function notes(slide, lines) {
  slide.speakerNotes.textFrame.setText(lines);
  slide.speakerNotes.setVisible(true);
}

function head(slide, page, section, title) {
  slide.background.fill = C.canvas;
  pill(slide, section, M, 44);
  T(slide, title, M, 92, 1000, 50, { size: 36, bold: true, color: C.ink, spacing: -1 });
  T(slide, String(page).padStart(2, "0"), RIGHT - 60, 664, 60, 18, {
    size: 10,
    bold: true,
    color: C.dim,
    spacing: 1,
    align: "right",
  });
}

// Two names stacked with a verdict. The core visual of the deck.
function namePair(slide, a, b, x, y, w, size = 23) {
  T(slide, a, x, y, w, size + 12, { size, bold: true, color: C.ink, spacing: -0.4 });
  T(slide, "vs", x, y + size + 14, w, 20, { size: 12, color: C.dim });
  T(slide, b, x, y + size + 36, w, size + 12, { size, bold: true, color: C.ink, spacing: -0.4 });
}

// Baseline -> after track where the green segment is the lift itself.
function meter(slide, name, before, after, x, y, w) {
  T(slide, name, x, y, w - 300, 24, { size: 15, bold: true, color: C.ink });
  T(slide, `${Math.round(before * 100)} → ${Math.round(after * 100)}`, x + w - 300, y, 180, 24, {
    size: 15,
    bold: true,
    color: C.body,
    align: "right",
  });
  chip(slide, `+${Math.round((after - before) * 100)}`, x + w - 92, y - 2, 92, C.gainSoft, C.gain);
  R(slide, x, y + 36, w, 10, C.track, "none", "rounded-full");
  R(slide, x, y + 36, w * before, 10, C.base, "none", "rounded-full");
  R(slide, x + w * before, y + 36, w * (after - before), 10, C.gain, "none", "rounded-full");
}

async function clean() {
  try {
    const files = await fs.readdir(TMP);
    await Promise.all(files.map((f) => fs.rm(`${TMP}/${f}`, { force: true })));
  } catch {}
}

async function main() {
  await fs.mkdir(TMP, { recursive: true });
  await clean();
  const p = Presentation.create({ slideSize: { width: W, height: H } });

  // ============================================================== 1 Title
  {
    const s = p.slides.add();
    s.background.fill = C.canvas;
    card(s, M, M, CW, 624);
    await logoImg(s, 96, 96, 46);

    pill(s, "Summer Research Project · ManTech", 96, 210);
    T(s, "Name Origin\nIntelligence", 96, 262, 700, 190, {
      size: 66,
      bold: true,
      color: C.ink,
      spacing: -2.2,
      leading: 1.0,
    });
    T(s, "Matching names across the world's naming conventions", 96, 462, 660, 32, { size: 19, color: C.body });
    T(s, "Varun Gullanki", 96, 516, 500, 30, { size: 20, bold: true, color: C.ink });

    // One example says more than a paragraph.
    tile(s, 800, 214, 384, 292);
    namePair(s, "R. Madhavan", "Ranganathan Madhavan", 832, 262, 320, 22);
    rule(s, 832, 396, 320, C.edge);
    chip(s, "SAME PERSON", 832, 424, 168, C.gainSoft, C.gain, 12);

    notes(s, [
      "[Slide 1 - Title]",
      "Open on the name pair. Ask the room: same person or not?",
      "Everyone says yes instantly. A string matcher says no. That gap is the project.",
      "Presenter: Varun Gullanki. Source: README.md.",
    ]);
  }

  // ============================================ 2 Description & Importance
  {
    const s = p.slides.add();
    head(s, 2, "Description & Importance", "Two ways name matching fails");

    T(s, "A matcher that reads how a name is built before it compares the letters.", M, 158, 1000, 34, {
      size: 22,
      color: C.body,
    });

    const cases = [
      ["Missed match", "R. Madhavan", "Ranganathan Madhavan", "No match", "Same person", C.warn, C.warnSoft],
      ["False match", "Karim bint Rahman", "Karim bint Yassin", "Match", "Different people", C.warn, C.warnSoft],
    ];
    cases.forEach(([kind, a, b, said, truth, color, fill], i) => {
      const x = M + i * 604;
      card(s, x, 212, 580, 318);
      pill(s, kind, x + 36, 244, fill, color);
      namePair(s, a, b, x + 36, 306, 508);
      rule(s, x + 36, 428, 508, C.edge);
      T(s, "Origin-blind matcher", x + 36, 452, 300, 22, { size: 13, color: C.dim });
      chip(s, said, x + 380, 448, 164, C.warnSoft, C.warn);
      T(s, "Truth", x + 36, 490, 300, 22, { size: 13, color: C.dim });
      chip(s, truth, x + 380, 486, 164, C.gainSoft, C.gain);
    });

    R(s, M, 556, CW, 62, C.cautionSoft, "none", "rounded-lg");
    label(s, "Scope", 80, 570, 200, C.caution);
    T(s, "Name strings only. Never race, ethnicity, nationality, or identity.", 80, 590, 1000, 24, {
      size: 14,
      bold: true,
      color: C.ink,
    });

    notes(s, [
      "[Slide 2 - Description & Importance]",
      "Left case: one person who looks like two. Right case: two people who look like one.",
      "Both come from the same blind spot - the matcher never asks how the name is built.",
      "Say the guardrail out loud: this reads name structure, never demographics.",
      "Sources: README.md, docs/naming_convention_taxonomy.md.",
    ]);
  }

  // ============================================================ 3 Background
  {
    const s = p.slides.add();
    head(s, 3, "Background", "Why the usual approach falls short");

    card(s, M, 164, 700, 326);
    label(s, "How matching works today", 80, 192, 400);
    T(s, "It compares letters and script. Nothing else.", 80, 214, 620, 32, { size: 20, bold: true, color: C.ink });

    chip(s, "WORKS", 80, 272, 104, C.gainSoft, C.gain, 11);
    T(s, "Robert Smith", 208, 268, 240, 28, { size: 18, bold: true, color: C.ink });
    T(s, "→", 444, 268, 40, 28, { size: 18, color: C.dim });
    T(s, "Bob Smith", 484, 268, 240, 28, { size: 18, bold: true, color: C.ink });

    rule(s, 80, 320, 636, C.edge);

    chip(s, "BREAKS", 80, 344, 104, C.warnSoft, C.warn, 11);
    T(s, "Omar ibn al Khattab", 208, 340, 240, 28, { size: 18, bold: true, color: C.ink });
    T(s, "→", 444, 340, 40, 28, { size: 18, color: C.dim });
    T(s, "Umar b. Khattab", 484, 340, 240, 28, { size: 18, bold: true, color: C.ink });

    T(s, "Latin names are the easy case. CBP sees the rest.", 80, 408, 636, 30, { size: 17, color: C.body });

    card(s, 772, 164, 460, 326);
    label(s, "The scale", 804, 192, 400);
    T(s, "1.15M", 804, 216, 396, 60, { size: 48, bold: true, color: C.accent, spacing: -1.6 });
    T(s, "people through CBP ports every day", 804, 278, 396, 26, { size: 15, color: C.body });
    rule(s, 804, 326, 396, C.edge);
    T(s, "+11,500", 804, 350, 396, 60, { size: 48, bold: true, color: C.gain, spacing: -1.6 });
    T(s, "more people matched from a 1% gain", 804, 412, 396, 26, { size: 15, color: C.body });

    card(s, M, 512, CW, 128);
    label(s, "The approach", 80, 538, 400, C.accent);
    T(s, "Learn the patterns inside each naming convention, then match on those.", 80, 558, 800, 30, {
      size: 18,
      color: C.ink,
    });
    const steps = ["Taxonomy", "Baseline", "Detector", "Rules", "Evaluate"];
    steps.forEach((name, i) => {
      const x = 80 + i * 196;
      chip(s, name, x, 600, 172, C.accentSoft, C.accent, 13);
      if (i < steps.length - 1) T(s, "→", x + 176, 602, 24, 24, { size: 14, color: C.dim, align: "center" });
    });

    notes(s, [
      "[Slide 3 - Background]",
      "Today's entity resolution reads text patterns and script structure. That is enough for Latin names.",
      "It struggles exactly where CBP operates most: patronymic chains, romanized spellings, reordered tokens.",
      "Scale: CBP ports process roughly 1.15 million people a day. A 1% gain in resolution is about 11,500 more people correctly matched daily.",
      "The bet: common structural themes run through naming conventions. Teach the model those and accuracy follows.",
      "Sources: README.md, docs/naming_convention_taxonomy.md, CBP published throughput figures.",
    ]);
  }

  // ================================================================= 4 Data
  {
    const s = p.slides.add();
    head(s, 4, "Data", "What it was tested on");

    const stats = [
      ["12,000", "synthetic pairs"],
      ["1,200", "holdout pairs"],
      ["52", "real Wikidata pairs"],
      ["12", "convention families"],
    ];
    stats.forEach(([v, l], i) => {
      const x = M + i * 302;
      card(s, x, 164, 278, 132);
      T(s, v, x + 28, 188, 222, 48, { size: 38, bold: true, color: C.accent, spacing: -1.2 });
      label(s, l, x + 28, 242, 222);
    });

    card(s, M, 308, CW, 256);
    label(s, "The twelve families", 80, 334, 400);
    const families = [
      ["Western", "John Michael Smith / John M. Smith"],
      ["Nicknames", "William Johnson / Bill Johnson"],
      ["South Indian initials", "R. Madhavan / Ranganathan Madhavan"],
      ["Arabic patronymic", "Omar ibn al Khattab / Umar b. Khattab"],
      ["Particles", "Anna van der Berg / Anna Berg"],
      ["Spanish compounds", "Gabriel Garcia Marquez / G. Garcia"],
      ["East Asian order", "Xi Jinping / Jinping Xi"],
      ["Chinese romanization", "Chang Wei / Zhang Wei"],
      ["Slavic patronymic", "Ivan Petrovich Sokolov / Ivan Sokolov"],
      ["Transliteration", "Mohammed / Muhammad / Mohamed"],
      ["Hyphenated", "Anne Smith-Jones / Anne Jones"],
      ["Mononyms", "Sukarno / Suharto"],
    ];
    families.forEach(([name, example], i) => {
      const x = 80 + (i % 4) * 286;
      const y = 372 + Math.floor(i / 4) * 62;
      T(s, name, x, y, 262, 22, { size: 14, bold: true, color: C.ink, spacing: -0.2 });
      T(s, example, x, y + 21, 262, 20, { size: 11.5, color: C.dim });
      if (i < 8) rule(s, x, y + 47, 262);
    });

    T(s, "Every pair carries a hard negative from the same family, so nothing passes by guessing.", M, 588, 900, 26, {
      size: 14,
      color: C.dim,
    });

    notes(s, [
      "[Slide 4 - Data]",
      "Sources: data/week6_name_pairs.csv (12,000), data/holdout_name_pairs.csv (1,200), Wikidata + cross-script (52).",
      "Synthetic rows come from documented real-world naming patterns, so each one isolates a single convention.",
      "Public grounding: Wikidata aliases, Apache-2.0 nicknames corpus, US Census and SSA name frequencies.",
      "The holdout came from a separate generator and was never used to tune a rule.",
    ]);
  }

  // ============================================================== 5 Results
  {
    const s = p.slides.add();
    head(s, 5, "Results", "What changed");

    card(s, M, 164, 700, 400);
    label(s, "Gray = baseline.  Green = the lift.", 80, 192, 500);
    const bars = [
      ["Synthetic · F1", 0.63, 0.81],
      ["Synthetic · recall", 0.8, 0.94],
      ["Holdout · F1", 0.72, 0.83],
      ["Real Wikidata · F1", 0.77, 0.95],
    ];
    bars.forEach(([name, b, a], i) => meter(s, name, b, a, 80, 238 + i * 84, 636));

    card(s, 772, 164, 460, 400);
    label(s, "Biggest gains by family", 804, 192, 400);
    const lifts = [
      ["Western names", "+0.50"],
      ["South Indian initials", "+0.44"],
      ["Nicknames", "+0.41"],
      ["Slavic patronymic", "+0.37"],
      ["Particles", "+0.26"],
      ["Chinese romanization", "+0.18"],
    ];
    lifts.forEach(([f, l], i) => {
      const y = 238 + i * 54;
      T(s, f, 804, y + 5, 292, 24, { size: 14.5, color: C.ink });
      chip(s, l, 1108, y, 92, C.accentSoft, C.accent);
    });

    T(s, "Live demo: type any two names and watch which rule fires.", M, 588, 900, 26, { size: 14, color: C.dim });

    notes(s, [
      "[Slide 5 - Results]",
      "Read the bars as: gray is what a normal matcher gets, green is what reading structure adds.",
      "Recall 0.80 to 0.94 means missed true matches fell from 20% of pairs to 6%, roughly a 70% cut.",
      "Demo: Matcher view, run 'Omar ibn al Khattab' vs 'Umar b. Khattab', then hand over the keyboard.",
      "Sources: docs/week6_evaluation_report.md, docs/holdout_evaluation_report.md.",
    ]);
  }

  // ================================================ 6 Conclusion & Next steps
  {
    const s = p.slides.add();
    head(s, 6, "Conclusion & Next Steps", "Where this lands");

    card(s, M, 164, 700, 340);
    label(s, "What held up", 80, 192, 400);
    const findings = [
      ["Structure beats spelling", "Better on every dataset tested."],
      ["70% fewer missed matches", "Recall 0.80 to 0.94."],
      ["It held on unseen data", "The holdout was never used for tuning."],
    ];
    findings.forEach(([title, text], i) => {
      const y = 232 + i * 84;
      T(s, title, 80, y, 636, 28, { size: 19, bold: true, color: C.ink, spacing: -0.4 });
      T(s, text, 80, y + 30, 636, 26, { size: 14, color: C.body });
      if (i < findings.length - 1) rule(s, 80, y + 64, 636);
    });

    R(s, 772, 164, 460, 340, C.accentDeep, "none", "rounded-lg");
    label(s, "Why it matters", 804, 196, 400, C.accentPale);
    T(s, "Every match counts.", 804, 222, 400, 44, { size: 30, bold: true, color: C.panel, spacing: -0.9 });
    T(s, "1% better matching is 11,500 more people identified every day.", 804, 292, 396, 90, {
      size: 17,
      color: C.accentPale,
      leading: 1.4,
    });
    rule(s, 804, 400, 396, "#4A45A8");
    T(s, "And every score arrives with the reason behind it.", 804, 422, 396, 60, {
      size: 17,
      bold: true,
      color: C.panel,
      leading: 1.4,
    });

    const next = [
      ["01", "Close the flat families", C.accent, C.accentSoft],
      ["02", "Fix the holdout regression", C.caution, C.cautionSoft],
      ["03", "Hand the datasets to the team", C.accent, C.accentSoft],
    ];
    next.forEach(([num, title, color, fill], i) => {
      const x = M + i * 403;
      card(s, x, 528, 378, 92);
      R(s, x + 28, 558, 36, 24, fill, "none", "rounded-full");
      T(s, num, x + 28, 562, 36, 18, { size: 11, bold: true, color, align: "center" });
      T(s, title, x + 74, 556, 280, 28, { size: 16, bold: true, color: C.ink, spacing: -0.3 });
    });

    notes(s, [
      "[Slide 6 - Conclusion & Next Steps]",
      "Overall: reading name structure beat the origin-blind baseline on all three datasets.",
      "Impact framing: at 1.15M travelers a day, a 1% resolution gain is about 11,500 more people correctly matched.",
      "Open item to name honestly: transliteration variants regressed on the holdout. That is the top bug.",
      "Handoff: every dataset regenerates from a deterministic builder, so the team can extend it on the contract.",
      "Sources: docs/week6_evaluation_report.md, docs/holdout_evaluation_report.md, docs/public_data_source_plan.md.",
    ]);
  }

  // ============================================================= 7 Closing
  {
    const s = p.slides.add();
    s.background.fill = C.canvas;
    card(s, M, M, CW, 624);
    await logoImg(s, 96, 96, 46);

    pill(s, "Questions", 96, 236);
    T(s, "Thank you.", 96, 292, 700, 118, { size: 74, bold: true, color: C.ink, spacing: -2.4, leading: 1.0 });
    R(s, 96, 434, 96, 4, C.accent, "none", "rounded-full");
    T(s, "Varun Gullanki", 96, 466, 500, 32, { size: 22, bold: true, color: C.ink });

    tile(s, 800, 236, 384, 248, C.accentSoft);
    T(s, "Read how a name is built, and the matches follow.", 832, 300, 324, 150, {
      size: 25,
      bold: true,
      color: C.accentDeep,
      spacing: -0.5,
      leading: 1.25,
    });

    notes(s, [
      "[Slide 7 - Questions]",
      "Q: a script with no coded rules? Script detection plus conservative romanization, then fall back to baseline.",
      "Q: why rules over a trained model? Auditable, and needs no labeled operational data. The gray-zone LLM handles the ambiguous tail.",
      "Q: what would it take on real records? It is a scoring layer. Two names in, a score and a reason out.",
    ]);
  }

  for (const [i, slide] of p.slides.items.entries()) {
    const png = await p.export({ slide, format: "png", scale: 1 });
    await fs.writeFile(`${TMP}/slide-${String(i + 1).padStart(2, "0")}.png`, new Uint8Array(await png.arrayBuffer()));
  }
  const pptx = await PresentationFile.exportPptx(p);
  await pptx.save(OUT);
  console.log(`Wrote ${OUT}`);
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
