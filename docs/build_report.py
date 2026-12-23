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

from chatbot.assistant import INTENT_LABELS  # noqa: E402
from models.selection import NAMES, reports, selected  # noqa: E402

DOCS, FIG = ROOT / "docs", ROOT / "docs/images"
NAVY, VIOLET, LAV, MUTED, LINE, BLUE = map(HexColor, ("#101828", "#7557F6", "#EEEAFE", "#5B6478", "#DADAE6", "#1F3F95"))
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
GROUP = (DOCS / "groupe.txt").read_text(encoding="utf-8").strip().removeprefix("Réalisé par : ").split(" et ")
ABLATION = {(r["model"], r["tokens"]): r["results"] for r in
            json.loads((ROOT / "evaluation/reports/ablation_longueur.json").read_text(encoding="utf-8"))}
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
            if f.getPlainText() != "Abstract":
                self.notify("TOCEntry", (level, f.getPlainText(), self.page, key))


def cover(c, doc):
    w, h = A4
    mid = w / 2
    c.setStrokeColor(BLUE)
    c.setLineWidth(1.2)
    c.rect(1.2 * cm, 1.2 * cm, w - 2.4 * cm, h - 2.4 * cm, fill=0, stroke=1)
    c.drawImage(str(FIG / "logo_est_tetouan.png"), mid - 5.6 * cm, h - 6.0 * cm, 11.2 * cm, 11.2 * cm * 512 / 1600, mask="auto")

    def center(text, y, font="T", size=12, color=NAVY):
        c.setFont(font, size)
        c.setFillColor(color)
        c.drawCentredString(mid, y * cm, text)

    center("Filière IDD, semestre 3", 21.9, size=12.5, color=MUTED)
    center("Module : Intelligence Artificielle Avancée", 21.1, size=12.5, color=MUTED)
    center("Rapport technique de mini-projet", 18.9, "TB", 15, BLUE)
    c.setFillColor(BLUE)
    c.rect(2.6 * cm, 13.1 * cm, w - 5.2 * cm, 4.7 * cm, fill=1, stroke=0)
    center("StagePilot AI", 15.75, "D", 36, white)
    center("Chatbot intelligent de recherche de stage", 14.7, size=14, color=white)
    center("avec Deep Learning et Streamlit", 14.0, size=14, color=white)
    for x, label, names in ((2.9, "Réalisé par", GROUP), (12.2, "Encadré par", ["Dr Chaimae Ouazri"])):
        c.setFont("T", 11)
        c.setFillColor(MUTED)
        c.drawString(x * cm, 9.7 * cm, label)
        c.setFont("TB", 13.5)
        c.setFillColor(NAVY)
        for i, name in enumerate(names):
            c.drawString(x * cm, (8.9 - .8 * i) * cm, name)
    center("Année universitaire 2026-2027", 3.0, size=12, color=MUTED)


def page(c, doc):
    c.setFont("T", 8.5)
    c.setFillColor(MUTED)
    c.drawString(2.3 * cm, 1.3 * cm, "StagePilot AI, rapport technique")
    c.drawRightString(A4[0] - 2.3 * cm, 1.3 * cm, str(doc.page))


def nbsp(t):
    """Espaces insécables devant % et à l'intérieur des guillemets français."""
    return str(t).replace(" %", "\u00a0%").replace("« ", "«\u00a0").replace(" »", "\u00a0»").replace(" :", "\u00a0:")


def table(rows, widths, bold_first=False):
    data = [[Paragraph(str(x), HEAD) for x in rows[0]]] + [
        [Paragraph(nbsp(f"<b>{x}</b>" if bold_first and i == 0 else x), CELL) for i, x in enumerate(r)] for r in rows[1:]]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("LINEBELOW", (0, 1), (-1, -1), .5, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 7)]))
    return [KeepTogether([t]) if len(rows) < 18 else t, Spacer(1, 10)]


def bullets(items):
    return ListFlowable([ListItem(Paragraph(nbsp(i), BODY), leftIndent=13, bulletColor=VIOLET) for i in items], bulletType="bullet",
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


def shot(name, caption, width=14.6):
    return figure(FIG / "rapport" / f"{name}.jpg", width, caption)


def formula(name):
    from PIL import Image as PI
    path = FIG / "rapport" / f"formule_{name}.png"
    w, h = PI.open(path).size
    return [Image(str(path), w / 300 * 72, h / 300 * 72, hAlign="CENTER"), Spacer(1, 9)]


FORMULAS = {
    "lstm": [r"$f_t=\sigma(W_f\,[h_{t-1},x_t]+b_f)$", r"$i_t=\sigma(W_i\,[h_{t-1},x_t]+b_i)$", r"$o_t=\sigma(W_o\,[h_{t-1},x_t]+b_o)$",
             r"$c_t=f_t\odot c_{t-1}+i_t\odot\tanh(W_c\,[h_{t-1},x_t]+b_c)$", r"$h_t=o_t\odot\tanh(c_t)$"],
    "attention": [r"$\alpha_t=\frac{\exp(w^\top h_t+b)}{\sum_k\exp(w^\top h_k+b)}\qquad v=\sum_t\alpha_t\,h_t\qquad p=\mathrm{softmax}(W\,v+b)$"],
    "transformer": [r"$\mathrm{Attention}(Q,K,V)=\mathrm{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V$"],
    "metriques": [r"$\mathrm{Pr\'ecision}=\frac{VP}{VP+FP}\qquad\mathrm{Rappel}=\frac{VP}{VP+FN}\qquad F_1=\frac{2\cdot\mathrm{Pr\'ecision}\cdot\mathrm{Rappel}}{\mathrm{Pr\'ecision}+\mathrm{Rappel}}$"],
}


def boxes(path, size, items, arrows):
    """Schéma simple. items : (x, y, largeur, hauteur, texte, style) ; arrows : (x1, y1, x2, y2)."""
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=size)
    look = {"data": ("#F3F1FD", "#101828"), "model": ("#7557F6", "white"), "step": ("white", "#101828"), "out": ("#101828", "white")}
    for x, y, w, h, text, kind in items:
        fill, ink = look[kind]
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=.08", fc=fill, ec="#B9ABF9" if kind in ("data", "step") else fill, lw=1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=ink, fontsize=8.6, linespacing=1.35)
    for x1, y1, x2, y2 in arrows:
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color="#5B6478", lw=1.1, shrinkA=0, shrinkB=0))
    ax.set_xlim(0, size[0])
    ax.set_ylim(0, size[1])
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(path, dpi=220)
    plt.close(fig)


