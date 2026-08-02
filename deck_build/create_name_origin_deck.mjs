import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin";
const OUT = `${ROOT}/Name_Origin_Intelligence_Presentation.pptx`;
const TMP = `${ROOT}/deck_build`;
const LOGO = `${ROOT}/assets/logo.png`;

const W = 1280;
const H = 720;
const C = {
  ink: "#0f172a",
  text: "#334155",
  muted: "#64748b",
  faint: "#94a3b8",
  line: "#d8e1ec",
  paper: "#ffffff",
  wash: "#eef7ff",
  blue: "#0ea5e9",
  blueDark: "#0369a1",
  navy: "#14213d",
  green: "#059669",
  greenSoft: "#e8fff6",
  amber: "#b45309",
  amberSoft: "#fff6df",
  violet: "#6d5bd0",
  violetSoft: "#f0edff",
  rose: "#e11d48",
  roseSoft: "#fff1f2",
};

function slideNotes(slide, sources) {
  slide.speakerNotes.textFrame.setText(["[Sources]", ...sources.map((source) => `- ${source}`)]);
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

function addRect(slide, x, y, w, h, fill = C.paper, line = C.line, radius = "rounded-xl") {
  return slide.shapes.add({
    geometry: "roundRect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: 1 },
    borderRadius: radius,
  });
}

function addRule(slide, x, y, w, h = 2, fill = C.line) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill, width: 0 },
  });
}

function addHeader(slide, title, eyebrow = "Name Origin Intelligence") {
  addText(slide, eyebrow, 72, 48, 360, 22, { size: 13, bold: true, color: C.blueDark });
  addText(slide, title, 72, 82, 980, 86, { size: 41, bold: true, color: C.ink });
  addRule(slide, 72, 188, 1136, 1, C.line);
}

function addKicker(slide, text, x, y, w, tone = C.blueDark) {
  addText(slide, text.toUpperCase(), x, y, w, 22, { size: 12, bold: true, color: tone });
}

function addBullet(slide, text, x, y, w, tone = C.blue) {
  addRect(slide, x, y + 7, 12, 12, tone, tone, "rounded-full");
  addText(slide, text, x + 28, y, w - 28, 52, { size: 22, bold: true, color: C.ink });
}

function addSmallBullet(slide, text, x, y, w, tone = C.blue) {
  addRect(slide, x, y + 8, 9, 9, tone, tone, "rounded-full");
  addText(slide, text, x + 24, y, w - 24, 34, { size: 18, color: C.text });
}

function addStat(slide, value, label, x, y, w, tone = "blue") {
  const colors = {
    blue: [C.wash, "#bae6fd", C.blueDark],
    green: [C.greenSoft, "#a7f3d0", C.green],
    amber: [C.amberSoft, "#fde68a", C.amber],
    violet: [C.violetSoft, "#ddd6fe", C.violet],
  };
  const [fill, line, accent] = colors[tone] ?? colors.blue;
  addRect(slide, x, y, w, 118, fill, line, "rounded-xl");
  addText(slide, value, x + 22, y + 22, w - 44, 40, { size: 32, bold: true, color: C.ink });
  addText(slide, label, x + 22, y + 66, w - 44, 32, { size: 16, bold: true, color: accent });
}

function addSplitLabel(slide, label, value, x, y, w, tone = C.blueDark) {
  addKicker(slide, label, x, y, w, tone);
  addText(slide, value, x, y + 34, w, 74, { size: 27, bold: true, color: C.ink });
}

function addFlowBox(slide, index, title, body, x, y, w) {
  addRect(slide, x, y, w, 120, C.paper, C.line, "rounded-xl");
  addText(slide, String(index), x + 22, y + 23, 42, 38, { size: 28, bold: true, color: C.blueDark });
  addText(slide, title, x + 72, y + 22, w - 96, 30, { size: 23, bold: true, color: C.ink });
  addText(slide, body, x + 24, y + 70, w - 48, 32, { size: 16, color: C.text });
}

function addBar(slide, label, before, after, x, y, w) {
  addText(slide, label, x, y, 175, 26, { size: 21, bold: true, color: C.ink });
  addText(slide, `${Math.round(before * 100)}% to ${Math.round(after * 100)}%`, x + w - 150, y, 150, 26, {
    size: 18,
    bold: true,
    color: C.green,
    align: "right",
  });
  addRect(slide, x, y + 38, w, 12, "#e8eef6", "#e8eef6", "rounded-full");
  addRect(slide, x, y + 38, w * before, 12, "#a9b8cc", "#a9b8cc", "rounded-full");
  addRect(slide, x, y + 60, w, 12, "#e8eef6", "#e8eef6", "rounded-full");
  addRect(slide, x, y + 60, w * after, 12, C.green, C.green, "rounded-full");
}

