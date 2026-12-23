// Produit docs/Presentation_StagePilot_AI.pptx.   Usage : node docs/build_slides.js <chemin vers apply_theme.js>
const fs = require("fs"), path = require("path");
const pptxgen = require("pptxgenjs");
const ROOT = path.join(__dirname, "..");
const read = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, f), "utf8"));
const stats = read("data/processed/stats.json"), intent = read("evaluation/reports/intent.json");
const rep = Object.fromEntries(["tfidf", "bilstm", "transformer", "e5_head"].map((k) => [k, read(`evaluation/reports/domain_${k}.json`)]));
const best = ["bilstm", "transformer", "e5_head"].reduce((a, b) => (rep[b].results.val.f1 > rep[a].results.val.f1 ? b : a));
const NAME = { tfidf: "TF-IDF (référence)", bilstm: "BiLSTM", transformer: "Transformer de zéro", e5_head: "E5 + tête neuronale" };
const abl = (m, t) => read("evaluation/reports/ablation_longueur.json").find((r) => r.model === m && r.tokens === t).results.test.f1;
const nb = (v) => String(v).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");
const pc = (v) => (100 * v).toFixed(1).replace(".", ",") + "\u00a0%";
const img = (f) => path.join(__dirname, "images", f);

const THEME = { name: "StagePilot", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "101828", lt1: "FFFFFF", dk2: "5B6478", lt2: "F3F1FD", accent1: "7557F6", accent2: "0E9F8E", accent3: "D9822B",
            accent4: "B9ABF9", accent5: "101828", accent6: "B42318", hlink: "5638D8", folHlink: "5638D8" } };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "StagePilot AI";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const title = { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 0.45, w: 11.9, h: 0.95, fontSize: 34, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } };
const num = { x: 12.1, y: 6.95, w: 0.6, h: 0.3, fontSize: 10, color: C.text2, align: "right" };
pres.defineSlideMaster({ title: "COUVERTURE", background: { color: C.text1 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 3.3, w: 9, h: 1.1, fontSize: 60, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } },
  { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.45, w: 9.5, h: 1.9, fontSize: 18, color: C.accent4, align: "left", valign: "top", margin: 0 }, text: "" } }] });
pres.defineSlideMaster({ title: "TITRE", background: { color: C.background1 }, objects: [title], slideNumber: num });
pres.defineSlideMaster({ title: "TITRE_TEXTE", background: { color: C.background1 }, slideNumber: num, objects: [title,
  { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 1.7, w: 4.7, h: 4.9, fontSize: 17, color: C.text1, align: "left", valign: "top", margin: 0, paraSpaceAfter: 12 }, text: "" } }] });

const add = (master, section, t, notes) => { const s = pres.addSlide({ masterName: master, sectionTitle: section }); s.addText(t, { placeholder: "title" }); s.addNotes(notes); return s; };
const txt = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, color: C.text1, fontSize: 16, align: "left", valign: "top", ...o });
const bul = (items) => items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } }));
const card = (s, x, y, w, h, name, fill = C.background2) => s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: name });
const axis = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelFontSize: 13, valAxisLabelFontSize: 12,
  dataLabelFontSize: 13, legendFontSize: 13, catAxisLabelColor: C.text1, valAxisLabelColor: C.text2, dataLabelColor: C.text1, legendColor: C.text1, valGridLine: { color: "E4E4EE", size: 0.5 }, catGridLine: { style: "none" } };