def extra_plots():
    out = FIG / "rapport"
    out.mkdir(exist_ok=True)
    for name, lines in FORMULAS.items():
        fig = plt.figure(figsize=(6.4, .34 * len(lines) if len(lines) > 1 else .55))
        for i, line in enumerate(lines):
            fig.text(.5, 1 - (i + .5) / len(lines), line, ha="center", va="center", fontsize=11, math_fontfamily="cm")
        fig.savefig(out / f"formule_{name}.png", dpi=300)
        plt.close(fig)

    corpus = ROOT / "data/processed/domain_corpus.parquet"
    if corpus.exists():   # absent du dépôt public : la figure déjà produite est alors réutilisée
        import pandas as pd
        from preprocessing.text import tokenize
        lengths = pd.read_parquet(corpus, columns=["text"]).text.map(lambda t: len(tokenize(t)))
        fig, ax = plt.subplots(figsize=(7, 2.6))
        ax.hist(lengths, bins=range(0, 661, 20), color="#B9ABF9", edgecolor="white", linewidth=.8)
        ax.axvline(200, color="#7557F6", lw=1.8)
        ax.text(192, ax.get_ylim()[1] * .9, "limite de lecture\ndes réseaux : 200", color="#5638D8", ha="right", va="top")
        ax.set(xlabel="Nombre de jetons par annonce", ylabel="Annonces")
        fig.tight_layout()
        fig.savefig(out / "fig_longueurs.png", dpi=200)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 2.7))
    for k, color in (("bilstm", "#7557F6"), ("transformer", "#0E9F8E"), ("e5_head", "#D9822B")):
        h = rep[k]["history"]
        ax.plot([x["epoch"] for x in h], [x["train_loss"] for x in h], "o-", color=color, lw=2, ms=4.5, label=NAMES[k])
    ax.set(xlabel="Époque", ylabel="Perte d'entraînement")
    ax.grid(axis="y", color="#E9E9F1")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncols=3, loc="lower center", bbox_to_anchor=(.5, 1))
    fig.tight_layout()
    fig.savefig(out / "fig_perte.png", dpi=200)
    plt.close(fig)

    boxes(out / "schema_global.png", (7, 3.5), [
        (.1, 2.6, 1.45, .7, "Hugging Face\n123 849 annonces", "data"), (1.95, 2.6, 1.4, .7, "Nettoyage et\nétiquetage", "step"),
        (3.75, 2.6, 1.35, .7, "Corpus\n24 796 annonces", "data"), (5.5, 2.6, 1.4, .7, "Classifieur\nde domaine", "model"),
        (.1, 1.4, 1.45, .7, "Corpus d'intentions\n556 phrases", "data"), (1.95, 1.4, 1.4, .7, "Classifieur\nd'intentions", "model"),
        (3.75, 1.4, 1.35, .7, "Catalogue\n1 470 stages", "data"), (5.5, 1.4, 1.4, .7, "Embeddings E5", "model"),
        (5.5, .2, 1.4, .7, "Profil et CV\nde l'étudiant", "data"), (1.95, .2, 1.4, .7, "Chatbot", "out"),
        (3.75, .2, 1.35, .7, "Score et\nclassement", "step"), (.1, .2, 1.45, .7, "Interface\nStreamlit", "out")],
        [(1.55, 2.95, 1.95, 2.95), (3.35, 2.95, 3.75, 2.95), (5.1, 2.95, 5.5, 2.95), (5.9, 2.6, 4.75, 2.1), (1.55, 1.75, 1.95, 1.75),
         (2.65, 1.4, 2.65, .9), (4.42, 1.4, 4.42, .9), (5.5, 1.5, 4.95, .9), (3.75, .55, 3.35, .55), (5.5, .55, 5.1, .55), (1.95, .55, 1.55, .55)])
    boxes(out / "schema_bilstm.png", (7, 1.55), [
        (.05, .4, 1.0, .75, "200 mots\nau maximum", "data"), (1.35, .4, 1.0, .75, "Embedding\n128", "step"),
        (2.65, .82, 1.25, .55, "LSTM gauche-droite\n128", "model"), (2.65, .18, 1.25, .55, "LSTM droite-gauche\n128", "model"),
        (4.2, .4, 1.05, .75, "Attention\nvecteur de 256", "model"), (5.55, .4, 1.4, .75, "Linéaire + softmax\n12 domaines", "out")],
        [(1.05, .775, 1.35, .775), (2.35, .85, 2.65, 1.08), (2.35, .7, 2.65, .47), (3.9, 1.08, 4.2, .85), (3.9, .47, 4.2, .7), (5.25, .775, 5.55, .775)])
    boxes(out / "schema_chatbot.png", (7, 2.75), [
        (.05, 1.85, 1.35, .7, "Message\nde l'étudiant", "data"), (1.75, 1.85, 1.4, .7, "Embedding E5\n384 valeurs", "model"),
        (3.5, 1.85, 1.5, .7, "Tête neuronale\n15 intentions", "model"), (5.4, 1.85, 1.5, .7, "Confiance d'au\nmoins 42 % ?", "step"),
        (.05, .25, 1.35, .7, "Réponse et\nactions", "out"), (1.75, .25, 1.4, .7, "Texte assemblé avec\nles données", "step"),
        (3.5, .25, 1.5, .7, "Catalogue, profil,\nscores", "data"), (5.4, .25, 1.5, .7, "Détails extraits :\nville, compétence…", "step")],
        [(1.4, 2.2, 1.75, 2.2), (3.15, 2.2, 3.5, 2.2), (5.0, 2.2, 5.4, 2.2), (6.15, 1.85, 6.15, .95), (5.4, .6, 5.0, .6), (3.5, .6, 3.15, .6), (1.75, .6, 1.4, .6)])


