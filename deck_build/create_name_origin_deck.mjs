import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin";
const OUT = `${ROOT}/Name_Origin_Intelligence_Presentation.pptx`;
const TMP = `${ROOT}/deck_build`;
const LOGO = `${ROOT}/assets/logo.png`;

const W = 1280;
const H = 720;
const C = {
  navy: "#203864",
  navy2: "#172b4d",
  blue: "#4f9bc4",
  gray: "#9aa4af",
  ink: "#111827",
  body: "#3f3f46",
  muted: "#6b7280",
  line: "#cfd8e3",
  light: "#eef6fb",
  green: "#8cc63f",
  greenDark: "#4f8f1f",
  amber: "#f4c542",
  red: "#c00000",
  white: "#ffffff",
};

function addText(slide, text, x, y, w, h, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.style = {
    fontSize: style.size ?? 20,
    bold: style.bold ?? false,
    italic: style.italic ?? false,
    color: style.color ?? C.body,
    alignment: style.align ?? "left",
  };
  return shape;
}

function addRect(slide, x, y, w, h, fill, line = fill) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: 1 },
  });
}

function addLine(slide, x, y, w, h = 2, fill = C.line) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill, width: 0 },
  });
}

function addDeckHeader(slide, title, page) {
  addLine(slide, 86, 62, 320, 8, C.navy);
  addLine(slide, 416, 62, 380, 8, C.blue);
  addLine(slide, 806, 62, 388, 8, C.gray);
  addRect(slide, 86, 76, 1108, 54, C.navy, C.navy);
  addText(slide, title.toUpperCase(), 110, 90, 1020, 30, {
    size: 26,
    bold: true,
    color: C.white,
  });
  addText(slide, String(page), 1172, 652, 24, 18, {
    size: 10,
    color: C.blue,
    align: "right",
  });
}

function slideNotes(slide, sources) {
  slide.speakerNotes.textFrame.setText(["[Sources]", ...sources.map((source) => `- ${source}`)]);
  slide.speakerNotes.setVisible(true);
}

function addBullet(slide, text, x, y, w, opts = {}) {
  const color = opts.color ?? C.blue;
  const fontSize = opts.size ?? 22;
  addRect(slide, x, y + 8, 11, 11, color, color);
  addText(slide, text, x + 30, y, w - 30, opts.height ?? 34, {
    size: fontSize,
    bold: opts.bold ?? false,
    color: opts.textColor ?? C.body,
  });
}

function addSubBullet(slide, text, x, y, w) {
  addText(slide, "o", x, y + 1, 18, 20, { size: 17, color: C.blue });
  addText(slide, text, x + 30, y, w - 30, 32, { size: 17, color: C.body });
}

function addSectionBlock(slide, title, bullets, x, y, w) {
  addBullet(slide, title, x, y, w, { size: 23, bold: true });
  bullets.forEach((item, index) => addSubBullet(slide, item, x + 34, y + 42 + index * 38, w - 34));
}

async function addLogo(slide, x, y, size) {
  const imageBytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: imageBytes,
    contentType: "image/png",
    alt: "Name-Origin ER logo",
    fit: "contain",
    position: { left: x, top: y, width: size, height: size },
  });
}

function addMetricCell(slide, label, value, x, y, w, h, fill = C.white) {
  addRect(slide, x, y, w, h, fill, "#798899");
  addText(slide, label, x + 12, y + 10, w - 24, 20, {
    size: 13,
    bold: true,
    color: C.body,
    align: "center",
  });
  addText(slide, value, x + 12, y + 36, w - 24, 28, {
    size: 19,
    bold: true,
    color: C.ink,
    align: "center",
  });
}

function addScoreCircle(slide, x, y, filledPct, label) {
  addRect(slide, x, y, 28, 28, "#f8fafc", "#1f2937");
  addRect(slide, x + 2, y + 2, Math.max(3, 24 * filledPct), 24, C.green, C.green);
  addRect(slide, x, y, 28, 28, "none", "#1f2937");
  addText(slide, label, x - 8, y + 37, 48, 15, { size: 9, color: C.body, align: "center" });
}

