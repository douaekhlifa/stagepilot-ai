// Produit docs/Presentation_StagePilot_AI.pptx.   Usage : node docs/build_slides.js <chemin vers apply_theme.js>
// Les chiffres viennent des fichiers de mesure du projet. Les images viennent de docs/build_slides_assets.py.
const fs = require("fs"), path = require("path");
const pptxgen = require("pptxgenjs"), JSZip = require("jszip");
const ROOT = path.join(__dirname, "..");
const read = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, f), "utf8"));
const stats = read("data/processed/stats.json"), intent = read("evaluation/reports/intent.json");
const KS = ["tfidf", "bilstm", "transformer", "e5_head"], NETS = KS.slice(1);
const rep = Object.fromEntries(KS.map((k) => [k, read(`evaluation/reports/domain_${k}.json`)]));
const abl = (m, t) => read("evaluation/reports/ablation_longueur.json").find((r) => r.model === m && r.tokens === t).results;
const NAME = { tfidf: "TF-IDF", bilstm: "BiLSTM", transformer: "Transformer", e5_head: "E5-small + tête" };
const nb = (v) => String(v).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");
const p1 = (v) => +(100 * v).toFixed(1);
const pc = (v) => p1(v).toFixed(1).replace(".", ",") + "\u00a0%";
const img = (f) => path.join(__dirname, "images", "slides", f);
const test = (k) => rep[k].results.test, stage = (k) => rep[k].results.internships;

const THEME = { name: "StagePilot Nuit", headFontFace: "Segoe UI Semibold", bodyFontFace: "Segoe UI",
  colors: { dk1: "0B1036", lt1: "FFFFFF", dk2: "151C50", lt2: "C2CAF0", accent1: "8B5CF6", accent2: "4F7BFF", accent3: "B49CFF",
            accent4: "7F8CC8", accent5: "33408F", accent6: "C7CEF5", hlink: "B49CFF", folHlink: "B49CFF" } };
const GRAD = "7A5BFF";       // repère remplacé par un dégradé violet vers bleu après l'écriture
const GRID = "2A3474", BAR = "6673B5";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.title = "StagePilot AI"; pres.subject = "Mini-projet d'Intelligence Artificielle Avancée";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;     // text1 : blanc, background1 : bleu nuit, background2 : cartes, text2 : texte secondaire
const S = pres.ShapeType;
const foot = [{ text: { text: "StagePilot AI", options: { x: 0.7, y: 7.02, w: 4, h: 0.28, margin: 0, fontSize: 10, color: C.accent4 } } }];
const num = { x: 11.6, y: 7.02, w: 1.03, h: 0.28, margin: 0, fontSize: 10, color: C.accent4, align: "right" };
const ph = (name, type, o) => ({ placeholder: { options: { name, type, align: "left", margin: 0, color: C.text1, ...o }, text: "" } });
pres.defineSlideMaster({ title: "COUVERTURE", background: { path: img("couverture.jpg") }, objects: [
  ph("title", "title", { x: 0.75, y: 2.0, w: 6.2, h: 1.15, fontSize: 64, bold: true, valign: "middle" }),
  ph("body", "body", { x: 0.75, y: 3.25, w: 5.6, h: 1.1, fontSize: 24, color: C.accent6, valign: "top" })] });
pres.defineSlideMaster({ title: "TITRE", background: { path: img("fond.jpg") }, slideNumber: num, objects: [...foot,
  ph("title", "title", { x: 0.7, y: 0.4, w: 11.93, h: 0.95, fontSize: 32, bold: true, valign: "middle" })] });

const txt = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, color: C.text1, fontSize: 16, align: "left", valign: "top", ...o });
const slide = (section, t, notes) => { const s = pres.addSlide({ masterName: "TITRE", sectionTitle: section }); s.addText(t, { placeholder: "title" }); s.addNotes(notes); return s; };
const card = (s, x, y, w, h, name, o = {}) => s.addShape(S.roundRect, { x, y, w, h, rectRadius: 0.12, fill: { color: o.fill || C.background2 }, line: { color: o.line || C.accent5, width: 1 }, objectName: name });
const icon = (s, i, x, y, d = 0.62, grad = true) => {
  s.addShape(S.ellipse, { x, y, w: d, h: d, fill: { color: grad ? GRAD : C.background1 }, line: { color: grad ? C.accent1 : C.accent5, width: 0.75 }, objectName: `Pastille ${i}` });
  s.addImage({ path: img(`i_${i}${grad ? "" : "_v"}.png`), x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5, objectName: `Icône ${i}`, altText: "" }); };
const line = (s, x1, y1, x2, y2, o = {}) => s.addShape(S.line, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1,
  line: { color: o.color || C.accent3, width: o.width || 1.75, endArrowType: o.end === false ? "none" : "triangle", dashType: o.dash || "solid" }, objectName: o.name || "Flèche" });
const FONT = "+mn-lt";
const axis = { catAxisLabelFontFace: FONT, valAxisLabelFontFace: FONT, dataLabelFontFace: FONT, legendFontFace: FONT, catAxisLabelFontSize: 14, valAxisLabelFontSize: 12, dataLabelFontSize: 16, legendFontSize: 14, dataLabelFontBold: true,
  catAxisLabelColor: C.text1, valAxisLabelColor: C.text2, dataLabelColor: C.text1, legendColor: C.text1, valGridLine: { color: GRID, size: 0.5 }, catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false };
const ctitle = (t) => ({ showTitle: true, title: t, titleFontSize: 14, titleColor: C.text2, titleFontFace: FONT });
const table = (s, rows, o) => { const n = rows.length, bd = { type: "solid", pt: 0.75, color: GRID }, no = { type: "none" };
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: String(c), options: { bold: i === 0 || j === 0 || i === o.hi, color: i === 0 ? C.accent3 : C.text1, fill: { color: i === o.hi ? C.accent5 : C.background2 }, align: j && !o.left ? "center" : "left", border: [no, no, i === n - 1 ? no : bd, no] } }))),
    { x: o.x, y: o.y, w: o.w, colW: o.colW, rowH: o.rowH || 0.45, fontSize: o.fontSize || 15, valign: "middle", margin: [0.04, o.pad || 0.12, 0.04, o.pad || 0.12], objectName: o.name }); };

/* 1. Couverture */
pres.addSection({ title: "Introduction" });
{ const s = pres.addSlide({ masterName: "COUVERTURE", sectionTitle: "Introduction" });
  s.addText("StagePilot AI", { placeholder: "title" });
  s.addText("Un chatbot intelligent de recherche de stage par Deep Learning", { placeholder: "body" });
  card(s, 0.75, 0.6, 3.05, 1.05, "Fond du logo", { fill: "FFFFFF", line: "FFFFFF" });
  s.addImage({ path: path.join(__dirname, "images", "logo_est_tetouan.png"), x: 0.9, y: 0.69, w: 2.72, h: 0.87, altText: "Logo de l'École Supérieure de Technologie de Tétouan", objectName: "Logo EST Tétouan" });
  const names = fs.readFileSync(path.join(__dirname, "groupe.txt"), "utf8").replace(/^[^:]*:/, "").trim().split(/\s*(?:,|\bet\b|\n)\s*/).filter(Boolean);
  [["Réalisé par", names.join("\n"), 0.75, 2.6], ["Encadré par", "Dr Chaimae Ouazri", 3.55, 2.6]].forEach(([h, t, x, w]) => { txt(s, h, { x, y: 5.05, w, h: 0.3, fontSize: 13, color: C.accent3 }); txt(s, t, { x, y: 5.37, w, h: 0.75, fontSize: 17, bold: true }); });
  txt(s, "Intelligence Artificielle Avancée\nIDD S3, EST de Tétouan", { x: 0.75, y: 6.4, w: 5.5, h: 0.62, fontSize: 14, color: C.text2 });
  const pill = (t, x, y, w, main) => s.addText(t, { shape: S.roundRect, rectRadius: 0.17, x, y, w, h: 0.36, margin: 0, align: "center", valign: "middle", fontSize: 12, bold: !!main, color: main ? C.background1 : C.text1, fill: { color: main ? "FFFFFF" : C.background2 }, line: { color: main ? "FFFFFF" : C.accent1, width: 1 }, objectName: `Étiquette ${t}` });
  pill("«\u00a0stage en analyse de données\u00a0»", 10.5, 2.5, 2.78, true); pill("Data Analytics Internship", 7.75, 1.45, 2.15); pill("Business Analytics Intern", 8.05, 2.67, 2.1);
  txt(s, "Les 1 470 stages du catalogue, placés selon leur sens (E5 et t-SNE)", { x: 7.2, y: 7.0, w: 5.6, h: 0.28, fontSize: 11, color: C.text2, align: "right" });
  s.addNotes("Se présenter. L'illustration n'est pas décorative : chaque point est un des 1 470 stages réels du catalogue, encodé par le modèle E5 puis projeté en deux dimensions avec t-SNE. Le point blanc est une question en français. Les traits la relient à ses offres les plus proches dans l'espace d'origine, à 384 dimensions. La projection en 2D déforme les distances : c'est pourquoi une offre très proche peut apparaître plus loin."); }

