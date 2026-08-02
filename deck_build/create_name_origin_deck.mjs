import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const OUT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin/Name_Origin_Intelligence_Presentation.pptx";
const TMP = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin/deck_build";
const LOGO = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin/assets/logo.png";

const W = 1280;
const H = 720;
const C = {
  ink: "#0f172a",
  text: "#334155",
  muted: "#64748b",
  faint: "#94a3b8",
  line: "#d8e1ec",
  panel: "#f8fafc",
  panel2: "#eaf7ff",
  blue: "#0ea5e9",
  blueDark: "#0369a1",
  green: "#059669",
  greenSoft: "#ecfdf5",
  amber: "#b45309",
  amberSoft: "#fff7e6",
  violet: "#6d5bd0",
  violetSoft: "#f0edff",
  rose: "#e11d48",
  roseSoft: "#fff1f2",
  white: "#ffffff",
};

function slideNotes(slide, sources) {
  slide.speakerNotes.textFrame.setText([
    "[Sources]",
    ...sources.map((source) => `- ${source}`),
  ]);
  slide.speakerNotes.setVisible(true);
}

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
    color: style.color ?? C.text,
    alignment: style.align ?? "left",
  };
  return shape;
}

function addRect(slide, x, y, w, h, fill = C.panel, line = C.line, radius = "rounded-xl") {
  return slide.shapes.add({
    geometry: "roundRect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: 1 },
    borderRadius: radius,
  });
}

function addLine(slide, x, y, w, h = 1, fill = C.line) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill, width: 0 },
  });
}

function addTitle(slide, title, subtitle = "") {
  addText(slide, title, 64, 52, 860, 92, { size: 39, bold: true, color: C.ink });
  if (subtitle) {
    addText(slide, subtitle, 66, 150, 950, 48, { size: 19, color: C.muted });
  }
  addText(slide, "Name Origin Intelligence", 980, 58, 235, 28, {
    size: 14,
    bold: true,
    color: C.faint,
    align: "right",
  });
  addLine(slide, 64, 210, 1152, 1, C.line);
}

function addPill(slide, text, x, y, w, tone = "blue") {
  const fill = tone === "green" ? C.greenSoft : tone === "amber" ? C.amberSoft : tone === "violet" ? C.violetSoft : C.panel2;
  const color = tone === "green" ? C.green : tone === "amber" ? C.amber : tone === "violet" ? C.violet : C.blueDark;
  addRect(slide, x, y, w, 38, fill, color, "rounded-full");
  addText(slide, text, x + 12, y + 9, w - 24, 18, { size: 14, bold: true, color, align: "center" });
}

function addLargePoint(slide, label, text, x, y, w, tone = "blue") {
  const accent = tone === "green" ? C.green : tone === "amber" ? C.amber : tone === "violet" ? C.violet : C.blue;
  addLine(slide, x, y, 5, 108, accent);
  addText(slide, label.toUpperCase(), x + 22, y - 1, w - 22, 22, { size: 12, bold: true, color: accent });
  addText(slide, text, x + 22, y + 30, w - 22, 74, { size: 23, bold: true, color: C.ink });
}

function addBullet(slide, title, body, x, y, w, tone = "blue") {
  const accent = tone === "green" ? C.green : tone === "amber" ? C.amber : tone === "violet" ? C.violet : C.blue;
  addRect(slide, x, y + 2, 14, 14, accent, accent, "rounded-full");
  addText(slide, title, x + 30, y - 3, w - 30, 28, { size: 23, bold: true, color: C.ink });
  addText(slide, body, x + 30, y + 31, w - 30, 48, { size: 17, color: C.text });
}

function addMetric(slide, value, label, note, x, y, w, tone = "blue") {
  const fill = tone === "green" ? C.greenSoft : tone === "amber" ? C.amberSoft : tone === "violet" ? C.violetSoft : C.panel2;
  const accent = tone === "green" ? C.green : tone === "amber" ? C.amber : tone === "violet" ? C.violet : C.blueDark;
  addRect(slide, x, y, w, 124, fill, C.line, "rounded-xl");
  addText(slide, value, x + 20, y + 18, w - 40, 38, { size: 30, bold: true, color: C.ink });
  addText(slide, label, x + 20, y + 58, w - 40, 24, { size: 18, bold: true, color: accent });
  addText(slide, note, x + 20, y + 88, w - 40, 24, { size: 14, color: C.text });
}

