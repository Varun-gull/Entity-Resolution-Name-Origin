import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const OUT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin/Name_Origin_Intelligence_Presentation.pptx";
const TMP = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin/deck_build";
const LOGO = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin/assets/logo.png";
const EVAL_SCREEN = `${TMP}/evaluation_demo.png`;
const FLOW_SCREEN = `${TMP}/how_it_works_demo.png`;

const W = 1280;
const H = 720;
const C = {
  ink: "#0f172a",
  text: "#334155",
  muted: "#64748b",
  faint: "#94a3b8",
  line: "#d8e1ec",
  panel: "#f1f5f9",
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

function addTitle(slide, title, subtitle = "") {
  addText(slide, title, 64, 54, 880, 92, { size: 40, bold: true, color: C.ink });
  if (subtitle) addText(slide, subtitle, 66, 152, 920, 44, { size: 18, color: C.muted });
  addText(slide, "Name Origin Intelligence", 1010, 58, 205, 28, { size: 14, bold: true, color: C.faint, align: "right" });
  addLine(slide, 64, 206, 1152, 1, C.line);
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

function addBulletList(slide, items, x, y, w, startIndex = 0, opts = {}) {
  const gap = opts.gap ?? 60;
  items.forEach((item, i) => {
    const top = y + i * gap;
    const n = startIndex ? String(startIndex + i) : String(i + 1);
    addRect(slide, x, top + 1, 36, 36, opts.numberFill ?? C.panel2, opts.numberLine ?? C.line, "rounded-lg");
    addText(slide, n, x, top + 7, 36, 24, { size: 17, bold: true, color: opts.numberColor ?? C.blueDark, align: "center" });
    addText(slide, item.title, x + 54, top, w - 54, 28, { size: opts.titleSize ?? 23, bold: true, color: C.ink });
    addText(slide, item.body, x + 54, top + 31, w - 54, opts.bodyHeight ?? 40, { size: opts.bodySize ?? 17, color: C.text });
  });
}

function addStat(slide, label, value, note, x, y, w, tone = "blue") {
  const fill = tone === "green" ? C.greenSoft : tone === "amber" ? C.amberSoft : tone === "violet" ? C.violetSoft : C.panel2;
  const accent = tone === "green" ? C.green : tone === "amber" ? C.amber : tone === "violet" ? C.violet : C.blue;
  addRect(slide, x, y, w, 120, C.white, C.line, "rounded-xl");
  addLine(slide, x, y, w, 6, accent);
  addText(slide, label.toUpperCase(), x + 18, y + 20, w - 36, 20, { size: 11, bold: true, color: C.faint });
  addText(slide, value, x + 18, y + 47, w - 36, 34, { size: 28, bold: true, color: C.ink });
  addText(slide, note, x + 18, y + 86, w - 36, 28, { size: 14, bold: true, color: accent });
}

function addProcessNode(slide, x, y, title, body, tone = C.blue) {
  addRect(slide, x, y, 160, 100, C.white, C.line, "rounded-xl");
  addLine(slide, x, y, 160, 6, tone);
  addText(slide, title, x + 16, y + 18, 128, 28, { size: 20, bold: true, color: C.ink, align: "center" });
  addText(slide, body, x + 14, y + 50, 132, 38, { size: 14, color: C.muted, align: "center" });
}

function addArrow(slide, x1, y, x2, color = C.faint) {
  addLine(slide, x1, y, x2 - x1 - 8, 3, color);
  slide.shapes.add({
    geometry: "triangle",
    position: { left: x2 - 12, top: y - 5, width: 13, height: 13 },
    fill: color,
    line: { style: "solid", fill: color, width: 0 },
    rotation: 90,
  });
}

function addBar(slide, label, baseline, aware, x, y, w) {
  addText(slide, label, x, y, 210, 24, { size: 18, bold: true, color: C.ink });
  addText(slide, `${Math.round(baseline * 100)}% -> ${Math.round(aware * 100)}%`, x + w - 130, y, 130, 24, { size: 16, bold: true, color: C.muted, align: "right" });
  addRect(slide, x, y + 34, w, 12, "#edf2f7", "#edf2f7", "rounded-full");
  addRect(slide, x, y + 34, w * baseline, 12, "#a9b8cc", "#a9b8cc", "rounded-full");
  addRect(slide, x, y + 54, w, 12, "#edf2f7", "#edf2f7", "rounded-full");
  addRect(slide, x, y + 54, w * aware, 12, C.green, C.green, "rounded-full");
}

function addSourceCaption(slide, text) {
  addText(slide, text, 64, 678, 900, 24, { size: 11, color: C.faint });
}

async function addLogo(slide, x = 64, y = 54, s = 44) {
  const imageBytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: imageBytes,
    contentType: "image/png",
    alt: "Name-Origin ER logo",
    fit: "contain",
    position: { left: x, top: y, width: s, height: s },
  });
}