async function addLogo(slide, x = 72, y = 54, size = 52) {
  const imageBytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: imageBytes,
    contentType: "image/png",
    alt: "Name-Origin ER logo",
    fit: "contain",
    position: { left: x, top: y, width: size, height: size },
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

  // 1. Project name and name
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    await addLogo(slide, 82, 62, 62);
    addText(slide, "Name Origin\nIntelligence", 80, 178, 760, 154, { size: 60, bold: true, color: C.ink });
    addText(slide, "Explainable entity resolution for personal names", 84, 350, 760, 38, { size: 24, color: C.text });
    addRule(slide, 84, 420, 430, 4, C.blue);
    addText(slide, "Varun Gullanki", 84, 462, 420, 34, { size: 25, bold: true, color: C.ink });
    addText(slide, "Summer research project", 84, 498, 420, 30, { size: 18, color: C.muted });
    addRect(slide, 792, 176, 360, 260, C.wash, "#bae6fd", "rounded-xl");
    addKicker(slide, "focus area", 832, 224, 280);
    addText(slide, "Names are often where entity resolution succeeds or fails.", 832, 266, 280, 88, {
      size: 26,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, ["README.md: project name, goal, and scope."]);
  }

  // 2. Project Description and Importance
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Project Description & Importance");
    addSplitLabel(slide, "Project", "A name-matching pipeline that compares a baseline matcher against name-structure-aware rules.", 92, 260, 460, C.blueDark);
    addSplitLabel(slide, "Importance", "Better matches. Fewer missed links. Clearer explanations for every decision.", 692, 260, 430, C.green);
    addRect(slide, 142, 520, 996, 58, C.roseSoft, "#fecdd3", "rounded-xl");
    addText(slide, "Scope guard: this describes name strings, not race, ethnicity, nationality, birthplace, or identity.", 174, 537, 930, 22, {
      size: 19,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, [
      "README.md: Goal section and explicit scope guard.",
      "docs/naming_convention_taxonomy.md: convention families and safety framing.",
    ]);
  }

  // 3. Problem / opportunity area
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Opportunity Area");
    addBullet(slide, "Baseline string matching can miss real variants.", 112, 260, 470, C.amber);
    addBullet(slide, "Shared names can create false confidence.", 112, 350, 470, C.rose);
    addBullet(slide, "Customers need to understand why a match decision changed.", 112, 440, 510, C.blue);
    addRect(slide, 745, 250, 330, 260, C.greenSoft, "#a7f3d0", "rounded-xl");
    addText(slide, "Goal", 790, 300, 240, 34, { size: 31, bold: true, color: C.ink, align: "center" });
    addText(slide, "Improve matching without turning the result into a black box.", 792, 362, 238, 78, {
      size: 24,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, [
      "README.md: project goal and convention-aware matcher summary.",
      "docs/week6_evaluation_report.md: baseline vs convention-aware evaluation.",
    ]);
  }

  // 4. Background
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Background: What a baseline matcher sees");
    addFlowBox(slide, 1, "Normalize", "lowercase, accents, punctuation", 84, 266, 250);
    addFlowBox(slide, 2, "Compare", "spelling, overlap, order, sound", 366, 266, 250);
    addFlowBox(slide, 3, "Threshold", "one score decides match/no match", 648, 266, 250);
    addFlowBox(slide, 4, "Explain?", "harder to say why it failed", 930, 266, 250);
    addRect(slide, 228, 498, 824, 62, C.amberSoft, "#fde68a", "rounded-xl");
    addText(slide, "Limitation: it treats name-structure words like bin, ibn, al, van, der, and initials mostly as plain text.", 262, 516, 760, 24, {
      size: 19,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, [
      "src/name_origin/baseline_matcher.py: origin-blind baseline scorer.",
      "README.md: Week 2 baseline matcher details.",
    ]);
  }

  // 5. Background
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Background: What the origin-aware layer adds");
    const labels = [
      ["Initials", "C. V. Raman"],
      ["Particles", "al, van, der"],
      ["Patronymics", "bin, ibn, bint"],
      ["Name order", "family name first"],
      ["Nicknames", "Robert to Bob"],
      ["Transliteration", "Arabic/Cyrillic aliases"],
    ];
    labels.forEach(([title, body], i) => {
      const x = 88 + (i % 3) * 370;
      const y = 250 + Math.floor(i / 3) * 142;
      const tone = [C.blue, C.green, C.violet, C.amber, C.rose, C.blueDark][i];
      addRule(slide, x, y, 5, 86, tone);
      addText(slide, title, x + 24, y, 270, 30, { size: 25, bold: true, color: C.ink });
      addText(slide, body, x + 24, y + 38, 270, 32, { size: 18, color: C.text });
    });
    addText(slide, "The key change: compare name roles, not just raw words.", 220, 560, 840, 34, {
      size: 26,
      bold: true,
      color: C.green,
      align: "center",
    });
    slideNotes(slide, [
      "docs/naming_convention_taxonomy.md: naming-convention families.",
      "src/name_origin/convention_detector.py: structural pattern detection.",
      "src/name_origin/convention_aware_matcher.py: matching rules.",
    ]);
  }

  // 6. Data used
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Data Used");
    addStat(slide, "12,000", "scaled benchmark pairs", 96, 260, 235, "blue");
    addStat(slide, "1,200", "holdout pairs", 374, 260, 235, "violet");
    addStat(slide, "52", "real-name slice", 652, 260, 235, "amber");
    addStat(slide, "public", "nickname + frequency priors", 930, 260, 235, "green");
    addBullet(slide, "Synthetic data mirrors known edge cases with controlled labels.", 148, 474, 440, C.blue);
    addBullet(slide, "Public/real slices keep examples grounded and reviewable.", 686, 474, 430, C.green);
    slideNotes(slide, [
      "README.md: Week 6 benchmark, holdout dataset, Wikidata/cross-script slice, and public data plan.",
      "docs/week6_evaluation_report.md: 12,000-row benchmark and 52-row real/Wikidata slice.",
      "docs/public_data_source_plan.md: public nickname and frequency-prior data.",
    ]);
  }

  // 7. Demo transition
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.navy;
    addText(slide, "Live Demo", 90, 142, 820, 92, { size: 72, bold: true, color: C.paper });
    addText(slide, "Now I’ll switch to the Name Origin Intelligence site.", 94, 254, 820, 42, { size: 26, color: "#dbeafe" });
    addRect(slide, 92, 382, 292, 96, "#1d3557", "#4cc9f0", "rounded-xl");
    addText(slide, "1", 122, 410, 30, 30, { size: 26, bold: true, color: "#7dd3fc" });
    addText(slide, "Pick a name pair", 164, 411, 190, 26, { size: 21, bold: true, color: C.paper });
    addRect(slide, 430, 382, 292, 96, "#1d3557", "#4cc9f0", "rounded-xl");
    addText(slide, "2", 460, 410, 30, 30, { size: 26, bold: true, color: "#7dd3fc" });
    addText(slide, "Compare both models", 502, 411, 190, 26, { size: 21, bold: true, color: C.paper });
    addRect(slide, 768, 382, 340, 96, "#1d3557", "#4cc9f0", "rounded-xl");
    addText(slide, "3", 798, 410, 30, 30, { size: 26, bold: true, color: "#7dd3fc" });
    addText(slide, "Explain the decision", 840, 411, 220, 26, { size: 21, bold: true, color: C.paper });
    slideNotes(slide, ["app.py: live demo route and matcher views."]);
  }

  // 8. Why it matters to CBP
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Why It Matters to CBP");
    addBar(slide, "F1 score", 0.63, 0.81, 90, 258, 500);
    addBar(slide, "Accuracy", 0.51, 0.77, 90, 374, 500);
    addRect(slide, 706, 248, 410, 242, C.greenSoft, "#a7f3d0", "rounded-xl");
    addText(slide, "Real-world value", 742, 292, 330, 34, { size: 30, bold: true, color: C.ink });
    addSmallBullet(slide, "Fewer missed links in screening workflows", 750, 354, 310, C.green);
    addSmallBullet(slide, "Fewer false matches for analysts to chase", 750, 398, 310, C.green);
    addSmallBullet(slide, "Reusable data and rules for the team", 750, 442, 310, C.green);
    addText(slide, "Every match counts when entity resolution supports national security and counter-narcotics work.", 154, 552, 980, 34, {
      size: 24,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, [
      "docs/week6_evaluation_report.md: F1 and accuracy lift.",
      "U.S. Customs and Border Protection, About CBP: https://www.cbp.gov/about",
      "U.S. Customs and Border Protection, Frontline Against Fentanyl: https://www.cbp.gov/border-security/international-initiatives/frontline-against-fentanyl",
      "U.S. Customs and Border Protection, Drug Seizure Statistics: https://www.cbp.gov/newsroom/stats/drug-seizure-statistics",
    ]);
  }

  // 9. Questions and thank you
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    await addLogo(slide, 82, 76, 58);
    addText(slide, "Thank You", 82, 224, 760, 82, { size: 68, bold: true, color: C.ink });
    addText(slide, "Questions?", 86, 326, 760, 54, { size: 38, bold: true, color: C.blueDark });
    addRule(slide, 86, 424, 430, 4, C.blue);
    addText(slide, "Name Origin Intelligence\nVarun Gullanki", 86, 462, 520, 74, { size: 24, color: C.text });
    addRect(slide, 788, 206, 330, 238, C.wash, "#bae6fd", "rounded-xl");
    addText(slide, "Final takeaway", 828, 250, 250, 32, { size: 27, bold: true, color: C.ink, align: "center" });
    addText(slide, "Name matching can be more accurate and easier to explain.", 828, 318, 250, 66, {
      size: 24,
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