function addProcess(slide, steps, x, y, w) {
  const gap = 18;
  const boxW = (w - gap * (steps.length - 1)) / steps.length;
  steps.forEach((step, i) => {
    const left = x + i * (boxW + gap);
    addRect(slide, left, y, boxW, 112, C.white, C.line, "rounded-xl");
    addText(slide, String(i + 1), left + 18, y + 18, 32, 32, { size: 24, bold: true, color: C.blueDark, align: "center" });
    addText(slide, step.title, left + 60, y + 20, boxW - 78, 28, { size: 21, bold: true, color: C.ink });
    addText(slide, step.body, left + 20, y + 58, boxW - 40, 36, { size: 15, color: C.text });
    if (i < steps.length - 1) {
      addLine(slide, left + boxW + 4, y + 56, gap - 8, 3, C.faint);
    }
  });
}

function addBar(slide, label, before, after, x, y, w) {
  addText(slide, label, x, y, 170, 26, { size: 20, bold: true, color: C.ink });
  addText(slide, `${Math.round(before * 100)}% -> ${Math.round(after * 100)}%`, x + w - 145, y, 145, 26, {
    size: 18,
    bold: true,
    color: C.green,
    align: "right",
  });
  addRect(slide, x, y + 38, w, 14, "#edf2f7", "#edf2f7", "rounded-full");
  addRect(slide, x, y + 38, w * before, 14, "#a9b8cc", "#a9b8cc", "rounded-full");
  addRect(slide, x, y + 62, w, 14, "#edf2f7", "#edf2f7", "rounded-full");
  addRect(slide, x, y + 62, w * after, 14, C.green, C.green, "rounded-full");
}

async function addLogo(slide, x = 64, y = 54, s = 54) {
  const imageBytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: imageBytes,
    contentType: "image/png",
    alt: "Name-Origin ER logo",
    fit: "contain",
    position: { left: x, top: y, width: s, height: s },
  });
}