pres.addSection({ title: "Introduction" });
{ const s = add("COUVERTURE", "Introduction", "StagePilot AI", "Se présenter, puis annoncer le plan : problème, données, modèles, chatbot, démonstration, limites.");
  s.addText([{ text: "Un chatbot de recherche de stage par Deep Learning", options: { breakLine: true, color: C.background1, fontSize: 24 } },
             { text: "Intelligence Artificielle Avancée, IDD S3, EST de Tétouan", options: { breakLine: true } },
             { text: fs.readFileSync(path.join(__dirname, "groupe.txt"), "utf8").trim() }], { placeholder: "body" });
  const pts = [[0.9, 2.5], [2.5, 1.35], [3.45, 1.95], [5.4, 0.75]];
  for (let i = 0; i < 3; i++) { const [a, b] = [pts[i], pts[i + 1]]; s.addShape(pres.ShapeType.line, { x: a[0], y: Math.min(a[1], b[1]), w: b[0] - a[0], h: Math.abs(b[1] - a[1]), flipV: b[1] < a[1], line: { color: C.accent1, width: 6, endArrowType: "none" }, objectName: `Trajectoire ${i + 1}` }); }
  s.addShape(pres.ShapeType.ellipse, { x: 5.26, y: 0.61, w: 0.28, h: 0.28, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "Point d'arrivée" }); }
{ const s = add("TITRE", "Introduction", "Les listes d'offres n'expliquent pas leurs résultats", "Poser la problématique : comprendre les annonces et les questions pour recommander en expliquant.");
  [["L'étudiant", "lit des dizaines d'annonces, sans savoir lesquelles correspondent à son profil."], ["Les sites d'offres", "filtrent par mots clés, mais ne justifient pas leurs résultats."], ["StagePilot", "comprend l'annonce, calcule un score expliqué et indique quoi apprendre."]].forEach(([h, t], i) => {
    const x = 0.7 + i * 4.05, dark = i === 2; card(s, x, 1.9, 3.75, 2.5, `Carte ${h}`, dark ? C.text1 : C.background2);
    txt(s, h, { x: x + 0.3, y: 2.15, w: 3.15, h: 0.5, fontSize: 22, bold: true, color: dark ? C.background1 : C.text1 }); txt(s, t, { x: x + 0.3, y: 2.75, w: 3.15, h: 1.45, fontSize: 17, color: dark ? C.background1 : C.text1 }); });
  txt(s, "Comment comprendre des annonces et des questions en langage naturel, pour recommander un stage de façon personnalisée et explicable ?", { x: 0.7, y: 5.0, w: 11.6, h: 1.1, fontSize: 24, bold: true, color: C.accent1 }); }