async function addImage(slide, path, x, y, w, h, alt) {
  const imageBytes = await fs.readFile(path);
  slide.images.add({
    blob: imageBytes,
    contentType: "image/png",
    alt,
    fit: "cover",
    position: { left: x, top: y, width: w, height: h },
    geometry: "roundRect",
    borderRadius: "rounded-xl",
  });
}

async function main() {
  await fs.mkdir(TMP, { recursive: true });
  const presentation = Presentation.create({ slideSize: { width: W, height: H } });

  // 1. Title
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    await addLogo(slide, 66, 58, 58);
    addText(slide, "Name Origin\nIntelligence", 64, 182, 760, 148, { size: 58, bold: true, color: C.ink });
    addText(slide, "Explainable entity resolution for personal names", 68, 344, 760, 38, { size: 24, color: C.text });
    addLine(slide, 68, 416, 460, 4, C.blue);
    addText(slide, "Varun Gullanki", 68, 454, 420, 34, { size: 24, bold: true, color: C.ink });
    addText(slide, "Summer research project", 68, 488, 420, 30, { size: 18, color: C.muted });
    addRect(slide, 805, 140, 360, 360, C.panel2, "#cbeafe", "rounded-xl");
    addText(slide, "Baseline", 850, 205, 270, 32, { size: 28, bold: true, color: C.ink, align: "center" });
    addText(slide, "string similarity", 850, 242, 270, 28, { size: 18, color: C.muted, align: "center" });
    addLine(slide, 920, 306, 150, 4, C.faint);
    addText(slide, "+", 953, 286, 85, 56, { size: 42, bold: true, color: C.blue, align: "center" });
    addText(slide, "Origin-aware", 850, 374, 270, 32, { size: 28, bold: true, color: C.ink, align: "center" });
    addText(slide, "name structure", 850, 411, 270, 28, { size: 18, color: C.muted, align: "center" });
    slideNotes(slide, ["README.md: project name, goal, current demo state."]);
  }

  // 2. Project description and importance
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The project makes name matching explainable", "It compares a normal string matcher with a convention-aware matcher that understands name structure.");
    addBulletList(slide, [
      { title: "Problem", body: "Standard name matching treats all words mostly the same, so it can miss true variants or over-trust shared tokens." },
      { title: "Solution", body: "Detect structural patterns such as initials, particles, patronymics, token order, nicknames, and transliteration." },
      { title: "Importance", body: "Entity resolution needs decisions that are accurate, auditable, and easy to explain to users or customers." },
    ], 80, 220, 620, 1, { gap: 100, titleSize: 25, bodySize: 18, bodyHeight: 52 });
    addRect(slide, 790, 220, 350, 250, C.greenSoft, "#a7e8cd", "rounded-xl");
    addText(slide, "Scope guard", 828, 254, 275, 34, { size: 26, bold: true, color: C.ink, align: "center" });
    addText(slide, "The model describes name strings, not people. It does not infer race, ethnicity, nationality, birthplace, or identity.", 828, 318, 275, 100, { size: 20, color: C.text, align: "center" });
    slideNotes(slide, ["README.md: Goal section and data policy.", "docs/naming_convention_taxonomy.md: design principle and out-of-scope signals."]);
  }

  // 3. Challenges
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The hard part is knowing when similarity is misleading", "Names can look different for structural reasons, or look similar for the wrong reason.");
    addStat(slide, "False negatives", "variants missed", "transliteration, initials, particles", 70, 220, 270, "amber");
    addStat(slide, "False positives", "shared tokens", "same surname or same given name", 370, 220, 270, "violet");
    addStat(slide, "Explainability", "why?", "customers need the rule behind the call", 670, 220, 270, "blue");
    addStat(slide, "Safety", "no identity inference", "structure only, not demographics", 970, 220, 240, "green");
    addRect(slide, 160, 410, 960, 100, C.panel, C.line, "rounded-xl");
    addText(slide, "Example tension", 190, 438, 170, 28, { size: 23, bold: true, color: C.ink });
    addText(slide, "Omar ibn al Khattab vs Umar b. Khattab should not fail just because one record abbreviates the patronymic marker.", 380, 432, 680, 50, { size: 21, color: C.text });
    slideNotes(slide, ["README.md: project goal and current demo examples.", "docs/naming_convention_taxonomy.md: matching signals in scope."]);
  }

  // 4. Background 1
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "Background: baseline matching is useful but origin-blind", "The baseline uses strong general-purpose similarity tools, but it does not understand the role of each token.");
    addRect(slide, 80, 225, 460, 280, C.white, C.line, "rounded-xl");
    addText(slide, "Origin-blind baseline", 112, 260, 390, 34, { size: 30, bold: true, color: C.ink });
    addBulletList(slide, [
      { title: "String similarity", body: "spelling and edit distance" },
      { title: "Token overlap", body: "shared words and sorted tokens" },
      { title: "Phonetic similarity", body: "sound-like encoders" },
    ], 112, 330, 380, 1, { gap: 64, titleSize: 21, bodySize: 17, bodyHeight: 30 });
    addRect(slide, 700, 225, 460, 280, C.panel2, "#cbeafe", "rounded-xl");
    addText(slide, "Where it struggles", 732, 260, 390, 34, { size: 30, bold: true, color: C.ink });
    addText(slide, "It can treat bin, ibn, b., al, van, der, initials, and family-name order as ordinary text instead of structural evidence.", 740, 342, 360, 96, { size: 22, color: C.text, align: "center" });
    slideNotes(slide, ["README.md: Week 2 baseline matcher using RapidFuzz, Jellyfish, and Unidecode.", "src/name_origin/baseline_matcher.py: baseline scoring implementation."]);
  }

  // 5. Background 2
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "Background: naming conventions are structural patterns", "The matcher looks for patterns in the name string, then selects the matching rule that fits.");
    const items = [
      ["Initials", "R. Madhavan -> Ranganathan Madhavan"],
      ["Particles", "van der Berg -> Vanderberg"],
      ["Patronymics", "ibn / bin / bint / bt"],
      ["Name order", "Xi Jinping -> Jinping Xi"],
      ["Nicknames", "Robert -> Bob"],
      ["Transliteration", "Cyrillic or romanized aliases"],
      ["Compound surnames", "Garcia Marquez -> Garcia"],
      ["Mononyms", "single-token names"],
    ];
    items.forEach(([title, body], i) => {
      const col = i % 4;
      const row = Math.floor(i / 4);
      const x = 70 + col * 298;
      const y = 230 + row * 150;
      addRect(slide, x, y, 250, 108, i % 2 ? C.panel : C.panel2, C.line, "rounded-xl");
      addText(slide, title, x + 18, y + 18, 214, 28, { size: 23, bold: true, color: C.ink });
      addText(slide, body, x + 18, y + 54, 214, 38, { size: 16, color: C.text });
    });
    addSourceCaption(slide, "Key point: these are name-structure conventions, not demographic labels.");
    slideNotes(slide, ["docs/naming_convention_taxonomy.md: taxonomy of 12 naming-convention families.", "README.md: Week 3 and Week 4 progress."]);
  }

  // 6. Data
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The data covers controlled tests, real-name sanity checks, and public priors", "Synthetic data gives controlled labels; public and real slices keep the examples grounded.");
    addStat(slide, "Week 2 seed", "240", "20 pairs per family", 72, 222, 230, "blue");
    addStat(slide, "Week 6 benchmark", "12,000", "1,000 pairs per family", 322, 222, 250, "green");
    addStat(slide, "Holdout", "1,200", "separate validation set", 592, 222, 230, "violet");
    addStat(slide, "Real slice", "52", "Wikidata + cross-script", 842, 222, 250, "amber");
    addRect(slide, 120, 410, 1040, 115, C.panel, C.line, "rounded-xl");
    addText(slide, "Public data added", 154, 440, 250, 28, { size: 24, bold: true, color: C.ink });
    addText(slide, "Nickname/diminutive aliases from a public nickname subset, plus public frequency priors seeded from US Census surnames and SSA given-name rankings.", 420, 430, 660, 58, { size: 20, color: C.text });
    slideNotes(slide, ["README.md: Week 2, Week 6, Holdout Evaluation Dataset, and Public Data Source Plan sections.", "docs/week6_evaluation_report.md: rows and real/Wikidata slice.", "docs/public_data_source_plan.md: planned and added public data sources."]);
  }

  // 7. Workflow
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The workflow compares two decisions side by side", "Every pair is scored by the baseline, then re-scored with detected name structure and explainable rules.");
    const nodes = [
      ["Input", "two name records", C.blue],
      ["Normalize", "case, accents, script", C.violet],
      ["Detect", "name patterns", C.green],
      ["Score", "baseline + rules", C.blueDark],
      ["Review", "gray-zone tiebreak", C.amber],
      ["Explain", "plain-English reason", C.green],
    ];
    nodes.forEach(([title, body, color], i) => {
      const x = 76 + i * 196;
      addProcessNode(slide, x, 272, title, body, color);
      if (i < nodes.length - 1) addArrow(slide, x + 160, 322, x + 196, C.faint);
    });
    addRect(slide, 210, 474, 860, 74, C.greenSoft, "#a7e8cd", "rounded-xl");
    addText(slide, "Output", 250, 498, 120, 28, { size: 24, bold: true, color: C.ink });
    addText(slide, "match/no-match decision, score movement, applied rule, evidence reviewed, and explanation", 385, 495, 640, 34, { size: 20, color: C.text });
    slideNotes(slide, ["README.md: Current Demo Features.", "src/name_origin/convention_detector.py, convention_aware_matcher.py, and llm_tiebreaker.py: pipeline stages."]);
  }

  // 8. Results/Demo
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "Results: convention-aware rules lift F1 by 18 points", "The demo now shows the score movement, corrected errors, and dataset-level evidence.");
    addImage(slide, EVAL_SCREEN, 64, 226, 660, 360, "Evaluation page screenshot with benchmark results");
    addRect(slide, 760, 226, 360, 260, C.white, C.line, "rounded-xl");
    addText(slide, "Full benchmark", 790, 256, 300, 30, { size: 27, bold: true, color: C.ink });
    addBar(slide, "F1", 0.63, 0.81, 790, 318, 270);
    addBar(slide, "Accuracy", 0.51, 0.77, 790, 404, 270);
    addText(slide, "12,000 evaluated pairs\n900 baseline misses recovered\n2,150 false matches caught\n3,050 fewer wrong calls", 790, 514, 320, 100, { size: 19, color: C.text });
    slideNotes(slide, ["docs/week6_evaluation_report.md: scaled synthetic benchmark metrics.", "app.py and local Streamlit screenshot: Evaluation page demo."]);
  }

  // 9. Conclusion / next steps
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "The prototype proves the core idea and is ready for harder validation", "Name-structure awareness improves match quality while keeping decisions explainable and scoped.");
    addBulletList(slide, [
      { title: "Conclusion", body: "The system now has a working baseline, convention detector, convention-aware matcher, evaluation pipeline, and demo." },
      { title: "Next validation", body: "Expand human-verified real-world pairs and measure performance beyond synthetic benchmarks." },
      { title: "Next product step", body: "Turn the explanation layer into customer-facing audit evidence for each match decision." },
    ], 86, 220, 720, 1, { gap: 104, titleSize: 26, bodySize: 19, bodyHeight: 58 });
    addRect(slide, 880, 230, 260, 260, C.panel2, "#cbeafe", "rounded-xl");
    addText(slide, "Most important next step", 920, 274, 180, 70, { size: 28, bold: true, color: C.ink, align: "center" });
    addText(slide, "more real, labeled data", 920, 376, 180, 62, { size: 24, bold: true, color: C.blueDark, align: "center" });
    slideNotes(slide, ["README.md: current phase, holdout dataset, and public data source plan.", "docs/holdout_evaluation_report.md: independent holdout evaluation context."]);
  }

  // 10. Questions
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addText(slide, "Questions", 76, 260, 820, 88, { size: 74, bold: true, color: C.ink });
    addText(slide, "Name Origin Intelligence\nVarun Gullanki", 82, 380, 480, 70, { size: 24, color: C.text });
    addRect(slide, 865, 190, 260, 260, C.panel2, "#cbeafe", "rounded-xl");
    addText(slide, "Q&A", 920, 275, 150, 58, { size: 54, bold: true, color: C.blueDark, align: "center" });
    slideNotes(slide, ["No source claims on this slide."]);
  }

  // 11. Appendix
  {
    const slide = presentation.slides.add();
    slide.background.fill = C.white;
    addTitle(slide, "Appendix: implementation reference", "This slide is not intended for presentation; it is here for follow-up questions.");
    addRect(slide, 78, 220, 514, 320, C.panel, C.line, "rounded-xl");
    addText(slide, "Core files", 108, 250, 420, 30, { size: 25, bold: true, color: C.ink });
    addText(slide, "src/name_origin/baseline_matcher.py\nsrc/name_origin/convention_detector.py\nsrc/name_origin/convention_aware_matcher.py\nsrc/name_origin/llm_tiebreaker.py\napp.py", 108, 300, 430, 155, { size: 18, color: C.text });
    addRect(slide, 660, 220, 514, 320, C.panel2, "#cbeafe", "rounded-xl");
    addText(slide, "Useful commands", 690, 250, 420, 30, { size: 25, bold: true, color: C.ink });
    addText(slide, "python3 -m src.name_origin.evaluate_week6\npython3 -m src.name_origin.evaluate_holdout\npython3 -m src.name_origin.evaluate_week7\npython3 -m unittest discover tests\npython3 -m streamlit run app.py --server.port 8701", 690, 300, 430, 175, { size: 17, color: C.text });
    addText(slide, "Exact metrics: Week 6 synthetic F1 0.63 -> 0.81; real slice F1 0.77 -> 0.95.", 82, 590, 950, 32, { size: 18, bold: true, color: C.ink });
    slideNotes(slide, ["README.md: run commands and current progress.", "docs/week6_evaluation_report.md: exact benchmark metrics.", "Project file tree inspected from current worktree."]);
  }

  const sourceNotes = [
    "README.md",
    "docs/naming_convention_taxonomy.md",
    "docs/week6_evaluation_report.md",
    "docs/week7_llm_tiebreaker_report.md",
    "docs/public_data_source_plan.md",
    "docs/holdout_evaluation_report.md",
    "src/name_origin/*.py files inspected from the current worktree",
    "Local Streamlit screenshots captured from http://localhost:8701",
  ].join("\n");
  await fs.writeFile(`${TMP}/source-notes.txt`, sourceNotes);

  for (const [index, slide] of presentation.slides.items.entries()) {
    const png = await presentation.export({ slide, format: "png", scale: 1 });
    await fs.writeFile(`${TMP}/slide-${String(index + 1).padStart(2, "0")}.png`, new Uint8Array(await png.arrayBuffer()));
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(`${TMP}/slide-${String(index + 1).padStart(2, "0")}.layout.json`, await layout.text());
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
