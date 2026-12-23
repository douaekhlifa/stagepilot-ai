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

const THEME = { name: "StagePilot", headFontFace: "Segoe UI Semibold", bodyFontFace: "Segoe UI",
  colors: { dk1: "0B1036", lt1: "FFFFFF", dk2: "474F7D", lt2: "F5F4FF", accent1: "5B3FE0", accent2: "2F8CFF", accent3: "5B3FE0",
            accent4: "6B74A3", accent5: "DCD8F8", accent6: "1E2A6B", hlink: "5B3FE0", folHlink: "5B3FE0" } };
const GRAD = "5B3FE0";       // violet principal, le même que accent1
const GRID = "DEDCF0", BAR = "A9B1D6";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.title = "StagePilot AI"; pres.subject = "Mini-projet d'Intelligence Artificielle Avancée";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;     // text1 : bleu nuit, background1 : blanc, background2 : cartes, text2 : texte secondaire
const S = pres.ShapeType;
const foot = [{ text: { text: "StagePilot AI", options: { x: 0.7, y: 7.02, w: 4, h: 0.28, margin: 0, fontSize: 10, color: C.accent4 } } }];
const num = { x: 11.6, y: 7.02, w: 1.03, h: 0.28, margin: 0, fontSize: 10, color: C.accent4, align: "right" };
const ph = (name, type, o) => ({ placeholder: { options: { name, type, align: "left", margin: 0, color: C.text1, ...o }, text: "" } });
pres.defineSlideMaster({ title: "COUVERTURE", background: { path: img("couverture.jpg") }, objects: [
  ph("title", "title", { x: 0.75, y: 2.0, w: 6.2, h: 1.15, fontSize: 64, bold: true, valign: "middle" }),
  ph("body", "body", { x: 0.75, y: 3.25, w: 5.6, h: 1.1, fontSize: 24, color: C.accent6, valign: "top" })] });