def story():
    P = lambda t: Paragraph(nbsp(t), BODY)
    B = lambda *items: bullets(list(items))
    S = lambda t: Paragraph(t, H1)
    H = lambda t: Paragraph(t, H2)
    esc = lambda t: t.replace("&", "&amp;")
    amp = lambda d: esc(d)
    e5, tf, bl = R("e5_head", "test"), R("tfidf", "test"), R("bilstm", "test")
    n_train, n_val, n_test = (stats["splits"][k] for k in ("train", "val", "test"))
    names = {"bilstm": "BiLSTM + attention", "transformer": "Transformer de zéro", "e5_head": "E5 + tête neuronale"}
    ab = lambda m, t, split, k="f1": ABLATION[(m, t)][split][k]
    front = ParagraphStyle("front", parent=H1, spaceBefore=0)

    s = [NextPageTemplate("page"), PageBreak(), Paragraph("Résumé", front),
         P("Un étudiant qui cherche un stage lit des dizaines d'annonces sans savoir lesquelles correspondent à son profil. <b>StagePilot AI</b> est un chatbot en français, "
           "intégré à une application Streamlit, qui comprend ses questions, lui propose des stages et explique chaque recommandation."),
         P(f"Le projet part de {n(stats['raw_rows'])} annonces LinkedIn publiées sur Hugging Face. Après nettoyage, un corpus de {n(stats['corpus'])} annonces sert à entraîner des modèles "
           f"qui reconnaissent le domaine d'une offre parmi 12. Nous comparons une référence TF-IDF, un BiLSTM avec attention, un Transformer entraîné depuis zéro et un modèle "
           f"multilingue pré-entraîné. Le BiLSTM est le meilleur réseau, avec {p(bl)} de F1 macro sur le test. Un second modèle reconnaît l'intention des messages parmi 15, avec "
           f"{p(intent['models'][intent['selected']]['results']['test']['f1'])} de F1 macro."),
         P(f"Le catalogue contient {n(stats['internships'])} stages réels. L'application est publiée en ligne et le code est public."),
         P("<b>Mots-clés :</b> chatbot, traitement automatique du langage, LSTM bidirectionnel, Transformer, apprentissage par transfert, recommandation explicable, Streamlit."),
         Spacer(1, 8), Paragraph("Abstract", H1),
         P(f"StagePilot AI is a French-speaking chatbot that helps students find internships and explains every recommendation. It is built on {n(stats['raw_rows'])} real LinkedIn postings from "
           f"Hugging Face. We compare a TF-IDF baseline, a BiLSTM with attention, a Transformer trained from scratch and a pre-trained multilingual encoder on a 12-class domain "
           f"classification task. The BiLSTM is the best neural model (macro F1 of {100 * bl:.1f}%). A second classifier detects 15 user intents. The application is deployed with Streamlit."),
         PageBreak(), Paragraph("Sommaire", ParagraphStyle("toc", parent=front))]
    toc = TableOfContents(levelStyles=[ParagraphStyle("t", parent=BODY, fontName="TB", fontSize=10, leading=15, spaceAfter=0, spaceBefore=4),
                                       ParagraphStyle("t2", parent=BODY, fontSize=9.2, leading=13, spaceAfter=0, leftIndent=14, textColor=MUTED)], dotsMinLevel=0)
    s += [toc, PageBreak()]

    # 1 -----------------------------------------------------------------------------------------------------------
    s += [S("1. Introduction et problématique"), H("1.1 Contexte"),
          P("Le stage est une étape obligatoire de nombreuses formations. Pour en trouver un, l'étudiant consulte des sites qui affichent de longues listes d'annonces. Il doit ensuite "
            "deviner lui-même si son profil convient, quelles compétences lui manquent et par où commencer pour les acquérir."),
          P("Les filtres par mots clés aident peu. Une recherche « créer des visuels pour une marque » ne trouve pas une annonce intitulée <i>Graphic Artist Intern</i>, alors que le sens est "
            "le même. De plus, ces sites expliquent rarement pourquoi une annonce est proposée."),
          H("1.2 Problématique"),
          P("<b>Comment comprendre automatiquement le contenu d'annonces de stage et les questions d'un étudiant, afin de produire des recommandations personnalisées et explicables ?</b>"),
          P("Cette question se divise en trois difficultés :"),
          B("comprendre une annonce longue, peu structurée et rédigée en anglais ;", "comprendre une question courte, formulée librement en français ;",
            "justifier un résultat, au lieu d'afficher un score sans explication."),
          H("1.3 Objectifs"),
          B("entraîner et comparer des modèles LSTM et Transformer sur des annonces réelles ;", "intégrer un modèle entraîné dans un chatbot qui comprend l'intention de l'étudiant ;",
            "calculer une compatibilité reproductible, dont chaque point est justifié ;", "publier une application utilisable en ligne ;", "présenter honnêtement les performances et les limites."),
          H("1.4 Vue d'ensemble de la solution"),
          P("La figure 1 résume le système. Les blocs violets sont des modèles de Deep Learning. Le score de compatibilité, lui, est une formule explicite."),
          figure(FIG / "rapport/schema_global.png", 15.4, "Figure 1. Des données brutes à l'interface.")]

    # 2 -----------------------------------------------------------------------------------------------------------
    s += [S("2. Présentation du dataset"), H("2.1 Source"),
          P("Les données viennent de Hugging Face : <b>datastax/linkedin_job_listings</b>. Ce dataset regroupe des offres d'emploi et de stage publiées sur LinkedIn.")]
    s += table([["Élément", "Valeur"], ["Adresse", "huggingface.co/datasets/datastax/linkedin_job_listings"], ["Volume", f"{n(stats['raw_rows'])} annonces, 31 colonnes"],
                ["Période", "24 mars au 20 avril 2024"], ["Langue", "Anglais, pour l'essentiel"], ["Format", "Parquet, environ 240 Mo"],
                ["Licence", "Non précisée sur la page. L'usage reste donc académique."]], [3.6, 12.4], True)
    s += [P("Nous l'avons choisi pour trois raisons : il contient de vraies annonces, son volume permet d'entraîner un réseau, et il comprend des stages en nombre suffisant pour alimenter l'application."),
          H("2.2 Colonnes utilisées")]
    s += table([["Colonne", "Usage dans le projet"], ["title", "Affichage, et étiquetage du domaine"], ["description", "Entrée des modèles ; extraction des compétences, de la durée et du niveau"],
                ["company_name", "Affichage, et découpage des jeux par entreprise"], ["location, remote_allowed", "Filtres et critère de localisation"],
                ["formatted_work_type", "Type de contrat"], ["listed_time, job_posting_url", "Date de publication et lien d'origine"]], [5, 11], True)
    s += [P("La colonne <b>skills_desc</b> est vide à 98 %. Les compétences sont donc extraites du texte de la description."), H("2.3 Nettoyage")]
    s += table([["Étape", "Annonces restantes"], ["Dataset d'origine", n(stats["raw_rows"])], ["Description d'au moins 200 caractères", n(stats["after_length_filter"])],
                ["Suppression des descriptions identiques", n(stats["after_deduplication"])], ["Annonces étiquetées par les règles, hors stages", n(stats["weakly_labeled"])],
                ["Corpus limité à 2 500 annonces par domaine", n(stats["corpus"])]], [11.5, 4.5])
    s += [P(f"La déduplication retire {n(stats['after_length_filter'] - stats['after_deduplication'])} annonces dont la description est déjà présente. La limite de 2 500 annonces par domaine évite que les domaines "
            "les plus fréquents dominent l'apprentissage."),
          H("2.4 Étiquetage des domaines"),
          P("Le dataset ne fournit pas de domaine. Une annotation manuelle de milliers d'annonces était hors de portée. Nous utilisons donc une <b>supervision faible</b> : des règles appliquées "
            "à l'intitulé attribuent l'un des 12 domaines. Si l'intitulé correspond à plusieurs domaines, l'annonce est écartée.")]
    from preprocessing.labeling import label_title
    titles = ["Territory Sales Representative", "Clinical Imaging Specialist", "Platform DevOps Engineer SME", "Marketing Data Analyst"]
    s += table([["Intitulé", "Domaine attribué"]] + [[t, amp(label_title(t)) if label_title(t) else "Aucun : deux domaines possibles, annonce écartée"] for t in titles], [8, 8])
    s += [P("Le risque est que le modèle recopie les règles au lieu d'apprendre. Trois précautions limitent cette fuite d'information :"),
          B("le modèle ne lit que la description, d'où l'intitulé exact est retiré ;", "une même entreprise n'apparaît que dans un seul jeu ;",
            "les stages sont exclus de l'entraînement et forment un second jeu de test, plus difficile."),
          H("2.5 Répartition du corpus"),
          P(f"Le corpus est découpé en trois jeux : {n(n_train)} annonces pour l'entraînement, {n(n_val)} pour la validation et {n(n_test)} pour le test. Le découpage se fait par entreprise : "
            f"7 508 entreprises pour l'entraînement, 1 326 pour la validation et 1 560 pour le test."),
          figure(FIG / "fig_classes.png", 14.6, f"Figure 2. Répartition des {n(stats['corpus'])} annonces. « Design &amp; création » est le domaine le plus rare.")]
    rows = [["Domaine", "Entraînement", "Validation", "Test", "Total"]]
    for d, c in sorted(stats["classes"].items(), key=lambda kv: -sum(kv[1].values())):
        rows.append([amp(d), n(c["train"]), n(c["val"]), n(c["test"]), n(sum(c.values()))])
    s += table(rows, [6, 2.7, 2.5, 2.3, 2.5], True)
    s += [H("2.6 Catalogue des stages"),
          P(f"<b>Les {n(stats['internships'])} stages affichés dans l'application sont de vraies annonces.</b> Une annonce est retenue si son intitulé contient « intern », « internship » ou « co-op », "
            "ou si son type est « Internship » et que la description le confirme. Ces stages viennent de 1 037 entreprises, et 250 sont proposés à distance."),
          P(f"Le domaine, les compétences, la durée et le niveau d'études sont calculés par le projet. Quand une information est absente, l'application l'indique : seules "
            f"{stats['internships_with_duration']} annonces précisent une durée.")]

    # 3 -----------------------------------------------------------------------------------------------------------
    s += [S("3. Prétraitement des données"), P("Un réseau de neurones ne lit pas du texte, mais des nombres. Le prétraitement transforme chaque annonce en une séquence d'identifiants."), H("3.1 Étapes")]
    s += table([["Étape", "Traitement"], ["Nettoyage", "Suppression des balises HTML, des URL et des adresses e-mail"], ["Normalisation", "Minuscules, accents retirés, apostrophes unifiées"],
                ["Tokenisation", "Découpage en mots, avec conservation de « c++ », « c# », « .net » et « node.js ». Les nombres deviennent &lt;num&gt;."],
                ["Vocabulaire", f"{n(rep['bilstm']['vocabulary'])} mots les plus fréquents, appris sur le jeu d'entraînement seul"],
                ["Encodage", "Un identifiant par mot, &lt;unk&gt; pour les mots inconnus"], ["Padding", "Séquences ramenées à 200 jetons au maximum. Les positions vides sont masquées."]], [3.6, 12.4], True)
    s += [H("3.2 Exemple"), P("Voici la sortie réelle de notre code sur une phrase courte, écrite pour l'exemple :")]
    s += table([["Étape", "Résultat"], ["Texte brut", "&lt;p&gt;We need a Node.js &amp;amp; C++ developer with 3 years of experience. Apply at jobs@acme.com or https://acme.com/jobs&lt;/p&gt;"],
                ["Nettoyé", "We need a Node.js &amp; C++ developer with 3 years of experience. Apply at or"],
                ["Jetons", "we · need · a · node.js · c++ · developer · with · &lt;num&gt; · years · of · experience · apply · at · or"],
                ["Identifiants", "19 · 298 · 6 · 3419 · 1972 · 1033 · 9 · 8 · 39 · 5 · 15 · 227 · 31 · 11"]], [3, 13], True)
    s += [P("Un découpage ordinaire aurait transformé « C++ » en « c », et perdu une information essentielle pour une offre d'informatique."),
          H("3.3 Vocabulaire et longueur des textes"),
          P("Le vocabulaire couvre 97,6 % des mots lus dans le jeu de test. Une annonce compte 407 jetons en médiane, et <b>86 % des annonces dépassent 200 jetons</b>. "
            "Les réseaux ne lisent donc que le début de la plupart des textes. Ce choix réduit le temps de calcul sans GPU, mais il a un coût, mesuré en partie 6.4."),
          figure(FIG / "rapport/fig_longueurs.png", 14.6, "Figure 3. Longueur des annonces du corpus. Le texte de chaque annonce est limité à 3 000 caractères."),
          H("3.4 Extraction des compétences"),
          P("Les compétences sont repérées avec un référentiel bilingue de 126 entrées. Par exemple, « analyse de données » et « data analysis » mènent à la même compétence. Cette étape est une "
            "recherche par motifs : elle n'est pas présentée comme du Deep Learning.")]

    # 4 -----------------------------------------------------------------------------------------------------------
    s += [S("4. Architecture des modèles"), H("4.1 Modèles comparés")]
    s += table([["Modèle", "Architecture", "Paramètres"],
                ["TF-IDF", "Régression logistique sur 20 000 termes. Référence sans Deep Learning.", "–"],
                ["BiLSTM", "Embedding 128, LSTM bidirectionnel 2 × 128, attention à score linéaire, couche linéaire.", n(rep["bilstm"]["parameters"])],
                ["Transformer", "Embedding 128 et positions apprises, 2 couches, 4 têtes, moyenne masquée.", n(rep["transformer"]["parameters"])],
                ["E5 + tête", "Transformer multilingue pré-entraîné et gelé, suivi d'une tête neuronale entraînée ici.", n(rep["e5_head"]["parameters"]) + " entraînés"]], [2.8, 9.9, 3.3], True)
    s += [P("La référence TF-IDF est indispensable : sans elle, on ne peut pas savoir si un réseau de neurones apporte quelque chose."),
          H("4.2 Modèle choisi : BiLSTM + attention"),
          figure(FIG / "rapport/schema_bilstm.png", 15.6, "Figure 4. Architecture du classifieur de domaine."),
          P("<b>Embedding.</b> Chaque mot devient un vecteur de 128 valeurs, appris pendant l'entraînement. Des mots utilisés dans des contextes proches obtiennent des vecteurs proches."),
          P("<b>LSTM bidirectionnel.</b> Un LSTM lit le texte mot après mot et garde une mémoire. À chaque pas, trois portes contrôlent cette mémoire : la porte d'oubli <i>f</i>, "
            "la porte d'entrée <i>i</i> et la porte de sortie <i>o</i>."),
          *formula("lstm"),
          P("Ici, <i>x</i> est le mot lu, <i>c</i> la mémoire, <i>h</i> la sortie et la lettre grecque sigma la fonction sigmoïde. Ces portes atténuent la disparition du gradient, qui empêche souvent un réseau récurrent simple "
            "d'apprendre sur de longs textes. Deux LSTM lisent l'annonce, l'un de gauche à droite, l'autre de droite à gauche. Chaque mot reçoit ainsi un vecteur de 256 valeurs."),
          P("<b>Attention et classification.</b> Tous les mots n'ont pas la même importance. Une couche calcule un poids pour chacun, puis la somme pondérée résume l'annonce en un seul vecteur. "
            "Une couche linéaire et un softmax donnent enfin une probabilité pour chacun des 12 domaines."),
          *formula("attention"),
          H("4.3 Transformer entraîné depuis zéro"),
          P("Le Transformer ne lit pas les mots l'un après l'autre. Son auto-attention compare chaque mot à tous les autres en une seule opération :"),
          *formula("transformer"),
          P("Notre modèle comprend 2 couches et 4 têtes d'attention. Comme cette opération ignore l'ordre des mots, un vecteur de position appris est ajouté à chaque embedding. La moyenne des sorties, "
            "sans les positions vides, est envoyée à la couche de classification."),
          H("4.4 Modèle pré-entraîné : multilingual-e5-small"),
          P("<b>intfloat/multilingual-e5-small</b> (Hugging Face, licence MIT) transforme un texte français ou anglais en vecteur de 384 valeurs. Nous utilisons sa conversion ONNX int8, "
            "<b>Xenova/multilingual-e5-small</b>, qui pèse 118 Mo. Ses poids ne sont pas modifiés : seules les têtes de classification sont entraînées ici."),
          P("Ce modèle place les deux langues dans le même espace. La similarité entre « Je cherche un stage en développement web » et <i>Looking for a web developer internship</i> est de 0,93, "
            "contre 0,85 avec « Recette de tajine aux pruneaux ». C'est ce qui permet de chercher en français dans des annonces en anglais.")]

    # 5 -----------------------------------------------------------------------------------------------------------
    s += [S("5. Entraînement et paramètres"), H("5.1 Hyperparamètres")]
    hist = lambda k: (max(rep[k]["history"], key=lambda x: x["val_f1"])["epoch"], len(rep[k]["history"]))
    lr = lambda k: str(rep[k]["config"]["lr"]).replace(".", ",")
    drop = lambda k: str(rep[k]["config"]["params"]["dropout"]).replace(".", ",")
    s += table([["Paramètre", "BiLSTM", "Transformer", "E5 + tête"], ["Optimiseur", "AdamW", "AdamW", "AdamW"],
                ["Taux d'apprentissage", lr("bilstm") + ", OneCycle", lr("transformer") + ", OneCycle", "0,001, constant"],
                ["Décroissance des poids", "0,01", "0,01", "0,05"], ["Taille de lot", "64", "64", "128"], ["Dropout", drop("bilstm"), drop("transformer"), "0,2 et 0,3"],
                ["Longueur maximale", "200 jetons", "200 jetons", "192 jetons"],
                ["Époques maximales", rep["bilstm"]["config"]["epochs"], rep["transformer"]["config"]["epochs"], "40"],
                ["Arrêt anticipé", "après 2 époques sans progrès", "après 2 époques sans progrès", "après 6 époques sans progrès"],
                ["Époque retenue", *("{} sur {} effectuées".format(*hist(k)) for k in ("bilstm", "transformer", "e5_head"))]], [4, 4, 4, 4], True)
    s += [H("5.2 Choix d'entraînement"),
          B("<b>Perte.</b> Entropie croisée, avec un poids plus élevé pour les domaines rares. Un lissage des étiquettes de 0,05 évite que le modèle soit trop sûr de lui, ce qui est utile avec des étiquettes imparfaites.",
            "<b>OneCycle.</b> Le taux d'apprentissage monte pendant les premiers 15 % de l'entraînement, puis redescend. Le départ est ainsi plus stable.",
            "<b>Écrêtage du gradient.</b> Sa norme est limitée à 1, pour éviter les sauts brusques dans le LSTM.",
            "<b>Lots de longueurs proches.</b> Les textes de même taille sont regroupés, ce qui réduit le padding et le temps de calcul.",
            "<b>Arrêt anticipé.</b> L'entraînement s'arrête quand le F1 macro de validation ne progresse plus. La meilleure époque est conservée.",
            "<b>Reproductibilité.</b> La graine aléatoire est fixée à 42."),
          H("5.3 Déroulement"),
          P(f"Tout a été entraîné sur 4 cœurs, sans GPU : environ {round(sum(x['seconds'] for x in rep['bilstm']['history']) / 60)} minutes pour le BiLSTM et "
            f"{round(sum(x['seconds'] for x in rep['transformer']['history']) / 60)} pour le Transformer.")]
    s += table([["Époque du BiLSTM", "Perte d'entraînement", "Accuracy de validation", "F1 macro de validation"]] +
               [[x["epoch"], f"{x['train_loss']:.3f}".replace(".", ","), p(x["val_accuracy"]), p(x["val_f1"])] for x in rep["bilstm"]["history"]], [4, 4, 4, 4])
    s += [P("La perte continue de baisser après l'époque 5, mais le F1 de validation ne progresse plus : c'est le début du surapprentissage. L'arrêt anticipé garde l'époque 5."),
          figure(FIG / "rapport/fig_perte.png", 14.2, "Figure 5. Perte d'entraînement."), figure(FIG / "fig_history.png", 14.2, "Figure 6. F1 macro de validation à chaque époque."),
          P("Le Transformer apprend plus vite les exemples d'entraînement, mais son F1 de validation plafonne dès l'époque 2. Entraîné depuis zéro, il lui faudrait sans doute plus de données."),
          H("5.4 Classifieur d'intentions"),
          P(f"Le chatbot utilise un second modèle, entraîné sur {intent['sizes']['train']} phrases et validé sur {intent['sizes']['val']}. Les trois mêmes architectures sont comparées. La tête retenue comprend "
            "une couche de 128 neurones et un dropout de 0,2 puis 0,3. Elle est entraînée pendant 60 époques avec AdamW, un taux de 0,002 et des lots de 32. L'époque dont le F1 de validation est le plus "
            "élevé est conservée.")]

    # 6 -----------------------------------------------------------------------------------------------------------
    s += [S("6. Résultats et évaluation"), H("6.1 Métriques"),
          P("L'<b>accuracy</b> est la part de prédictions correctes. Pour chaque domaine, la précision, le rappel et le F1 se calculent avec les vrais positifs (VP), les faux positifs (FP) et les faux négatifs (FN) :"),
          *formula("metriques"),
          P("Les valeurs <b>macro</b> sont la moyenne des 12 domaines. Elles donnent le même poids à un domaine rare et à un domaine fréquent. Nous choisissons donc les modèles sur le F1 macro."),
          H("6.2 Comparaison des modèles")]
    rows = [["Modèle", "Accuracy", "Précision", "Rappel", "F1 macro", "F1 sur les stages"]]
    for k in ("tfidf", "bilstm", "transformer", "e5_head"):
        rows.append([NAMES[k], *(p(R(k, "test", m)) for m in ("accuracy", "precision", "recall", "f1")), p(R(k, "internships"))])
    s += table(rows, [5.2, 2.1, 2.1, 2.1, 2.1, 2.4], True)
    s += [P(f"Les quatre premiers scores portent sur les {n(n_test)} annonces de test, le dernier sur {n(rep[best]['results']['internships']['support'])} stages jamais vus."),
          B(f"<b>{NAMES[best]}</b> est le meilleur réseau sur la validation ({p(R(best, 'val'))}). Il est donc retenu, et atteint {p(bl)} de F1 macro sur le test.",
            f"La référence TF-IDF obtient {p(tf)}, soit davantage que tous les réseaux. La partie 6.4 explique cet écart.",
            f"Le Transformer entraîné depuis zéro suit avec {p(R('transformer', 'test'))}.",
            f"E5 avec une tête neuronale obtient {p(e5)}. Ses poids sont gelés et n'ont pas été adaptés à cette tâche. Nous le gardons pour les annonces collées en français, que les modèles entraînés sur l'anglais ne savent pas lire.",
            "Tous les scores baissent sur les stages. Ces annonces diffèrent de celles de l'entraînement, qui sont des emplois."),
          H("6.3 Résultats par domaine")]
    per = sorted(rep[best]["results"]["test"]["per_class"].items(), key=lambda kv: -kv[1]["f1"])
    s += table([["Domaine", "Précision", "Rappel", "F1", "Annonces de test"]] + [[amp(d), p(v["precision"]), p(v["recall"]), p(v["f1"]), v["support"]] for d, v in per], [6, 2.4, 2.4, 2.4, 2.8], True)
    s += [P(f"« {amp(per[0][0])} » et « {amp(per[1][0])} » sont les mieux reconnus, car leur vocabulaire est très spécifique. « {amp(per[-1][0])} » est le plus difficile : c'est aussi le domaine "
            "qui a le moins d'exemples."),
          figure(FIG / "fig_confusion.png", 13.2, f"Figure 7. Matrice de confusion sur le test, {NAMES[best]}.")]
    lab, mat = rep[best]["labels"], rep[best]["results"]["test"]["confusion"]
    pairs = sorted(((mat[i][j], lab[i], lab[j]) for i in range(12) for j in range(12) if i != j), reverse=True)[:4]
    s += [P("Les confusions les plus fréquentes concernent des métiers réellement proches :"),
          B(*(f"{c} annonces « {amp(a)} » classées en « {amp(b)} » ;" for c, a, b in pairs[:-1]), f"{pairs[-1][0]} annonces « {amp(pairs[-1][1])} » classées en « {amp(pairs[-1][2])} »."),
          P("Certaines erreurs viennent des étiquettes. L'annonce <i>Senior Software Engineer - Data Platforms</i> est étiquetée « Développement logiciel », et le modèle prédit « Data &amp; IA » : les deux réponses se "
            "défendent. L'annonce <i>Clinical Imaging Specialist</i>, étiquetée « Santé &amp; sciences », décrit en fait un poste de vente de matériel médical, et le modèle répond « Commerce &amp; vente »."),
          P("La confiance du modèle est utile. Pour les deux tiers des annonces de test où elle atteint 90 %, l'accuracy monte à 95,2 %."),
          H("6.4 Pourquoi le TF-IDF fait mieux")]
    rows = [["Modèle", "Texte lu", "F1 validation", "F1 test", "F1 stages"], ["TF-IDF", "Texte complet", *(p(ab("tfidf", None, x)) for x in ("val", "test", "internships"))],
            ["TF-IDF", "200 premiers jetons", *(p(ab("tfidf", 200, x)) for x in ("val", "test", "internships"))],
            ["BiLSTM", "200 premiers jetons", *(p(R("bilstm", x)) for x in ("val", "test", "internships"))]]
    s += [P("Le TF-IDF lit toute l'annonce, alors que les réseaux s'arrêtent à 200 jetons. La comparaison n'était donc pas équitable. Nous avons mesuré l'effet de cette différence :")]
    s += table(rows, [3, 4.6, 2.8, 2.8, 2.8], True)
    s += [P(f"<b>À longueur égale, le BiLSTM passe devant</b> : {p(bl)} contre {p(ab('tfidf', 200, 'test'))} sur le test, et {p(R('bilstm', 'internships'))} contre "
            f"{p(ab('tfidf', 200, 'internships'))} sur les stages. L'avantage du TF-IDF vient donc surtout du texte supplémentaire qu'il lit.")]
    s += [P("Une expérience réalisée avec une seule graine reste indicative : un écart d'un point peut varier d'un entraînement à l'autre."),
          H("6.5 Reconnaissance des intentions")]
    s += table([["Modèle", "F1 validation", "Accuracy test", "Précision test", "Rappel test", "F1 test"]] + [
        [names[k], p(v["results"]["val"]["f1"]), *(p(v["results"]["test"][m]) for m in ("accuracy", "precision", "recall", "f1"))] for k, v in intent["models"].items()],
        [4.4, 2.4, 2.4, 2.4, 2.2, 2.2], True)
    s += [P(f"Avec si peu de phrases, l'apprentissage par transfert est nettement supérieur : E5 connaît déjà le français. L'écart entre validation et test vient des phrases de test, écrites "
            f"séparément avec d'autres tournures. Avec {intent['sizes']['test']} phrases de test, une seule erreur change l'accuracy d'un point."),
          P("Exemples d'erreurs réelles :")]
    lbl = lambda k: INTENT_LABELS[k]
    want = ("montre des annonces full remote", "je rencontre un recruteur la semaine prochaine", "calcule la racine carrée de 144")
    s += table([["Phrase de test", "Intention attendue", "Intention prédite"]] + [[f"« {t} »", lbl(a), lbl(b)] for t, a, b in intent["models"]["e5_head"]["errors"] if t in want], [7, 4.5, 4.5])
    s += [P("<b>Effet du processeur.</b> E5 est compressé en int8 et ses calculs varient légèrement selon la machine : l'accuracy de 77,2 % mesurée sur notre serveur devient 74,3 % sur un PC "
            "équipé d'un Core i5-8350U. La documentation d'ONNX Runtime décrit une saturation possible sur les processeurs x64 sans instructions VNNI, ce qui est l'explication la plus probable.")]

    # 7 -----------------------------------------------------------------------------------------------------------
    s += [S("7. Chatbot"), H("7.1 De la question à la réponse"),
          figure(FIG / "rapport/schema_chatbot.png", 15.4, "Figure 8. Traitement d'un message."),
          B("Le message est encodé par E5, puis la tête neuronale donne une probabilité à chacune des 15 intentions.",
            "Si la confiance est inférieure à 42 %, l'assistant lance une recherche quand le message cite une compétence, un domaine ou une ville. Sinon, il demande une précision.",
            "Les détails sont extraits du message : compétences, domaine, ville, travail à distance, ou numéro d'une offre déjà affichée.",
            "La réponse est assemblée avec le catalogue, le profil, les scores et les candidatures de l'étudiant."),
          H("7.2 Corpus d'intentions"),
          P(f"Nous n'avons pas trouvé de dataset public en français pour ce sujet. Nous avons donc <b>rédigé un corpus</b> de {intent['sizes']['train'] + intent['sizes']['val']} phrases, puis un test séparé de "
            f"{intent['sizes']['test']} phrases.")]
    examples = {"chercher_stage": "je cherche un stage en data", "recommandations": "quels stages me recommandes-tu", "exigences_offre": "que demande cette offre", "competences_manquantes": "quelles compétences me manquent",
                "parcours_apprentissage": "comment apprendre Python", "conseils_cv": "comment améliorer mon cv", "preparer_candidature": "comment rédiger une lettre de motivation",
                "preparer_entretien": "quelles questions pose-t-on en entretien", "suivi_candidatures": "où en sont mes candidatures", "expliquer_score": "pourquoi ce score",
                "modele_ia": "quel modèle utilises-tu", "aide": "que peux-tu faire", "salutation": "bonjour", "remerciement": "merci beaucoup", "hors_sujet": "raconte moi une blague"}
    pc = intent["models"][intent["selected"]]["results"]["test"]["per_class"]
    s += table([["Intention", "Exemple", "F1 test"]] + [[lbl(k), f"« {examples[k]} »", p(pc[k]["f1"])] for k in intent["labels"]], [5.4, 8, 2.6], True)
    s += [H("7.3 Exemple de conversation"), P("Ces réponses sont celles de l'application, avec le profil de démonstration :")]
    s += table([["Message", "Intention (confiance)", "Réponse, abrégée"],
                ["Je cherche un stage en data à distance", "Rechercher des stages (96 %)", "18 offres trouvées pour Data &amp; IA, à distance"],
                ["Quelles compétences me manquent pour la deuxième ?", "Analyser mes écarts (89 %)", "Pour la deuxième offre : Excel et Python acquis, Statistiques manquante, cinq compétences à renforcer"],
                ["Pourquoi ce score ?", "Comprendre un score (97 %)", "69 %, avec le détail des cinq critères"],
                ["Je cherche un stage à Tétouan", "Rechercher des stages (95 %)", "Aucune offre à Tétouan dans le catalogue, qui vient surtout des États-Unis ; propose d'ajouter une annonce locale"],
                ["Raconte-moi une blague", "Hors sujet (98 %)", "Rappelle ce que l'assistant sait faire"]], [5, 4.4, 6.6])
    s += [P("L'assistant garde le contexte : « la deuxième » désigne la deuxième offre de la liste précédente, et « ce score » celui de cette offre."),
          H("7.4 Pourquoi ce n'est pas un chatbot à règles"),
          P("L'intention est prédite par un réseau de neurones entraîné, y compris pour des phrases absentes du corpus. Les règles ne servent qu'à repérer les détails du message, comme la ville, "
            "et à traiter les cas de faible confiance. Les offres sont trouvées par similarité entre embeddings et classées avec le domaine prédit par le BiLSTM."),
          P("Le texte final est assemblé par le programme à partir des données calculées. Nous n'utilisons pas de modèle génératif : l'assistant ne peut donc pas inventer une offre, "
            "mais ses formulations sont moins variées.")]

    # 8 -----------------------------------------------------------------------------------------------------------
    s += [S("8. Moteur de recommandation"), H("8.1 Quatre calculs séparés")]
    s += table([["Étape", "Technique", "Deep Learning"], ["1. Domaine", NAMES[best], "Oui, entraîné ici"], ["2. Similarité", "Cosinus entre embeddings multilingual-e5-small", "Oui, pré-entraîné"],
                ["3. Compatibilité", "Cinq critères pondérés", "Non, formule explicable"], ["4. Classement", "Combinaison des trois résultats, puis coefficient de fiabilité", "Non"]], [3.2, 9.1, 3.7], True)
    s += [H("8.2 Score de compatibilité")]
    s += table([["Critère", "Poids", "Calcul"], ["Compétences", "45 %", "Couverture des compétences de l'annonce, selon le niveau de l'étudiant"], ["Formation", "20 %", "Affinité entre la spécialité et les domaines prédits par le modèle"],
                ["Expérience", "15 %", "Usage des compétences demandées dans les projets et expériences"], ["Préférences", "10 %", "Domaine visé et type de stage"], ["Localisation", "10 %", "Lieu souhaité, distance ou mobilité"]], [3.4, 2, 10.6], True)
    s += [P("Une compétence rapporte 0,5 au niveau débutant, 0,85 au niveau intermédiaire et 1 au niveau avancé. Une compétence voisine rapporte 0,3 : par exemple, connaître Python aide à apprendre R. "
            "Une compétence compte 1,5 fois plus si elle est dans l'intitulé ou citée au moins deux fois. Un critère sans information est retiré, et son poids est réparti sur les autres."),
          H("8.3 Exemple calculé"),
          P("L'offre <i>Business Analytics Intern</i> (BIGO, Los Angeles) face au profil de démonstration, en informatique décisionnelle :")]
    ex = [("Compétences", .45, .5525, "3 acquises, 4 à renforcer, 1 manquante"), ("Formation", .20, .99645, "Domaine « Data & IA » prédit à 99 %"), ("Expérience", .15, .9, "3 projets ou expériences utilisent SQL, Excel ou JavaScript"),
          ("Préférences", .10, 1.0, "Domaine visé et type de stage accepté"), ("Localisation", .10, .5, "Hors des lieux souhaités, mais mobilité acceptée")]
    points = lambda v: f"{100 * v:.1f}".replace(".", ",")
    total = sum(w * v for _, w, v, _ in ex)
    s += table([["Critère", "Résultat", "Points", "Justification"]] + [[a, p(v), points(w * v), amp(t)] for a, w, v, t in ex] + [["Total", "", points(total), f"Affiché : {round(100 * total)} %"]], [3.2, 2.4, 2, 8.4], True)
    s += [H("8.4 Classement final"),
          P("Le classement combine 0,70 × compatibilité, 0,20 × similarité sémantique et 0,10 × domaine visé. Un coefficient de fiabilité réduit la place des annonces qui citent très peu de compétences. "
            "L'affichage est limité à deux offres par entreprise."),
          P("Aucun score n'est aléatoire : un test automatique vérifie qu'un même profil donne toujours le même résultat. Les poids sont des choix de conception, pas des valeurs apprises.")]

    # 9 -----------------------------------------------------------------------------------------------------------
    s += [S("9. Présentation de l'interface"),
          P("L'interface est développée avec Streamlit et rédigée entièrement en français. Elle comprend douze pages, réparties en quatre groupes : Explorer, Se préparer, Mon espace et Coulisses. Les captures "
            "suivantes utilisent un profil fictif, fourni avec l'application."),
          H("9.1 Connexion et tableau de bord"),
          P("L'étudiant crée un compte ou explore l'application avec le profil de démonstration. Le tableau de bord affiche ensuite ses meilleures recommandations et l'état de ses candidatures."),
          shot("connexion", "Figure 9. Page d'accueil et connexion.", 13), shot("tableau_de_bord", "Figure 10. Tableau de bord.", 14.6),
          H("9.2 Recherche et analyse d'une offre"),
          P("La recherche accepte une phrase libre en français. Dans la figure 11, « créer des visuels pour une marque » retrouve des stages de design rédigés en anglais. Des filtres portent sur le domaine, "
            "le lieu, les compétences et la durée."),
          shot("recherche", "Figure 11. Recherche sémantique.", 13.4),
          P("L'étudiant peut aussi coller une annonce trouvée ailleurs, par exemple au Maroc. Elle est analysée comme celles du catalogue."),
          shot("analyser_offre", "Figure 12. Ajout d'une annonce locale en français.", 13.4),
          H("9.3 Assistant"), P("Sous chaque réponse, l'assistant affiche l'intention détectée et sa confiance. L'utilisateur voit donc ce que le modèle a compris."),
          shot("assistant", "Figure 13. Assistant : explication d'un score.", 13.4),
          H("9.4 Compatibilité, écarts et parcours"),
          P("La page Compatibilité montre le score comme une piste : la largeur d'un segment est le poids du critère, et sa partie remplie est le résultat. L'étudiant peut simuler l'acquisition d'une compétence et observer le nouveau score."),
          shot("compatibilite", "Figure 14. Compatibilité avec l'annonce ajoutée.", 13.4),
          P("La page Écarts compare le niveau de l'étudiant au niveau attendu. Le parcours trie ensuite les compétences selon les points qu'elles feraient gagner, avec une ressource et un exercice pour chacune."),
          shot("ecarts", "Figure 15. Écarts de compétences.", 12.4), shot("parcours", "Figure 16. Parcours d'apprentissage.", 12.8),
          H("9.5 Entretien, candidatures et CV"),
          P("Le simulateur pose des questions adaptées à l'offre. Il évalue la longueur de la réponse, sa structure et sa proximité avec les points attendus, mesurée par E5. Il ne vérifie pas l'exactitude technique."),
          shot("entretien", "Figure 17. Évaluation d'une réponse d'entretien.", 13.2),
          P("Le suivi des candidatures distingue cinq statuts : brouillon, envoyée, en attente, acceptée et refusée. L'analyse de CV lit un PDF, en extrait les informations et propose des améliorations."),
          shot("candidatures", "Figure 18. Suivi des candidatures.", 13), shot("cv", "Figure 19. Analyse d'un CV fictif.", 12.6)]

    # 10 ----------------------------------------------------------------------------------------------------------
    s += [S("10. Réalisation et déploiement"), H("10.1 Outils")]
    s += table([["Outil", "Rôle"], ["PyTorch", "Définition et entraînement des réseaux"], ["scikit-learn", "Référence TF-IDF, métriques et découpage des jeux"], ["ONNX Runtime, tokenizers", "Exécution de multilingual-e5-small sans GPU"],
                ["pandas, NumPy", "Préparation des données et calcul des similarités"], ["Streamlit, Plotly", "Interface et graphiques"], ["pdfplumber", "Lecture des CV en PDF"], ["SQLite", "Comptes, profils, candidatures et messages"]], [5, 11], True)
    s += [H("10.2 Organisation du code"),
          P("Chaque dossier a un seul rôle : <b>data</b> et <b>preprocessing</b> préparent les textes, <b>models</b> et <b>training</b> contiennent les réseaux et leur entraînement, <b>evaluation</b> les métriques, "
            "<b>recommendation</b> le score, <b>chatbot</b> l'assistant, <b>cv_analyzer</b> la lecture des CV, <b>database</b> la persistance et <b>app</b> l'interface."),
          P("Les domaines des stages sont prédits à l'avance et enregistrés. L'application s'ouvre ainsi sans refaire 1 470 prédictions. Les mots de passe sont hachés avec scrypt, et chaque compte ne voit que ses propres données."),
          H("10.3 Tests"),
          P("77 tests automatiques couvrent le prétraitement, l'extraction de CV, la base de données, le score, les modèles sauvegardés, le chatbot et les parcours dans l'interface. Un test vérifie que les métriques du rapport "
            "correspondent au modèle d'intentions livré."),
          H("10.4 Déploiement"),
          P("Le code est hébergé sur GitHub et l'application sur Streamlit Community Cloud, qui installe les dépendances de <b>requirements.txt</b>. Le modèle E5 est trop volumineux pour GitHub : il est téléchargé depuis Hugging Face au premier lancement."),
          P("Sur cet hébergement gratuit, la base SQLite est effacée à chaque redémarrage du serveur. C'est suffisant pour une démonstration, pas pour un usage réel.")]

    # 11 ----------------------------------------------------------------------------------------------------------
    s += [S("11. Limites et perspectives")]
    s += table([["Limite", "Conséquence", "Perspective"],
                ["Étiquettes faibles", "Les métriques mesurent l'accord avec nos règles, pas avec un expert.", "Annoter un échantillon à la main"],
                ["Annonces américaines de 2024", "Le catalogue démontre la méthode, il ne sert pas à postuler.", "Collecter des offres marocaines"],
                ["Lecture limitée à 200 jetons", "Les réseaux ignorent la fin de la plupart des annonces.", "Intégrer un modèle qui lit un texte plus long"],
                ["Annonces en français", "Leur classification passe par E5 et n'a pas été mesurée sur un corpus dédié.", "Constituer un test d'annonces en français"],
                ["Corpus d'intentions réduit", "Les tournures inattendues sont moins bien comprises.", "Ajouter de vraies conversations d'étudiants"],
                ["Poids choisis à la main", "Ils n'ont pas été appris sur des recrutements.", "Les apprendre à partir de retours d'utilisateurs"],
                ["Réponses assemblées", "Les formulations sont peu variées.", "Ajouter un modèle génératif contrôlé par les données"]], [4.2, 6.4, 5.4], True)
    s += [S("12. Conclusion"),
          P("StagePilot AI couvre toute la chaîne d'un projet de Deep Learning : des données réelles, un prétraitement, des modèles LSTM et Transformer, une évaluation, un chatbot et une application en ligne."),
          P(f"Trois enseignements ressortent. Une référence simple est indispensable : le TF-IDF, avec {p(tf)}, nous a obligés à chercher pourquoi nos réseaux faisaient moins bien. "
            "La réponse se trouvait dans les données d'entrée plus que dans l'architecture, puisque le BiLSTM passe devant à longueur égale. Enfin, l'apprentissage par transfert devient décisif quand les exemples sont rares, comme pour nos 15 intentions."),
          P("La suite la plus utile serait de collecter des offres marocaines et de faire tester l'application par des étudiants."),
          CondPageBreak(7 * cm), S("Références"),
          B("DataStax, <i>linkedin_job_listings</i>, Hugging Face. huggingface.co/datasets/datastax/linkedin_job_listings",
            "Hochreiter S. et Schmidhuber J., <i>Long Short-Term Memory</i>, Neural Computation, 1997.", "Vaswani A. et al., <i>Attention Is All You Need</i>, NeurIPS, 2017.",
            "Wang L. et al., <i>Multilingual E5 Text Embeddings: A Technical Report</i>, 2024.",
            "Modèle <i>intfloat/multilingual-e5-small</i>, licence MIT. huggingface.co/intfloat/multilingual-e5-small", "Conversion ONNX du modèle. huggingface.co/Xenova/multilingual-e5-small",
            "ONNX Runtime, <i>Quantize ONNX Models</i>. onnxruntime.ai/docs", "Documentation de PyTorch, scikit-learn et Streamlit."),
          CondPageBreak(9 * cm), S("Annexe : liens et installation"),
          P("<b>Application en ligne.</b> douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app"),
          P("<b>Code source.</b> github.com/douaekhlifa/stagepilot-ai. Les textes complets des annonces n'y figurent pas, car le dataset ne déclare aucune licence ; <b>data/build_dataset.py</b> les télécharge et recrée le corpus."),
          P("<b>Installation.</b> Python 3.12 ou plus récent est nécessaire.")]
    s += table([["Action", "Commande"], ["Installer les bibliothèques", "pip install -r requirements.txt"], ["Lancer l'application", "streamlit run app/main.py"], ["Recréer le corpus", "python -m data.build_dataset"],
                ["Entraîner les classifieurs de domaine", "python -m training.train_domain"], ["Entraîner le classifieur d'intentions", "python -m training.train_intent"],
                ["Mesurer l'effet de la longueur", "python -m training.ablation_length"], ["Lancer les tests", "pytest -q"]], [7, 9])
    return s


def keep_headings(flow):
    """Garde un titre avec le tableau ou la figure qui le suit."""
    out, heads = [], []
    for f in flow:
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2") and f.getPlainText() != "Abstract":
            heads.append(f)
        elif heads and isinstance(f, KeepTogether):
            out.append(KeepTogether(heads + list(f._content)))
            heads = []
        else:
            out += heads + [f]
            heads = []
    return out + heads


def main():
    plots()
    extra_plots()
    target = DOCS / "Rapport_StagePilot_AI.pdf"
    doc = Doc(str(target), pagesize=A4, title="StagePilot AI, rapport technique", author=", ".join(GROUP), lang="fr")
    frame = Frame(2.3 * cm, 2.1 * cm, A4[0] - 4.6 * cm, A4[1] - 4.2 * cm, 0, 0, 0, 0)
    doc.addPageTemplates([PageTemplate("cover", [frame], onPage=cover), PageTemplate("page", [frame], onPage=page)])
    doc.multiBuild([Spacer(1, 1)] + keep_headings(story()))
    print(target)


if __name__ == "__main__":
    main()
