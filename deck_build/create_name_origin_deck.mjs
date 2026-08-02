import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin";
const OUT = `${ROOT}/Name_Origin_Intelligence_Presentation.pptx`;
const TMP = `${ROOT}/deck_build`;
const LOGO = `${ROOT}/assets/logo.png`;

const W = 1280;
const H = 720;
const C = {
  ink: "#111827",
  text: "#334155",
  muted: "#64748b",
  line: "#d7e1ee",
  paper: "#ffffff",
  wash: "#f4f8fc",
  blue: "#1286c8",
  blue2: "#58bfe8",
  navy: "#172554",
  navy2: "#0f172a",
  green: "#059669",
  greenSoft: "#e7f8ef",
  amber: "#b45309",
  amberSoft: "#fff4d6",
  purple: "#6d5bd0",
  purpleSoft: "#f0edff",
  rose: "#e11d48",
  roseSoft: "#fff1f2",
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
    fontSize: style.size ?? 18,
    bold: style.bold ?? false,
    italic: style.italic ?? false,
    color: style.color ?? C.text,
    alignment: style.align ?? "left",
  };
  return shape;
}

function addRect(slide, x, y, w, h, fill = C.paper, line = C.line, radius = "rounded-lg") {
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

function slideNotes(slide, sources) {
  slide.speakerNotes.textFrame.setText(["[Sources]", ...sources.map((source) => `- ${source}`)]);
  slide.speakerNotes.setVisible(true);
}

function addHeader(slide, title, section, page) {
  addRule(slide, 72, 48, 180, 5, C.blue);
  addRule(slide, 260, 48, 360, 5, C.blue2);
  addText(slide, section.toUpperCase(), 72, 68, 330, 20, { size: 12, bold: true, color: C.blue });
  addText(slide, title, 72, 96, 1000, 52, { size: 35, bold: true, color: C.ink });
  addRule(slide, 72, 160, 1136, 1, C.line);
  addText(slide, String(page), 1160, 660, 48, 16, { size: 10, color: C.muted, align: "right" });
}

function addBullet(slide, text, x, y, w, tone = C.blue, bold = false) {
  addRect(slide, x, y + 7, 10, 10, tone, tone, "rounded-full");
  addText(slide, text, x + 24, y, w - 24, 40, { size: 17, bold, color: C.text });
}

function addBigBullet(slide, title, body, x, y, w, tone = C.blue) {
  addRect(slide, x, y + 4, 13, 13, tone, tone, "rounded-full");
  addText(slide, title, x + 28, y - 2, w - 28, 25, { size: 20, bold: true, color: C.ink });
  addText(slide, body, x + 28, y + 29, w - 28, 44, { size: 15, color: C.text });
}

function addStat(slide, label, value, detail, x, y, w, fill, accent) {
  addRect(slide, x, y, w, 112, fill, accent);
  addText(slide, label.toUpperCase(), x + 20, y + 16, w - 40, 18, { size: 11, bold: true, color: C.muted });
  addText(slide, value, x + 20, y + 42, w - 40, 32, { size: 29, bold: true, color: C.ink });
  addText(slide, detail, x + 20, y + 78, w - 40, 18, { size: 13, bold: true, color: accent });
}

function addFlowNode(slide, label, detail, x, y, w, color = C.blue) {
  addRect(slide, x, y, w, 96, C.paper, color);
  addText(slide, label, x + 18, y + 16, w - 36, 34, { size: 18, bold: true, color: C.ink, align: "center" });
  addText(slide, detail, x + 18, y + 58, w - 36, 24, { size: 13, color: C.text, align: "center" });
}

function addArrow(slide, x1, y1, x2, y2, color = C.line) {
  addRule(slide, x1, y1, x2 - x1, 3, color);
  slide.shapes.add({
    geometry: "triangle",
    position: { left: x2 - 8, top: y2 - 6, width: 14, height: 14 },
    fill: color,
    line: { style: "solid", fill: color, width: 0 },
    rotation: 90,
  });
}

function addLane(slide, name, score, decision, body, x, y, w, tone, fill) {
  addRect(slide, x, y, w, 162, fill, tone);
  addText(slide, name.toUpperCase(), x + 18, y + 18, w - 36, 18, { size: 11, bold: true, color: tone });
  addText(slide, decision, x + 18, y + 45, 220, 32, { size: 25, bold: true, color: C.ink });
  addText(slide, score, x + w - 94, y + 47, 72, 28, { size: 23, bold: true, color: tone, align: "right" });
  addText(slide, body, x + 18, y + 92, w - 36, 48, { size: 14, color: C.text });
}

function addConvention(slide, title, example, body, x, y, w, tone, fill) {
  addRect(slide, x, y, w, 98, fill, tone);
  addText(slide, title, x + 16, y + 14, w - 32, 22, { size: 18, bold: true, color: C.ink });
  addText(slide, example, x + 16, y + 42, w - 32, 18, { size: 14, bold: true, color: tone });
  addText(slide, body, x + 16, y + 66, w - 32, 16, { size: 12, color: C.text });
}

function addMiniBar(slide, label, before, after, x, y, w) {
  addText(slide, label, x, y, 270, 26, { size: 17, bold: true, color: C.ink });
  addText(slide, `${Math.round(before * 100)}% -> ${Math.round(after * 100)}%`, x + w - 140, y, 140, 24, {
    size: 15,
    bold: true,
    color: C.green,
    align: "right",
  });
  addRect(slide, x, y + 34, w, 12, "#e8eef6", "#e8eef6", "rounded-full");
  addRect(slide, x, y + 34, w * before, 12, "#94a3b8", "#94a3b8", "rounded-full");
  addRect(slide, x, y + 56, w, 12, "#e8eef6", "#e8eef6", "rounded-full");
  addRect(slide, x, y + 56, w * after, 12, C.green, C.green, "rounded-full");
}

function addTable(slide, headers, rows, x, y, widths, rowH = 44) {
  let left = x;
  headers.forEach((header, i) => {
    addRect(slide, left, y, widths[i], 38, "#eaf3fb", C.line, "rounded-none");
    addText(slide, header, left + 8, y + 10, widths[i] - 16, 16, { size: 12, bold: true, color: C.navy, align: "center" });
    left += widths[i];
  });
  rows.forEach((row, r) => {
    left = x;
    row.forEach((cell, c) => {
      addRect(slide, left, y + 38 + r * rowH, widths[c], rowH, r % 2 === 0 ? C.paper : C.wash, C.line, "rounded-none");
      addText(slide, cell, left + 8, y + 50 + r * rowH, widths[c] - 16, 16, {
        size: c === 0 ? 12 : 13,
        bold: c > 0,
        color: c === row.length - 1 ? C.green : C.ink,
        align: c === 0 ? "left" : "center",
      });
      left += widths[c];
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
      // Output folders may not exist yet.
    }
  }
}

async function main() {
  await fs.mkdir(TMP, { recursive: true });
  await cleanGeneratedPreviews();
  const presentation = Presentation.create({ slideSize: { width: W, height: H } });

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addRule(slide, 0, 0, W, 14, C.navy);
    await addLogo(slide, 80, 70, 68);
    addText(slide, "Name Origin\nIntelligence", 78, 192, 750, 136, { size: 62, bold: true, color: C.ink });
    addText(slide, "Explainable entity resolution for personal names", 82, 348, 760, 34, { size: 24, color: C.text });
    addRule(slide, 82, 410, 460, 4, C.blue);
    addText(slide, "Varun Gullanki", 82, 464, 430, 32, { size: 25, bold: true, color: C.ink });
    addText(slide, "Summer Research Project", 82, 502, 430, 24, { size: 17, color: C.muted });
    addRect(slide, 786, 184, 338, 280, C.wash, C.line);
    addText(slide, "Project thesis", 822, 224, 270, 24, { size: 20, bold: true, color: C.blue, align: "center" });
    addText(slide, "Name matching improves when the system understands structural patterns, not just spelling similarity.", 826, 270, 262, 116, {
      size: 24,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, ["README.md: project goal, current phase, and scope."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "The Problem: names are structured data, not plain strings", "Project context", 2);
    addBigBullet(slide, "String similarity is useful but incomplete", "Two names can look different because of initials, particles, name order, transliteration, or omitted name parts.", 104, 220, 520, C.blue);
    addBigBullet(slide, "False confidence is a real risk", "A shared first name or surname can look like a match even when the name roles point to different people.", 104, 330, 520, C.rose);
    addBigBullet(slide, "The output needs to be explainable", "A useful matcher should say which name pattern changed the score and why the final call changed.", 104, 440, 520, C.green);
    addRect(slide, 720, 226, 360, 234, C.roseSoft, "#fecdd3");
    addText(slide, "Scope guard", 752, 264, 296, 28, { size: 26, bold: true, color: C.ink, align: "center" });
    addText(slide, "This project describes name-string structure only. It does not infer race, ethnicity, nationality, birthplace, or identity.", 762, 320, 276, 86, {
      size: 18,
      bold: true,
      color: C.ink,
      align: "center",
    });
    slideNotes(slide, ["README.md: Goal and scope guard.", "docs/naming_convention_taxonomy.md: design principle and out-of-scope signals."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "End-to-end convention-aware matching pipeline", "System overview", 3);
    const nodes = [
      ["Input pair", "two name records"],
      ["Normalize", "text, accents, scripts"],
      ["Detect structure", "signals and roles"],
      ["Score", "baseline + rules"],
      ["Explain", "decision trace"],
    ];
    nodes.forEach(([label, detail], i) => {
      const x = 82 + i * 226;
      addFlowNode(slide, label, detail, x, 244, 160, i === 2 ? C.green : C.blue);
      if (i < nodes.length - 1) addArrow(slide, x + 170, 292, x + 214, 292);
    });
    addRect(slide, 130, 438, 1018, 102, C.wash, C.line);
    addText(slide, "Current implementation", 164, 462, 300, 24, { size: 20, bold: true, color: C.ink });
    addText(slide, "Python matching library + deterministic evaluation scripts + Streamlit demo + local Ollama gray-zone tiebreaker with fallback.", 164, 496, 920, 46, { size: 18, color: C.text });
    slideNotes(slide, ["README.md: Current phase, demo features, and run commands.", "app.py: Streamlit demo.", "src/name_origin/llm_tiebreaker.py: gray-zone tiebreaker."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Name conventions handled by the matcher", "Name-structure intelligence", 4);
    const conventions = [
      ["Initials", "R. Madhavan", "expands or aligns initial-based names", C.blue, C.wash],
      ["Particles", "Anna van der Berg", "keeps surname particles together", C.green, C.greenSoft],
      ["Patronymics", "Omar ibn al Khattab", "folds bin, ibn, bint markers", C.amber, C.amberSoft],
      ["Family-name first", "Xi Jinping", "checks possible order reversal", C.purple, C.purpleSoft],
      ["Nicknames", "Robert / Bob", "uses public nickname aliases", C.rose, C.roseSoft],
      ["Transliteration", "محمد / Mohammed", "compares conservative aliases", C.blue, C.wash],
      ["Compound surnames", "Garcia Marquez", "protects multi-part surnames", C.green, C.greenSoft],
      ["False-positive guard", "Olivia Smith / Olivia Johnson", "does not reward shared given names blindly", C.rose, C.roseSoft],
    ];
    conventions.forEach(([title, example, body, tone, fill], i) => {
      const x = 76 + (i % 4) * 282;
      const y = 214 + Math.floor(i / 4) * 150;
      addConvention(slide, title, example, body, x, y, 246, tone, fill);
    });
    addText(slide, "Important: these are structural name patterns, not demographic labels.", 224, 570, 830, 24, {
      size: 19,
      bold: true,
      color: C.navy,
      align: "center",
    });
    slideNotes(slide, ["docs/naming_convention_taxonomy.md: convention families.", "src/name_origin/convention_detector.py: detected structural signals.", "README.md: Current demo features."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "How the baseline and convention-aware matcher differ", "Model behavior", 5);
    addLane(slide, "Origin-blind baseline", "0.82", "No match", "Normalizes text and compares spelling, token overlap, word order, Jaro-Winkler, and phonetic similarity against one global threshold.", 92, 226, 492, C.blue, C.wash);
    addLane(slide, "Convention-aware matcher", "0.91", "Match", "Starts with the same baseline, then checks whether a structural rule explains the difference: patronymics, particles, initials, name order, aliases, or guards.", 696, 226, 492, C.green, C.greenSoft);
    addText(slide, "Example: Omar ibn al Khattab vs Umar b. Khattab", 180, 438, 920, 28, {
      size: 25,
      bold: true,
      color: C.ink,
      align: "center",
    });
    addText(slide, "The baseline sees spelling differences and abbreviation. The convention-aware matcher recognizes ibn/b. as patronymic markers and aligns the family-name token.", 184, 486, 912, 52, {
      size: 18,
      color: C.text,
      align: "center",
    });
    slideNotes(slide, ["src/name_origin/baseline_matcher.py: baseline scorer.", "src/name_origin/convention_aware_matcher.py: convention-aware rules.", "README.md: matcher examples and features."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Data used to build and validate the system", "Data foundation", 6);
    addStat(slide, "Scaled benchmark", "12,000", "1,000 rows per convention family", 82, 214, 250, C.wash, C.blue);
    addStat(slide, "Holdout set", "1,200", "balanced match/non-match split", 360, 214, 250, C.purpleSoft, C.purple);
    addStat(slide, "Real-name slice", "52", "Wikidata/cross-script examples", 638, 214, 250, C.amberSoft, C.amber);
    addStat(slide, "Public priors", "2 files", "nicknames + name frequencies", 916, 214, 250, C.greenSoft, C.green);
    addBigBullet(slide, "Synthetic data", "Creates controlled edge cases for particles, initials, name order, nicknames, transliteration, mononyms, and false positives.", 110, 396, 500, C.blue);
    addBigBullet(slide, "Public/real data", "Keeps the examples grounded while preserving the project rule: public data supports name-structure matching only.", 680, 396, 470, C.green);
    slideNotes(slide, ["README.md: Week 6, holdout, and public data sections.", "docs/week6_evaluation_report.md: benchmark sizes.", "docs/public_data_source_plan.md: public source plan."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Evaluation shows clear matching lift", "Results", 7);
    addMiniBar(slide, "Scaled synthetic F1", 0.63, 0.81, 110, 232, 480);
    addMiniBar(slide, "Scaled synthetic accuracy", 0.51, 0.77, 110, 334, 480);
    addMiniBar(slide, "Real/Wikidata slice F1", 0.77, 0.95, 110, 436, 480);
    addTable(
      slide,
      ["Pattern family", "Baseline F1", "Aware F1", "Lift"],
      [
        ["Western given/surname", "0.50", "1.00", "+0.50"],
        ["South Indian initials", "0.42", "0.86", "+0.44"],
        ["Nicknames", "0.50", "0.91", "+0.41"],
        ["Slavic patronymic", "0.35", "0.71", "+0.37"],
        ["Particles", "0.69", "0.95", "+0.26"],
      ],
      680,
      222,
      [220, 110, 110, 90],
      46,
    );
    addText(slide, "Largest gains happen where raw text similarity misses the name role.", 690, 548, 480, 22, { size: 16, bold: true, color: C.navy, align: "center" });
    slideNotes(slide, ["docs/week6_evaluation_report.md: scaled synthetic and real/Wikidata slice results."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "What the system explains for each decision", "Explainability", 8);
    addFlowNode(slide, "1. Baseline score", "what surface similarity says", 100, 234, 210, C.blue);
    addFlowNode(slide, "2. Detected pattern", "what name structure exists", 390, 234, 210, C.green);
    addFlowNode(slide, "3. Rule adjustment", "why the score moves", 680, 234, 210, C.amber);
    addFlowNode(slide, "4. Final call", "match / no match + reason", 970, 234, 210, C.purple);
    addArrow(slide, 320, 282, 378, 282);
    addArrow(slide, 610, 282, 668, 282);
    addArrow(slide, 900, 282, 958, 282);
    addRect(slide, 170, 418, 940, 112, C.wash, C.line);
    addText(slide, "Example explanation", 204, 444, 230, 22, { size: 20, bold: true, color: C.ink });
    addText(slide, "The matcher recognized a patronymic marker and surname particle, so it compared the role of each token instead of treating every word as general text overlap.", 204, 482, 860, 30, { size: 17, color: C.text });
    slideNotes(slide, ["README.md: Current demo features and explanation behavior.", "src/name_origin/convention_aware_matcher.py: rule explanations."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Gray-zone review adds a second layer for ambiguous cases", "LLM tiebreaker", 9);
    addStat(slide, "Escalation band", "0.74-0.88", "ambiguous score range", 108, 214, 270, C.wash, C.blue);
    addStat(slide, "Rows evaluated", "6,000", "Week 7 review set", 408, 214, 270, C.purpleSoft, C.purple);
    addStat(slide, "Escalated", "625", "10.4% of rows", 708, 214, 270, C.amberSoft, C.amber);
    addBigBullet(slide, "Local Ollama path", "If Ollama is available, the tiebreaker can review gray-zone cases locally with no external API cost.", 130, 392, 480, C.green);
    addBigBullet(slide, "Deterministic fallback", "If Ollama is offline or returns an invalid response, the pipeline still produces a reproducible review and log entry.", 690, 392, 480, C.blue);
    addText(slide, "Each escalation logs the pair, scores, applied rule, explanation, latency, and estimated cost.", 204, 560, 870, 24, { size: 18, bold: true, color: C.navy, align: "center" });
    slideNotes(slide, ["docs/week7_llm_tiebreaker_report.md: gray-zone band, escalation count, and logging fields.", "src/name_origin/llm_tiebreaker.py: local Ollama and fallback behavior."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Live demo: how to present the project", "Demo flow", 10);
    addFlowNode(slide, "Overview", "show headline lift", 106, 232, 190, C.blue);
    addFlowNode(slide, "How It Works", "step through both models", 326, 232, 190, C.green);
    addFlowNode(slide, "Matcher", "test custom pairs", 546, 232, 190, C.amber);
    addFlowNode(slide, "Origins", "browse conventions", 766, 232, 190, C.purple);
    addFlowNode(slide, "Evaluation", "show benchmark evidence", 986, 232, 190, C.blue);
    for (const x of [306, 526, 746, 966]) addArrow(slide, x, 280, x + 18, 280);
    addRect(slide, 208, 430, 864, 92, C.greenSoft, "#a7f3d0");
    addText(slide, "Recommended demo example", 244, 454, 320, 22, { size: 20, bold: true, color: C.ink });
    addText(slide, "Use a Middle Eastern patronymic pair to show how structure changes the call, then use custom testing to prove the app is interactive.", 244, 490, 790, 24, { size: 17, color: C.text });
    slideNotes(slide, ["README.md: current demo navigation and features.", "app.py: Streamlit app."]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addHeader(slide, "Why this matters and where it goes next", "Impact", 11);
    addBigBullet(slide, "For CBP-style entity resolution", "Better name matching can reduce missed links, reduce false analyst leads, and make screening decisions easier to explain.", 112, 214, 520, C.blue);
    addBigBullet(slide, "For customer trust", "The output is not just a score. It identifies which name pattern changed the result and keeps the scope limited to name strings.", 112, 342, 520, C.green);
    addBigBullet(slide, "Next technical steps", "Expand public data coverage, stress-test more real-world name pairs, improve gray-zone review quality, and package the demo for presentation.", 112, 470, 560, C.purple);
    addRect(slide, 768, 254, 330, 266, C.wash, C.line);
    addText(slide, "Bottom line", 808, 302, 250, 30, { size: 28, bold: true, color: C.ink, align: "center" });
    addText(slide, "Turns black-box name scores into explainable entity-resolution decisions.", 812, 374, 244, 82, { size: 23, bold: true, color: C.navy, align: "center" });
    slideNotes(slide, [
      "README.md: current capabilities and next areas.",
      "U.S. Customs and Border Protection, About CBP: https://www.cbp.gov/about",
      "U.S. Customs and Border Protection, Frontline Against Fentanyl: https://www.cbp.gov/border-security/international-initiatives/frontline-against-fentanyl",
      "U.S. Customs and Border Protection, Drug Seizure Statistics: https://www.cbp.gov/newsroom/stats/drug-seizure-statistics",
    ]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.paper;
    addRule(slide, 0, 0, W, 14, C.navy);
    await addLogo(slide, 82, 92, 62);
    addText(slide, "Thank You", 82, 240, 680, 72, { size: 62, bold: true, color: C.ink });
    addText(slide, "Questions?", 86, 328, 600, 46, { size: 38, bold: true, color: C.blue });
    addRule(slide, 86, 420, 520, 4, C.blue2);
    addText(slide, "Name Origin Intelligence\nVarun Gullanki", 86, 462, 480, 70, { size: 24, color: C.text });
    addRect(slide, 770, 240, 350, 210, C.wash, C.line);
    addText(slide, "Final takeaway", 812, 284, 266, 24, { size: 20, bold: true, color: C.ink, align: "center" });
    addText(slide, "More accurate matching\nwith clearer\nexplanations.", 812, 334, 266, 86, { size: 20, bold: true, color: C.navy, align: "center" });
    slideNotes(slide, ["No external claims on this slide."]);
  }

  const sourceNotes = [
    "README.md",
    "docs/naming_convention_taxonomy.md",
    "docs/week6_evaluation_report.md",
    "docs/week7_llm_tiebreaker_report.md",
    "docs/public_data_source_plan.md",
    "src/name_origin/baseline_matcher.py",
    "src/name_origin/convention_detector.py",
    "src/name_origin/convention_aware_matcher.py",
    "src/name_origin/llm_tiebreaker.py",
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