pres.addSection({ title: "Données et modèles" });
{ const s = add("TITRE_TEXTE", "Données et modèles", `${nb(stats.raw_rows)} annonces réelles, ${nb(stats.internships)} vrais stages`, "Source : datastax/linkedin_job_listings sur Hugging Face. Annonces LinkedIn de mars et avril 2024. Rien n'est inventé.");
  s.addText(bul(["Source : Hugging Face, datastax/linkedin_job_listings", "Domaine déduit de l'intitulé par des règles (supervision faible)", "Le modèle ne lit que la description, sans l'intitulé", "Une entreprise n'apparaît que dans un seul jeu", "Les stages sont exclus de l'entraînement"]), { placeholder: "body" });
  const rows = [["Dataset d'origine", stats.raw_rows], ["Sans doublons", stats.after_deduplication], ["Étiquetées", stats.weakly_labeled], ["Corpus équilibré", stats.corpus]].reverse();
  s.addChart(pres.charts.BAR, [{ name: "Annonces", labels: rows.map((r) => r[0]), values: rows.map((r) => r[1]) }], { ...axis, x: 5.8, y: 1.6, w: 6.9, h: 4.9, barDir: "bar", barGapWidthPct: 70, chartColors: [C.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", valAxisHidden: true, valGridLine: { style: "none" }, showTitle: true, title: "Annonces conservées à chaque étape", titleFontSize: 14, titleColor: C.text2, titleFontFace: "+mn-lt", altText: "Annonces conservées à chaque étape du nettoyage" }); }
{ const s = add("TITRE", "Données et modèles", "Du texte brut à une séquence de 200 identifiants", "Montrer l'exemple. Insister sur le vocabulaire appris uniquement sur l'entraînement.");
  [["Nettoyer", "HTML, liens et e-mails retirés", "« <p>Develop C++ APIs… »"], ["Tokeniser", "Minuscules, sans accents, « c++ » conservé", "develop · c++ · apis"], ["Encoder", `Vocabulaire de ${nb(rep.bilstm.vocabulary)} mots`, "214 · 873 · 1902"], ["Compléter", "Padding et masque d'attention", "214 · 873 · 1902 · 0 · 0"]].forEach(([h, t, e], i) => {
    const x = 0.7 + i * 3.02; s.addShape(pres.ShapeType.ellipse, { x, y: 1.95, w: 0.6, h: 0.6, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `Étape ${i + 1}` });
    s.addText(String(i + 1), { isTextBox: true, x, y: 1.95, w: 0.6, h: 0.6, align: "center", valign: "middle", margin: 0, bold: true, fontSize: 18, color: C.background1 });
    txt(s, h, { x, y: 2.8, w: 2.7, h: 0.45, fontSize: 22, bold: true }); txt(s, t, { x, y: 3.3, w: 2.65, h: 0.95, fontSize: 16 });
    card(s, x, 4.5, 2.75, 1.0, `Exemple ${i + 1}`); s.addText(e, { isTextBox: true, x: x + 0.1, y: 4.5, w: 2.55, h: 1.0, margin: 0, align: "center", valign: "middle", fontSize: 14, color: C.text1 }); });
  txt(s, "Identifiants donnés à titre d'illustration.", { x: 0.7, y: 5.75, w: 8, h: 0.3, fontSize: 12, color: C.text2 }); }
{ const s = add("TITRE", "Données et modèles", "Deux réseaux entraînés de zéro, un modèle pré-entraîné", "Expliquer la différence entre récurrence et attention, puis l'apprentissage par transfert.");
  [["BiLSTM", "Lit la séquence dans les deux sens. Une attention pondère les mots utiles.", ["Embedding 128", "LSTM 2 × 128", "Attention"], rep.bilstm.parameters], ["Transformer", "Chaque mot regarde tous les autres grâce à l'attention multi-têtes.", ["Embedding + positions", "2 couches, 4 têtes", "Moyenne masquée"], rep.transformer.parameters], ["E5 + tête", "intfloat/multilingual-e5-small, gelé. Seule la tête est entraînée ici.", ["E5 pré-entraîné", "Vecteur de 384", "Tête neuronale"], rep.e5_head.parameters]].forEach(([h, t, l, n], i) => {
    const x = 0.7 + i * 4.05; card(s, x, 1.65, 3.75, 4.9, `Modèle ${h}`);
    txt(s, h, { x: x + 0.3, y: 1.9, w: 3.15, h: 0.45, fontSize: 23, bold: true }); txt(s, t, { x: x + 0.3, y: 2.4, w: 3.15, h: 1.05, fontSize: 15 });
    l.forEach((b, j) => s.addText(b, { shape: pres.ShapeType.roundRect, rectRadius: 0.05, x: x + 0.3, y: 3.6 + j * 0.62, w: 3.15, h: 0.5, margin: 0, align: "center", valign: "middle", fontSize: 14, color: j === 2 ? C.background1 : C.text1, fill: { color: j === 2 ? C.accent1 : C.background1 }, objectName: `${h} bloc ${j + 1}` }));
    txt(s, `${nb(n)} paramètres entraînés`, { x: x + 0.3, y: 5.75, w: 3.15, h: 0.4, fontSize: 14, color: C.text2 }); }); }
{ const s = add("TITRE_TEXTE", "Données et modèles", "L'arrêt anticipé garde la meilleure époque", "Expliquer époque, lot, taux d'apprentissage et surapprentissage. Validation : choisir le modèle. Test : mesurer le résultat final.");
  const ks = ["bilstm", "transformer", "e5_head"], top = (k) => rep[k].history.reduce((a, b) => (b.val_f1 > a.val_f1 ? b : a)).epoch, len = Math.max(...ks.map((k) => rep[k].history.length));
  s.addText(bul([`${nb(stats.splits.train)} annonces pour l'entraînement, ${nb(stats.splits.val)} pour la validation, ${nb(stats.splits.test)} pour le test`, "BiLSTM : AdamW, taux de 0,003, lots de 64, dropout de 0,35", `Meilleure époque du BiLSTM : ${top("bilstm")}`, "Perte pondérée pour les domaines rares", "Entraînement sur 4 cœurs, sans GPU"]), { placeholder: "body" });
  s.addChart(pres.charts.LINE, ks.map((k) => ({ name: NAME[k], labels: Array.from({ length: len }, (_, e) => String(e + 1)), values: Array.from({ length: len }, (_, e) => (rep[k].history[e] ? +(100 * rep[k].history[e].val_f1).toFixed(1) : null)) })), { ...axis, x: 5.7, y: 1.6, w: 7, h: 5.0, chartColors: [C.accent1, C.accent2, C.accent3], lineSize: 2.5, lineDataSymbolSize: 7, valAxisMinVal: 60, valAxisMaxVal: 90, showCatAxisTitle: true, catAxisTitle: "Époque", catAxisTitleFontSize: 12, catAxisTitleColor: C.text2, catAxisTitleFontFace: "+mn-lt", showLegend: true, legendPos: "t", showTitle: true, title: "F1 macro de validation (%), axe à partir de 60", titleFontSize: 14, titleColor: C.text2, titleFontFace: "+mn-lt", altText: "F1 macro de validation à chaque époque pour les trois réseaux" }); }
{ const t = (k) => rep[k].results.test.f1, i = (k) => rep[k].results.internships.f1, ks = ["tfidf", "bilstm", "transformer", "e5_head"];
  const top = ks.reduce((a, b) => (t(b) > t(a) ? b : a));
  const s = add("TITRE_TEXTE", "Données et modèles", top === "tfidf" ? "La référence simple devance nos réseaux de neurones" : `${NAME[top]} obtient le meilleur score sur le test`, "Présenter ce résultat franchement. La comparaison n'était pas équitable : le TF-IDF lit tout le texte. À longueur égale, le BiLSTM passe devant.");
  s.addText(bul([`Meilleur modèle profond : ${NAME[best]}, ${pc(t(best))} de F1 macro`, `Référence TF-IDF : ${pc(t("tfidf"))}`, "Il lit toute l'annonce, nos réseaux seulement 200 mots", `Limité à 200 mots, il tombe à ${pc(abl("tfidf", 200))} : le BiLSTM passe devant`, "Le score baisse sur les stages, jamais vus à l'entraînement"]), { placeholder: "body" });
  s.addChart(pres.charts.BAR, [{ name: "Test", labels: ks.map((k) => NAME[k]), values: ks.map((k) => +(100 * t(k)).toFixed(1)) }, { name: "Stages jamais vus", labels: ks.map((k) => NAME[k]), values: ks.map((k) => +(100 * i(k)).toFixed(1)) }], { ...axis, x: 5.7, y: 1.6, w: 7, h: 5.0, barDir: "col", barGapWidthPct: 60, chartColors: [C.accent1, C.accent4], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 100, showLegend: true, legendPos: "t", showTitle: true, title: "F1 macro (%)", titleFontSize: 14, titleColor: C.text2, titleFontFace: "+mn-lt", altText: "F1 macro des quatre modèles sur le test et sur les stages" }); }

pres.addSection({ title: "Chatbot et application" });
{ const ks = ["bilstm", "transformer", "e5_head"], f = (k) => intent.models[k].results.test.f1;
  const s = add("TITRE_TEXTE", "Chatbot et application", "Le chatbot comprend 15 intentions en français", "Ce n'est pas un chatbot if/else : un réseau entraîné prédit l'intention, même pour une phrase absente du corpus. Le texte de la réponse est ensuite assemblé à partir des données.");
  s.addText(bul([`${intent.sizes.train + intent.sizes.val} phrases rédigées pour le projet, ${intent.sizes.test} phrases de test séparées`, `Modèle intégré : ${NAME[intent.selected]}`, "Pas de if/else : un réseau de neurones prédit l'intention", "Sous 42 % de confiance, il demande une précision", "Les réponses viennent du catalogue et du profil"]), { placeholder: "body" });
  s.addChart(pres.charts.BAR, [{ name: "F1 macro", labels: ks.map((k) => NAME[k]), values: ks.map((k) => +(100 * f(k)).toFixed(1)) }], { ...axis, x: 5.8, y: 1.6, w: 6.9, h: 5.0, barDir: "col", barGapWidthPct: 90, chartColors: [C.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 100, showTitle: true, title: "F1 macro sur le test d'intentions (%)", titleFontSize: 14, titleColor: C.text2, titleFontFace: "+mn-lt", altText: "F1 macro des modèles d'intention" }); }
{ const s = add("TITRE", "Chatbot et application", "Chaque point du score est justifié", "Insister : le score est une formule, pas du Deep Learning. Le modèle fournit le domaine.");
  const parts = [["Compétences", 45], ["Formation", 20], ["Expérience", 15], ["Préférences", 10], ["Lieu", 10]]; let x = 0.7; const W = 11.9;
  parts.forEach(([l, w], i) => { const ww = (W * w) / 100 - 0.05; s.addShape(pres.ShapeType.rect, { x, y: 1.8, w: ww, h: 0.8, fill: { color: i % 2 ? C.accent4 : C.accent1 }, line: { color: C.background1 }, objectName: `Poids ${l}` });
    txt(s, [{ text: `${w} %`, options: { bold: true, fontSize: 20, breakLine: true } }, { text: l, options: { fontSize: 14 } }], { x, y: 2.7, w: Math.max(ww, 1.15), h: 0.75 }); x += (W * w) / 100; });
  [["Domaine", "Modèle entraîné", "Deep Learning"], ["Similarité", "Embeddings E5", "Pré-entraîné"], ["Compatibilité", "Formule pondérée", "Explicable"], ["Classement", "70 % compatibilité, 20 % similarité, 10 % domaine", "Explicable"]].forEach(([h, t, k], i) => { const cx = 0.7 + i * 3.02; card(s, cx, 4.0, 2.8, 2.35, `Étape ${h}`);
    txt(s, `${i + 1}. ${h}`, { x: cx + 0.22, y: 4.2, w: 2.4, h: 0.4, fontSize: 19, bold: true }); txt(s, t, { x: cx + 0.22, y: 4.7, w: 2.4, h: 0.95, fontSize: 15 }); txt(s, k, { x: cx + 0.22, y: 5.8, w: 2.4, h: 0.35, fontSize: 14, bold: true, color: C.hyperlink || C.accent1 }); }); }
const shot = (t, file, ratio, notes, caption) => { const s = add("TITRE", "Chatbot et application", t, notes); let h = 4.95, w = h * ratio; if (w > 11.9) { w = 11.9; h = w / ratio; } s.addImage({ path: img(file), x: (13.33 - w) / 2, y: 1.5, w, h, altText: caption, objectName: caption }); txt(s, caption, { x: 0.7, y: 6.55, w: 11, h: 0.35, fontSize: 13, color: C.text2, align: "left" }); };
const size = (f) => { const b = fs.readFileSync(img(f)); return b.readUInt32BE(16) / b.readUInt32BE(20); };
shot("Un score se lit d'un coup d'œil", "slide_analyse.png", size("slide_analyse.png"), "Passer à la démonstration en direct. Cette capture sert de secours.", "Page Compatibilité avec le profil de démonstration");
shot("L'assistant répond avec les données réelles", "slide_assistant.png", size("slide_assistant.png"), "Démonstration : recherche, écarts, score, lettre, question hors sujet.", "Assistant : l'intention détectée est affichée sous la réponse");

pres.addSection({ title: "Bilan" });
{ const s = add("TITRE", "Bilan", "Ce que le projet ne prouve pas encore", "Assumer les limites. Proposer les suites.");
  [["Étiquettes faibles", "Les scores mesurent l'accord avec nos règles.", "Annoter un échantillon à la main"], ["Annonces américaines de 2024", "Elles démontrent la méthode, pas une candidature réelle.", "Collecter des offres marocaines"], ["Petit corpus d'intentions", "Les tournures inattendues sont moins bien comprises.", "Ajouter de vraies conversations"], ["Poids choisis à la main", "Ils n'ont pas été appris sur des recrutements.", "Apprendre les poids avec des retours"]].forEach(([h, t, n], i) => { const y = 1.65 + i * 1.22; card(s, 0.7, y, 11.9, 1.07, `Limite ${i + 1}`);
    txt(s, h, { x: 1.0, y, w: 3.4, h: 1.07, fontSize: 18, bold: true, valign: "middle" }); txt(s, t, { x: 4.55, y, w: 4.1, h: 1.07, fontSize: 15, valign: "middle" }); txt(s, n, { x: 8.95, y, w: 3.4, h: 1.07, fontSize: 15, bold: true, valign: "middle", color: C.accent1 }); }); }
{ const s = add("COUVERTURE", "Bilan", "Merci", "Questions probables : voir docs/DEMONSTRATION.md.");
  s.addText([{ text: "Données réelles, modèles comparés, score expliqué.", options: { breakLine: true, color: C.background1, fontSize: 24 } }, { text: "Avez-vous des questions ?", options: { breakLine: true } }, { text: "Application : douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app", options: { breakLine: true } }, { text: "Code source : github.com/douaekhlifa/stagepilot-ai" }], { placeholder: "body" }); }

(async () => { const out = path.join(__dirname, "Presentation_StagePilot_AI.pptx"); await pres.writeFile({ fileName: out }); await require(path.resolve(process.argv[2])).applyTheme(out, THEME); console.log(out); })();