pres.defineSlideMaster({ title: "TITRE", background: { color: C.background1 }, slideNumber: num, objects: [...foot,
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

const W = C.background1;     // texte blanc, seulement sur un dégradé
const pic = (s, i, x, y, d, white) => s.addImage({ path: img(`i_${i}${white ? "" : "_v"}.png`), x, y, w: d, h: d, altText: "", objectName: `Icône ${i}` });
const key = (s, t) => { card(s, 0.7, 6.05, 11.93, 0.72, "À retenir", { line: C.accent1 }); pic(s, "lightbulb", 0.95, 6.23, 0.36); txt(s, t, { x: 1.5, y: 6.05, w: 10.9, h: 0.72, fontSize: 18, bold: true, valign: "middle" }); };
const dec = (v, d = 1) => v.toFixed(d).replace(".", ",");

/* 1. Couverture */
pres.addSection({ title: "Introduction" });
{ const s = pres.addSlide({ masterName: "COUVERTURE", sectionTitle: "Introduction" });
  s.addText("StagePilot AI", { placeholder: "title" });
  s.addText("Un chatbot intelligent de recherche de stage par Deep Learning", { placeholder: "body" });
  s.addImage({ path: path.join(__dirname, "images", "logo_est_tetouan.png"), x: 0.7, y: 0.6, w: 3.3, h: 1.056, altText: "Logo de l'École Supérieure de Technologie de Tétouan", objectName: "Logo EST Tétouan" });
  const names = fs.readFileSync(path.join(__dirname, "groupe.txt"), "utf8").replace(/^[^:]*:/, "").trim().split(/\s*(?:,|\bet\b|\n)\s*/).filter(Boolean);
  [["Réalisé par", names.join("\n"), 0.75, 2.6], ["Encadré par", "Dr Chaimae Ouazri", 3.55, 2.6]].forEach(([h, t, x, w]) => { txt(s, h, { x, y: 5.05, w, h: 0.3, fontSize: 13, color: C.accent3 }); txt(s, t, { x, y: 5.37, w, h: 0.75, fontSize: 17, bold: true }); });
  txt(s, "Intelligence Artificielle Avancée\nIDD S3, EST de Tétouan", { x: 0.75, y: 6.4, w: 5.5, h: 0.62, fontSize: 14, color: C.text2 });
  const pill = (t, x, y, w, main) => s.addText(t, { shape: S.roundRect, rectRadius: 0.17, x, y, w, h: 0.36, margin: 0, align: "center", valign: "middle", fontSize: 12, bold: true, color: main ? W : C.text1, fill: { color: main ? C.text1 : W }, line: { color: main ? C.text1 : C.accent1, width: 1 }, objectName: `Étiquette ${t}` });
  pill("«\u00a0stage en analyse de données\u00a0»", 10.5, 2.5, 2.78, true); pill("Data Analytics Internship", 7.75, 1.45, 2.25); pill("Business Analytics Intern", 7.95, 2.67, 2.2);
  txt(s, "Les 1 470 stages du catalogue, placés selon leur sens (E5 et t-SNE)", { x: 7.0, y: 7.0, w: 5.7, h: 0.28, fontSize: 11, color: C.text2, align: "right" });
  s.addNotes("Se présenter. Chaque point de l'illustration est un des 1 470 stages réels du catalogue, encodé par le modèle E5 puis projeté en deux dimensions avec t-SNE. Le point foncé est une question en français. Les traits la relient à ses offres les plus proches dans l'espace d'origine, à 384 dimensions. La projection en 2D déforme les distances : une offre très proche peut donc apparaître plus loin."); }

/* 2. Problématique */
{ const s = slide("Introduction", "Trouver le bon stage est difficile", "Poser le besoin avant la technique. Une annonce compte 407 jetons en médiane, elle est en anglais pour l'essentiel. L'étudiant pose ses questions en français, avec ses mots. Un score sans explication ne l'aide pas à progresser. Chaque objectif correspond à un module réellement développé. Le score est une formule explicable, ce n'est pas du Deep Learning : le dire clairement.");
  txt(s, "Comment comprendre des annonces et des questions en langage naturel, pour recommander un stage de façon personnalisée et explicable ?", { x: 0.7, y: 1.5, w: 11.6, h: 1.25, fontSize: 25, color: C.accent1, bold: true, valign: "middle" });
  [["file-text", "Le problème", "Les annonces sont longues, en anglais pour la plupart, et difficiles à comparer."], ["messages-square", "Notre solution", "Un chatbot en français qui comprend les annonces et les questions de l'étudiant."], ["target", "Pour l'étudiant", "Des stages classés, un score expliqué et les compétences à apprendre."]].forEach(([i, h, t], k) => { const x = 0.7 + k * 4.14, hot = k === 1; card(s, x, 3.1, 3.65, 3.4, h, hot ? { fill: GRAD, line: C.accent1 } : {}); pic(s, i, x + 0.3, 3.4, 0.65, hot); txt(s, h, { x: x + 0.3, y: 4.25, w: 3.15, h: 0.45, fontSize: 21, bold: true, color: hot ? W : C.text1 }); txt(s, t, { x: x + 0.3, y: 4.8, w: 3.1, h: 1.5, fontSize: 18, color: hot ? W : C.text2 }); if (k < 2) line(s, x + 3.71, 4.8, x + 4.08, 4.8, { width: 2.25 }); }); }

/* 3. Pipeline */
{ const s = slide("Introduction", "Le pipeline, de l'annonce brute au résultat expliqué", "Suivre les numéros. Tout ce qui est affiché est implémenté. Les blocs violets contiennent un réseau de neurones. La classification et la similarité sont deux calculs parallèles, qui se rejoignent dans le matching. Le chatbot utilise son propre classifieur d'intentions. Ses réponses sont assemblées à partir des données : il ne génère pas de texte libre. L'application Streamlit est publiée en ligne, avec 1 470 stages réels.");
  const box = (n, i, h, t, x, y, w, hgt, neural, compact) => { const c1 = neural ? W : C.text1, c2 = neural ? W : C.text2; card(s, x, y, w, hgt, `${n}. ${h}`, neural ? { fill: GRAD, line: C.accent1 } : {}); pic(s, i, x + 0.2, y + 0.18, 0.36, neural);
    if (compact) { txt(s, h, { x: x + 0.7, y: y + 0.13, w: w - 1.15, h: 0.48, fontSize: 14, bold: true, valign: "middle", color: c1 }); txt(s, String(n), { x: x + w - 0.5, y: y + 0.13, w: 0.3, h: 0.36, fontSize: 14, bold: true, align: "right", valign: "middle", color: c1 }); txt(s, t, { x: x + 0.2, y: y + 0.66, w: w - 0.35, h: 0.32, fontSize: 13, color: c2 }); }
    else { txt(s, String(n), { x: x + w - 0.6, y: y + 0.18, w: 0.4, h: 0.36, fontSize: 14, bold: true, align: "right", valign: "middle", color: neural ? W : C.accent3 }); txt(s, h, { x: x + 0.2, y: y + 0.66, w: w - 0.35, h: 0.34, fontSize: 16, bold: true, color: c1 }); txt(s, t, { x: x + 0.2, y: y + 1.03, w: w - 0.35, h: hgt - 1.1, fontSize: 14, color: c2 }); } };
  const X = [0.75, 3.83, 6.91, 9.99], B = 2.64;
  box(1, "database", "Dataset", `${nb(stats.raw_rows)} annonces LinkedIn`, X[0], 1.6, B, 1.75);
  box(2, "scan-text", "Prétraitement NLP", "Nettoyer et découper le texte", X[1], 1.6, B, 1.75);
  box(3, "binary", "Caractéristiques", "Le texte devient des nombres", X[2], 1.6, B, 1.75);
  box(4, "brain-circuit", "Modèles comparés", "E5-small, BiLSTM, Transformer", X[3], 1.6, B, 1.75, true);
  box(5, "tags", "Classification des domaines", "BiLSTM, 12 domaines", X[0], 4.15, B, 1.08, true, true);
  box(6, "waypoints", "Similarité sémantique", "E5-small et cosinus", X[0], 5.42, B, 1.08, true, true);
  box(7, "target", "Matching", "Comparer le profil et l'offre", X[1], 4.15, B, 2.35);
  box(8, "messages-square", "Chatbot", "Comprendre la question en français", X[2], 4.15, B, 2.35, true);
  box(9, "list-checks", "Résultats", "Stages classés et score expliqué", X[3], 4.15, B, 2.35);
  for (let i = 0; i < 3; i++) line(s, X[i] + B + 0.05, 2.47, X[i + 1] - 0.05, 2.47);
  line(s, 11.31, 3.38, 11.31, 3.75, { end: false }); line(s, 11.31, 3.75, 0.4, 3.75, { end: false }); line(s, 0.4, 3.75, 0.4, 5.96, { end: false });
  line(s, 0.4, 4.69, 0.72, 4.69); line(s, 0.4, 5.96, 0.72, 5.96);
  line(s, X[0] + B + 0.05, 4.69, X[1] - 0.05, 4.69); line(s, X[0] + B + 0.05, 5.96, X[1] - 0.05, 5.96);
  line(s, X[1] + B + 0.05, 5.32, X[2] - 0.05, 5.32); line(s, X[2] + B + 0.05, 5.32, X[3] - 0.05, 5.32);
  s.addShape(S.roundRect, { x: 6.91, y: 6.7, w: 0.3, h: 0.18, rectRadius: 0.04, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Légende réseau" }); txt(s, "Réseau de neurones", { x: 7.3, y: 6.65, w: 2.3, h: 0.28, fontSize: 12, valign: "middle", color: C.text2 });
  card(s, 9.99, 6.7, 0.3, 0.18, "Légende calcul"); txt(s, "Données, règles ou calcul", { x: 10.38, y: 6.65, w: 2.25, h: 0.28, fontSize: 12, valign: "middle", color: C.text2 }); }

/* 4. Dataset */
pres.addSection({ title: "Données" });
{ const s = slide("Données", `Les données : ${nb(stats.raw_rows)} annonces réelles`, `Source publique : datastax/linkedin_job_listings, sur Hugging Face, licence non précisée, donc usage académique. Un filtre retire aussi les descriptions de moins de 200 caractères. Le corpus est limité à 2 500 annonces par domaine. Découpage par entreprise : ${nb(stats.splits.train)} annonces d'entraînement, ${nb(stats.splits.val)} de validation, ${nb(stats.splits.test)} de test. Le dataset n'a pas de colonne domaine : des règles lisent l'intitulé. Si deux domaines sont possibles, comme pour Marketing Data Analyst, l'annonce est écartée. Point à reconnaître : les métriques mesurent l'accord avec ces règles, pas avec un expert humain.`);
  card(s, 0.7, 1.55, 6.3, 4.25, "Carte graphique");
  const rows = [["Annonces d'origine", stats.raw_rows], ["Sans doublons", stats.after_deduplication], ["Avec un domaine", stats.weakly_labeled], ["Corpus équilibré", stats.corpus]].reverse();
  s.addChart(pres.charts.BAR, [{ name: "Annonces", labels: rows.map((r) => r[0]), values: rows.map((r) => r[1]) }], { ...axis, x: 0.8, y: 1.65, w: 6.1, h: 4.05, barDir: "bar", barGapWidthPct: 60, chartColors: [GRAD], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '#" "##0', catAxisLabelFontSize: 15, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 155000, valGridLine: { style: "none" }, altText: "Annonces conservées à chaque étape du nettoyage" });
  [["database", "Source", "datastax/linkedin_job_listings, sur Hugging Face. Offres LinkedIn de 2024."], ["tags", "Domaines", "Des règles lisent l'intitulé et donnent un des 12 domaines : c'est la supervision faible."], ["graduation-cap", "Stages", `${nb(stats.internships)} stages réels, jamais utilisés pour l'entraînement.`]].forEach(([i, h, t], k) => { const y = 1.55 + k * 1.45; icon(s, i, 7.35, y + 0.2, 0.75); txt(s, h, { x: 8.4, y: y + 0.05, w: 4.2, h: 0.38, fontSize: 19, bold: true }); txt(s, t, { x: 8.4, y: y + 0.45, w: 4.23, h: 0.85, fontSize: 15, color: C.text2 }); });
  key(s, "Le modèle lit la description de l'annonce, jamais son intitulé."); }

/* 5. Prétraitement */
{ const s = slide("Données", "Prétraitement : du texte aux nombres", "Cet exemple est la sortie réelle de notre code, sur une phrase écrite pour la démonstration. Un découpage ordinaire réduirait C++ à la lettre c. Les nombres deviennent <num>. Les mots absents du vocabulaire deviennent <unk>. Le vocabulaire compte 20 000 mots, appris sur l'entraînement seul. Les positions vides sont masquées et ne participent pas au calcul de l'attention. Le vocabulaire couvre 97,6 % des mots du jeu de test. 86 % des annonces dépassent 200 jetons : les réseaux n'en lisent que le début.");
  const step = (n, h, y) => { s.addText(String(n), { shape: S.ellipse, x: 0.7, y, w: 0.5, h: 0.5, margin: 0, align: "center", valign: "middle", bold: true, fontSize: 16, color: W, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Étape ${n}` }); txt(s, h, { x: 1.38, y, w: 1.55, h: 0.5, fontSize: 17, bold: true, valign: "middle" }); };
  const strip = (t, y, name) => s.addText(t, { shape: S.roundRect, rectRadius: 0.1, x: 3.05, y, w: 9.58, h: 0.72, margin: 7, valign: "middle", fontSize: 14, color: C.text1, fill: { color: C.background2 }, line: { color: C.accent5 }, objectName: name });
  step(1, "Texte brut", 1.71); strip("<p>We need a Node.js &amp; C++ developer with 3 years of experience. Apply at jobs@acme.com or https://acme.com/jobs</p>", 1.6, "Texte brut");
  step(2, "Nettoyage", 2.71); strip("We need a Node.js & C++ developer with 3 years of experience. Apply at or", 2.6, "Texte nettoyé");
  step(3, "Jetons", 3.65); step(4, "Identifiants", 4.4);
  const T = [["need", 298], ["a", 6], ["node.js", 3419], ["c++", 1972], ["developer", 1033], ["with", 9], ["<num>", 8], ["years", 39]]; const L = [0.86, 0.62, 1.02, 0.86, 1.3, 0.8, 0.98, 0.9]; let x = 3.05;
  const chip = (t, x, y, w, o = {}) => s.addText(String(t), { shape: S.roundRect, rectRadius: 0.08, x, y, w, h: 0.52, margin: 0, align: "center", valign: "middle", fontSize: 14, color: o.hot ? W : C.text1, fill: { color: o.hot ? GRAD : C.background2 }, line: { color: o.hot ? C.accent1 : C.accent5 }, objectName: `Jeton ${t}` });
  T.forEach(([t, id], k) => { const hot = [2, 3, 6].includes(k); chip(t, x, 3.64, L[k], { hot }); chip(id, x, 4.39, L[k], { hot }); line(s, x + L[k] / 2, 4.18, x + L[k] / 2, 4.37, { width: 1 }); x += L[k] + 0.1; });
  txt(s, "…", { x, y: 3.64, w: 0.4, h: 0.52, fontSize: 18, valign: "middle", align: "center" }); txt(s, "… puis 0", { x: x + 0.05, y: 4.39, w: 1.3, h: 0.52, fontSize: 14, valign: "middle", color: C.text2 });
  txt(s, "Extrait des 14 jetons. En violet : les cas traités par nos règles de découpage.", { x: 3.05, y: 5.0, w: 9.5, h: 0.3, fontSize: 12, color: C.text2 });
  key(s, `Un numéro par mot connu, 200 jetons lus au plus.`); }

/* 6. Modèles */
pres.addSection({ title: "Modèles" });
{ const s = slide("Modèles", "Trois modèles de Deep Learning comparés", `BiLSTM : un LSTM garde une mémoire contrôlée par trois portes, oubli, entrée et sortie. Un LSTM lit de gauche à droite, un autre de droite à gauche. Chaque mot reçoit 128 + 128 = 256 valeurs. L'attention donne un score linéaire par mot, puis un softmax : c'est une agrégation, différente de l'auto-attention. Formules : αₜ = softmax(w · hₜ + b), v = Σ αₜ hₜ. Transformer : Attention(Q, K, V) = softmax(QKᵀ / √d) V, chaque jeton est comparé à tous les autres. E5-small est aussi un Transformer, déjà entraîné sur de nombreuses langues. Ses poids sont gelés, nous n'entraînons que la tête : c'est de l'apprentissage par transfert, sans fine-tuning. Conversion ONNX int8 de Xenova.`);
  [["scan-text", "BiLSTM + attention", "Lit le texte dans les deux sens et pondère les mots.", ["Embedding", "LSTM dans les deux sens", "Attention"], nb(rep.bilstm.parameters), "Utilisé pour les 12 domaines", true],
   ["layers", "Transformer", "Compare tous les mots entre eux. Entraîné de zéro.", ["Embedding + positions", "2 couches, 4 têtes", "Moyenne"], nb(rep.transformer.parameters), "Sert de comparaison", false],
   ["sparkles", "E5-small + tête", "Connaît déjà plusieurs langues. Seule la tête est entraînée.", ["E5 pré-entraîné, gelé", "Vecteur de 384 valeurs", "Tête neuronale"], nb(rep.e5_head.parameters), "Utilisé pour le chatbot et la similarité", true]].forEach(([i, h, t, l, v, role, used], k) => { const x = 0.7 + k * 4.04, w = 3.85; card(s, x, 1.55, w, 5.2, h, used ? { line: C.accent1 } : {}); icon(s, i, x + 0.25, 1.8, 0.62); txt(s, h, { x: x + 1.03, y: 1.8, w: 2.75, h: 0.62, fontSize: 19, bold: true, valign: "middle" }); txt(s, t, { x: x + 0.25, y: 2.6, w: w - 0.45, h: 0.8, fontSize: 15, color: C.text2 });
    l.forEach((b, j) => { const y = 3.5 + j * 0.65; s.addText(b, { shape: S.roundRect, rectRadius: 0.07, x: x + 0.25, y, w: w - 0.5, h: 0.46, margin: 0, align: "center", valign: "middle", fontSize: 15, color: C.text1, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `${h}, bloc ${j + 1}` }); if (j < 2) line(s, x + w / 2, y + 0.47, x + w / 2, y + 0.64, { width: 1.25 }); });
    txt(s, `${v} paramètres appris`, { x: x + 0.25, y: 5.42, w: w - 0.5, h: 0.32, fontSize: 14, color: C.text2, align: "center" }); s.addText(role, { shape: S.roundRect, rectRadius: 0.07, x: x + 0.25, y: 5.9, w: w - 0.5, h: 0.6, margin: 0, align: "center", valign: "middle", fontSize: 14, bold: true, color: used ? W : C.text1, fill: { color: used ? GRAD : W }, line: { color: used ? C.accent1 : C.accent4 }, objectName: `Rôle ${h}` }); }); }

/* 7. Entraînement */
{ const top = (k) => rep[k].history.reduce((a, b) => (b.val_f1 > a.val_f1 ? b : a)).epoch, len = Math.max(...NETS.map((k) => rep[k].history.length));
  const s = slide("Modèles", "Entraînement : garder la meilleure époque", "La validation sert à choisir l'époque et le modèle. Le test sert seulement à mesurer. Optimiseur AdamW pour les trois. Le BiLSTM et le Transformer lisent 200 jetons, E5 en lit 192. Perte : entropie croisée, avec un poids plus fort pour les domaines rares et un lissage de 0,05. Pour le BiLSTM et le Transformer, le taux d'apprentissage suit un planning OneCycle et le gradient est limité à 1. Entraînement sur 4 cœurs, sans GPU, graine 42. Le BiLSTM garde l'époque 5 : ensuite la perte baisse encore, mais la validation ne progresse plus, c'est le début du surapprentissage.");
  card(s, 0.7, 1.55, 6.9, 4.25, "Carte courbes");
  s.addChart(pres.charts.LINE, NETS.map((k) => ({ name: NAME[k], labels: Array.from({ length: len }, (_, e) => String(e + 1)), values: Array.from({ length: len }, (_, e) => (rep[k].history[e] ? p1(rep[k].history[e].val_f1) : null)) })), { ...axis, x: 0.8, y: 1.6, w: 6.7, h: 4.15, chartColors: [C.accent1, C.accent2, C.accent6], lineSize: 3, lineDataSymbolSize: 7, valAxisMinVal: 60, valAxisMaxVal: 90, valAxisMajorUnit: 10, catAxisLabelFontSize: 12, showCatAxisTitle: true, catAxisTitle: "Époque", catAxisTitleFontSize: 12, catAxisTitleColor: C.text2, catAxisTitleFontFace: FONT, showLegend: true, legendPos: "b", ...ctitle("F1 macro de validation (%), axe à partir de 60"), altText: "F1 macro de validation à chaque époque pour les trois réseaux" });
  table(s, [["", "BiLSTM", "Transformer", "E5 + tête"], ["Taux", "0,003", "0,001", "0,001"], ["Lot", "64", "64", "128"], ["Dropout", "0,35", "0,2", "0,2 et 0,3"], ["Meilleure époque", ...NETS.map((k) => String(top(k)))]], { x: 7.9, y: 1.55, w: 4.73, colW: [1.28, 1.05, 1.3, 1.1], rowH: 0.72, pad: 0.08, fontSize: 14, hi: 4, name: "Paramètres d'entraînement" });
  txt(s, `${nb(stats.splits.train)} annonces pour l'entraînement, ${nb(stats.splits.val)} pour la validation, ${nb(stats.splits.test)} pour le test.`, { x: 7.9, y: 5.25, w: 4.73, h: 0.55, fontSize: 14, color: C.text2 });
  key(s, "La validation choisit le modèle. Le test mesure le résultat final."); }

/* 8. Résultats des domaines */
pres.addSection({ title: "Résultats" });
{ const t2 = abl("tfidf", 200), s = slide("Résultats", "Résultats : reconnaître le domaine d'une annonce", `Ne pas cacher le résultat global : TF-IDF obtient 87,9 %, plus que tous les réseaux. Mais il lit toute l'annonce, alors que les réseaux lisent 200 jetons au plus. À droite, les deux modèles lisent les mêmes 200 premiers jetons : le BiLSTM passe devant, de peu. TF-IDF perd ${dec(p1(test("tfidf").f1) - p1(t2.test.f1))} points quand on lui retire la fin des annonces : son avance vient donc surtout du texte supplémentaire. Chaque comparaison a sa portée : à gauche, quel système complet classe le mieux ; à droite, quel modèle exploite le mieux le même texte. Rester prudent : un point d'écart et un seul entraînement. Sur les stages, à 200 jetons, l'écart est de 4 points : 74,7 contre 70,7. Le F1 macro donne le même poids à chaque domaine. E5 a des poids gelés, non adaptés à cette tâche. Détail sur le test, accuracy, précision et rappel : ${KS.map((k) => NAME[k] + " " + ["accuracy", "precision", "recall"].map((m) => pc(test(k)[m])).join(", ")).join(" ; ")}.`);
  const side = (x, w, h, sub, main) => { card(s, x, 1.55, w, 4.25, h, main ? { line: C.accent1 } : {}); txt(s, h, { x: x + 0.25, y: 1.7, w: w - 0.5, h: 0.4, fontSize: 19, bold: true, color: main ? C.accent1 : C.text1 }); txt(s, sub, { x: x + 0.25, y: 2.12, w: w - 0.5, h: 0.34, fontSize: 15, color: C.text2 }); };
  const o = { ...axis, barDir: "col", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 20, valAxisHidden: true, valGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 105 };
  side(0.7, 7.1, "Résultat global, F1 macro (%)", "TF-IDF lit toute l'annonce, les réseaux 200 jetons au plus");
  s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: KS.map((k) => NAME[k]), values: KS.map((k) => p1(test(k).f1)) }], { ...o, x: 0.8, y: 2.5, w: 6.9, h: 3.2, barGapWidthPct: 60, chartColors: [BAR, GRAD, BAR, BAR], altText: "F1 macro des quatre modèles sur le jeu de test" });
  side(8.05, 4.58, "À conditions égales", "200 jetons chacun, F1 macro (%)", true);
  s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: ["TF-IDF", "BiLSTM"], values: [p1(t2.test.f1), p1(test("bilstm").f1)] }], { ...o, x: 8.15, y: 2.5, w: 4.38, h: 3.2, barGapWidthPct: 70, chartColors: [BAR, GRAD], altText: `À 200 jetons : TF-IDF ${pc(t2.test.f1)}, BiLSTM ${pc(test("bilstm").f1)}` });
  key(s, "TF-IDF mène en lisant tout le texte. À texte égal, le BiLSTM le dépasse d'un point.");
 }

/* 9. Stages */
{ const n = stage("bilstm").support, dl = (k) => (p1(test(k).f1) - p1(stage(k).f1)).toFixed(1).replace(".", ",");
  const s = slide("Résultats", "Sur les stages jamais vus, les scores baissent", `Test de généralisation : les stages sont exclus de l'entraînement. Baisse du F1 macro : TF-IDF ${dl("tfidf")} points, BiLSTM ${dl("bilstm")}, Transformer ${dl("transformer")}, E5 ${dl("e5_head")}. Seuls ${n} des ${nb(stats.internships)} stages ont une étiquette par les règles : le score ne porte que sur eux. Ne pas dire que le modèle généralise parfaitement. Une explication possible de la baisse : les annonces de stage diffèrent des emplois de l'entraînement. Nous ne l'avons pas démontrée.`);
  card(s, 0.7, 1.55, 7.6, 4.25, "Carte graphique");
  s.addChart(pres.charts.BAR, [{ name: "Emplois (test)", labels: KS.map((k) => NAME[k]), values: KS.map((k) => p1(test(k).f1)) }, { name: "Stages jamais vus", labels: KS.map((k) => NAME[k]), values: KS.map((k) => p1(stage(k).f1)) }], { ...axis, x: 0.8, y: 1.6, w: 7.4, h: 4.15, barDir: "col", barGapWidthPct: 50, chartColors: [BAR, C.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 15, valAxisMinVal: 0, valAxisMaxVal: 105, valAxisHidden: true, valGridLine: { style: "none" }, showLegend: true, legendPos: "b", ...ctitle("F1 macro (%)"), altText: "F1 macro des quatre modèles sur le test et sur les stages" });
  [["circle-check", "Ce que cela montre", `L'ordre des modèles reste le même. Le BiLSTM garde ${pc(stage("bilstm").f1)}.`], ["triangle-alert", "La limite", `Seuls ${n} stages sur ${nb(stats.internships)} ont pu être évalués, surtout américains.`]].forEach(([i, h, t], k) => { const y = 1.55 + k * 2.2; card(s, 8.6, y, 4.03, 2.05, h); pic(s, i, 8.85, y + 0.24, 0.42); txt(s, h, { x: 9.45, y: y + 0.22, w: 3.05, h: 0.45, fontSize: 18, bold: true, valign: "middle" }); txt(s, t, { x: 8.85, y: y + 0.85, w: 3.6, h: 1.05, fontSize: 16, color: C.text2 }); });
  key(s, "Le modèle généralise en partie : il perd 7,9 points sur les stages.".replace("7,9", dl("bilstm"))); }

/* 10. Chatbot */
pres.addSection({ title: "Chatbot et recommandation" });
{ const f = (k, sp = "test") => intent.models[k].results[sp], n = intent.sizes, s = slide("Chatbot et recommandation", "Le chatbot comprend 15 types de questions", `Ce n'est pas un chatbot à règles : l'intention est prédite par un réseau entraîné, même pour une phrase absente du corpus. Sous 42 % de confiance, l'assistant lance une recherche si le message cite une compétence, un domaine ou une ville, sinon il demande une précision. La réponse est assemblée à partir des données. Corpus rédigé pour le projet, faute de dataset public français trouvé : ${n.train} phrases d'entraînement, ${n.val} de validation, ${n.test} de test écrites à part. Avec si peu de phrases, E5, qui connaît déjà le français, est nettement meilleur. Accuracy sur le test : BiLSTM 57,4 %, Transformer 60,4 %, E5 77,2 %. F1 de validation d'E5 : 91,1 %, contre 76,2 % sur le test : les tournures nouvelles restent difficiles. Sur 101 phrases, une erreur change l'accuracy d'environ un point. Sur un PC avec un autre processeur, l'accuracy mesurée est de 74,3 %, à cause des calculs int8.`);
  const F = [["message-square-text", "Message"], ["sparkles", "E5-small"], ["brain-circuit", "Tête neuronale"], ["gauge", "Intention trouvée"], ["list-checks", "Réponse assemblée"]];
  F.forEach(([i, t], k) => { const x = 0.7 + k * 2.44, neural = k === 1 || k === 2; card(s, x, 1.55, 2.17, 0.85, `Étape ${t}`, neural ? { fill: GRAD, line: C.accent1 } : {}); pic(s, i, x + 0.15, 1.8, 0.35, neural); txt(s, t, { x: x + 0.6, y: 1.55, w: 1.52, h: 0.85, fontSize: 14, bold: true, valign: "middle", color: neural ? W : C.text1 }); if (k < 4) line(s, x + 2.19, 1.975, x + 2.42, 1.975, { width: 1.5 }); });
  [["search", "Trouver", ["Rechercher des stages", "Voir mes recommandations", "Connaître les exigences", "Comprendre un score"]], ["trending-up", "Progresser", ["Analyser mes écarts", "Apprendre une compétence", "Améliorer mon CV"]], ["briefcase", "Candidater", ["Préparer ma candidature", "Préparer un entretien", "Suivre mes candidatures"]], ["messages-square", "Dialoguer", ["Fonctionnement de l'IA", "Aide", "Salutation, remerciement", "Hors sujet"]]].forEach(([i, h, l], k) => { const x = 0.7 + (k % 2) * 3.13, y = 2.65 + (k >> 1) * 1.65; card(s, x, y, 2.98, 1.53, `Groupe ${h}`); pic(s, i, x + 0.18, y + 0.13, 0.32); txt(s, h, { x: x + 0.62, y: y + 0.1, w: 2.2, h: 0.38, fontSize: 16, bold: true, valign: "middle", color: C.accent3 }); txt(s, l.join("\n"), { x: x + 0.18, y: y + 0.52, w: 2.75, h: 0.98, fontSize: 14 }); });
  card(s, 7.05, 2.65, 5.58, 3.18, "Carte graphique", { line: C.accent1 });
  s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: NETS.map((k) => NAME[k]), values: NETS.map((k) => p1(f(k).f1)) }], { ...axis, x: 7.15, y: 2.7, w: 5.38, h: 3.08, barDir: "col", barGapWidthPct: 75, chartColors: [BAR, BAR, GRAD], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 18, valAxisHidden: true, valGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 100, ...ctitle("F1 macro sur le test d'intentions (%)"), altText: "F1 macro des trois modèles d'intention" });
  key(s, "Un réseau de neurones prédit l'intention : ce n'est pas un chatbot if/else."); }

