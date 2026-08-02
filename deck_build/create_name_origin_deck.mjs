import fs from "node:fs/promises";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = "/Users/varun/Downloads/Mantech-Entity Resolution/Entity-Resolution-Name-Origin";
const OUT = `${ROOT}/Name_Origin_Intelligence_Presentation.pptx`;
const TMP = `${ROOT}/deck_build`;
const LOGO = `${ROOT}/assets/logo.png`;

const W = 1280;
const H = 720;
const C = {
  night: "#08111f",
  navy: "#10233f",
  panel: "#f7fafc",
  paper: "#ffffff",
  ink: "#0f172a",
  text: "#334155",
  muted: "#64748b",
  line: "#d6e2ef",
  cyan: "#38bdf8",
  blue: "#2563eb",
  green: "#059669",
  amber: "#d97706",
  red: "#e11d48",
  purple: "#7c3aed",
  tealSoft: "#e6fffb",
  blueSoft: "#eff6ff",
  greenSoft: "#ecfdf5",
  amberSoft: "#fff7ed",
  redSoft: "#fff1f2",
  purpleSoft: "#f5f3ff",
};

function text(slide, value, x, y, w, h, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = value;
  shape.text.style = {
    fontSize: style.size ?? 18,
    bold: style.bold ?? false,
    italic: style.italic ?? false,
    color: style.color ?? C.text,
    alignment: style.align ?? "left",
  };
  return shape;
}

function rect(slide, x, y, w, h, fill, line = "none", radius = "rounded-lg") {
  return slide.shapes.add({
    geometry: "roundRect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: line === "none" ? 0 : 1 },
    borderRadius: radius,
  });
}

function rule(slide, x, y, w, h, fill) {
  return slide.shapes.add({
    geometry: "rect",
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill, width: 0 },
  });
}

async function logo(slide, x, y, size) {
  const imageBytes = await fs.readFile(LOGO);
  slide.images.add({
    blob: imageBytes,
    contentType: "image/png",
    alt: "Name-Origin ER logo",
    fit: "contain",
    position: { left: x, top: y, width: size, height: size },
  });
}

function notes(slide, sources) {
  slide.speakerNotes.textFrame.setText(["[Sources]", ...sources.map((s) => `- ${s}`)]);
  slide.speakerNotes.setVisible(true);
}

function chrome(slide, page, section, title, dark = false) {
  slide.background.fill = dark ? C.night : C.paper;
  rect(slide, 0, 0, 96, H, dark ? "#0b1b31" : C.night, "none", "rounded-none");
  text(slide, String(page).padStart(2, "0"), 24, 42, 48, 30, { size: 20, bold: true, color: C.cyan, align: "center" });
  text(slide, "NOI", 24, 626, 48, 20, { size: 13, bold: true, color: "#dbeafe", align: "center" });
  rule(slide, 128, 58, 140, 4, C.cyan);
  text(slide, section.toUpperCase(), 128, 78, 330, 18, { size: 12, bold: true, color: C.cyan });
  text(slide, title, 128, 108, 980, 50, { size: 34, bold: true, color: dark ? C.paper : C.ink });
}

function bullet(slide, title, body, x, y, w, color = C.blue) {
  rect(slide, x, y + 5, 14, 14, color, color, "rounded-full");
  text(slide, title, x + 28, y, w - 28, 24, { size: 19, bold: true, color: C.ink });
  text(slide, body, x + 28, y + 30, w - 28, 42, { size: 14, color: C.text });
}

function metric(slide, value, label, x, y, w, color, fill = C.blueSoft) {
  rect(slide, x, y, w, 118, fill, color);
  text(slide, value, x + 20, y + 24, w - 40, 38, { size: 33, bold: true, color: C.ink });
  text(slide, label, x + 20, y + 70, w - 40, 24, { size: 14, bold: true, color });
}

function node(slide, label, detail, x, y, w, h, color, fill = C.paper) {
  rect(slide, x, y, w, h, fill, color);
  text(slide, label, x + 16, y + 16, w - 32, 24, { size: 18, bold: true, color: C.ink, align: "center" });
  text(slide, detail, x + 16, y + 48, w - 32, 26, { size: 12, color: C.text, align: "center" });
}

function connector(slide, x1, y, x2, color = C.line) {
  rule(slide, x1, y, x2 - x1, 3, color);
  slide.shapes.add({
    geometry: "triangle",
    position: { left: x2 - 8, top: y - 6, width: 14, height: 14 },
    fill: color,
    line: { style: "solid", fill: color, width: 0 },
    rotation: 90,
  });
}

