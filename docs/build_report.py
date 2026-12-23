"""Produit docs/Rapport_StagePilot_AI.pdf à partir des métriques enregistrées.

Usage : python docs/build_report.py      (les noms du groupe se modifient dans docs/groupe.txt)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from reportlab.lib.colors import HexColor, white  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, ListFlowable, ListItem,  # noqa: E402
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents  # noqa: E402

from models.selection import NAMES, reports, selected  # noqa: E402

DOCS, FIG = ROOT / "docs", ROOT / "docs/images"
NAVY, VIOLET, LAV, MUTED, LINE = map(HexColor, ("#101828", "#7557F6", "#EEEAFE", "#5B6478", "#DADAE6"))
for name, file in (("D", "Bricolage-600"), ("T", "Instrument-400"), ("TB", "Instrument-600")):
    pdfmetrics.registerFont(TTFont(name, str(DOCS / "fonts" / f"{file}.ttf")))
pdfmetrics.registerFontFamily("T", normal="T", bold="TB", italic="T", boldItalic="TB")
font_manager.fontManager.addfont(str(DOCS / "fonts/Instrument-400.ttf"))
plt.rcParams.update({"font.family": font_manager.FontProperties(fname=str(DOCS / "fonts/Instrument-400.ttf")).get_name(),
                     "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#DADAE6",
                     "text.color": "#101828", "axes.labelcolor": "#5B6478", "xtick.color": "#5B6478", "ytick.color": "#101828"})

stats = json.loads((ROOT / "data/processed/stats.json").read_text(encoding="utf-8"))
rep, best = reports(), selected()
intent = json.loads((ROOT / "evaluation/reports/intent.json").read_text(encoding="utf-8"))
GROUP = (DOCS / "groupe.txt").read_text(encoding="utf-8").strip().splitlines()
n = lambda v: f"{v:,}".replace(",", "\u00a0")
p = lambda v: f"{100 * v:.1f}".replace(".", ",") + "\u00a0%"
R = lambda k, split, m="f1": rep[k]["results"][split][m]

BODY = ParagraphStyle("body", fontName="T", fontSize=10.2, leading=15.2, textColor=NAVY, spaceAfter=7, alignment=TA_LEFT)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.6, leading=12, textColor=MUTED, spaceAfter=12)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=9, leading=12, spaceAfter=0)
HEAD = ParagraphStyle("head", parent=CELL, fontName="TB", textColor=white)
H1 = ParagraphStyle("h1", fontName="D", fontSize=19, leading=23, textColor=NAVY, spaceBefore=16, spaceAfter=9, keepWithNext=1)
H2 = ParagraphStyle("h2", fontName="D", fontSize=12.6, leading=16, textColor=NAVY, spaceBefore=9, spaceAfter=5, keepWithNext=1)


class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            key = f"h{id(f)}"
            self.canv.bookmarkPage(key)
            level = int(f.style.name[1]) - 1
            self.canv.addOutlineEntry(f.getPlainText(), key, level, level > 0)
            if level == 0:
                self.notify("TOCEntry", (0, f.getPlainText(), self.page, key))


def cover(c, doc):
    w, h = A4
    c.setFillColor(NAVY)
    c.rect(0, 0, w, h, fill=1, stroke=0)
    c.setStrokeColor(VIOLET)
    c.setFillColor(VIOLET)
    c.setLineWidth(5)
    c.setLineCap(1)
    c.setLineJoin(1)
    path = c.beginPath()
    pts = [(2.5, 16.2), (7.2, 20.4), (10, 18.1), (17.3, 24.6)]
    path.moveTo(pts[0][0] * cm, pts[0][1] * cm)
    for x, y in pts[1:]:
        path.lineTo(x * cm, y * cm)
    c.drawPath(path)
    c.circle(17.3 * cm, 24.6 * cm, 9, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("D", 40)
    c.drawString(2.4 * cm, 12.6 * cm, "StagePilot AI")
    c.setFont("T", 14.5)
    c.drawString(2.5 * cm, 11.5 * cm, "Un chatbot de recherche de stage par Deep Learning et NLP")
    c.setFont("T", 10.5)
    c.setFillColor(HexColor("#C5CAD8"))
    lines = ["Rapport technique", "Module Intelligence Artificielle Avancée, IDD S3",
             "École Supérieure de Technologie de Tétouan", "Dr Chaimae Ouazri", ""] + GROUP
    for i, line in enumerate(lines):
        c.drawString(2.5 * cm, 7.6 * cm - i * 17, line)


def page(c, doc):
    c.setFont("T", 8.5)
    c.setFillColor(MUTED)
    c.drawString(2.3 * cm, 1.3 * cm, "StagePilot AI, rapport technique")
    c.drawRightString(A4[0] - 2.3 * cm, 1.3 * cm, str(doc.page))


def table(rows, widths, bold_first=False):
    data = [[Paragraph(str(x), HEAD) for x in rows[0]]] + [
        [Paragraph(f"<b>{x}</b>" if bold_first and i == 0 else str(x), CELL) for i, x in enumerate(r)] for r in rows[1:]]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("LINEBELOW", (0, 1), (-1, -1), .5, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 7)]))
    return [t, Spacer(1, 10)]


def bullets(items):
    return ListFlowable([ListItem(Paragraph(i, BODY), leftIndent=13, bulletColor=VIOLET) for i in items], bulletType="bullet",
                        start="•", leftIndent=13, bulletFontSize=9)


def figure(path, width, caption):
    from PIL import Image as PI
    w, h = PI.open(path).size
    return KeepTogether([Image(str(path), width * cm, width * cm * h / w), Spacer(1, 4), Paragraph(caption, SMALL)])


def plots():
    classes = sorted(stats["classes"].items(), key=lambda kv: sum(kv[1].values()))
    fig, ax = plt.subplots(figsize=(7, 3.5))
    left = [0] * len(classes)
    for split, color, label in (("train", "#7557F6", "Entraînement"), ("val", "#B9ABF9", "Validation"), ("test", "#101828", "Test")):
        vals = [c[1][split] for c in classes]
        ax.barh([c[0] for c in classes], vals, left=left, color=color, label=label, height=.6, edgecolor="white", linewidth=1.2)
        left = [a + b for a, b in zip(left, vals)]
    ax.legend(frameon=False, ncols=3, loc="lower center", bbox_to_anchor=(.45, 1))
    fig.tight_layout()
    fig.savefig(FIG / "fig_classes.png", dpi=200)

    fig, ax = plt.subplots(figsize=(7, 3.1))
    for k, color in (("bilstm", "#7557F6"), ("transformer", "#0E9F8E"), ("e5_head", "#D9822B")):
        h = rep[k]["history"]
        ax.plot([x["epoch"] for x in h], [100 * x["val_f1"] for x in h], "o-", color=color, lw=2, ms=4.5, label=NAMES[k])
    ax.set(xlabel="Époque", ylabel="F1 macro de validation (%)")
    ax.grid(axis="y", color="#E9E9F1")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncols=3, loc="lower center", bbox_to_anchor=(.5, 1))
    fig.tight_layout()
    fig.savefig(FIG / "fig_history.png", dpi=200)

    labels, mat = rep[best]["labels"], rep[best]["results"]["test"]["confusion"]
    share = [[v / max(1, sum(r)) for v in r] for r in mat]
    fig, ax = plt.subplots(figsize=(7, 5.6))
    ax.imshow(share, cmap="Purples", vmin=0, vmax=1)
    ax.set_xticks(range(len(labels)), labels, rotation=42, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    for i, r in enumerate(mat):
        for j, v in enumerate(r):
            if v:
                ax.text(j, i, v, ha="center", va="center", fontsize=7.5, color="white" if share[i][j] > .5 else "#101828")
    ax.set(xlabel="Domaine prédit", ylabel="Domaine réel")
    fig.tight_layout()
    fig.savefig(FIG / "fig_confusion.png", dpi=200)
    plt.close("all")


def story():
    P = lambda t: Paragraph(t, BODY)
    e5, tf = R("e5_head", "test"), R("tfidf", "test")
    s = [NextPageTemplate("page"), PageBreak(), Paragraph("Sommaire", ParagraphStyle("toc", parent=H1, spaceBefore=0))]
    toc = TableOfContents(levelStyles=[ParagraphStyle("t", parent=BODY, fontSize=11, leading=21, spaceAfter=0)], dotsMinLevel=0)
    s += [toc, PageBreak()]

    s += [Paragraph("1. Introduction et problématique", H1),
          P("Trouver un stage demande de lire des dizaines d'annonces, de deviner si son profil convient et de savoir quoi apprendre pour être retenu. "
            "Les sites d'offres affichent des listes, mais expliquent rarement pourquoi une annonce convient à un étudiant."),
          P("<b>Problématique.</b> Comment comprendre automatiquement le contenu d'annonces de stage et les questions d'un étudiant, afin de produire des "
            "recommandations personnalisées et explicables ?"),
          P("StagePilot AI répond avec un chatbot en français, intégré à une application Streamlit. Le projet poursuit quatre objectifs :"),
          bullets(["entraîner et comparer des modèles LSTM et Transformer sur des annonces réelles ;",
                   "intégrer un modèle entraîné dans un chatbot qui comprend l'intention de l'étudiant ;",
                   "calculer une compatibilité reproductible, dont chaque point est justifié ;",
                   "présenter honnêtement les performances et les limites."])]

    s += [Paragraph("2. Présentation du dataset", H1),
          P("Les données viennent de Hugging Face : <b>datastax/linkedin_job_listings</b>. Il contient "
            f"{n(stats['raw_rows'])} annonces LinkedIn publiées en mars et avril 2024, avec 31 colonnes. Sa page ne précise pas de licence : "
            "l'usage reste académique."),
          Paragraph("Nettoyage", H2)]
    s += table([["Étape", "Annonces"], ["Dataset d'origine", n(stats["raw_rows"])],
                ["Description d'au moins 200 caractères", n(stats["after_length_filter"])],
                ["Suppression des descriptions identiques", n(stats["after_deduplication"])],
                ["Annonces étiquetées, hors stages", n(stats["weakly_labeled"])],
                ["Corpus limité à 2 500 annonces par domaine", n(stats["corpus"])],
                ["Stages réels conservés pour le catalogue", n(stats["internships"])]], [11.5, 4.5])
    s += [Paragraph("Étiquettes", H2),
          P("Le dataset ne fournit pas de domaine. Nous utilisons une <b>supervision faible</b> : des règles appliquées à l'intitulé attribuent l'un des "
            "12 domaines, et les cas ambigus sont écartés. Le modèle ne voit que la description. Trois précautions limitent la fuite d'information :"),
          bullets(["l'intitulé exact est retiré de la description ;", "une même entreprise n'apparaît que dans un seul jeu ;",
                   "les stages sont exclus de l'entraînement et forment un second jeu de test, plus difficile."]),
          figure(FIG / "fig_classes.png", 15.2, f"Figure 1. Répartition des {n(stats['corpus'])} annonces du corpus. « Design &amp; création » est la classe la plus rare.")]

    s += [Paragraph("3. Prétraitement des données", H1)]
    s += table([["Étape", "Traitement"],
                ["Nettoyage", "Suppression des balises HTML, des URL et des adresses e-mail"],
                ["Normalisation", "Minuscules, accents retirés, apostrophes unifiées"],
                ["Tokenisation", "Mots, avec conservation de « c++ », « c# », « .net » et « node.js » ; nombres remplacés par &lt;num&gt;"],
                ["Vocabulaire", f"{n(rep['bilstm']['vocabulary'])} mots les plus fréquents, appris sur l'entraînement seul"],
                ["Encodage", "Un identifiant par mot, &lt;unk&gt; pour les mots inconnus"],
                ["Padding", "Séquences de 200 jetons au maximum, masquées dans l'attention"]], [3.6, 12.4], True)
    s += [P("Les compétences sont extraites avec un référentiel bilingue de 126 entrées. Cette étape est une recherche par motifs et n'est pas présentée comme du Deep Learning.")]

    s += [Paragraph("4. Architecture des modèles", H1)]
    s += table([["Modèle", "Architecture", "Paramètres"],
                ["TF-IDF", "Régression logistique sur 20 000 termes. Référence sans Deep Learning.", "–"],
                ["BiLSTM", "Embedding 128, LSTM bidirectionnel 2 × 128, attention additive, couche linéaire.", n(rep["bilstm"]["parameters"])],
                ["Transformer", "Embedding 128 et positions apprises, 2 couches, 4 têtes, moyenne masquée.", n(rep["transformer"]["parameters"])],
                ["E5 + tête", "Transformer multilingue pré-entraîné et gelé, suivi d'une tête neuronale entraînée ici.",
                 n(rep["e5_head"]["parameters"]) + " entraînés"]], [2.8, 9.9, 3.3], True)
    s += [Paragraph("Modèle choisi : BiLSTM + attention", H2),
          bullets(["<b>Embedding.</b> Chaque mot devient un vecteur de 128 valeurs, appris pendant l'entraînement.",
                   "<b>LSTM bidirectionnel.</b> Un LSTM garde une mémoire du texte et décide, avec ses portes, ce qu'il retient ou oublie. Deux LSTM lisent l'annonce, l'un de gauche à droite, "
                   "l'autre de droite à gauche. Chaque mot reçoit ainsi un vecteur de 256 valeurs qui dépend de son contexte.",
                   "<b>Attention.</b> Une couche donne un poids à chaque mot. La somme pondérée résume l'annonce en un seul vecteur.",
                   "<b>Classification.</b> Une couche linéaire et un softmax donnent une probabilité pour chacun des 12 domaines."]),
          P("Le Transformer remplace la lecture mot après mot par une auto-attention : chaque mot est comparé directement à tous les autres."),
          Paragraph("Modèle pré-entraîné utilisé", H2),
          P("<b>intfloat/multilingual-e5-small</b> (Hugging Face, licence MIT) transforme un texte français ou anglais en vecteur de 384 valeurs. Nous utilisons sa conversion ONNX int8, "
            "<b>Xenova/multilingual-e5-small</b>. Ses poids ne sont pas modifiés : seules les têtes de classification sont entraînées ici.")]

    s += [Paragraph("5. Entraînement et paramètres", H1)]
    hist = lambda k: (max(rep[k]["history"], key=lambda x: x["val_f1"])["epoch"], len(rep[k]["history"]))
    lr = lambda k: str(rep[k]["config"]["lr"]).replace(".", ",")
    drop = lambda k: str(rep[k]["config"]["params"]["dropout"]).replace(".", ",")
    s += table([["Paramètre", "BiLSTM", "Transformer", "E5 + tête"],
                ["Optimiseur", "AdamW", "AdamW", "AdamW"],
                ["Taux d'apprentissage", lr("bilstm") + ", OneCycle", lr("transformer") + ", OneCycle", "0,001, constant"],
                ["Décroissance des poids", "0,01", "0,01", "0,05"], ["Taille de lot", "64", "64", "128"],
                ["Dropout", drop("bilstm"), drop("transformer"), "0,2 et 0,3"],
                ["Époques maximales", rep["bilstm"]["config"]["epochs"], rep["transformer"]["config"]["epochs"], "40"],
                ["Arrêt anticipé", "après 2 époques sans progrès", "après 2 époques sans progrès", "après 6 époques sans progrès"],
                ["Époque retenue", *("{} sur {} effectuées".format(*hist(k)) for k in ("bilstm", "transformer", "e5_head"))]], [4, 4, 4, 4], True)
    s += [P(f"Le corpus est découpé en {n(stats['splits']['train'])} annonces d'entraînement, {n(stats['splits']['val'])} de validation et {n(stats['splits']['test'])} de test."),
          P("La perte est une entropie croisée, avec un lissage des étiquettes de 0,05 et un poids plus élevé pour les classes rares. L'arrêt anticipé suit le F1 macro de validation, "
            "ce qui limite le surapprentissage. La graine est fixée à 42. Tout a été entraîné sur 4 cœurs, sans GPU : environ "
            f"{round(sum(x['seconds'] for x in rep['bilstm']['history']) / 60)} minutes pour le BiLSTM et {round(sum(x['seconds'] for x in rep['transformer']['history']) / 60)} pour le Transformer."),
          figure(FIG / "fig_history.png", 15, "Figure 2. F1 macro de validation à chaque époque.")]

    s += [Paragraph("6. Résultats et évaluation", H1), Paragraph("Classification du domaine", H2)]
    rows = [["Modèle", "Accuracy", "Précision", "Rappel", "F1 macro", "F1 sur les stages"]]
    for k in ("tfidf", "bilstm", "transformer", "e5_head"):
        rows.append([NAMES[k], *(p(R(k, "test", m)) for m in ("accuracy", "precision", "recall", "f1")), p(R(k, "internships"))])
    s += table(rows, [5.2, 2.1, 2.1, 2.1, 2.1, 2.4], True)
    order = sorted(("bilstm", "transformer", "e5_head"), key=lambda k: -R(k, "test"))
    s += [P(f"Précision, rappel et F1 sont des moyennes macro sur les {n(rep[best]['results']['test']['support'])} annonces de test. La dernière colonne porte sur "
            f"{n(rep[best]['results']['internships']['support'])} stages jamais vus."),
          P(f"Parmi les modèles profonds, <b>{NAMES[best]}</b> est retenu sur la validation et atteint {p(R(best, 'test'))} de F1 sur le test. "
            + (f"La référence TF-IDF obtient {p(tf)}, soit davantage que tous les réseaux. " if tf > R(order[0], "test") else
               f"La référence TF-IDF obtient {p(tf)}. ")
            + "Le domaine d'une annonce dépend beaucoup de mots clés, ce qui favorise un modèle linéaire, et un corpus de moins de 20 000 exemples reste modeste "
              "pour un réseau entraîné depuis zéro."),
          P(f"Le BiLSTM ({p(R('bilstm', 'test'))}) et le Transformer entraîné depuis zéro ({p(R('transformer', 'test'))}) confirment ce point. Les scores baissent sur les stages, "
            "dont les annonces ont sans doute un contenu plus général."),
          P(f"E5 avec une tête neuronale obtient {p(e5)}. Ses embeddings sont gelés et n'ont pas été adaptés à cette tâche. Nous le conservons pour un usage précis : classer les "
            "annonces collées en français, que les modèles entraînés sur l'anglais ne savent pas lire."),
          figure(FIG / "fig_confusion.png", 13.6, f"Figure 3. Matrice de confusion sur le test, {NAMES[best]}.")]
    per = sorted(rep[best]["results"]["test"]["per_class"].items(), key=lambda kv: kv[1]["f1"])
    s += [P(f"Le domaine le mieux reconnu est « {per[-1][0].replace('&', '&amp;')} » (F1 de {p(per[-1][1]['f1'])}). Le plus difficile est « {per[0][0].replace('&', '&amp;')} » "
            f"({p(per[0][1]['f1'])}).")]

    s += [Paragraph("7. Chatbot", H1),
          P(f"Le chatbot reconnaît {len(intent['labels'])} intentions : chercher un stage, connaître ses écarts, améliorer son CV, préparer un entretien, etc. Aucun dataset public "
            f"français ne couvre ce sujet. Nous avons donc <b>rédigé un corpus</b> de {intent['sizes']['train'] + intent['sizes']['val']} phrases, puis un test séparé de "
            f"{intent['sizes']['test']} phrases.")]
    names = {"bilstm": "BiLSTM + attention", "transformer": "Transformer de zéro", "e5_head": "E5 + tête neuronale"}
    s += table([["Modèle", "Accuracy", "Précision", "Rappel", "F1 macro"]] + [
        [names[k], *(p(v["results"]["test"][m]) for m in ("accuracy", "precision", "recall", "f1"))] for k, v in intent["models"].items()],
        [6, 2.5, 2.5, 2.5, 2.5], True)
    s += [P(f"Avec si peu de phrases, l'apprentissage par transfert est nettement supérieur. Le modèle « {names[intent['selected']]} » est intégré au chatbot."),
          P("<b>Effet du processeur.</b> E5 est compressé en int8. Ses calculs varient légèrement selon la machine : l'exactitude de 77,2 % mesurée sur notre serveur devient 74,3 % sur un PC "
            "équipé d'un Core i5-8350U. La documentation d'ONNX Runtime décrit une saturation possible sur les processeurs x64 sans instructions VNNI, ce qui est l'explication la plus probable."),
          CondPageBreak(3 * cm), Paragraph("De la question à la réponse", H2),
          bullets(["le modèle donne une intention et une confiance ; sous 42 %, l'assistant lance une recherche si le message cite une compétence, un domaine ou une ville, sinon il demande une précision ;",
                   "les compétences, le domaine, la ville et l'offre citée sont extraits du message ;",
                   "la réponse est composée avec le catalogue, le profil et les candidatures de l'étudiant."]),
          P("<b>Pourquoi ce n'est pas un chatbot à règles.</b> L'intention est prédite par un réseau de neurones entraîné, y compris pour des phrases absentes du corpus. "
            "Les règles ne servent qu'à repérer les détails du message, comme la ville, et à traiter les cas de faible confiance. Les offres sont ensuite trouvées par similarité entre embeddings et classées avec le domaine prédit par le BiLSTM."),
          P("Le texte final est assemblé par le programme à partir des données calculées. Nous n'utilisons pas de modèle génératif : l'assistant ne peut donc pas inventer une offre, "
            "mais ses formulations sont moins variées.")]

    s += [Paragraph("8. Moteur de recommandation", H1), P("Quatre calculs restent séparés, pour distinguer ce qui relève du Deep Learning de ce qui n'en relève pas.")]
    s += table([["Étape", "Technique", "Deep Learning"], ["1. Domaine", NAMES[best], "Oui, entraîné ici"],
                ["2. Similarité", "Cosinus entre embeddings multilingual-e5-small", "Oui, pré-entraîné"],
                ["3. Compatibilité", "Compétences 45 %, formation 20 %, expérience 15 %, préférences 10 %, localisation 10 %", "Non, formule explicable"],
                ["4. Classement", "0,70 × compatibilité + 0,20 × similarité + 0,10 × domaine visé, puis coefficient de fiabilité", "Non"]], [3.2, 9.1, 3.7], True)
    s += [P("Aucun score n'est aléatoire : un test automatique vérifie qu'un même profil donne toujours le même résultat. Les poids sont des choix de conception, pas des valeurs apprises.")]

    s += [Paragraph("9. Présentation de l'interface", H1),
          P("L'interface est développée avec Streamlit et comprend douze pages : tableau de bord, recherche, analyse d'une offre, assistant, compatibilité, écarts, parcours, simulateur d'entretien, candidatures, profil, "
            "CV et modèles. Les données de chaque compte sont conservées dans SQLite. L'application est publiée sur Streamlit Community Cloud, où cette base est effacée à chaque redémarrage du serveur.")]
    for file, caption in (("analyse.png", "Figure 4. Page Compatibilité. La largeur d'un segment est le poids du critère, la partie remplie est le résultat."),
                          ("assistant.png", "Figure 5. Assistant. L'intention détectée et sa confiance sont affichées sous chaque réponse."),
                          ("ecarts.png", "Figure 6. Écarts de compétences entre le profil et l'annonce.")):
        s.append(figure(FIG / file, 14.2, caption))
    s += [Paragraph("Tests", H2),
          P("Les tests automatiques couvrent le prétraitement, l'extraction de CV, la base de données, le score, les modèles sauvegardés, le chatbot et les parcours dans l'interface.")]

    s += [Paragraph("10. Limites et perspectives", H1),
          bullets(["<b>Étiquettes faibles.</b> Les métriques mesurent l'accord avec nos règles. Une annotation humaine d'un échantillon donnerait une mesure plus sûre.",
                   "<b>Données américaines et archivées.</b> Les annonces, en anglais, datent de 2024. Une collecte d'offres marocaines rendrait l'outil directement utile.",
                   "<b>Annonces en français.</b> Le classifieur est entraîné en anglais. Le transfert vers le français passe par E5 et n'a pas été mesuré sur un corpus dédié.",
                   "<b>Corpus d'intentions réduit.</b> De vraies conversations d'étudiants amélioreraient la compréhension.",
                   "<b>Poids choisis à la main.</b> Ils pourraient être appris à partir de retours d'étudiants ou de recruteurs.",
                   f"<b>Durée souvent absente.</b> Seules {stats['internships_with_duration']} annonces sur {n(stats['internships'])} l'indiquent."]),
          Paragraph("11. Conclusion", H1),
          P("StagePilot AI couvre toute la chaîne : données réelles, prétraitement, modèles LSTM et Transformer, évaluation, chatbot et application. Le projet montre qu'un modèle simple peut "
            "égaler ou dépasser un réseau profond quand les mots clés suffisent, et que l'apprentissage par transfert devient décisif quand les données manquent."),
          CondPageBreak(6 * cm), Paragraph("Références", H1),
          bullets(["DataStax, <i>linkedin_job_listings</i>, Hugging Face. huggingface.co/datasets/datastax/linkedin_job_listings",
                   "Hochreiter S. et Schmidhuber J., <i>Long Short-Term Memory</i>, Neural Computation, 1997.",
                   "Vaswani A. et al., <i>Attention Is All You Need</i>, NeurIPS, 2017.",
                   "Wang L. et al., <i>Multilingual E5 Text Embeddings: A Technical Report</i>, 2024.",
                   "Modèle <i>intfloat/multilingual-e5-small</i>, licence MIT. huggingface.co/intfloat/multilingual-e5-small",
                   "Conversion ONNX du modèle. huggingface.co/Xenova/multilingual-e5-small",
                   "Documentation de PyTorch, scikit-learn, ONNX Runtime et Streamlit."]),
          Paragraph("Liens du projet", H1),
          P("<b>Application en ligne.</b> douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app, déployée sur Streamlit Community Cloud."),
          P("<b>Code source.</b> Le code, les modèles entraînés et le notebook sont publics : github.com/douaekhlifa/stagepilot-ai. Les textes complets des annonces n'y figurent pas, car le dataset ne déclare "
            "aucune licence ; <b>data/build_dataset.py</b> les télécharge et recrée le corpus.")]
    return s


def main():
    plots()
    target = DOCS / "Rapport_StagePilot_AI.pdf"
    doc = Doc(str(target), pagesize=A4, title="StagePilot AI, rapport technique", author=", ".join(GROUP).removeprefix("Réalisé par : "), lang="fr")
    frame = Frame(2.3 * cm, 2.1 * cm, A4[0] - 4.6 * cm, A4[1] - 4.2 * cm, 0, 0, 0, 0)
    doc.addPageTemplates([PageTemplate("cover", [frame], onPage=cover), PageTemplate("page", [frame], onPage=page)])
    doc.multiBuild([Spacer(1, 1)] + story())
    print(target)


if __name__ == "__main__":
    main()