/* 11. Matching */
{ const s = slide("Chatbot et recommandation", "Le score de compatibilité est expliqué", "Exemple réel : profil de démonstration et offre Business Analytics Intern, chez BIGO. Total : 73,3 points, affichés 73 %. Compétence débutante : 0,5 ; intermédiaire : 0,85 ; avancée : 1 ; compétence voisine : 0,3. Une compétence compte 1,5 fois plus si elle est dans l'intitulé ou citée au moins deux fois. Un critère sans information est retiré, et son poids est réparti sur les autres. Classement : D est la probabilité, selon le BiLSTM, des domaines visés ; S est le cosinus entre les vecteurs E5 du profil et de l'annonce, ramené entre 0 et 1. Le domaine sert aussi dans la compatibilité, pour les critères formation et préférences. Le coefficient f vaut 1, 0,95 ou 0,80 selon le nombre de compétences citées et les critères renseignés. Deux offres au plus par entreprise. Le même profil donne toujours le même résultat. Les poids sont choisis à la main. Formules : C = Σ wᵢcᵢ / Σ wᵢ sur les critères renseignés, puis R = f × (0,70 C + 0,20 S + 0,10 D).");
  const P = [["Compétences", 45, 24.9, "list-checks", "Celles demandées par l'annonce"], ["Formation", 20, 19.9, "graduation-cap", "Spécialité et domaine de l'offre"], ["Expérience", 15, 13.5, "briefcase", "Projets et expériences utiles"], ["Préférences", 10, 10, "heart", "Domaine et type de stage visés"], ["Localisation", 10, 5, "map-pin", "Lieu, distance ou mobilité"]];
  txt(s, "Exemple réel : Business Analytics Intern, chez BIGO", { x: 0.7, y: 1.5, w: 9.3, h: 0.38, fontSize: 17, bold: true });
  let x = 0.7; const U = 9.5 / 100; P.forEach(([h, w, v]) => { const L = w * U - 0.06; s.addShape(S.rect, { x, y: 2.05, w: L, h: 0.85, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: `Poids ${h}` }); s.addShape(S.rect, { x, y: 2.05, w: L * v / w, h: 0.85, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Points ${h}` }); x += w * U; });
  txt(s, "73\u00a0%", { x: 10.4, y: 1.55, w: 2.23, h: 0.95, fontSize: 50, bold: true, align: "right", valign: "middle", color: C.accent1 }); txt(s, "de compatibilité", { x: 10.4, y: 2.55, w: 2.23, h: 0.35, fontSize: 15, align: "right", color: C.text2 });
  P.forEach(([h, w, v, i, t], k) => { const cx = 0.7 + k * 2.42; card(s, cx, 3.25, 2.25, 2.55, h); pic(s, i, cx + 0.2, 3.45, 0.4); txt(s, `${w}\u00a0%`, { x: cx + 1.0, y: 3.42, w: 1.05, h: 0.46, fontSize: 22, bold: true, align: "right", valign: "middle", color: C.accent1 }); txt(s, h, { x: cx + 0.2, y: 4.05, w: 1.95, h: 0.36, fontSize: 17, bold: true }); txt(s, t, { x: cx + 0.2, y: 4.45, w: 1.95, h: 0.75, fontSize: 14, color: C.text2 }); txt(s, `${dec(v)} points`, { x: cx + 0.2, y: 5.3, w: 1.95, h: 0.35, fontSize: 15, bold: true }); });
  key(s, "Classement final : 70 % compatibilité, 20 % similarité, 10 % domaine."); }

/* 12. Démonstration */
pres.addSection({ title: "Démonstration" });
{ const s = slide("Démonstration", "Démonstration de l'application", "Passer à l'application en direct. Ces captures réelles servent de secours. Parcours conseillé : profil de démonstration, tableau de bord, Voir l'analyse, simulation d'une compétence, Rechercher un stage avec « créer des visuels pour une marque ». Dans l'assistant, poser à la suite : « Je cherche un stage en data à distance », « Quelles compétences me manquent pour la deuxième ? », « Pourquoi ce score ? », « Raconte-moi une blague ». L'intention et sa confiance sont affichées sous chaque réponse.");
  const shot = (f, r, x, h, t, alt) => { txt(s, h, { x, y: 1.5, w: 5.84, h: 0.36, fontSize: 17, bold: true, color: C.accent3 }); s.addShape(S.roundRect, { x, y: 1.95, w: 5.84, h: 3.15, rectRadius: 0.08, fill: { color: "F8F7FD" }, line: { color: C.accent1, width: 1.25 }, objectName: `Cadre ${h}` }); const w = 5.64, hh = w * r; s.addImage({ path: img(f), x: x + 0.1, y: 1.95 + (3.15 - hh) / 2, w, h: hh, altText: alt, objectName: `Capture ${h}` }); txt(s, t, { x, y: 5.2, w: 5.84, h: 0.32, fontSize: 14, color: C.text2 }); };
  shot("demo_compatibilite.png", 796 / 1530, 0.7, "Un score vérifiable", "Capture réelle de la page Compatibilité.", "Page Compatibilité : Business Analytics Intern, 73 % de compatibilité, avec le détail des cinq critères");
  shot("demo_assistant.png", 576 / 1450, 6.79, "Un assistant qui répond avec les données", "Capture réelle de l'assistant.", "Assistant : réponse sur les compétences manquantes, intention détectée à 96 %");
  ["Ouvrir le profil de démonstration", "Lire le score et ses critères", "Simuler une compétence", "Interroger\nl'assistant"].forEach((t, k) => { const x = 0.7 + k * 3.04; card(s, x, 5.75, 2.81, 0.95, `Étape ${k + 1}`); s.addText(String(k + 1), { shape: S.ellipse, x: x + 0.18, y: 5.985, w: 0.48, h: 0.48, margin: 0, align: "center", valign: "middle", bold: true, fontSize: 16, color: W, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: `Numéro ${k + 1}` }); txt(s, t, { x: x + 0.82, y: 5.75, w: 1.92, h: 0.95, fontSize: 14, bold: true, valign: "middle" }); if (k < 3) line(s, x + 2.82, 6.225, x + 3.03, 6.225, { width: 1.5 }); }); }

/* 13. Limites, perspectives et conclusion */
pres.addSection({ title: "Bilan" });
{ const s = slide("Bilan", "Limites, perspectives et conclusion", "Présenter les limites sans attendre la question du jury. Les perspectives ne sont pas développées : le dire clairement. La première suite serait l'annotation manuelle, pour savoir ce que valent vraiment nos métriques. Conclure sur trois idées : une chaîne complète sur des données réelles, une évaluation honnête où TF-IDF mène sur le texte complet et le BiLSTM à 200 jetons, des recommandations dont chaque point est justifié. Remercier, puis passer aux questions. Le QR code ouvre l'application. Réponses aux questions probables : docs/DEMONSTRATION.md.");
  txt(s, "Limite actuelle", { x: 1.5, y: 1.45, w: 3.4, h: 0.32, fontSize: 15, bold: true, color: C.accent3 }); txt(s, "Perspective, non développée", { x: 6.0, y: 1.45, w: 3.5, h: 0.32, fontSize: 15, bold: true, color: C.accent3 });
  [["tags", "Étiquettes issues de règles, sans annotateur humain", "Annoter un échantillon à la main"], ["globe", "Données surtout américaines, de 2024", "Collecter des offres de stage marocaines"], ["messages-square", "15 intentions et 556 phrases seulement", "Enrichir avec de vraies conversations"], ["sliders-horizontal", "Poids du matching fixés à la main", "Apprendre les poids avec les retours des utilisateurs"]].forEach(([i, h, n], k) => { const y = 1.85 + k * 0.93; card(s, 0.7, y, 4.65, 0.82, `Limite ${k + 1}`); pic(s, i, 0.92, y + 0.22, 0.38); txt(s, h, { x: 1.5, y, w: 3.75, h: 0.82, fontSize: 15, bold: true, valign: "middle" }); line(s, 5.42, y + 0.41, 5.78, y + 0.41); card(s, 5.85, y, 3.7, 0.82, `Perspective ${k + 1}`, { line: C.accent1, fill: W }); txt(s, n, { x: 6.0, y, w: 3.45, h: 0.82, fontSize: 15, valign: "middle" }); });
  s.addShape(S.roundRect, { x: 0.7, y: 5.7, w: 8.85, h: 1.05, rectRadius: 0.12, fill: { color: GRAD }, line: { color: C.accent1 }, objectName: "Bandeau conclusion" }); txt(s, "Des données réelles, des modèles comparés honnêtement, des recommandations explicables.", { x: 1.0, y: 5.7, w: 8.3, h: 1.05, fontSize: 19, bold: true, valign: "middle", color: W });
  card(s, 9.85, 1.45, 2.78, 5.3, "Carte liens", { line: C.accent1 }); txt(s, "Merci", { x: 9.85, y: 1.65, w: 2.78, h: 0.5, fontSize: 26, bold: true, align: "center", color: C.accent3 }); txt(s, "Avez-vous des questions ?", { x: 9.85, y: 2.2, w: 2.78, h: 0.32, fontSize: 14, align: "center" });
  s.addImage({ path: img("qr_application.png"), x: 10.12, y: 2.75, w: 2.24, h: 2.24, altText: "QR code vers l'application en ligne", objectName: "QR code", hyperlink: { url: "https://douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app" } });
  txt(s, "Essayer l'application", { x: 9.85, y: 5.05, w: 2.78, h: 0.32, fontSize: 14, bold: true, align: "center" }); txt(s, "Code source", { x: 9.85, y: 5.7, w: 2.78, h: 0.28, fontSize: 12, align: "center", color: C.text2 }); txt(s, [{ text: "github.com/douaekhlifa/\nstagepilot-ai", options: { hyperlink: { url: "https://github.com/douaekhlifa/stagepilot-ai" } } }], { x: 9.9, y: 5.98, w: 2.68, h: 0.55, fontSize: 12, align: "center" }); }


/* Écriture, puis thème */
(async () => {
  const out = path.join(__dirname, "Presentation_StagePilot_AI.pptx");
  await pres.writeFile({ fileName: out });
  await require(path.resolve(process.argv[2])).applyTheme(out, THEME);
  const zip = await JSZip.loadAsync(fs.readFileSync(out));
  for (const f of Object.keys(zip.files).filter((n) => /^ppt\/(slides\/slide|charts\/chart)\d+\.xml$/.test(n)))   // violet relié au thème
    zip.file(f, (await zip.file(f).async("string")).replace(new RegExp(`<a:srgbClr val="${GRAD}"\\s*/>`, "g"), '<a:schemeClr val="accent1"/>').replace(new RegExp(`<a:srgbClr val="${GRAD}"\\s*>(.*?)</a:srgbClr>`, "g"), '<a:schemeClr val="accent1">$1</a:schemeClr>'));
  for (const n of Object.keys(zip.files)) if (n.endsWith("/")) delete zip.files[n];
  fs.writeFileSync(out, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(out);
})();