function comparePanel(slide, label, score, decision, body, x, y, w, color, fill) {
  rect(slide, x, y, w, 190, fill, color);
  text(slide, label.toUpperCase(), x + 20, y + 20, w - 40, 18, { size: 11, bold: true, color });
  text(slide, decision, x + 20, y + 54, 220, 34, { size: 28, bold: true, color: C.ink });
  text(slide, score, x + w - 100, y + 58, 76, 26, { size: 22, bold: true, color, align: "right" });
  text(slide, body, x + 20, y + 108, w - 40, 48, { size: 15, color: C.text });
}

function conventionPill(slide, title, example, x, y, w, color, fill) {
  rect(slide, x, y, w, 74, fill, color);
  text(slide, title, x + 14, y + 12, w - 28, 20, { size: 16, bold: true, color: C.ink });
  text(slide, example, x + 14, y + 40, w - 28, 18, { size: 12, bold: true, color });
}

function bar(slide, label, before, after, x, y, w) {
  text(slide, label, x, y, 250, 22, { size: 18, bold: true, color: C.ink });
  text(slide, `${Math.round(before * 100)}% -> ${Math.round(after * 100)}%`, x + w - 140, y, 140, 22, { size: 15, bold: true, color: C.green, align: "right" });
  rect(slide, x, y + 34, w, 12, "#e8eef6", "#e8eef6", "rounded-full");
  rect(slide, x, y + 34, w * before, 12, "#94a3b8", "#94a3b8", "rounded-full");
  rect(slide, x, y + 58, w, 12, "#e8eef6", "#e8eef6", "rounded-full");
  rect(slide, x, y + 58, w * after, 12, C.green, C.green, "rounded-full");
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
    } catch {}
  }
}