function addMiniMatrix(slide, x, y) {
  const cols = ["Rules", "Data", "Demo", "Explain", "Eval"];
  const rows = ["Baseline", "Detector", "Aware", "LLM", "Demo"];
  addText(slide, "Capability fit", x + 90, y - 34, 360, 24, { size: 18, bold: true, color: C.body, align: "center" });
  cols.forEach((col, i) => addText(slide, col, x + 118 + i * 76, y, 65, 28, { size: 10, color: C.body, align: "center" }));
  rows.forEach((row, r) => {
    addText(slide, row, x, y + 38 + r * 44, 90, 18, { size: 11, color: C.body, align: "right" });
    cols.forEach((_, c) => {
      const score = [
        [0.9, 0.55, 0.2, 0.25, 0.6],
        [0.85, 0.8, 0.35, 0.55, 0.85],
        [0.95, 0.9, 0.7, 0.85, 0.9],
        [0.45, 0.45, 0.55, 0.9, 0.6],
        [0.75, 0.75, 0.95, 0.9, 0.8],
      ][r][c];
      addLine(slide, x + 105 + c * 76, y + 62 + r * 44, 58, 1, C.blue);
      addScoreCircle(slide, x + 120 + c * 76, y + 42 + r * 44, score, "");
    });
  });
}

function addSimpleFlow(slide, steps, x, y, gap) {
  steps.forEach((step, i) => {
    const bx = x + i * gap;
    addRect(slide, bx, y, 160, 70, C.light, C.blue);
    addText(slide, String(i + 1), bx + 12, y + 15, 30, 26, { size: 22, bold: true, color: C.navy });
    addText(slide, step, bx + 42, y + 17, 106, 24, { size: 15, bold: true, color: C.ink, align: "center" });
    if (i < steps.length - 1) {
      addLine(slide, bx + 170, y + 34, gap - 180, 3, C.gray);
    }
  });
}

function addResultTable(slide, x, y) {
  const headers = ["Metric", "Baseline", "Aware", "Lift"];
  const rows = [
    ["F1 score", "63%", "81%", "+18 pts"],
    ["Accuracy", "51%", "77%", "+25 pts"],
    ["Baseline misses recovered", "-", "900", "recovered"],
    ["False matches caught", "-", "2,150", "corrected"],
  ];
  const widths = [192, 132, 132, 132];
  const lefts = widths.reduce((acc, width, index) => {
    acc.push(index === 0 ? x : acc[index - 1] + widths[index - 1]);
    return acc;
  }, []);
  headers.forEach((header, i) => {
    addRect(slide, lefts[i], y, widths[i], 42, "#d9e2f3", "#798899");
    addText(slide, header, lefts[i] + 8, y + 12, widths[i] - 16, 18, {
      size: 13,
      bold: true,
      color: C.body,
      align: "center",
    });
  });
  rows.forEach((row, r) => {
    row.forEach((cell, c) => {
      const fill = r === 1 && c > 0 ? "#e2f0d9" : C.white;
      addRect(slide, lefts[c], y + 42 + r * 52, widths[c], 52, fill, "#798899");
      addText(slide, cell, lefts[c] + 8, y + 58 + r * 52, widths[c] - 16, 18, {
        size: c === 0 ? 13 : 18,
        bold: true,
        color: c === 3 ? C.greenDark : C.ink,
        align: c === 0 ? "left" : "center",
      });
    });
  });
}

async function cleanGeneratedPreviews() {
  const dirs = [`${ROOT}/Name_Origin_Intelligence_Presentation`, TMP];
  for (const dir of dirs) {
    try {
      const files = await fs.readdir(dir);
      await Promise.all(
        files
          .filter((file) => /^slide-\d+\.(png|layout\.json)$/.test(file) || ["deck-montage.webp", "rendered_contact.png"].includes(file))
          .map((file) => fs.rm(`${dir}/${file}`, { force: true })),
      );
    } catch {
      // The render output directory may not exist yet.
    }
  }
}

