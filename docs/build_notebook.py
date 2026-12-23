"""Construit notebooks/StagePilot_AI.ipynb.   Usage : python docs/build_notebook.py [--executer]"""
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
cells = []
md = lambda t: cells.append(nbf.v4.new_markdown_cell(t.strip()))
code = lambda t: cells.append(nbf.v4.new_code_cell(t.strip()))

md("""
# StagePilot AI : recherche de stage par Deep Learning et NLP
**Module Intelligence Artificielle Avancée · IDD S3 · EST Tétouan**

Réalisé par Oumama Benkaddour et Douae Khlifa. Encadré par Dr Chaimae Ouazri.

Ce notebook suit les étapes du projet : dataset, prétraitement NLP, modèles LSTM et Transformer, évaluation, chatbot et recommandation.

Pour réentraîner les modèles, choisissez un GPU (*Exécution > Modifier le type d'exécution*) puis passez `ENTRAINER` à `True`.
""")
md("## 1. Installation\nIndiquez l'adresse de votre dépôt GitHub, ou importez le dossier du projet dans Colab.")
code("""
import os, sys, subprocess
from pathlib import Path

REPO_URL = "https://github.com/douaekhlifa/stagepilot-ai.git"
ENTRAINER = False   # True : réentraîne les modèles (long sans GPU)

if Path("../preprocessing").exists():
    os.chdir("..")                                   # notebook ouvert depuis le projet
elif not Path("preprocessing").exists():
    subprocess.run(["git", "clone", "--depth", "1", REPO_URL, "stagepilot-ai"], check=True)
    os.chdir("stagepilot-ai")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True)
sys.path.insert(0, os.getcwd())

import json
import numpy as np, pandas as pd, torch
import matplotlib.pyplot as plt
print("PyTorch", torch.__version__, "| GPU :", torch.cuda.is_available())
""")
md("""
## 2. Dataset
Source : [datastax/linkedin_job_listings](https://huggingface.co/datasets/datastax/linkedin_job_listings) (Hugging Face), 123 849 annonces LinkedIn de mars et avril 2024.
Le script `data/build_dataset.py` télécharge les données, les nettoie, extrait les stages et étiquette le corpus.
""")
code("""
from pathlib import Path
if ENTRAINER or not Path("data/processed/domain_corpus.parquet").exists():
    from data import build_dataset
    build_dataset.main()
stats = json.loads(Path("data/processed/stats.json").read_text(encoding="utf-8"))
corpus = pd.read_parquet("data/processed/domain_corpus.parquet")
stages = pd.read_parquet("data/processed/internships.parquet")
print({k: v for k, v in stats.items() if isinstance(v, (int, str))})
stages[["title", "company", "location", "schedule", "duration"]].head()
""")
code("""
table = corpus.groupby(["label", "split"]).size().unstack()[["train", "val", "test"]].sort_values("train")
ax = table.plot.barh(stacked=True, figsize=(9, 5), color=["#7557F6", "#B9ABF9", "#101828"], width=.6)
ax.set(title="Annonces par domaine et par jeu", xlabel="Annonces", ylabel=""); ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.show()
assert not (set(corpus[corpus.split == "train"].group) & set(corpus[corpus.split == "test"].group)), "fuite entre jeux"
""")
md("## 3. Prétraitement NLP\nNettoyage, normalisation, tokenisation, vocabulaire (appris sur l'entraînement seul), encodage et padding.")
code("""
from preprocessing.text import clean_text, tokenize, Vocabulary, pad_sequences
exemple = "<p>Développeur C++ / Node.js : 12 mois &amp; équipe agile. Voir https://exemple.com</p>"
print("Nettoyé :", clean_text(exemple))
print("Jetons  :", tokenize(exemple))

vocab_demo = Vocabulary.build([tokenize(t) for t in corpus[corpus.split == "train"].text.head(2000)], max_size=5000)
ids = [vocab_demo.encode(tokenize(t), 12) for t in ["Build data pipelines in Python", "Sales associate"]]
x, longueurs = pad_sequences(ids, 12)
print("Séquences complétées :\\n", x, "\\nLongueurs :", longueurs)
""")
code("""
longueurs = corpus.text.head(4000).map(lambda t: len(tokenize(t)))
plt.figure(figsize=(8, 3)); plt.hist(longueurs, bins=50, color="#7557F6"); plt.axvline(200, color="#101828", ls="--")
plt.title("Longueur des descriptions (jetons) et coupure à 200"); plt.tight_layout(); plt.show()
""")
md("## 4. Modèles\nUn BiLSTM avec attention et un Transformer encodeur sont entraînés depuis zéro. Voici leur code.")
code("""
import inspect
from models.architectures import BiLSTMClassifier, TransformerClassifier
print(inspect.getsource(BiLSTMClassifier)); print(inspect.getsource(TransformerClassifier))
""")
md("## 5. Entraînement\nAdamW, OneCycle, perte pondérée par classe et arrêt anticipé sur le F1 macro de validation.")
code("""
if ENTRAINER:
    from training import train_domain, embed_corpus, train_domain_e5, train_intent, build_index
    sets = train_domain.load()
    train_domain.run_tfidf(sets)
    for modele in ("bilstm", "transformer"):
        train_domain.run_neural(modele, sets)
    embed_corpus.main(); train_domain_e5.main(); train_intent.main(); build_index.main()

from models.selection import reports, selected, NAMES
rapports = reports()
fig, ax = plt.subplots(figsize=(8, 3.6))
for (nom, r), couleur in zip([(k, v) for k, v in rapports.items() if v["history"]], ["#7557F6", "#0E9F8E", "#D9822B"]):
    ax.plot([h["epoch"] for h in r["history"]], [h["val_f1"] for h in r["history"]], "o-", label=NAMES[nom], color=couleur)
ax.set(title="F1 macro de validation", xlabel="Époque"); ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.show()
""")
md("## 6. Évaluation\nLe jeu « internships » contient uniquement des stages, exclus de l'entraînement.")
code("""
lignes = [{"Modèle": NAMES[k], "Jeu": jeu, **{m: r["results"][jeu][c] for m, c in
           [("Accuracy", "accuracy"), ("Précision", "precision"), ("Rappel", "recall"), ("F1 macro", "f1")]}}
          for k, r in rapports.items() for jeu in ("test", "internships")]
pd.DataFrame(lignes).round(4)
""")
md("Vérification : le modèle sauvegardé est rechargé, puis réévalué sur le jeu de test.")
code("""
from models.inference import domain_model
from training.trainer import metrics
from recommendation.domains import DOMAINS

test = corpus[corpus.split == "test"]
y = test.label.map(DOMAINS.index).to_numpy()
modele = domain_model("bilstm")
pred = np.concatenate([modele.predict(test.text.iloc[i:i + 256].tolist()).argmax(1) for i in range(0, len(test), 256)])
m = metrics(y, pred, DOMAINS)
print({k: round(m[k], 4) for k in ("accuracy", "precision", "recall", "f1")})

mat = np.array(m["confusion"]); part = mat / mat.sum(1, keepdims=True)
fig, ax = plt.subplots(figsize=(9, 7.5)); ax.imshow(part, cmap="Purples", vmin=0, vmax=1)
ax.set_xticks(range(12), DOMAINS, rotation=45, ha="right"); ax.set_yticks(range(12), DOMAINS)
for i in range(12):
    for j in range(12):
        if mat[i, j]: ax.text(j, i, mat[i, j], ha="center", va="center", fontsize=8, color="white" if part[i, j] > .5 else "#101828")
ax.set(title="Matrice de confusion, BiLSTM", xlabel="Prédit", ylabel="Réel"); plt.tight_layout(); plt.show()
""")
md("## 7. Modèle d'intention du chatbot\nLe corpus français (15 intentions) est rédigé pour ce projet. Les phrases de test sont écrites séparément.")
code("""
rapport = json.loads(Path("evaluation/reports/intent.json").read_text(encoding="utf-8"))
display(pd.DataFrame([{"Modèle": k, **{c: round(v["results"]["test"][c], 4) for c in ("accuracy", "precision", "recall", "f1")}}
                      for k, v in rapport["models"].items()]))
print("Modèle retenu sur la validation :", rapport["selected"])
""")
md("## 8. Chatbot et recommandation\nLe chatbot combine le modèle d'intention, le catalogue réel et le profil de l'étudiant.")
code("""
from recommendation import engine
from chatbot.assistant import Assistant
from app.state import DEMO

scores = engine.score_all(DEMO)
bot = Assistant(DEMO, scores, [], {})
for question in ["Je cherche un stage en data à distance", "Quelles compétences me manquent pour la première ?",
                 "Pourquoi ce score ?", "Comment apprendre Docker ?"]:
    r = bot.reply(question)
    print(f"\\n>>> {question}   [{r['intent']}, confiance {r['confidence']:.0%}]\\n{r['text']}")
""")
code("""
pd.DataFrame([{"Stage": o["title"], "Entreprise": o["company"], "Domaine": o["domain"], "Compatibilité": m.score,
               "Similarité": round(m.semantic, 2), "Classement": round(m.ranking, 3)} for o, m in engine.recommend(scores, 8)])
""")
md("""
## 9. Conclusion
- Les métriques proviennent toutes de jeux de test séparés et peuvent être recalculées avec ce notebook.
- Les étiquettes de domaine sont faibles (règles sur l'intitulé) : les scores mesurent l'accord avec ces règles.
- Pour lancer l'application : `streamlit run app/main.py`.
""")

nb = nbf.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}, "language_info": {"name": "python"},
    "accelerator": "GPU", "colab": {"provenance": []}})
target = ROOT / "notebooks" / "StagePilot_AI.ipynb"
if "--executer" in sys.argv:
    from nbclient import NotebookClient
    NotebookClient(nb, timeout=900, resources={"metadata": {"path": str(ROOT / "notebooks")}}).execute()
nbf.write(nb, target)
print(target)
