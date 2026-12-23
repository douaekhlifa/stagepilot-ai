# Dataset

## Source

| Élément | Valeur |
|---|---|
| Nom | `datastax/linkedin_job_listings` |
| Lien | https://huggingface.co/datasets/datastax/linkedin_job_listings |
| Hébergement | Hugging Face |
| Contenu | Offres d'emploi et de stage publiées sur LinkedIn |
| Période | 24 mars au 20 avril 2024 |
| Volume | 123 849 lignes, 31 colonnes |
| Format | Conversion Parquet fournie par Hugging Face (environ 240 Mo) |
| Licence | Non précisée sur la page Hugging Face au moment du téléchargement |

Une autre copie sur Hugging Face, [MichaelYitzchak/LinkedInJobPostings](https://huggingface.co/datasets/MichaelYitzchak/LinkedInJobPostings), présente presque les mêmes colonnes et cite le dataset Kaggle « arshkon/linkedin-job-postings » comme source d'une version de 123 850 lignes. Le dataset utilisé ici provient donc probablement du même jeu, mais sa page ne le confirme pas.

L'absence de licence explicite limite l'usage : ce projet est académique et les textes appartiennent à leurs auteurs. Vérifiez les droits avant toute utilisation commerciale.

## Colonnes utilisées

| Colonne | Usage |
|---|---|
| `job_id` | Identifiant |
| `title` | Affichage et étiquetage faible |
| `description` | Entrée des modèles, extraction des compétences, de la durée et du niveau |
| `company_name` | Affichage et découpage des jeux par entreprise |
| `location`, `remote_allowed` | Filtres et critère de localisation |
| `formatted_work_type` | Type de stage |
| `listed_time` | Date de publication |
| `job_posting_url` | Lien d'origine |

`skills_desc` est vide à 98 % : les compétences sont donc extraites du texte de la description.

## Nettoyage

| Étape | Lignes restantes |
|---|---|
| Dataset d'origine | 123 849 |
| Descriptions d'au moins 200 caractères | 123 184 |
| Suppression des descriptions identiques | 106 889 |
| Offres étiquetées par les règles, hors stages | 53 997 |
| Corpus limité à 2 500 offres par domaine | 24 796 |

Le texte est débarrassé des balises HTML, des URL et des adresses e-mail.

## Stages réels et données dérivées

**Les 1 470 stages du catalogue sont de vraies annonces du dataset.** Aucune annonce n'a été inventée. Une annonce est retenue si son intitulé contient « intern », « internship » ou « co-op », ou si son type est « Internship » et que la description le confirme.

Ces champs sont **dérivés** par le projet, ils n'existent pas dans le dataset :

- domaine : prédit par le modèle ;
- compétences : extraites avec un référentiel de 126 entrées ;
- durée : extraite du texte, présente dans 242 annonces seulement, sinon affichée « non précisée » ;
- niveau d'études : extrait du texte.

## Étiquettes des domaines

Le dataset ne fournit pas de domaine. L'étiquette vient de règles appliquées à l'intitulé (`preprocessing/labeling.py`). Une offre qui correspond à plusieurs domaines est écartée. C'est de la **supervision faible**, pas une annotation humaine.

Trois précautions limitent la fuite d'information :

1. le modèle lit la description, d'où l'intitulé exact est retiré ;
2. une entreprise n'apparaît que dans un seul jeu (entraînement, validation ou test) ;
3. les stages sont exclus de l'entraînement et forment un second jeu de test.

## Corpus d'intentions du chatbot

`chatbot/intents.py` contient un corpus en français **rédigé pour ce projet** : 556 phrases d'entraînement et de validation, 101 phrases de test écrites séparément, 15 intentions. Ce n'est pas un dataset public.

## Limites

- Annonces américaines, en anglais, datant de 2024 : elles servent à démontrer la méthode, pas à postuler.
- Les étiquettes reproduisent les erreurs éventuelles des règles.
- Les règles écartent les intitulés ambigus, donc le corpus est plus simple que la réalité.
- Le Maroc et la France sont absents. La page « Analyser une offre » permet d'ajouter des annonces locales.

## Recréer le corpus

`python -m data.build_dataset` recrée les deux fichiers de textes, absents du dépôt public. Les annonces, les étiquettes et le découpage sont identiques à ceux de l'entraînement. Pour environ 630 textes sur 24 796, le retrait de l'intitulé diffère de quelques mots, car son ordre n'était pas fixé dans la première version du script. L'effet sur le BiLSTM est faible : 82,6 % de F1 macro sur le test recréé, contre 82,7 % sur l'original.