/* 2. Problématique */
{ const s = slide("Introduction", "Trouver un stage oblige à lire, comparer et deviner", "Poser le besoin de l'étudiant avant de parler de technique. Trois difficultés : le texte de l'annonce, la question de l'étudiant, la justification du résultat. La médiane de 407 jetons est mesurée sur notre corpus.");
  s.addShape(S.roundRect, { x: 0.7, y: 1.7, w: 5.35, h: 4.95, rectRadius: 0.16, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Carte problématique" });
  s.addImage({ path: img("i_search.png"), x: 1.1, y: 2.05, w: 0.6, h: 0.6, altText: "", objectName: "Icône recherche" });
  txt(s, "Problématique", { x: 1.1, y: 2.9, w: 4.6, h: 0.35, fontSize: 16, bold: true });
  txt(s, "Comment comprendre des annonces et des questions en langage naturel, pour recommander un stage de façon personnalisée et explicable ?", { x: 1.1, y: 3.35, w: 4.6, h: 2.95, fontSize: 25, bold: true });
  [["file-text", "Des annonces longues", "407 jetons en médiane, en anglais pour l'essentiel, sans structure commune."], ["message-square-text", "Des questions libres", "L'étudiant écrit en français, avec ses propres mots."], ["scale", "Un résultat à justifier", "Un score sans explication n'aide pas l'étudiant à progresser."]].forEach(([i, h, t], k) => { const y = 1.7 + k * 1.7;
    card(s, 6.45, y, 6.18, 1.55, `Difficulté ${k + 1}`); icon(s, i, 6.75, y + 0.42, 0.7); txt(s, h, { x: 7.75, y: y + 0.24, w: 4.6, h: 0.4, fontSize: 20, bold: true }); txt(s, t, { x: 7.75, y: y + 0.68, w: 4.6, h: 0.7, fontSize: 16, color: C.text2 }); }); }

/* 3. Objectifs et solution */
{ const s = slide("Introduction", "Quatre objectifs, quatre réponses dans l'application", "Chaque objectif correspond à un module réellement développé. Le score est une formule explicable, ce n'est pas du Deep Learning : le dire clairement.");
  [["brain-circuit", "Comprendre l'annonce", "Un BiLSTM avec attention classe chaque offre dans l'un des 12 domaines."], ["messages-square", "Comprendre l'étudiant", "Un classifieur neuronal reconnaît 15 intentions écrites en français."], ["target", "Recommander et expliquer", "Cinq critères pondérés donnent un score dont chaque point est justifié."], ["trending-up", "Aider à progresser", "L'application montre les écarts de compétences et propose un parcours."]].forEach(([i, h, t], k) => { const x = 0.7 + k * 3.04;
    card(s, x, 1.75, 2.81, 3.5, `Objectif ${k + 1}`); icon(s, i, x + 0.28, 2.05, 0.8); txt(s, h, { x: x + 0.28, y: 3.1, w: 2.35, h: 0.68, fontSize: 18, bold: true, valign: "middle" }); txt(s, t, { x: x + 0.28, y: 3.88, w: 2.33, h: 1.25, fontSize: 14, color: C.text2 }); });
  s.addShape(S.roundRect, { x: 0.7, y: 5.55, w: 11.93, h: 1.1, rectRadius: 0.12, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Bandeau solution" });
  s.addImage({ path: img("i_globe.png"), x: 1.0, y: 5.85, w: 0.5, h: 0.5, altText: "", objectName: "Icône en ligne" });
  txt(s, "StagePilot AI : une application Streamlit en français, publiée en ligne, avec un catalogue de 1 470 stages réels.", { x: 1.8, y: 5.55, w: 10.4, h: 1.1, fontSize: 18, bold: true, valign: "middle" }); }

/* 4. Pipeline */
{ const s = slide("Introduction", "Le pipeline, de l'annonce brute au résultat expliqué", "Suivre les numéros. Tout ce qui est affiché est implémenté. Les blocs en dégradé contiennent un réseau de neurones. La classification et la similarité sont deux calculs parallèles, qui se rejoignent dans le matching. Le chatbot utilise son propre classifieur d'intentions. Ses réponses sont assemblées à partir des données : il ne génère pas de texte libre.");
  const box = (n, i, h, t, x, y, w, hgt, neural, compact) => { card(s, x, y, w, hgt, `${n}. ${h}`, neural ? { fill: GRAD, line: C.accent1 } : {});
    s.addImage({ path: img(`i_${i}${neural ? "" : "_v"}.png`), x: x + 0.2, y: y + 0.18, w: 0.36, h: 0.36, altText: "", objectName: `Icône ${h}` });
    if (compact) { txt(s, h, { x: x + 0.7, y: y + 0.13, w: w - 1.15, h: 0.48, fontSize: 14, bold: true, valign: "middle" }); txt(s, String(n), { x: x + w - 0.5, y: y + 0.13, w: 0.3, h: 0.36, fontSize: 14, bold: true, align: "right", valign: "middle" }); txt(s, t, { x: x + 0.2, y: y + 0.64, w: w - 0.35, h: 0.32, fontSize: 13, color: neural ? C.text1 : C.text2 }); }
    else { txt(s, String(n), { x: x + w - 0.6, y: y + 0.18, w: 0.4, h: 0.36, fontSize: 14, bold: true, align: "right", valign: "middle", color: neural ? C.text1 : C.accent3 }); txt(s, h, { x: x + 0.2, y: y + 0.66, w: w - 0.35, h: 0.34, fontSize: 16, bold: true }); txt(s, t, { x: x + 0.2, y: y + 1.03, w: w - 0.35, h: hgt - 1.1, fontSize: 14, color: neural ? C.text1 : C.text2 }); } };
  const X = [0.75, 3.83, 6.91, 9.99], W = 2.64;
  box(1, "database", "Dataset", `${nb(stats.raw_rows)} annonces LinkedIn`, X[0], 1.6, W, 1.75);
  box(2, "scan-text", "Prétraitement NLP", "Nettoyage, étiquettes faibles, jetons", X[1], 1.6, W, 1.75);
  box(3, "binary", "Caractéristiques", "Identifiants, TF-IDF, vecteurs E5", X[2], 1.6, W, 1.75);
  box(4, "brain-circuit", "Modèles comparés", "E5-small, BiLSTM, Transformer", X[3], 1.6, W, 1.75, true);
  box(5, "tags", "Classification des domaines", "BiLSTM, 12 domaines", X[0], 4.15, W, 1.08, true, true);
  box(6, "waypoints", "Similarité sémantique", "E5-small et cosinus", X[0], 5.42, W, 1.08, true, true);
  box(7, "target", "Matching", "Score pondéré de compatibilité, puis classement", X[1], 4.15, W, 2.35);
  box(8, "messages-square", "Chatbot", "15 intentions reconnues par E5-small et une tête neuronale", X[2], 4.15, W, 2.35, true);
  box(9, "list-checks", "Résultats", "Stages classés, score expliqué, écarts et parcours", X[3], 4.15, W, 2.35);
  for (let i = 0; i < 3; i++) line(s, X[i] + W + 0.05, 2.47, X[i + 1] - 0.05, 2.47);
  line(s, 11.31, 3.38, 11.31, 3.75, { end: false }); line(s, 11.31, 3.75, 0.4, 3.75, { end: false }); line(s, 0.4, 3.75, 0.4, 5.96, { end: false });
  line(s, 0.4, 4.69, 0.72, 4.69); line(s, 0.4, 5.96, 0.72, 5.96);
  line(s, X[0] + W + 0.05, 4.69, X[1] - 0.05, 4.69); line(s, X[0] + W + 0.05, 5.96, X[1] - 0.05, 5.96);
  line(s, X[1] + W + 0.05, 5.32, X[2] - 0.05, 5.32); line(s, X[2] + W + 0.05, 5.32, X[3] - 0.05, 5.32);
  s.addShape(S.roundRect, { x: 6.91, y: 6.7, w: 0.3, h: 0.18, rectRadius: 0.04, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Légende réseau" }); txt(s, "Réseau de neurones", { x: 7.3, y: 6.65, w: 2.3, h: 0.28, fontSize: 12, valign: "middle", color: C.text2 });
  card(s, 9.99, 6.7, 0.3, 0.18, "Légende calcul"); txt(s, "Données, règles ou calcul", { x: 10.38, y: 6.65, w: 2.25, h: 0.28, fontSize: 12, valign: "middle", color: C.text2 }); }

/* 5. Dataset */
pres.addSection({ title: "Données" });
{ const s = slide("Données", `De ${nb(stats.raw_rows)} annonces réelles à un corpus de ${nb(stats.corpus)}`, "Source publique : datastax/linkedin_job_listings, sur Hugging Face. La licence n'est pas précisée sur la page : usage académique uniquement. Entre l'origine et la version sans doublons, un filtre retire aussi les descriptions de moins de 200 caractères. Le corpus est limité à 2 500 annonces par domaine. Le découpage se fait par entreprise.");
  card(s, 0.7, 1.65, 6.6, 4.95, "Carte entonnoir");
  const rows = [["Dataset d'origine", stats.raw_rows], ["Sans doublons", stats.after_deduplication], ["Étiquetées", stats.weakly_labeled], ["Corpus équilibré", stats.corpus]].reverse();
  s.addChart(pres.charts.BAR, [{ name: "Annonces", labels: rows.map((r) => r[0]), values: rows.map((r) => r[1]) }], { ...axis, x: 0.85, y: 1.75, w: 6.3, h: 4.75, barDir: "bar", barGapWidthPct: 65, chartColors: [GRAD], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '#" "##0', valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 150000, valGridLine: { style: "none" }, ...ctitle("Annonces conservées à chaque étape"), altText: "Annonces conservées à chaque étape du nettoyage" });
  card(s, 7.6, 1.65, 5.03, 2.35, "Carte provenance"); icon(s, "database", 7.88, 1.9, 0.62);
  txt(s, "Provenance", { x: 8.7, y: 1.9, w: 3.7, h: 0.62, fontSize: 19, bold: true, valign: "middle" });
  txt(s, "Hugging Face, datastax/linkedin_job_listings\nOffres publiées sur LinkedIn, du 24 mars au 20 avril 2024, en anglais pour l'essentiel", { x: 7.88, y: 2.68, w: 4.55, h: 1.2, fontSize: 14, color: C.text2 });
  [["Entraînement", stats.splits.train], ["Validation", stats.splits.val], ["Test", stats.splits.test]].forEach(([h, v], k) => { const x = 7.6 + k * 1.71; card(s, x, 4.25, 1.61, 1.05, `Jeu ${h}`); txt(s, nb(v), { x, y: 4.35, w: 1.61, h: 0.48, fontSize: 21, bold: true, align: "center", valign: "middle" }); txt(s, h, { x, y: 4.85, w: 1.61, h: 0.32, fontSize: 13, align: "center", color: C.text2 }); });
  card(s, 7.6, 5.5, 5.03, 1.1, "Carte stages", { fill: GRAD, line: C.accent1 }); txt(s, nb(stats.internships), { x: 7.85, y: 5.5, w: 1.45, h: 1.1, fontSize: 30, bold: true, valign: "middle" }); txt(s, "vrais stages, gardés à part pour le catalogue et un second test", { x: 9.35, y: 5.5, w: 3.1, h: 1.1, fontSize: 15, valign: "middle" }); }

/* 6. Supervision faible */
{ const s = slide("Données", "Supervision faible : des étiquettes issues de règles", "Le dataset ne contient pas de colonne domaine. Annoter des milliers d'annonces à la main était hors de portée. Des règles lisent l'intitulé et attribuent un domaine. Si deux domaines sont possibles, l'annonce est écartée. Point à reconnaître devant le jury : les métriques mesurent l'accord avec ces règles, pas avec un expert humain.");
  txt(s, "Des règles attribuent le domaine", { x: 0.7, y: 1.6, w: 6.5, h: 0.4, fontSize: 18, bold: true, color: C.accent3 });
  [["Territory Sales Representative", "Commerce & vente"], ["Clinical Imaging Specialist", "Santé & sciences"], ["Platform DevOps Engineer SME", "Développement logiciel"], ["Marketing Data Analyst", "Ambiguë, écartée"]].forEach(([a, b], k) => { const y = 2.15 + k * 0.82, out = k === 3;
    s.addText(a, { shape: S.roundRect, rectRadius: 0.1, x: 0.7, y, w: 3.35, h: 0.64, margin: 8, valign: "middle", fontSize: 15, color: C.text1, fill: { color: C.background2 }, line: { color: C.accent5 }, objectName: `Intitulé ${k + 1}` });
    line(s, 4.12, y + 0.32, 4.6, y + 0.32, { color: out ? C.accent4 : C.accent3, dash: out ? "dash" : "solid" });
    s.addText(b, { shape: S.roundRect, rectRadius: 0.1, x: 4.67, y, w: 2.75, h: 0.64, margin: 0, align: "center", valign: "middle", fontSize: 15, bold: true, color: C.text1, fill: { color: out ? C.background1 : GRAD }, line: { color: out ? C.accent4 : C.accent1, dashType: out ? "dash" : "solid" }, objectName: `Domaine ${k + 1}` }); });
  txt(s, "Trois protections contre la fuite", { x: 7.95, y: 1.6, w: 4.7, h: 0.4, fontSize: 18, bold: true, color: C.accent3 });
  [["eye-off", "Intitulé retiré du texte lu par le modèle"], ["building-2", "Une entreprise ne figure que dans un seul jeu"], ["graduation-cap", "Stages exclus de l'entraînement"]].forEach(([i, t], k) => { const y = 2.15 + k * 1.07; card(s, 7.95, y, 4.68, 0.95, `Protection ${k + 1}`); icon(s, i, 8.15, y + 0.165, 0.62, false); txt(s, t, { x: 9.0, y, w: 3.45, h: 0.95, fontSize: 16, valign: "middle" }); });
  card(s, 0.7, 5.75, 11.93, 0.95, "Portée des métriques", { line: C.accent1 }); s.addImage({ path: img("i_triangle-alert_v.png"), x: 0.98, y: 6.0, w: 0.45, h: 0.45, altText: "", objectName: "Icône attention" });
  txt(s, "Les scores mesurent l'accord avec ces règles, et non avec l'avis d'un annotateur humain.", { x: 1.7, y: 5.75, w: 10.6, h: 0.95, fontSize: 18, bold: true, valign: "middle" }); }

/* 7. Prétraitement */
{ const s = slide("Données", "Une phrase devient une séquence de 200 identifiants", "Cet exemple est la sortie réelle de notre code, sur une phrase écrite pour la démonstration. Un découpage ordinaire réduirait C++ à la lettre c. Les nombres deviennent <num>. Les mots absents du vocabulaire deviennent <unk>. Le vocabulaire est appris sur l'entraînement seul. Les positions vides sont masquées et ne participent pas au calcul de l'attention.");
  const step = (n, h, y) => { s.addText(String(n), { shape: S.ellipse, x: 0.7, y, w: 0.5, h: 0.5, margin: 0, align: "center", valign: "middle", bold: true, fontSize: 16, color: C.text1, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Étape ${n}` }); txt(s, h, { x: 1.38, y, w: 1.55, h: 0.5, fontSize: 17, bold: true, valign: "middle" }); };
  const strip = (t, y, name) => s.addText(t, { shape: S.roundRect, rectRadius: 0.1, x: 3.05, y, w: 9.58, h: 0.72, margin: 7, valign: "middle", fontSize: 14, color: C.text1, fill: { color: C.background2 }, line: { color: C.accent5 }, objectName: name });
  step(1, "Texte brut", 1.71); strip("<p>We need a Node.js &amp; C++ developer with 3 years of experience. Apply at jobs@acme.com or https://acme.com/jobs</p>", 1.6, "Texte brut");
  step(2, "Nettoyage", 2.71); strip("We need a Node.js & C++ developer with 3 years of experience. Apply at or", 2.6, "Texte nettoyé");
  step(3, "Jetons", 3.65); step(4, "Identifiants", 4.4);
  const T = [["need", 298], ["a", 6], ["node.js", 3419], ["c++", 1972], ["developer", 1033], ["with", 9], ["<num>", 8], ["years", 39]]; const L = [0.86, 0.62, 1.02, 0.86, 1.3, 0.8, 0.98, 0.9]; let x = 3.05;
  const chip = (t, x, y, w, o = {}) => s.addText(String(t), { shape: S.roundRect, rectRadius: 0.08, x, y, w, h: 0.52, margin: 0, align: "center", valign: "middle", fontSize: 14, color: C.text1, fill: { color: o.hot ? GRAD : C.background2 }, line: { color: o.hot ? C.accent1 : C.accent5 }, objectName: `Jeton ${t}` });
  T.forEach(([t, id], k) => { const hot = [2, 3, 6].includes(k); chip(t, x, 3.64, L[k], { hot }); chip(id, x, 4.39, L[k], { hot }); line(s, x + L[k] / 2, 4.18, x + L[k] / 2, 4.37, { width: 1 }); x += L[k] + 0.1; });
  txt(s, "…", { x, y: 3.64, w: 0.4, h: 0.52, fontSize: 18, valign: "middle", align: "center" }); txt(s, "… puis 0", { x: x + 0.05, y: 4.39, w: 1.3, h: 0.52, fontSize: 14, valign: "middle", color: C.text2 });
  txt(s, "Extrait des 14 jetons. En dégradé : les cas traités par nos règles de découpage.", { x: 3.05, y: 5.0, w: 9.5, h: 0.3, fontSize: 12, color: C.text2 });
  [[nb(rep.bilstm.vocabulary), "mots dans le vocabulaire, appris sur l'entraînement seul"], ["97,6 %", "des mots du jeu de test sont couverts par ce vocabulaire"], ["86 %", "des annonces dépassent 200 jetons : les réseaux n'en lisent que le début"]].forEach(([v, t], k) => { const cx = 0.7 + k * 4.04; card(s, cx, 5.5, 3.85, 1.2, `Repère ${k + 1}`); txt(s, v, { x: cx + 0.2, y: 5.5, w: 1.25, h: 1.2, fontSize: 21, bold: true, color: C.accent3, valign: "middle" }); txt(s, t, { x: cx + 1.5, y: 5.5, w: 2.25, h: 1.2, fontSize: 13, valign: "middle" }); }); }

/* 8. BiLSTM */
pres.addSection({ title: "Modèles" });
{ const s = slide("Modèles", "BiLSTM avec attention : lire, puis pondérer", "C'est le modèle intégré pour les domaines. Un LSTM garde une mémoire contrôlée par trois portes : oubli, entrée, sortie. Un LSTM lit de gauche à droite, un autre de droite à gauche. Chaque mot reçoit 128 + 128 = 256 valeurs. L'attention calcule un score linéaire par mot, puis un softmax. La somme pondérée résume l'annonce. Précision : ce n'est pas l'auto-attention du Transformer, c'est une agrégation par attention.");
  const T = ["need", "a", "node.js", "c++", "developer"], cx = (k) => 3.0 + k * 1.2;
  const lab = (t, y, h = 0.5) => txt(s, t, { x: 0.7, y, w: 1.6, h, fontSize: 14, bold: true, color: C.accent3, valign: "middle" });
  lab("Jetons", 1.65); lab("Embedding", 2.5); lab("LSTM →", 3.35); lab("LSTM ←", 4.1); lab("Attention", 4.95); lab("Vecteur", 5.72, 0.42); lab("Softmax", 6.35, 0.42);
  const cell = (t, x, y, w, h, o = {}) => s.addText(t, { shape: o.round ? S.ellipse : S.roundRect, rectRadius: o.round ? undefined : 0.08, x, y, w, h, margin: 0, align: "center", valign: "middle", fontSize: o.size || 13, bold: !!o.bold, color: C.text1, fill: { color: o.fill || C.background2 }, line: { color: o.fill ? C.accent1 : C.accent5 }, objectName: o.name });
  T.forEach((t, k) => { const c = cx(k); cell(t, c - 0.52, 1.65, 1.04, 0.5, { name: `Mot ${t}` }); line(s, c, 2.18, c, 2.47, { width: 1 }); cell("128", c - 0.4, 2.5, 0.8, 0.5, { name: `Embedding ${k + 1}` }); line(s, c, 3.03, c, 3.32, { width: 1 });
    cell("h", c - 0.3, 3.35, 0.6, 0.5, { fill: C.accent1, name: `LSTM avant ${k + 1}`, size: 14 }); cell("h", c - 0.3, 4.1, 0.6, 0.5, { fill: C.accent2, name: `LSTM arrière ${k + 1}`, size: 14 }); line(s, c, 4.63, c, 4.92, { width: 1 });
    cell(`α${"₁₂₃₄₅"[k]}`, c - 0.27, 4.95, 0.54, 0.54, { round: true, size: 14, name: `Poids ${k + 1}` });
    if (k < 4) { line(s, c + 0.33, 3.6, c + 0.87, 3.6); line(s, c + 0.87, 4.35, c + 0.33, 4.35, { color: C.accent2 }); } });
  line(s, cx(2), 5.52, cx(2), 5.69, { width: 1 }); cell("Somme pondérée : 256 valeurs", 2.5, 5.72, 5.8, 0.42, { fill: GRAD, bold: true, name: "Vecteur de l'annonce", size: 14 }); line(s, cx(2), 6.16, cx(2), 6.33, { width: 1 }); cell("Une probabilité pour chacun des 12 domaines", 2.5, 6.35, 5.8, 0.42, { name: "Sortie", size: 14 });
  card(s, 8.8, 1.65, 3.83, 2.95, "Carte formules"); txt(s, "Agrégation par attention", { x: 9.05, y: 1.85, w: 3.4, h: 0.4, fontSize: 17, bold: true });
  txt(s, "αₜ = softmax(w · hₜ + b)\nv = Σ αₜ hₜ\np = softmax(W v + c)", { x: 9.05, y: 2.4, w: 3.4, h: 1.25, fontSize: 18, fontFace: "Cambria", color: C.accent6, paraSpaceAfter: 4 });
  txt(s, "Les mots les plus utiles pèsent davantage dans le résumé.", { x: 9.05, y: 3.8, w: 3.4, h: 0.65, fontSize: 14, color: C.text2 });
  [[nb(rep.bilstm.parameters), "paramètres appris, embeddings compris"], ["12 domaines", "retenu : meilleur réseau en validation"]].forEach(([v, t], k) => { const y = 4.8 + k * 1.03; card(s, 8.8, y, 3.83, 0.94, `Repère ${v}`); txt(s, v, { x: 9.05, y: y + 0.09, w: 3.4, h: 0.38, fontSize: 18, bold: true, color: C.accent3 }); txt(s, t, { x: 9.05, y: y + 0.5, w: 3.5, h: 0.35, fontSize: 13 }); }); }

/* 9. Transformer et E5 */
{ const s = slide("Modèles", "Transformer de zéro ou pré-entraîné : deux stratégies", "Les deux colonnes sont des Transformers. À gauche, tout est appris sur nos annonces. À droite, E5-small a déjà appris le sens des phrases dans de nombreuses langues : nous gelons ses poids et n'entraînons qu'une petite tête. C'est de l'apprentissage par transfert, sans fine-tuning. Nous utilisons la conversion ONNX int8 de Xenova.");
  txt(s, "Attention(Q, K, V) = softmax(Q Kᵀ / √d) V", { x: 0.7, y: 1.45, w: 8.0, h: 0.5, fontSize: 20, fontFace: "Cambria", color: C.accent6, valign: "middle" });
  txt(s, "chaque jeton est comparé à tous les autres", { x: 6.95, y: 1.45, w: 5.6, h: 0.5, fontSize: 15, color: C.text2, valign: "middle" });
  [["layers", "Transformer entraîné de zéro", ["Embedding 128 + positions apprises", "2 couches, 4 têtes d'attention", "Moyenne des sorties non masquées", "Couche linéaire, 12 domaines"], nb(rep.transformer.parameters), "paramètres appris", "Rôle : comparaison avec le BiLSTM."],
   ["sparkles", "E5-small multilingue, pré-entraîné", ["intfloat/multilingual-e5-small", "Poids gelés, version int8", "Vecteur de 384 valeurs par texte", "Tête neuronale entraînée ici"], nb(rep.e5_head.parameters), "paramètres appris", "Rôle : similarité, intentions et annonces en français."]].forEach(([i, h, l, v, u, role], k) => { const x = 0.7 + k * 6.09; card(s, x, 2.15, 5.84, 4.55, h, k ? { line: C.accent1 } : {}); icon(s, i, x + 0.28, 2.38, 0.62); txt(s, h, { x: x + 1.08, y: 2.38, w: 4.6, h: 0.62, fontSize: 19, bold: true, valign: "middle" });
    l.forEach((t, j) => { const own = k ? j === 3 : true; s.addText(t, { shape: S.roundRect, rectRadius: 0.07, x: x + 0.28, y: 3.2 + j * 0.56, w: 5.28, h: 0.43, margin: 0, align: "center", valign: "middle", fontSize: 14, bold: own && !!k, color: C.text1, fill: { color: k && own ? GRAD : k ? C.background1 : C.accent5 }, line: { color: k && own ? C.accent1 : C.accent5, dashType: k && !own ? "dash" : "solid" }, objectName: `${h}, bloc ${j + 1}` }); });
    txt(s, [{ text: v + " ", options: { bold: true, fontSize: 20, color: C.accent3 } }, { text: u, options: { fontSize: 14 } }], { x: x + 0.28, y: 5.52, w: 5.3, h: 0.45, valign: "middle" }); txt(s, role, { x: x + 0.28, y: 6.05, w: 5.3, h: 0.4, fontSize: 14, color: C.text2 }); }); }

/* 10. Entraînement */
{ const top = (k) => rep[k].history.reduce((a, b) => (b.val_f1 > a.val_f1 ? b : a)).epoch, len = Math.max(...NETS.map((k) => rep[k].history.length));
  const s = slide("Modèles", "Entraînement : la validation choisit le modèle", "La validation sert à choisir l'époque et le modèle. Le test n'est utilisé qu'une fois, pour mesurer. Perte : entropie croisée, avec un poids plus fort pour les domaines rares et un lissage de 0,05. Pour le BiLSTM et le Transformer, le taux d'apprentissage suit un planning OneCycle et le gradient est limité à 1. Entraînement sur 4 cœurs, sans GPU, graine 42. Le BiLSTM garde l'époque 5 : ensuite la perte baisse encore, mais la validation ne progresse plus, c'est le début du surapprentissage.");
  card(s, 0.7, 1.6, 6.0, 5.1, "Carte courbes");
  s.addChart(pres.charts.LINE, NETS.map((k) => ({ name: NAME[k], labels: Array.from({ length: len }, (_, e) => String(e + 1)), values: Array.from({ length: len }, (_, e) => (rep[k].history[e] ? p1(rep[k].history[e].val_f1) : null)) })), { ...axis, x: 0.8, y: 1.7, w: 5.8, h: 4.9, chartColors: [C.accent1, C.accent2, C.accent6], lineSize: 3, lineDataSymbolSize: 7, valAxisMinVal: 60, valAxisMaxVal: 90, valAxisMajorUnit: 10, catAxisLabelFontSize: 12, showCatAxisTitle: true, catAxisTitle: "Époque", catAxisTitleFontSize: 12, catAxisTitleColor: C.text2, catAxisTitleFontFace: FONT, showLegend: true, legendPos: "b", ...ctitle("F1 macro de validation (%), axe à partir de 60"), altText: "F1 macro de validation à chaque époque pour les trois réseaux" });
  table(s, [["", "BiLSTM", "Transformer", "E5 + tête"], ["Optimiseur", "AdamW", "AdamW", "AdamW"], ["Taux", "0,003", "0,001", "0,001"], ["Lot", "64", "64", "128"], ["Dropout", "0,35", "0,2", "0,2 et 0,3"], ["Jetons lus", "200", "200", "192"], ["Époque retenue", ...NETS.map((k) => `${top(k)} sur ${rep[k].history.length}`)]], { x: 7.0, y: 1.6, w: 5.63, colW: [1.6, 1.25, 1.43, 1.35], rowH: 0.47, fontSize: 14, hi: 6, name: "Paramètres d'entraînement" });
  [["shield", "Perte pondérée pour les domaines rares, étiquettes lissées à 0,05"], ["clipboard-check", "Choix du modèle sur la validation, mesure finale sur le test"]].forEach(([i, t], k) => { const y = 5.12 + k * 0.82; card(s, 7.0, y, 5.63, 0.74, `Protocole ${k + 1}`); s.addImage({ path: img(`i_${i}_v.png`), x: 7.2, y: y + 0.19, w: 0.36, h: 0.36, altText: "", objectName: `Icône ${i}` }); txt(s, t, { x: 7.75, y, w: 4.75, h: 0.74, fontSize: 14, valign: "middle" }); }); }

/* 11. Résultats domaines */
pres.addSection({ title: "Résultats" });
{ const s = slide("Résultats", "Domaines : TF-IDF en tête, BiLSTM meilleur réseau", "Ne pas cacher ce résultat : la référence simple obtient le meilleur score global. Le BiLSTM est le meilleur des trois réseaux, et il avait été choisi sur la validation avec 83,7 %. Le F1 macro donne le même poids à chaque domaine, même rare. Annoncer la diapositive suivante : les modèles ne lisent pas la même quantité de texte. E5 a des poids gelés, non adaptés à cette tâche.");
  card(s, 0.7, 1.6, 6.2, 5.1, "Carte graphique");
  s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: KS.map((k) => NAME[k]), values: KS.map((k) => p1(test(k).f1)) }], { ...axis, x: 0.8, y: 1.7, w: 6.0, h: 4.9, barDir: "col", barGapWidthPct: 55, chartColors: [BAR, GRAD, BAR, BAR], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 18, valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25, catAxisLabelFontSize: 13, ...ctitle("F1 macro sur le test (%)"), altText: "F1 macro des quatre modèles sur le jeu de test" });
  table(s, [["Test", "Accuracy", "Précision", "Rappel", "F1"], ...KS.map((k) => [NAME[k], ...["accuracy", "precision", "recall", "f1"].map((m) => p1(test(k)[m]).toFixed(1).replace(".", ","))])], { x: 7.2, y: 1.6, w: 5.43, colW: [1.5, 1.08, 1.05, 0.85, 0.95], rowH: 0.5, pad: 0.05, fontSize: 13, hi: 2, name: "Performances sur le test" });
  txt(s, `En %, sur ${nb(stats.splits.test)} annonces. Précision, rappel et F1 en moyenne macro.`, { x: 7.2, y: 4.2, w: 5.43, h: 0.3, fontSize: 12, color: C.text2 });
  card(s, 7.2, 4.7, 5.43, 2.0, "Lecture", { line: C.accent1 }); txt(s, "Lecture", { x: 7.45, y: 4.85, w: 4.9, h: 0.35, fontSize: 17, bold: true, color: C.accent3 });
  txt(s, [{ text: "TF-IDF lit l'annonce entière, les réseaux 200 jetons au plus.", options: { bullet: true, breakLine: true } }, { text: "Le BiLSTM est retenu : meilleur F1 de validation des réseaux, 83,7 %.", options: { bullet: true } }], { x: 7.45, y: 5.27, w: 4.95, h: 1.3, fontSize: 15, paraSpaceAfter: 6 }); }

/* 12. Conditions égales */
{ const t2 = abl("tfidf", 200), s = slide("Résultats", "À longueur de texte égale, le BiLSTM passe devant TF-IDF", "Deux comparaisons, deux questions. À gauche : quel système complet classe le mieux ? TF-IDF, car il lit toute l'annonce. À droite : quel modèle exploite le mieux le même texte ? Le BiLSTM, de peu. TF-IDF perd 6,2 points quand on lui retire la fin des annonces : son avance vient donc surtout du texte supplémentaire. Rester prudent : l'écart est d'un point, avec un seul entraînement. Sur les stages, l'écart à 200 jetons est de 4 points, 74,7 contre 70,7.");
  const side = (x, h, sub, a, b, la, lb, main) => { card(s, x, 1.6, 5.84, 3.35, h, main ? { line: C.accent1 } : {}); txt(s, h, { x: x + 0.3, y: 1.75, w: 5.2, h: 0.42, fontSize: 20, bold: true, color: main ? C.accent3 : C.text1 }); txt(s, sub, { x: x + 0.3, y: 2.19, w: 5.2, h: 0.32, fontSize: 14, color: C.text2 });
    s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: [lb, la], values: [p1(b), p1(a)] }], { ...axis, x: x + 0.15, y: 2.5, w: 5.55, h: 2.35, barDir: "bar", barGapWidthPct: 45, chartColors: [GRAD, BAR], showValue: true, dataLabelPosition: "inEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 22, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 100, valGridLine: { style: "none" }, altText: `${h} : ${la} ${pc(a)}, ${lb} ${pc(b)}` }); };
  side(0.7, "Comparaison globale", "TF-IDF lit tout, le BiLSTM 200 jetons au plus. F1 test (%)", test("tfidf").f1, test("bilstm").f1, "TF-IDF, texte complet", "BiLSTM, 200 jetons");
  side(6.79, "Conditions égales", "Les deux modèles lisent les 200 premiers jetons. F1 test (%)", t2.test.f1, test("bilstm").f1, "TF-IDF, 200 jetons", "BiLSTM, 200 jetons", true);
  [["scale", "Différence de méthode", `En passant à 200 jetons, TF-IDF perd ${(p1(test("tfidf").f1) - p1(t2.test.f1)).toFixed(1).replace(".", ",")} points.`], ["file-text", "Ce que cela explique", "L'avance de TF-IDF vient surtout du texte qu'il lit en plus."], ["triangle-alert", "Portée", "Un point d'écart et un seul entraînement : à confirmer avec d'autres graines."]].forEach(([i, h, t], k) => { const x = 0.7 + k * 4.04; card(s, x, 5.2, 3.85, 1.5, h); s.addImage({ path: img(`i_${i}_v.png`), x: x + 0.22, y: 5.38, w: 0.36, h: 0.36, altText: "", objectName: `Icône ${h}` }); txt(s, h, { x: x + 0.72, y: 5.36, w: 3.0, h: 0.4, fontSize: 16, bold: true, valign: "middle" }); txt(s, t, { x: x + 0.22, y: 5.85, w: 3.45, h: 0.75, fontSize: 14, color: C.text2 }); }); }

/* 13. Stages */
{ const n = stage("bilstm").support, dl = (k) => (p1(test(k).f1) - p1(stage(k).f1)).toFixed(1).replace(".", ",");
  const s = slide("Résultats", "Stages jamais vus : une baisse de 7 à 11 points", `Test de généralisation : les stages sont exclus de l'entraînement. Baisse du F1 macro : TF-IDF ${dl("tfidf")} points, BiLSTM ${dl("bilstm")}, Transformer ${dl("transformer")}, E5 ${dl("e5_head")}. Seuls ${n} des ${nb(stats.internships)} stages ont une étiquette par les règles : le score ne porte que sur eux. Ne pas dire que le modèle généralise parfaitement. Une explication possible de la baisse : les annonces de stage diffèrent des emplois de l'entraînement. Nous ne l'avons pas démontrée.`);
  card(s, 0.7, 1.6, 7.2, 5.1, "Carte graphique");
  s.addChart(pres.charts.BAR, [{ name: "Test (emplois)", labels: KS.map((k) => NAME[k]), values: KS.map((k) => p1(test(k).f1)) }, { name: "Stages exclus de l'entraînement", labels: KS.map((k) => NAME[k]), values: KS.map((k) => p1(stage(k).f1)) }], { ...axis, x: 0.8, y: 1.7, w: 7.0, h: 4.9, barDir: "col", barGapWidthPct: 50, chartColors: [BAR, C.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 15, valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25, showLegend: true, legendPos: "b", ...ctitle("F1 macro (%)"), altText: "F1 macro des quatre modèles sur le test et sur les stages" });
  const box = (y, h, i, t, l, line) => { card(s, 8.2, y, 4.43, h, t, line ? { line: C.accent1 } : {}); s.addImage({ path: img(`i_${i}_v.png`), x: 8.42, y: y + 0.2, w: 0.38, h: 0.38, altText: "", objectName: `Icône ${t}` }); txt(s, t, { x: 8.95, y: y + 0.18, w: 3.5, h: 0.42, fontSize: 17, bold: true, valign: "middle" }); txt(s, l.map((q, j) => ({ text: q, options: { bullet: true, breakLine: j < l.length - 1 } })), { x: 8.42, y: y + 0.72, w: 4.05, h: h - 0.82, fontSize: 14, paraSpaceAfter: 5 }); };
  box(1.6, 2.3, "circle-check", "Ce que cela montre", ["L'ordre des quatre modèles ne change pas.", `Le BiLSTM garde ${pc(stage("bilstm").f1)}, soit ${dl("bilstm")} points de moins que sur le test.`], true);
  box(4.1, 2.6, "triangle-alert", "Ce que cela ne montre pas", [`Seuls ${n} stages sur ${nb(stats.internships)} ont une étiquette évaluable.`, "Leurs étiquettes viennent des mêmes règles.", "Aucune mesure sur des offres marocaines."]); }

/* 14. Intentions */
pres.addSection({ title: "Chatbot et recommandation" });
{ const s = slide("Chatbot et recommandation", "Le chatbot reconnaît 15 intentions écrites en français", "Ce n'est pas un chatbot à règles : l'intention est prédite par un réseau entraîné, même pour une phrase absente du corpus. Les règles repèrent seulement les détails du message, comme la ville ou une compétence. Sous 42 % de confiance, l'assistant lance une recherche si le message cite une compétence, un domaine ou une ville. Sinon, il demande une précision. La réponse est assemblée à partir des données, sans texte génératif.");
  const F = [["message-square-text", "Message"], ["sparkles", "Vecteur E5"], ["brain-circuit", "Tête neuronale"], ["gauge", "Confiance ≥\u00a042\u00a0%\u00a0?"], ["list-checks", "Réponse assemblée"]];
  F.forEach(([i, t], k) => { const x = 0.7 + k * 2.44, neural = k === 1 || k === 2; card(s, x, 1.6, 2.17, 0.95, `Étape ${t}`, neural ? { fill: GRAD, line: C.accent1 } : {}); s.addImage({ path: img(`i_${i}${neural ? "" : "_v"}.png`), x: x + 0.15, y: 1.9, w: 0.35, h: 0.35, altText: "", objectName: `Icône ${t}` }); txt(s, t, { x: x + 0.6, y: 1.6, w: 1.5, h: 0.95, fontSize: 14, bold: true, valign: "middle" }); if (k < 4) line(s, x + 2.19, 2.07, x + 2.42, 2.07, { width: 1.5 }); });
  [["search", "Trouver", [["Rechercher des stages", "je cherche un stage en data"], ["Voir mes recommandations", "quels stages me recommandes-tu"], ["Connaître les exigences", "que demande cette offre"], ["Comprendre un score", "pourquoi ce score"]]],
   ["trending-up", "Progresser", [["Analyser mes écarts", "quelles compétences me manquent"], ["Apprendre une compétence", "comment apprendre Python"], ["Améliorer mon CV", "comment améliorer mon cv"]]],
   ["briefcase", "Candidater", [["Préparer ma candidature", "comment rédiger une lettre de motivation"], ["Préparer un entretien", "quelles questions pose-t-on en entretien"], ["Suivre mes candidatures", "où en sont mes candidatures"]]],
   ["messages-square", "Dialoguer", [["Fonctionnement de l'IA", "quel modèle utilises-tu"], ["Aide", "que peux-tu faire"], ["Salutation", "bonjour"], ["Remerciement", "merci beaucoup"], ["Hors sujet", "raconte-moi une blague"]]]].forEach(([i, h, l], k) => { const x = 0.7 + k * 3.04; card(s, x, 2.85, 2.81, 3.85, `Groupe ${h}`); s.addImage({ path: img(`i_${i}_v.png`), x: x + 0.2, y: 3.05, w: 0.36, h: 0.36, altText: "", objectName: `Icône ${h}` }); txt(s, h, { x: x + 0.7, y: 3.02, w: 2.0, h: 0.42, fontSize: 18, bold: true, valign: "middle", color: C.accent3 });
    const runs = []; l.forEach(([a, b], j) => { const last = j === l.length - 1; runs.push({ text: a, options: { bold: true, fontSize: 14, breakLine: !(last && !b), paraSpaceBefore: j ? 7 : 0 } }); if (b) runs.push({ text: `«\u00a0${b}\u00a0»`, options: { fontSize: 13, color: C.text2, breakLine: !last } }); }); txt(s, runs, { x: x + 0.2, y: 3.58, w: 2.5, h: 3.0 }); }); }

/* 15. Résultats intentions */
{ const f = (k, sp = "test") => intent.models[k].results[sp], n = intent.sizes, s = slide("Chatbot et recommandation", "Intentions : le pré-entraînement fait la différence", "Résultats séparés de ceux des domaines : autre tâche, autre corpus, 15 classes. Nous n'avons pas trouvé de dataset public français pour ce sujet, le corpus est donc rédigé pour le projet. Avec 469 phrases d'entraînement, un réseau appris de zéro ne suffit pas. E5 connaît déjà le français. L'écart entre 91,1 % en validation et 76,2 % en test vient de phrases de test écrites séparément, avec d'autres tournures. Sur 101 phrases, une erreur change l'accuracy d'environ un point. Sur un PC avec un autre processeur, l'accuracy mesurée est de 74,3 % au lieu de 77,2 %, à cause des calculs int8.");
  card(s, 0.7, 1.6, 5.9, 5.1, "Carte graphique");
  s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: NETS.map((k) => NAME[k]), values: NETS.map((k) => p1(f(k).f1)) }], { ...axis, x: 0.8, y: 1.7, w: 5.7, h: 4.9, barDir: "col", barGapWidthPct: 70, chartColors: [BAR, BAR, GRAD], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 20, valAxisMinVal: 0, valAxisMaxVal: 100, valAxisMajorUnit: 25, ...ctitle("F1 macro sur le test d'intentions (%)"), altText: "F1 macro des trois modèles d'intention" });
  table(s, [["", "Accuracy test", "F1 validation", "F1 test"], ...NETS.map((k) => [NAME[k], pc(f(k).accuracy), pc(f(k, "val").f1), pc(f(k).f1)])], { x: 6.9, y: 1.6, w: 5.73, colW: [1.83, 1.35, 1.35, 1.2], rowH: 0.5, fontSize: 14, hi: 3, name: "Résultats des intentions" });
  [[String(n.train + n.val), `phrases rédigées pour le projet : ${n.train} d'entraînement et ${n.val} de validation`], [String(n.test), "phrases de test écrites à part, avec d'autres tournures"], ["15 points", "d'écart entre validation et test : les tournures nouvelles restent difficiles"]].forEach(([v, t], k) => { const y = 3.85 + k * 0.98; card(s, 6.9, y, 5.73, 0.87, `Repère ${v}`, k === 2 ? { line: C.accent1 } : {}); txt(s, v, { x: 7.12, y, w: 1.5, h: 0.87, fontSize: 21, bold: true, color: C.accent3, valign: "middle" }); txt(s, t, { x: 8.7, y, w: 3.8, h: 0.87, fontSize: 14, valign: "middle" }); }); }

/* 16. Recommandation */
{ const s = slide("Chatbot et recommandation", "Trois signaux séparés construisent le classement", "Seuls les deux premiers signaux viennent de réseaux de neurones. La compatibilité est une formule. Le domaine sert aussi à l'intérieur de la compatibilité, pour les critères formation et préférences. La similarité est un cosinus entre le profil et l'annonce, ramené entre 0 et 1 sur le catalogue. Le coefficient de fiabilité vaut 1 si l'annonce cite assez de compétences, sinon 0,95 ou 0,80. Le même profil donne toujours le même résultat : un test automatique le vérifie.");
  [["brain-circuit", "Domaine", "Probabilité, selon le BiLSTM, des domaines visés par l'étudiant", "10 %", true], ["waypoints", "Similarité sémantique", "Cosinus entre les vecteurs E5 du profil et de l'annonce", "20 %", true], ["target", "Compatibilité", "Formule à cinq critères, détaillée à la diapositive suivante", "70 %", false]].forEach(([i, h, t, w, neural], k) => { const y = 1.6 + k * 1.2; card(s, 0.7, y, 6.35, 1.05, `Signal ${h}`); icon(s, i, 0.92, y + 0.21, 0.63, neural); txt(s, h, { x: 1.8, y: y + 0.13, w: 3.9, h: 0.36, fontSize: 17, bold: true }); txt(s, t, { x: 1.8, y: y + 0.49, w: 4.05, h: 0.5, fontSize: 13, color: C.text2 }); txt(s, w, { x: 5.8, y, w: 1.05, h: 1.05, fontSize: 24, bold: true, color: C.accent3, align: "right", valign: "middle" }); line(s, 7.1, y + 0.525, 7.6, y + 0.525); });
  s.addShape(S.roundRect, { x: 7.67, y: 1.6, w: 4.96, h: 3.45, rectRadius: 0.14, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Carte classement" });
  txt(s, "Score de classement", { x: 7.97, y: 1.85, w: 4.4, h: 0.42, fontSize: 20, bold: true });
  txt(s, "R = f × (0,70 C + 0,20 S + 0,10 D)", { x: 7.97, y: 2.5, w: 4.45, h: 0.6, fontSize: 21, bold: true, fontFace: "Cambria", valign: "middle" });
  txt(s, "C : compatibilité    S : similarité    D : domaine\nf : fiabilité de l'annonce, égale à 1, 0,95 ou 0,80 selon le nombre de compétences qu'elle cite", { x: 7.97, y: 3.35, w: 4.4, h: 1.4, fontSize: 15, paraSpaceAfter: 6 });
  [["list-checks", "Deux offres au plus par entreprise"], ["scale", "Même profil, même résultat : aucun hasard"], ["sliders-horizontal", "Poids choisis à la main, non appris"]].forEach(([i, t], k) => { const x = 0.7 + k * 4.04; card(s, x, 5.45, 3.85, 1.15, t); icon(s, i, x + 0.22, 5.72, 0.6, false); txt(s, t, { x: x + 1.02, y: 5.45, w: 2.7, h: 1.15, fontSize: 15, bold: true, valign: "middle" }); }); }

/* 17. Score */
{ const s = slide("Chatbot et recommandation", "Compatibilité : cinq critères, chaque point justifié", "Exemple réel de l'application : profil de démonstration et offre Business Analytics Intern, chez BIGO. Compétence débutante : 0,5 ; intermédiaire : 0,85 ; avancée : 1 ; compétence voisine : 0,3. Une compétence compte 1,5 fois plus si elle est dans l'intitulé ou citée au moins deux fois. Un critère sans information est retiré, et son poids est réparti sur les autres : c'est la division par la somme des poids actifs.");
  txt(s, "C = Σ wᵢ cᵢ / Σ wᵢ", { x: 0.7, y: 1.45, w: 3.1, h: 0.5, fontSize: 22, bold: true, fontFace: "Cambria", color: C.accent6, valign: "middle" }); txt(s, "où wᵢ est le poids du critère et cᵢ son résultat entre 0 et 1, sur les critères renseignés", { x: 3.85, y: 1.45, w: 8.75, h: 0.5, fontSize: 15, color: C.text2, valign: "middle" });
  const P = [["Compétences", 45, 24.9, "55,2 %", "Couverture des compétences de l'annonce, selon le niveau"], ["Formation", 20, 19.9, "99,6 %", "Affinité entre la spécialité et les domaines prédits"], ["Expérience", 15, 13.5, "90,0 %", "Compétences de l'annonce utilisées dans des projets"], ["Préférences", 10, 10, "100,0 %", "Domaine visé et type de stage"], ["Localisation", 10, 5, "50,0 %", "Lieu souhaité, distance ou mobilité"]];
  let x = 0.7; const U = 9.55 / 100; txt(s, "Business Analytics Intern, chez BIGO : profil de démonstration", { x: 0.7, y: 2.15, w: 9.5, h: 0.32, fontSize: 14, bold: true });
  P.forEach(([h, w, v]) => { const W = w * U - 0.06; s.addShape(S.rect, { x, y: 2.58, w: W, h: 0.62, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `Poids ${h}` }); s.addShape(S.rect, { x, y: 2.58, w: W * v / w, h: 0.62, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Points ${h}` }); txt(s, `${w}\u00a0%`, { x: x + 0.1, y: 2.58, w: 0.8, h: 0.62, fontSize: 16, bold: true, valign: "middle" }); x += w * U; });
  card(s, 10.5, 2.05, 2.13, 1.25, "Score", { fill: "FFFFFF", line: "FFFFFF" }); txt(s, "73\u00a0%", { x: 10.5, y: 2.1, w: 2.13, h: 0.75, fontSize: 36, bold: true, align: "center", valign: "middle", color: C.accent1 }); txt(s, "73,3 points sur 100", { x: 10.5, y: 2.86, w: 2.13, h: 0.3, fontSize: 12, align: "center", color: C.background1 });
  const f1 = (v) => v.toFixed(1).replace(".", ",");
  table(s, [["Critère", "Poids", "Ce qui est mesuré", "Résultat", "Points"], ...P.map(([h, w, v, r, d]) => [h, `${w}\u00a0%`, d, r, f1(v)]), ["Total", "100\u00a0%", "Compatibilité affichée, arrondie", "", f1(P.reduce((a, r) => a + r[2], 0))]], { x: 0.7, y: 3.55, w: 11.93, colW: [2.0, 1.2, 6.03, 1.35, 1.35], rowH: 0.45, fontSize: 15, hi: 6, left: true, name: "Détail du score" }); }

/* 18-19. Démonstration */
pres.addSection({ title: "Démonstration" });
{ const s = slide("Démonstration", "Démonstration : un score que l'étudiant peut vérifier", "Passer à l'application en direct. Cette capture réelle sert de secours. Parcours conseillé : profil de démonstration, tableau de bord, Voir l'analyse, simulation d'une compétence, puis Rechercher un stage avec « créer des visuels pour une marque ».");
  s.addShape(S.roundRect, { x: 0.7, y: 1.6, w: 8.35, h: 4.5, rectRadius: 0.1, fill: { color: "F8F7FD" }, line: { color: C.accent1, width: 1.5 }, objectName: "Cadre de la capture" }); s.addImage({ path: img("demo_compatibilite.png"), x: 0.82, y: 1.74, w: 8.11, h: 8.11 * 796 / 1530, altText: "Page Compatibilité : Business Analytics Intern, 73 % de compatibilité, avec le détail des cinq critères", objectName: "Capture Compatibilité" });
  txt(s, "Capture réelle de la page Compatibilité, avec le profil de démonstration.", { x: 0.7, y: 6.25, w: 8.35, h: 0.3, fontSize: 12, color: C.text2 });
  ["Ouvrir le profil de démonstration", "Lire le score et ses cinq critères", "Simuler une compétence acquise", "Chercher en français parmi des offres en anglais"].forEach((t, k) => { const y = 1.6 + k * 1.16; card(s, 9.35, y, 3.28, 1.02, `Étape ${k + 1}`); s.addText(String(k + 1), { shape: S.ellipse, x: 9.52, y: y + 0.26, w: 0.5, h: 0.5, margin: 0, align: "center", valign: "middle", bold: true, fontSize: 16, color: C.text1, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Numéro ${k + 1}` }); txt(s, t, { x: 10.18, y, w: 2.35, h: 1.02, fontSize: 14, bold: true, valign: "middle" }); }); }
{ const s = slide("Démonstration", "Démonstration : un assistant qui répond avec les données", "Questions à poser à la suite : « Je cherche un stage en data à distance », « Quelles compétences me manquent pour la deuxième ? », « Pourquoi ce score ? », « Raconte-moi une blague ». L'assistant garde le contexte de la conversation. L'intention et sa confiance sont affichées sous chaque réponse.");
  s.addShape(S.roundRect, { x: 0.7, y: 1.6, w: 11.93 * 0.7, h: 3.62, rectRadius: 0.1, fill: { color: "F8F7FD" }, line: { color: C.accent1, width: 1.5 }, objectName: "Cadre de la capture" }); s.addImage({ path: img("demo_assistant.png"), x: 0.82, y: 1.78, w: 8.11, h: 8.11 * 576 / 1450, altText: "Assistant : réponse sur les compétences manquantes, intention détectée à 96 %", objectName: "Capture Assistant" });
  txt(s, "Capture réelle de l'assistant, avec le profil de démonstration.", { x: 0.7, y: 5.35, w: 8.35, h: 0.3, fontSize: 12, color: C.text2 });
  [["gauge", "Intention visible", "Le modèle affiche ce qu'il a compris et sa confiance."], ["database", "Réponse vérifiable", "Le texte vient du catalogue et du profil, sans génération libre."], ["trending-up", "Suite proposée", "L'assistant indique quoi apprendre et le gain estimé."]].forEach(([i, h, t], k) => { const y = 1.6 + k * 1.3; card(s, 9.35, y, 3.28, 1.17, h); s.addImage({ path: img(`i_${i}_v.png`), x: 9.52, y: y + 0.13, w: 0.3, h: 0.3, altText: "", objectName: `Icône ${h}` }); txt(s, h, { x: 9.95, y: y + 0.1, w: 2.6, h: 0.36, fontSize: 15, bold: true, valign: "middle" }); txt(s, t, { x: 9.52, y: y + 0.5, w: 3.0, h: 0.6, fontSize: 13, color: C.text2 }); });
  ["« Je cherche un stage en data à distance »", "« Pourquoi ce score ? »", "« Raconte-moi une blague »"].forEach((t, k) => s.addText(t, { shape: S.roundRect, rectRadius: 0.28, x: [0.7, 6.03, 9.35][k], y: 5.95, w: [5.13, 3.12, 3.28][k], h: 0.62, margin: 0, align: "center", valign: "middle", fontSize: 15, bold: true, color: C.text1, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Question ${k + 1}` })); }

/* 20. Limites */
pres.addSection({ title: "Bilan" });
{ const s = slide("Bilan", "Quatre limites assumées, quatre suites réalistes", "Présenter les limites sans attendre la question du jury. Les perspectives ne sont pas développées : le dire clairement. La première suite à faire serait l'annotation manuelle, car elle permettrait de savoir ce que valent vraiment nos métriques.");
  txt(s, "Limite actuelle", { x: 1.65, y: 1.5, w: 5.4, h: 0.35, fontSize: 15, bold: true, color: C.accent3 }); txt(s, "Perspective, non développée", { x: 8.45, y: 1.5, w: 4.1, h: 0.35, fontSize: 15, bold: true, color: C.accent3 });
  [["tags", "Étiquettes issues de règles", "Les métriques mesurent l'accord avec la supervision faible.", "clipboard-check", "Annoter un échantillon à la main"], ["globe", "Données surtout américaines, de 2024", "Le catalogue démontre la méthode, il ne sert pas à postuler.", "map-pin", "Collecter des offres de stage marocaines"], ["messages-square", "15 intentions, 556 phrases rédigées", "Les tournures inattendues sont moins bien comprises.", "users", "Enrichir le corpus avec de vraies conversations"], ["sliders-horizontal", "Poids du matching fixés à la main", "Ils n'ont pas été validés sur des choix réels.", "trending-up", "Apprendre les poids avec les retours des utilisateurs"]].forEach(([i, h, t, i2, n], k) => { const y = 1.95 + k * 1.2; card(s, 0.7, y, 6.55, 1.06, `Limite ${k + 1}`); s.addImage({ path: img(`i_${i}_v.png`), x: 0.98, y: y + 0.32, w: 0.42, h: 0.42, altText: "", objectName: `Icône limite ${k + 1}` }); txt(s, h, { x: 1.65, y: y + 0.15, w: 5.45, h: 0.38, fontSize: 17, bold: true }); txt(s, t, { x: 1.65, y: y + 0.55, w: 5.45, h: 0.38, fontSize: 14, color: C.text2 });
    line(s, 7.32, y + 0.53, 7.83, y + 0.53); card(s, 7.9, y, 4.73, 1.06, `Perspective ${k + 1}`, { fill: GRAD, line: C.accent1 }); s.addImage({ path: img(`i_${i2}.png`), x: 8.12, y: y + 0.34, w: 0.38, h: 0.38, altText: "", objectName: `Icône perspective ${k + 1}` }); txt(s, n, { x: 8.75, y, w: 3.7, h: 1.06, fontSize: 16, bold: true, valign: "middle" }); }); }

/* 21. Conclusion */
{ const s = slide("Bilan", "Ce que StagePilot AI démontre", "Conclure sur trois idées, puis remercier et passer aux questions. Le QR code ouvre l'application en ligne. Questions probables et réponses : docs/DEMONSTRATION.md.");
  [["database", "Une chaîne complète sur des données réelles", `De ${nb(stats.raw_rows)} annonces à une application publiée en ligne.`], ["scale", "Une évaluation honnête", "TF-IDF mène sur le texte complet, le BiLSTM à 200 jetons."], ["target", "Des recommandations explicables", "Chaque point du score est justifié et peut être recalculé."]].forEach(([i, h, t], k) => { const y = 1.65 + k * 1.3; card(s, 0.7, y, 7.6, 1.15, h); icon(s, i, 0.95, y + 0.245, 0.66); txt(s, h, { x: 1.9, y: y + 0.17, w: 6.2, h: 0.4, fontSize: 19, bold: true }); txt(s, t, { x: 1.9, y: y + 0.6, w: 6.2, h: 0.4, fontSize: 15, color: C.text2 }); });
  s.addShape(S.roundRect, { x: 0.7, y: 5.6, w: 7.6, h: 1.1, rectRadius: 0.12, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Bandeau merci" }); txt(s, "Merci. Avez-vous des questions ?", { x: 1.0, y: 5.6, w: 7.0, h: 1.1, fontSize: 25, bold: true, valign: "middle" });
  card(s, 8.6, 1.65, 4.03, 5.05, "Carte liens", { line: C.accent1 }); txt(s, "Essayer l'application", { x: 8.6, y: 1.85, w: 4.03, h: 0.4, fontSize: 18, bold: true, align: "center" });
  s.addImage({ path: img("qr_application.png"), x: 9.27, y: 2.4, w: 2.7, h: 2.7, altText: "QR code vers l'application en ligne", objectName: "QR code", hyperlink: { url: "https://douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app" } });
  txt(s, "Code source", { x: 8.8, y: 5.4, w: 3.63, h: 0.32, fontSize: 14, align: "center", color: C.text2 }); txt(s, [{ text: "github.com/douaekhlifa/stagepilot-ai", options: { hyperlink: { url: "https://github.com/douaekhlifa/stagepilot-ai" } } }], { x: 8.7, y: 5.75, w: 3.83, h: 0.35, fontSize: 14, align: "center" }); }

/* Écriture, puis thème, fond sombre par défaut et dégradés modifiables dans PowerPoint */
(async () => {
  const out = path.join(__dirname, "Presentation_StagePilot_AI.pptx");
  await pres.writeFile({ fileName: out });
  await require(path.resolve(process.argv[2])).applyTheme(out, THEME);
  const zip = await JSZip.loadAsync(fs.readFileSync(out));
  const grad = `<a:gradFill rotWithShape="1"><a:gsLst><a:gs pos="0"><a:schemeClr val="accent1"><a:lumMod val="88000"/></a:schemeClr></a:gs><a:gs pos="100000"><a:schemeClr val="accent2"><a:lumMod val="88000"/></a:schemeClr></a:gs></a:gsLst><a:lin ang="2700000" scaled="0"/></a:gradFill>`;
  for (const f of Object.keys(zip.files).filter((n) => /^ppt\/(slides\/slide|slideMasters\/slideMaster|charts\/chart)\d+\.xml$/.test(n))) {
    let x = await zip.file(f).async("string");
    x = x.replace(new RegExp(`<a:solidFill>\\s*<a:srgbClr val="${GRAD}"\\s*(?:/>|>.*?</a:srgbClr>)\\s*</a:solidFill>`, "g"), grad);
    if (f.includes("slideMaster")) x = x.replace(/<p:clrMap [^>]*\/>/, '<p:clrMap bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>');
    if (x.includes(GRAD)) console.log("dégradé non remplacé dans", f);
    zip.file(f, x);
  }
  for (const n of Object.keys(zip.files)) if (n.endsWith("/")) delete zip.files[n];
  fs.writeFileSync(out, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(out);
})();
