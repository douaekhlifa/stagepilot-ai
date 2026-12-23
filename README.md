# StagePilot AI

**Application en ligne** : https://douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app

Plateforme de recherche de stage qui explique ses recommandations. Projet du module Intelligence Artificielle Avancée (IDD S3).

L'étudiant décrit son profil ou importe son CV. StagePilot le compare à 1 470 annonces de stage réelles, calcule une compatibilité expliquée, repère les compétences manquantes et propose un parcours. Un chatbot en français répond à partir des données de l'application.

## Lancer l'application

**Windows** : double-cliquez sur `Lancer_StagePilot.bat`. La première fois, il installe tout automatiquement. Il faut Python 3.12 ou plus récent.

**Toutes plateformes** :

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/main.py
```

L'application s'ouvre sur http://localhost:8501. Cliquez sur « Explorer avec un profil de démonstration ». Si le dossier `models/artifacts/e5` est absent, le modèle E5 (135 Mo) est téléchargé au premier lancement.

## Modules

| Module | Contenu |
|---|---|
| Tableau de bord | Recommandations, répartition des scores, compétences demandées, activité |
| Rechercher un stage | Recherche sémantique en français, filtres et tris |
| Analyser une offre | Analyse d'une annonce collée, en français ou en anglais |
| Assistant | Chatbot avec modèle d'intention entraîné |
| Compatibilité | Score détaillé, raisons, freins, comparaison avec le CV, simulation |
| Écarts de compétences | Acquis, à renforcer, manquants |
| Parcours | Étapes, ressources, exercices et progression |
| Simulateur d'entretien | Questions adaptées et retour structuré |
| Candidatures, Profil, Analyse de CV | Suivi, données de l'étudiant, extraction PDF |
| Modèles et données | Métriques réelles, matrices de confusion, limites |

## Refaire l'entraînement

```bash
pip install -r requirements-dev.txt
python -m data.build_dataset        # télécharge et prépare le dataset (240 Mo)
python -m training.train_domain     # TF-IDF, BiLSTM, Transformer
python -m training.embed_corpus     # embeddings E5 du corpus
python -m training.train_domain_e5  # tête neuronale sur E5
python -m training.train_intent     # intentions du chatbot
python -m training.build_index      # catalogue de l'application
```

La graine est fixée à 42. De légers écarts restent possibles d'un processeur à l'autre. Les rapports sont écrits dans `evaluation/reports/`.

## Tests

```bash
python -m pytest
```

## Organisation

```
app/              interface Streamlit (pages, composants, thème)
chatbot/          corpus d'intentions, assistant, simulateur d'entretien
cv_analyzer/      lecture des PDF et évaluation du CV
data/             construction du dataset et données préparées
database/         persistance SQLite
docs/             dataset, méthodologie, architecture, démonstration, rapport
evaluation/       rapports de métriques
models/           architectures, modèles entraînés, inférence
notebooks/        notebook Google Colab
preprocessing/    nettoyage, tokenisation, compétences, étiquetage
recommendation/   embeddings, recherche, score, parcours
training/         scripts d'entraînement
tests/            tests automatiques
```

Voir aussi [Dataset](docs/DATASET.md), [Méthodologie](docs/METHODOLOGIE.md), [Architecture](docs/ARCHITECTURE.md) et [Démonstration](docs/DEMONSTRATION.md).

## Mettre en ligne

1. Créez un dépôt GitHub et envoyez-y ce dossier. Le fichier `.gitignore` exclut le modèle E5 et les données brutes, trop volumineux.
   Il exclut aussi `domain_corpus.parquet` et `internships.parquet`, qui contiennent les textes complets d'un dataset sans licence déclarée. L'application n'en a pas besoin ; `python -m data.build_dataset` (et le notebook) les recrée.
2. Sur https://share.streamlit.io, créez une application depuis ce dépôt avec `app/main.py` comme fichier principal.
3. Reportez l'adresse du dépôt dans la première cellule du notebook.

Sur Streamlit Community Cloud, la base SQLite est effacée à chaque redémarrage du serveur. C'est suffisant pour une démonstration, pas pour un usage réel.

## Limites

Les annonces sont américaines et datent de 2024 : elles servent à démontrer la méthode. Les étiquettes de domaine sont faibles et les poids du score sont choisis à la main. Le détail figure dans la documentation.

## Crédits

- Dataset : [datastax/linkedin_job_listings](https://huggingface.co/datasets/datastax/linkedin_job_listings), sans licence déclarée sur sa page.
- Modèle : [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT), conversion ONNX par [Xenova](https://huggingface.co/Xenova/multilingual-e5-small).
- Polices : Bricolage Grotesque et Instrument Sans, licence OFL.
- Icônes de la présentation : [Lucide](https://lucide.dev), licence ISC.