async function main() {
  await fs.mkdir(TMP, { recursive: true });
  await cleanGeneratedPreviews();
  const presentation = Presentation.create({ slideSize: { width: W, height: H } });

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.night;
    rule(slide, 0, 0, 96, H, "#07101d");
    await logo(slide, 130, 74, 64);
    text(slide, "Name Origin\nIntelligence", 128, 182, 720, 150, { size: 68, bold: true, color: C.paper });
    text(slide, "An explainable entity-resolution workflow for personal names", 132, 352, 700, 34, { size: 24, color: "#dbeafe" });
    rule(slide, 132, 418, 520, 5, C.cyan);
    text(slide, "Varun Gullanki", 132, 468, 420, 34, { size: 26, bold: true, color: C.paper });
    text(slide, "Summer Research Project", 132, 506, 420, 24, { size: 17, color: "#9fb6d8" });
    rect(slide, 806, 180, 310, 294, "#122747", "#2dd4bf");
    text(slide, "Main idea", 842, 224, 238, 24, { size: 22, bold: true, color: C.cyan, align: "center" });
    text(slide, "Match names by reading their structure, not only their spelling.", 842, 286, 238, 96, { size: 28, bold: true, color: C.paper, align: "center" });
    notes(slide, ["README.md: project goal, current phase, and scope."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 2, "Problem", "Why plain name matching breaks");
    bullet(slide, "Same person can look different", "Initials, particles, omitted tokens, order changes, and transliteration can hide a real match.", 142, 220, 470, C.blue);
    bullet(slide, "Different people can look similar", "Shared first names or surnames can push a general matcher over the threshold.", 142, 332, 470, C.red);
    bullet(slide, "A score is not enough", "Users need to know which name pattern changed the decision.", 142, 444, 470, C.green);
    rect(slide, 744, 220, 340, 262, C.redSoft, "#fecdd3");
    text(slide, "Guardrail", 790, 262, 250, 32, { size: 28, bold: true, color: C.ink, align: "center" });
    text(slide, "The system analyzes name strings only. It does not infer race, ethnicity, nationality, birthplace, or identity.", 786, 326, 258, 92, { size: 19, bold: true, color: C.ink, align: "center" });
    notes(slide, ["README.md: Goal and scope guard.", "docs/naming_convention_taxonomy.md: out-of-scope signals."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 3, "Architecture", "The pipeline is built as a decision trace");
    const steps = [
      ["Names in", "two records"],
      ["Normalize", "scripts + text"],
      ["Detect", "name structure"],
      ["Dispatch", "matching rule"],
      ["Explain", "final reason"],
    ];
    steps.forEach(([a, b], i) => {
      const x = 138 + i * 214;
      node(slide, a, b, x, 270, 150, 96, i === 2 ? C.green : C.blue, i === 2 ? C.greenSoft : C.blueSoft);
      if (i < steps.length - 1) connector(slide, x + 160, 318, x + 202);
    });
    rect(slide, 198, 470, 840, 82, C.panel, C.line);
    text(slide, "Implementation: Python matching modules, deterministic data builders, evaluation scripts, Streamlit demo, and local Ollama gray-zone review.", 230, 498, 770, 28, { size: 18, color: C.text, align: "center" });
    notes(slide, ["README.md: current phase and demo features.", "app.py: Streamlit demo.", "src/name_origin/llm_tiebreaker.py: gray-zone tiebreaker."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 4, "Signals", "The matcher looks for name-structure patterns");
    const items = [
      ["Initials", "R. Madhavan", C.blue, C.blueSoft],
      ["Particles", "van der Berg", C.green, C.greenSoft],
      ["Patronymics", "ibn, bin, bint", C.amber, C.amberSoft],
      ["Family-name first", "Xi Jinping", C.purple, C.purpleSoft],
      ["Nicknames", "Robert / Bob", C.red, C.redSoft],
      ["Transliteration", "Arabic/Cyrillic aliases", C.blue, C.blueSoft],
      ["Compound surnames", "Garcia Marquez", C.green, C.greenSoft],
      ["False-positive guard", "Olivia Smith / Olivia Johnson", C.red, C.redSoft],
    ];
    items.forEach(([title, example, color, fill], i) => {
      const x = 132 + (i % 4) * 254;
      const y = 218 + Math.floor(i / 4) * 132;
      conventionPill(slide, title, example, x, y, 220, color, fill);
    });
    text(slide, "These are structural signals in the name text, not demographic labels.", 232, 542, 810, 28, { size: 22, bold: true, color: C.navy, align: "center" });
    notes(slide, ["docs/naming_convention_taxonomy.md: convention families.", "src/name_origin/convention_detector.py: structural detector."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 5, "Decision", "Baseline vs convention-aware behavior");
    comparePanel(slide, "Origin-blind baseline", "0.82", "No match", "Compares normalized strings, token overlap, word order, Jaro-Winkler, and phonetic similarity against a fixed threshold.", 136, 224, 450, C.blue, C.blueSoft);
    comparePanel(slide, "Convention-aware matcher", "0.91", "Match", "Starts with the same score, then applies name-structure rules for patronymics, particles, initials, ordering, aliases, and guards.", 704, 224, 450, C.green, C.greenSoft);
    rect(slide, 214, 478, 852, 92, C.panel, C.line);
    text(slide, "Example: Omar ibn al Khattab vs Umar b. Khattab", 242, 500, 796, 28, { size: 22, bold: true, color: C.ink, align: "center" });
    text(slide, "The smarter matcher recognizes ibn/b. as a patronymic marker and aligns Khattab as the family-name token.", 242, 538, 796, 24, { size: 14, color: C.text, align: "center" });
    notes(slide, ["src/name_origin/baseline_matcher.py: baseline scorer.", "src/name_origin/convention_aware_matcher.py: convention-aware rules."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 6, "Data", "The evaluation uses controlled and real-name slices");
    metric(slide, "12,000", "scaled synthetic pairs", 136, 224, 220, C.blue, C.blueSoft);
    metric(slide, "1,200", "holdout pairs", 386, 224, 220, C.purple, C.purpleSoft);
    metric(slide, "52", "real/Wikidata slice", 636, 224, 220, C.amber, C.amberSoft);
    metric(slide, "public", "nickname + frequency priors", 886, 224, 220, C.green, C.greenSoft);
    bullet(slide, "Synthetic benchmark", "Controlled rows isolate the exact convention that should change a decision.", 156, 420, 450, C.blue);
    bullet(slide, "Public and real data", "Wikidata aliases, public nicknames, and frequency priors keep examples grounded and reviewable.", 700, 420, 430, C.green);
    notes(slide, ["README.md: Week 6, holdout, and public data sections.", "docs/week6_evaluation_report.md: dataset sizes.", "docs/public_data_source_plan.md: public source plan."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 7, "Results", "The structure-aware layer improves the benchmark");
    bar(slide, "Scaled synthetic F1", 0.63, 0.81, 150, 236, 520);
    bar(slide, "Scaled accuracy", 0.51, 0.77, 150, 342, 520);
    bar(slide, "Real/Wikidata F1", 0.77, 0.95, 150, 448, 520);
    rect(slide, 776, 232, 290, 270, C.greenSoft, "#a7f3d0");
    text(slide, "Largest lifts", 816, 268, 210, 28, { size: 26, bold: true, color: C.ink, align: "center" });
    text(slide, "Western names\n+50 pts\n\nSouth Indian initials\n+44 pts\n\nNicknames\n+41 pts", 820, 318, 204, 136, { size: 20, bold: true, color: C.navy, align: "center" });
    notes(slide, ["docs/week6_evaluation_report.md: scaled synthetic and real/Wikidata slice results."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 8, "Explainability", "Every decision is presented as a short chain");
    const y = 250;
    node(slide, "Baseline score", "surface similarity", 160, y, 190, 92, C.blue, C.blueSoft);
    node(slide, "Detected pattern", "name roles", 420, y, 190, 92, C.green, C.greenSoft);
    node(slide, "Rule movement", "score change", 680, y, 190, 92, C.amber, C.amberSoft);
    node(slide, "Final call", "match + reason", 940, y, 190, 92, C.purple, C.purpleSoft);
    connector(slide, 360, y + 46, 408);
    connector(slide, 620, y + 46, 668);
    connector(slide, 880, y + 46, 928);
    rect(slide, 220, 448, 840, 96, C.panel, C.line);
    text(slide, "Plain-English explanation", 252, 472, 300, 24, { size: 21, bold: true, color: C.ink });
    text(slide, "The matcher explains which name structure was detected, which rule applied, and why the score moved or stayed the same.", 252, 508, 760, 24, { size: 17, color: C.text });
    notes(slide, ["README.md: demo explanation behavior.", "src/name_origin/convention_aware_matcher.py: rule explanations."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 9, "Gray Zone", "Ambiguous scores can be escalated locally");
    metric(slide, "0.74-0.88", "gray-zone band", 150, 232, 260, C.blue, C.blueSoft);
    metric(slide, "625", "escalations in 6,000 rows", 510, 232, 260, C.amber, C.amberSoft);
    metric(slide, "$0", "local Ollama path", 870, 232, 260, C.green, C.greenSoft);
    bullet(slide, "Local review", "Ollama can review ambiguous cases without a hosted API call.", 170, 428, 420, C.green);
    bullet(slide, "Fallback included", "If Ollama is offline, the deterministic reviewer still logs a reproducible explanation.", 684, 428, 450, C.blue);
    notes(slide, ["docs/week7_llm_tiebreaker_report.md: gray-zone band and escalation count.", "src/name_origin/llm_tiebreaker.py: local Ollama and fallback behavior."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 10, "Demo", "Recommended customer-facing walkthrough");
    const views = ["Overview", "How It Works", "Matcher", "Origins", "Evaluation"];
    views.forEach((view, i) => {
      const x = 142 + i * 204;
      node(slide, view, ["headline lift", "step map", "custom names", "patterns", "metrics"][i], x, 244, 150, 86, [C.blue, C.green, C.amber, C.purple, C.blue][i], C.paper);
      if (i < views.length - 1) connector(slide, x + 160, 287, x + 194);
    });
    rect(slide, 218, 442, 830, 88, C.greenSoft, "#a7f3d0");
    text(slide, "Strong demo moment", 252, 466, 260, 24, { size: 22, bold: true, color: C.ink });
    text(slide, "Show a Middle Eastern patronymic pair, then switch to custom testing so the audience sees it working live.", 252, 502, 742, 22, { size: 17, color: C.text });
    notes(slide, ["README.md: current demo navigation and features.", "app.py: Streamlit app."]);
  }

  {
    const slide = presentation.slides.add();
    chrome(slide, 11, "Impact", "Why this matters for CBP-style entity resolution");
    bullet(slide, "Fewer missed links", "Structure-aware matching recovers valid matches hidden by abbreviation, order, or transliteration.", 152, 218, 480, C.blue);
    bullet(slide, "Fewer false leads", "False-positive guards reduce cases where shared name tokens create misleading matches.", 152, 340, 480, C.red);
    bullet(slide, "Clearer analyst review", "The app explains the rule behind each score movement instead of only showing a number.", 152, 462, 480, C.green);
    rect(slide, 760, 248, 320, 250, C.blueSoft, "#bfdbfe");
    text(slide, "Bottom line", 804, 296, 230, 30, { size: 28, bold: true, color: C.ink, align: "center" });
    text(slide, "The project turns name matching into an explainable workflow.", 806, 364, 228, 74, { size: 25, bold: true, color: C.navy, align: "center" });
    notes(slide, ["README.md: project capabilities and current demo features.", "docs/week6_evaluation_report.md: evaluation lift.", "U.S. Customs and Border Protection, About CBP: https://www.cbp.gov/about"]);
  }

  {
    const slide = presentation.slides.add();
    slide.background.fill = C.night;
    await logo(slide, 120, 92, 64);
    text(slide, "Thank You", 120, 250, 620, 72, { size: 70, bold: true, color: C.paper });
    text(slide, "Questions?", 124, 344, 540, 46, { size: 40, bold: true, color: C.cyan });
    rule(slide, 124, 424, 520, 5, C.cyan);
    text(slide, "Name Origin Intelligence\nVarun Gullanki", 124, 476, 440, 62, { size: 24, color: "#dbeafe" });
    rect(slide, 770, 250, 360, 180, "#122747", "#2dd4bf");
    text(slide, "Final takeaway", 812, 292, 280, 26, { size: 22, bold: true, color: C.cyan, align: "center" });
    text(slide, "More accurate matching\nwith clearer explanations.", 812, 346, 280, 58, { size: 24, bold: true, color: C.paper, align: "center" });
    notes(slide, ["No external claims on this slide."]);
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