async function main() {
  await fs.mkdir(TMP, { recursive: true });
  const presentation = Presentation.create({ slideSize: { width: W, height: H } });

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    await addLogo(slide, 66, 56, 62);
    addText(slide, "Name Origin\nIntelligence", 64, 168, 720, 150, { size: 58, bold: true, color: C.ink });
    addText(slide, "Explainable entity resolution for personal names", 68, 332, 760, 38, { size: 24, color: C.text });
    addLine(slide, 68, 402, 440, 4, C.blue);
    addText(slide, "Varun Gullanki", 68, 444, 420, 34, { size: 24, bold: true, color: C.ink });
    addText(slide, "Summer research project", 68, 478, 420, 30, { size: 18, color: C.muted });
    addRect(slide, 760, 146, 390, 340, C.panel2, "#cbeafe", "rounded-xl");
    addText(slide, "Why I chose this", 805, 196, 300, 36, { size: 29, bold: true, color: C.ink, align: "center" });
    addText(slide, "Names are a common point of failure in entity resolution. Small differences can hide true connections or create false matches.", 814, 272, 280, 112, { size: 21, color: C.text, align: "center" });
    addPill(slide, "Intro -> demo -> impact", 808, 426, 294, "blue");
    slideNotes(slide, [
      "README.md: project name and goal.",
      "Project scope: name-structure matching only; no demographic inference.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The opportunity: make name matching less brittle", "The goal is not to identify a person's origin. It is to understand the structure of a name string so matching is more accurate and explainable.");
    addLargePoint(slide, "What we are solving", "Baseline string matching can miss real variants and over-trust shared tokens.", 86, 260, 330, "amber");
    addLargePoint(slide, "What we improve", "Add convention-aware signals for initials, particles, patronymics, nicknames, order, and transliteration.", 474, 260, 350, "blue");
    addLargePoint(slide, "Why CBP cares", "Cleaner entity resolution helps preserve signal in high-stakes screening, targeting, and investigation workflows.", 862, 260, 330, "green");
    addRect(slide, 130, 516, 1018, 58, C.roseSoft, "#fecdd3", "rounded-xl");
    addText(slide, "Guardrail: the system describes name structure, not race, ethnicity, nationality, birthplace, or personal identity.", 166, 532, 940, 24, { size: 20, bold: true, color: C.ink, align: "center" });
    slideNotes(slide, [
      "README.md: Goal and project scope.",
      "U.S. Customs and Border Protection, About CBP: https://www.cbp.gov/about",
      "U.S. Customs and Border Protection, Frontline Against Fentanyl: https://www.cbp.gov/border-security/international-initiatives/frontline-against-fentanyl",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "I attacked the problem with a baseline-plus-rules design", "The baseline stays visible, then the convention-aware layer explains exactly why a score should move.");
    addProcess(slide, [
      { title: "Baseline", body: "Compare spelling, token overlap, word order, and sound." },
      { title: "Detect", body: "Find structural signals in each name string." },
      { title: "Apply rules", body: "Use the rule that fits the detected pattern." },
      { title: "Explain", body: "Return the score movement and plain-English reason." },
    ], 74, 268, 1132);
    addBullet(slide, "Design choice", "Keep the normal matcher as the starting point so every improvement can be compared directly.", 108, 468, 470, "blue");
    addBullet(slide, "Demo handoff", "This is where I will show the live site: baseline vs origin-aware on real examples.", 672, 468, 470, "green");
    slideNotes(slide, [
      "src/name_origin/baseline_matcher.py: baseline scoring.",
      "src/name_origin/convention_detector.py: structural signal detection.",
      "src/name_origin/convention_aware_matcher.py: convention-aware scoring rules.",
      "app.py: live demo interface.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The data was built to mirror the edge cases that break matching", "Synthetic labels give control; public and real-name slices keep the work grounded.");
    addMetric(slide, "12,000", "benchmark pairs", "1,000 per convention family", 78, 250, 240, "blue");
    addMetric(slide, "1,200", "holdout pairs", "separate validation set", 348, 250, 240, "violet");
    addMetric(slide, "52", "real-name slice", "Wikidata + cross-script", 618, 250, 240, "amber");
    addMetric(slide, "public", "name priors", "nicknames and frequency seeds", 888, 250, 240, "green");
    addRect(slide, 132, 460, 1016, 86, C.panel, C.line, "rounded-xl");
    addText(slide, "What I hoped to find", 172, 486, 240, 28, { size: 24, bold: true, color: C.ink });
    addText(slide, "Whether adding name-structure rules could recover missed matches without making the system harder to explain or audit.", 430, 484, 650, 34, { size: 21, color: C.text });
    slideNotes(slide, [
      "README.md: Week 2, Week 6, Holdout Evaluation Dataset, and Public Data Source Plan sections.",
      "docs/week6_evaluation_report.md: benchmark and real/Wikidata slice row counts.",
      "docs/public_data_source_plan.md: public nickname and frequency-prior data.",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "Why it matters: every match decision changes what an analyst sees", "The prototype showed measurable lift while keeping the decision trail readable.");
    addBar(slide, "F1 score", 0.63, 0.81, 86, 254, 500);
    addBar(slide, "Accuracy", 0.51, 0.77, 86, 372, 500);
    addRect(slide, 690, 246, 420, 248, C.greenSoft, "#a7e8cd", "rounded-xl");
    addText(slide, "CBP impact", 728, 278, 340, 34, { size: 29, bold: true, color: C.ink });
    addText(slide, "Reducing false negatives helps surface connections that might otherwise be missed. Reducing false positives helps analysts spend attention on better leads.", 728, 334, 330, 112, { size: 19, color: C.text });
    addBullet(slide, "Next steps", "Validate on more human-reviewed operational-style data, then share reusable datasets and rules with the team.", 112, 526, 510, "blue");
    addBullet(slide, "Bottom line", "This turns name matching from a black-box score into evidence the contract team can inspect, tune, and reuse.", 674, 526, 500, "green");
    slideNotes(slide, [
      "docs/week6_evaluation_report.md: scaled synthetic benchmark F1 0.63 to 0.81 and accuracy 0.51 to 0.77.",
      "README.md: holdout evaluation and public data source plan.",
      "U.S. Customs and Border Protection, About CBP: https://www.cbp.gov/about",
      "U.S. Customs and Border Protection, Drug Seizure Statistics: https://www.cbp.gov/newsroom/stats/drug-seizure-statistics",
    ]);
  }

  const sourceNotes = [
    "README.md",
    "docs/naming_convention_taxonomy.md",
    "docs/week6_evaluation_report.md",
    "docs/week7_llm_tiebreaker_report.md",
    "docs/public_data_source_plan.md",
    "docs/holdout_evaluation_report.md",
    "src/name_origin/baseline_matcher.py",
    "src/name_origin/convention_detector.py",
    "src/name_origin/convention_aware_matcher.py",
    "src/name_origin/llm_tiebreaker.py",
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