async function main() {
  await fs.mkdir(TMP, { recursive: true });
  await cleanGeneratedPreviews();
  const presentation = Presentation.create({ slideSize: { width: W, height: H } });

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addLine(slide, 86, 72, 320, 8, C.navy);
    addLine(slide, 416, 72, 380, 8, C.blue);
    addLine(slide, 806, 72, 388, 8, C.gray);
    await addLogo(slide, 90, 118, 70);
    addText(slide, "NAME ORIGIN INTELLIGENCE", 90, 232, 1000, 66, { size: 46, bold: true, color: C.navy });
    addLine(slide, 90, 322, 760, 4, C.blue);
    addText(slide, "Explainable entity resolution for personal names", 92, 356, 920, 34, { size: 24, color: C.body });
    addText(slide, "Varun Gullanki", 92, 470, 460, 36, { size: 28, bold: true, color: C.ink });
    addText(slide, "Summer Research Project", 92, 512, 460, 28, { size: 19, color: C.muted });
    addRect(slide, 820, 410, 310, 120, C.light, C.blue);
    addText(slide, "Core idea", 848, 436, 250, 20, { size: 15, bold: true, color: C.navy, align: "center" });
    addText(slide, "compare name structure,\nnot only spelling", 848, 464, 250, 48, { size: 18, bold: true, color: C.ink, align: "center" });
    addText(slide, "1", 1172, 652, 24, 18, { size: 10, color: C.blue, align: "right" });
    slideNotes(slide, ["README.md: project name, goal, and scope."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Project Description & Its Importance", 2);
    addSectionBlock(slide, "Project objective", [
      "Compare an origin-blind baseline with a convention-aware matcher",
      "Detect initials, particles, patronymics, name order, nicknames, and transliteration",
      "Return a match decision with a plain-English explanation",
    ], 110, 178, 1020);
    addSectionBlock(slide, "Why it matters", [
      "Personal names vary by structure, not just spelling",
      "Surface similarity can create missed matches and false matches",
      "Analysts need an explainable reason for score changes",
    ], 110, 352, 1020);
    addRect(slide, 110, 584, 980, 40, "#f9fafb", C.line);
    addText(slide, "Scope: name-string structure only. The system does not infer race, ethnicity, nationality, birthplace, or identity.", 128, 594, 940, 18, {
      size: 15,
      bold: true,
      color: C.body,
      align: "center",
    });
    slideNotes(slide, [
      "README.md: Goal section and explicit scope guard.",
      "docs/naming_convention_taxonomy.md: convention families and safety framing.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Opportunity Area", 3);
    addText(slide, "BLUF:  Standard name matching is useful, but it can confuse name structure with identity evidence.", 110, 170, 1020, 32, {
      size: 21,
      bold: true,
      color: C.ink,
    });
    addSectionBlock(slide, "Baseline risks", [
      "May miss valid variants when markers are abbreviated or reordered",
      "May over-trust shared first names or surnames",
      "Often gives a score without a structural explanation",
    ], 110, 242, 520);
    addMiniMatrix(slide, 686, 268);
    addText(slide, "This comparison frames where an origin-aware layer adds value over raw string similarity.", 232, 610, 820, 22, {
      size: 17,
      italic: true,
      color: C.body,
      align: "center",
    });
    slideNotes(slide, [
      "README.md: project goal and convention-aware matcher summary.",
      "docs/week6_evaluation_report.md: baseline vs convention-aware evaluation.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Background", 4);
    addText(slide, "BLUF:  The baseline matcher only asks whether two strings look or sound similar.", 110, 166, 1040, 28, {
      size: 21,
      bold: true,
      color: C.ink,
    });
    addSimpleFlow(slide, ["Normalize", "Compare", "Threshold", "Decide"], 154, 270, 235);
    addSectionBlock(slide, "Baseline signals used", [
      "Spelling similarity",
      "Token overlap and token order",
      "Jaro-Winkler and phonetic similarity",
    ], 120, 420, 500);
    addSectionBlock(slide, "Main limitation", [
      "It does not know whether al, ibn, bint, van, der, or an initial is structural",
      "One global threshold can be too simple for names with different conventions",
    ], 680, 420, 500);
    slideNotes(slide, [
      "src/name_origin/baseline_matcher.py: origin-blind baseline scorer.",
      "README.md: Week 2 baseline matcher details.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Background Continued", 5);
    addText(slide, "BLUF:  The convention-aware layer identifies name roles before adjusting the score.", 110, 166, 1040, 28, {
      size: 21,
      bold: true,
      color: C.ink,
    });
    const items = [
      ["Initials", "C. V. Raman"],
      ["Particles", "al, van, der"],
      ["Patronymics", "bin, ibn, bint"],
      ["Name order", "family-name first"],
      ["Nicknames", "Robert / Bob"],
      ["Transliteration", "cross-script aliases"],
    ];
    items.forEach(([title, body], i) => {
      const x = 124 + (i % 3) * 360;
      const y = 242 + Math.floor(i / 3) * 120;
      addRect(slide, x, y, 274, 74, i % 2 === 0 ? "#f8fafc" : C.white, C.line);
      addText(slide, title, x + 18, y + 12, 240, 22, { size: 19, bold: true, color: C.navy });
      addText(slide, body, x + 18, y + 42, 240, 18, { size: 15, color: C.body });
    });
    addText(slide, "Key change: compare name roles, not just raw words.", 244, 548, 790, 28, {
      size: 24,
      bold: true,
      color: C.navy,
      align: "center",
    });
    slideNotes(slide, [
      "docs/naming_convention_taxonomy.md: naming-convention families.",
      "src/name_origin/convention_detector.py: structural pattern detection.",
      "src/name_origin/convention_aware_matcher.py: matching rules.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Data", 6);
    addSectionBlock(slide, "Data used", [
      "12,000 scaled synthetic benchmark pairs",
      "1,200 holdout pairs for validation",
      "52 real-name Wikidata / cross-script slice",
      "Public nickname and frequency-prior sources",
    ], 110, 176, 560);
    addSectionBlock(slide, "Why these sources", [
      "Synthetic pairs isolate specific name-convention edge cases",
      "Public and real-name slices keep examples reviewable",
      "Holdout data checks that rules generalize beyond hand-picked demos",
    ], 110, 392, 560);
    addRect(slide, 770, 194, 310, 70, "#d9e2f3", "#798899");
    addText(slide, "Rows Evaluated", 800, 212, 250, 18, { size: 15, bold: true, color: C.body, align: "center" });
    addText(slide, "12,000", 800, 236, 250, 26, { size: 26, bold: true, color: C.ink, align: "center" });
    addResultTable(slide, 650, 304);
    slideNotes(slide, [
      "README.md: Week 6 benchmark, holdout dataset, Wikidata/cross-script slice, and public data plan.",
      "docs/week6_evaluation_report.md: 12,000-row benchmark and 52-row real/Wikidata slice.",
      "docs/public_data_source_plan.md: public nickname and frequency-prior data.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Demo Transition", 7);
    addText(slide, "RESULTS/DEMO", 110, 190, 1000, 54, { size: 44, bold: true, color: C.navy });
    addText(slide, "Now I will switch to the Name Origin Intelligence web demo.", 112, 270, 940, 32, {
      size: 24,
      color: C.body,
    });
    addSimpleFlow(slide, ["Pick names", "Run both models", "Review explanation", "Show evidence"], 128, 386, 250);
    addText(slide, "The demo shows the exact point where name-structure awareness changes the decision.", 186, 560, 900, 24, {
      size: 19,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, ["app.py: live demo route and matcher views."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Why It Matters to CBP", 8);
    addText(slide, "BLUF:  Better name matching can reduce missed links and reduce false analyst leads.", 110, 166, 1040, 28, {
      size: 21,
      bold: true,
      color: C.ink,
    });
    addMetricCell(slide, "F1 score", "63% -> 81%", 130, 244, 250, 92, "#e2f0d9");
    addMetricCell(slide, "Accuracy", "51% -> 77%", 416, 244, 250, 92, "#e2f0d9");
    addMetricCell(slide, "Errors reduced", "3,050", 702, 244, 250, 92, "#fff2cc");
    addSectionBlock(slide, "Operational value", [
      "Fewer missed links in screening and investigative workflows",
      "Fewer false matches for analysts to chase",
      "Clear explanation trail for customer review",
    ], 130, 404, 940);
    addText(slide, "Every match counts when entity resolution supports national security and counter-narcotics work.", 168, 596, 910, 24, {
      size: 20,
      bold: true,
      color: C.navy,
      align: "center",
    });
    slideNotes(slide, [
      "docs/week6_evaluation_report.md: F1 and accuracy lift.",
      "U.S. Customs and Border Protection, About CBP: https://www.cbp.gov/about",
      "U.S. Customs and Border Protection, Frontline Against Fentanyl: https://www.cbp.gov/border-security/international-initiatives/frontline-against-fentanyl",
      "U.S. Customs and Border Protection, Drug Seizure Statistics: https://www.cbp.gov/newsroom/stats/drug-seizure-statistics",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addDeckHeader(slide, "Questions", 9);
    await addLogo(slide, 104, 184, 74);
    addText(slide, "THANK YOU", 106, 300, 780, 70, { size: 54, bold: true, color: C.navy });
    addText(slide, "Questions?", 110, 390, 780, 44, { size: 34, bold: true, color: C.blue });
    addLine(slide, 110, 468, 640, 4, C.blue);
    addText(slide, "Name Origin Intelligence\nVarun Gullanki", 112, 504, 520, 58, { size: 22, color: C.body });
    addRect(slide, 800, 282, 300, 150, C.light, C.blue);
    addText(slide, "Final takeaway", 832, 310, 236, 20, { size: 16, bold: true, color: C.navy, align: "center" });
    addText(slide, "More accurate matching\nwith clearer\nexplanations.", 832, 348, 236, 60, {
      size: 17,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, ["No external claims on this slide."]);
  }

  const sourceNotes = [
    "README.md",
    "docs/naming_convention_taxonomy.md",
    "docs/week6_evaluation_report.md",
    "docs/public_data_source_plan.md",
    "src/name_origin/baseline_matcher.py",
    "src/name_origin/convention_detector.py",
    "src/name_origin/convention_aware_matcher.py",
    "app.py",
    "U.S. Customs and Border Protection About CBP: https://www.cbp.gov/about",
    "U.S. Customs and Border Protection Frontline Against Fentanyl: https://www.cbp.gov/border-security/international-initiatives/frontline-against-fentanyl",
    "U.S. Customs and Border Protection Drug Seizure Statistics: https://www.cbp.gov/newsroom/stats/drug-seizure-statistics",
  ].join("\n");
  await fs.writeFile(`${TMP}/source-notes.txt`, sourceNotes);

  for (const [index, slide] of presentation.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    const png = await presentation.export({ slide, format: "png", scale: 1 });
    await fs.writeFile(`${TMP}/${stem}.png`, new Uint8Array(await png.arrayBuffer()));
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(`${TMP}/${stem}.layout.json`, await layout.text());
  }

  const montage = await presentation.export({ format: "webp", montage: true, scale: 1 });
  await fs.writeFile(`${TMP}/deck-montage.webp`, new Uint8Array(await montage.arrayBuffer()));
  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(OUT);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
