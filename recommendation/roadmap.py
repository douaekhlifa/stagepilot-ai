"""Écarts de compétences et parcours d'apprentissage lié à une offre."""
from __future__ import annotations

from urllib.parse import quote_plus

from preprocessing.skills import SKILLS
from recommendation.matching import LEVEL_NAMES, PRIOR, Match

RESOURCES: dict[str, tuple[str, str]] = {
    "Python": ("Tutoriel officiel Python (français)", "https://docs.python.org/fr/3/tutorial/"),
    "Java": ("Dev.java, tutoriels officiels", "https://dev.java/learn/"),
    "JavaScript": ("MDN, guide JavaScript", "https://developer.mozilla.org/fr/docs/Web/JavaScript/Guide"),
    "TypeScript": ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html"),
    "C++": ("LearnCpp", "https://www.learncpp.com/"),
    "C#": ("Microsoft Learn, C#", "https://learn.microsoft.com/fr-fr/dotnet/csharp/"),
    "PHP": ("Manuel PHP (français)", "https://www.php.net/manual/fr/"),
    "Go": ("A Tour of Go", "https://go.dev/tour/"),
    "Kotlin": ("Documentation Kotlin", "https://kotlinlang.org/docs/home.html"),
    "Swift": ("The Swift Programming Language", "https://docs.swift.org/swift-book/"),
    "R": ("R for Data Science", "https://r4ds.hadley.nz/"),
    "HTML": ("MDN, apprendre HTML", "https://developer.mozilla.org/fr/docs/Web/HTML"),
    "CSS": ("MDN, apprendre CSS", "https://developer.mozilla.org/fr/docs/Web/CSS"),
    "Tailwind CSS": ("Documentation Tailwind CSS", "https://tailwindcss.com/docs"),
    "Bootstrap": ("Documentation Bootstrap", "https://getbootstrap.com/docs/"),
    "React": ("React, documentation officielle", "https://fr.react.dev/learn"),
    "Angular": ("Angular, tutoriels officiels", "https://angular.dev/tutorials"),
    "Vue.js": ("Vue.js, guide officiel", "https://vuejs.org/guide/introduction.html"),
    "Node.js": ("Node.js, Learn", "https://nodejs.org/en/learn"),
    "Django": ("Tutoriel Django (français)", "https://docs.djangoproject.com/fr/stable/intro/tutorial01/"),
    "Flask": ("Documentation Flask", "https://flask.palletsprojects.com/"),
    "Spring Boot": ("Guides Spring", "https://spring.io/guides"),
    "Laravel": ("Documentation Laravel", "https://laravel.com/docs"),
    ".NET": ("Microsoft Learn, .NET", "https://learn.microsoft.com/fr-fr/dotnet/"),
    "SQL": ("SQLBolt, exercices interactifs", "https://sqlbolt.com/"),
    "MongoDB": ("MongoDB University", "https://learn.mongodb.com/"),
    "Excel": ("Microsoft, formation Excel", "https://support.microsoft.com/fr-fr/excel"),
    "Power BI": ("Microsoft Learn, Power BI", "https://learn.microsoft.com/fr-fr/power-bi/"),
    "Tableau": ("Tableau, vidéos de formation", "https://www.tableau.com/learn/training"),
    "Pandas": ("Pandas, premiers pas", "https://pandas.pydata.org/docs/getting_started/"),
    "Statistiques": ("Khan Academy, statistiques", "https://fr.khanacademy.org/math/statistics-probability"),
    "Machine Learning": ("Google, cours intensif de Machine Learning",
                         "https://developers.google.com/machine-learning/crash-course"),
    "Deep Learning": ("Dive into Deep Learning", "https://d2l.ai/"),
    "PyTorch": ("Tutoriels PyTorch", "https://pytorch.org/tutorials/"),
    "TensorFlow": ("Tutoriels TensorFlow", "https://www.tensorflow.org/tutorials"),
    "NLP": ("Hugging Face, cours NLP", "https://huggingface.co/learn"),
    "Computer Vision": ("Tutoriels OpenCV", "https://docs.opencv.org/4.x/d9/df8/tutorial_root.html"),
    "Git": ("Pro Git (français)", "https://git-scm.com/book/fr/v2"),
    "Docker": ("Docker, Get started", "https://docs.docker.com/get-started/"),
    "Kubernetes": ("Tutoriels Kubernetes", "https://kubernetes.io/fr/docs/tutorials/"),
    "AWS": ("AWS Skill Builder", "https://skillbuilder.aws/"),
    "Azure": ("Microsoft Learn, Azure", "https://learn.microsoft.com/fr-fr/azure/"),
    "Google Cloud": ("Google Cloud, formations", "https://cloud.google.com/learn/training"),
    "Linux": ("Linux Journey", "https://linuxjourney.com/"),
    "Agile / Scrum": ("Le Guide Scrum", "https://scrumguides.org/"),
    "Réseaux": ("Cisco Networking Academy", "https://www.netacad.com/"),
    "Cybersécurité": ("OWASP Top 10", "https://owasp.org/www-project-top-ten/"),
    "Figma": ("Figma Learn", "https://help.figma.com/"),
    "SEO": ("Google Search Central, guide SEO",
            "https://developers.google.com/search/docs/fundamentals/seo-starter-guide"),
    "Google Analytics": ("Google Skillshop", "https://skillshop.withgoogle.com/"),
    "Marketing digital": ("Google Skillshop", "https://skillshop.withgoogle.com/"),
    "CRM": ("Salesforce Trailhead", "https://trailhead.salesforce.com/fr"),
    "SAP": ("SAP Learning", "https://learning.sap.com/"),
}

# Par catégorie : (pourquoi c'est important, exercice pratique, heures indicatives pour un débutant)
_CATEGORY = {
    "Programmation": ("C'est un langage de travail : il intervient dès les premières tâches du stage.",
                      "Écrire un petit programme complet et le publier sur GitHub", 35),
    "Web": ("Cette technologie structure l'application sur laquelle l'équipe travaille.",
            "Construire une mini-application avec trois écrans", 30),
    "Données": ("Vous en aurez besoin pour extraire, contrôler et présenter des données fiables.",
                "Analyser un jeu de données public et en présenter trois conclusions", 20),
    "IA": ("Elle conditionne votre capacité à entraîner, évaluer et expliquer un modèle.",
           "Entraîner un modèle sur un jeu de données public et mesurer ses erreurs", 40),
    "Outils & Cloud": ("Les équipes s'en servent chaque jour pour collaborer et livrer.",
                       "Intégrer l'outil dans l'un de vos projets existants", 12),
    "Réseaux & Sécurité": ("Elle est nécessaire pour diagnostiquer et protéger une infrastructure.",
                           "Monter un laboratoire virtuel et documenter un diagnostic", 30),
    "Design": ("Elle permet de produire des livrables directement utilisables par l'équipe.",
               "Refaire l'interface d'un service existant et justifier vos choix", 18),
    "Ingénierie": ("Elle sert à produire et vérifier des plans ou des procédés.",
                   "Modéliser une pièce ou un procédé simple et rédiger sa fiche technique", 30),
    "Marketing": ("Elle sert à concevoir des campagnes et à en mesurer l'effet.",
                  "Préparer une mini-campagne avec un objectif et un indicateur", 12),
    "Commerce": ("Elle intervient directement dans la relation avec les clients.",
                 "Simuler un échange client complet et rédiger son compte rendu", 10),
    "Finance": ("Elle fonde la fiabilité des chiffres que vous présenterez.",
                "Traiter un cas réel à partir des comptes publiés d'une entreprise", 22),
    "RH & Droit": ("Elle encadre les décisions de l'équipe et limite les risques.",
                   "Rédiger une note de synthèse sur un cas concret", 15),
    "Opérations": ("Elle permet de suivre les délais, les coûts et les ressources.",
                   "Planifier un projet fictif avec jalons et risques", 12),
    "Sciences & Santé": ("Elle garantit des gestes et des résultats conformes aux protocoles.",
                         "Rédiger un protocole détaillé avec ses contrôles", 25),
    "Bureautique": ("Elle est utilisée quotidiennement pour les rapports et présentations.",
                    "Produire un document professionnel complet", 6),
    "Savoir-être": ("Les recruteurs l'évaluent en entretien à partir de situations vécues.",
                    "Préparer un exemple vécu selon la méthode STAR", 3),
}


# Raison et exercice propres aux compétences les plus fréquentes ; les autres utilisent leur catégorie
_SPECIFIC = {
    "Python": ("Python sert à automatiser des tâches et à analyser des données dans la plupart des équipes techniques.", "Automatiser un traitement de fichiers et publier le script"),
    "Java": ("Java fait tourner une grande partie des applications d'entreprise.", "Développer une petite application de gestion avec tests"),
    "JavaScript": ("JavaScript rend les pages interactives et reste la base de tous les frameworks web.", "Créer une application de liste de tâches sans framework"),
    "TypeScript": ("TypeScript détecte les erreurs avant l'exécution, ce qui sécurise le travail à plusieurs.", "Convertir un projet JavaScript existant en TypeScript"),
    "HTML": ("HTML structure chaque page web et conditionne son accessibilité.", "Structurer une page complète avec des balises sémantiques"),
    "CSS": ("CSS détermine la mise en page et l'adaptation au mobile.", "Reproduire une page existante en version mobile et bureau"),
    "React": ("React permet de construire l'interface à partir de composants réutilisables.", "Construire un tableau de bord avec trois composants reliés à une API"),
    "Angular": ("Angular fournit la structure complète de l'application : composants, services et routage.", "Construire une application de trois écrans avec un service partagé"),
    "Node.js": ("Node.js permet d'écrire le serveur et les API en JavaScript.", "Créer une API avec quatre routes et la tester"),
    "API REST": ("Les API relient l'interface, les données et les services externes.", "Concevoir et documenter une API de cinq routes"),
    "SQL": ("SQL donne un accès direct aux données de l'entreprise, sans dépendre d'un tiers.", "Répondre à dix questions sur une base publique, avec jointures"),
    "Excel": ("Excel reste l'outil commun pour partager des chiffres entre services.", "Nettoyer un fichier réel et le résumer par un tableau croisé dynamique"),
    "Google Sheets": ("Google Sheets permet à plusieurs personnes de suivre les mêmes chiffres en direct.", "Créer un suivi partagé avec filtres et graphique"),
    "Power BI": ("Power BI transforme des données brutes en tableaux de bord que les décideurs consultent.", "Construire un tableau de bord de trois pages sur des ventes"),
    "Tableau": ("Tableau sert à explorer les données visuellement et à partager les résultats.", "Publier une visualisation interactive sur Tableau Public"),
    "Pandas": ("Pandas accélère le nettoyage et l'analyse de données en Python.", "Nettoyer et analyser un fichier de 10 000 lignes"),
    "Analyse de données": ("L'analyse relie une question métier à une conclusion vérifiable.", "Rédiger une étude d'une page à partir d'un jeu de données public"),
    "Visualisation de données": ("Un graphique clair fait gagner du temps à ceux qui doivent décider.", "Refaire trois graphiques confus et expliquer vos choix"),
    "Statistiques": ("Les statistiques évitent de prendre un hasard pour une tendance.", "Comparer deux groupes avec un test et interpréter le résultat"),
    "ETL": ("Les pipelines ETL garantissent que les analyses reposent sur des données à jour.", "Créer un script qui extrait, nettoie et charge des données"),
    "R": ("R est très utilisé pour les études statistiques et la recherche.", "Reproduire dans R une analyse déjà faite dans Python"),
    "Machine Learning": ("Le machine learning permet de prédire ou de classer à partir d'exemples passés.", "Entraîner deux modèles, comparer leurs erreurs et conclure"),
    "Deep Learning": ("Le deep learning traite le texte et l'image, que les modèles classiques gèrent mal.", "Entraîner un petit réseau et tracer ses courbes d'apprentissage"),
    "NLP": ("Le NLP permet d'exploiter les textes : avis, messages ou documents.", "Classer des avis clients et analyser les erreurs"),
    "Git": ("Git conserve l'historique du code et permet de travailler à plusieurs sans l'écraser.", "Gérer un projet avec branches et demandes de fusion"),
    "Docker": ("Docker garantit que l'application fonctionne de la même façon partout.", "Mettre une application existante dans une image Docker"),
    "AWS": ("AWS héberge les applications et les données de nombreuses entreprises.", "Déployer un site statique avec l'offre gratuite"),
    "Linux": ("La plupart des serveurs fonctionnent sous Linux.", "Administrer une machine virtuelle : utilisateurs, services, journaux"),
    "Agile / Scrum": ("Les équipes organisent leur travail en cycles courts et en rituels Scrum.", "Mener un projet de deux semaines avec un tableau de tâches"),
    "UX/UI": ("L'UX évite de développer des écrans que personne ne sait utiliser.", "Tester un parcours avec trois personnes et le corriger"),
    "Figma": ("Figma est l'espace commun entre designers et développeurs.", "Créer un prototype cliquable de cinq écrans"),
    "Réseaux sociaux": ("Les réseaux sociaux sont souvent le premier contact avec la marque.", "Tenir un calendrier éditorial de deux semaines et mesurer l'engagement"),
    "SEO": ("Le SEO attire des visiteurs sans budget publicitaire.", "Auditer un site et proposer cinq corrections"),
    "Création de contenu": ("Un contenu régulier et utile entretient la relation avec le public.", "Produire trois contenus sur un même thème, pour trois formats"),
    "CRM": ("Le CRM garde la mémoire de chaque échange avec les clients.", "Suivre dix contacts fictifs dans un CRM gratuit"),
    "Comptabilité": ("La comptabilité fonde la fiabilité de tous les chiffres financiers.", "Tenir le journal et le bilan d'une entreprise fictive"),
    "Analyse financière": ("L'analyse financière éclaire les choix d'investissement et de budget.", "Analyser les comptes publiés d'une entreprise cotée"),
    "Gestion de projet": ("La gestion de projet rend visibles les délais, les risques et les responsabilités.", "Planifier un projet avec jalons, risques et bilan"),
    "SolidWorks": ("SolidWorks sert à concevoir et vérifier une pièce avant sa fabrication.", "Modéliser un assemblage de cinq pièces avec ses plans"),
    "AutoCAD": ("AutoCAD produit les plans qui servent de référence à la fabrication ou au chantier.", "Dessiner et coter un plan complet aux normes"),
}


def why(skill: str) -> str:
    return _SPECIFIC[skill][0] if skill in _SPECIFIC else _CATEGORY[SKILLS[skill].category][0]


def resource(skill: str) -> tuple[str, str]:
    if skill in RESOURCES:
        return RESOURCES[skill]
    return f"Coursera, cours « {skill} »", f"https://www.coursera.org/search?query={quote_plus(skill)}"


def build_roadmap(match: Match, student: dict[str, int]) -> list[dict]:
    """Étapes triées par gain attendu : poids de la compétence multiplié par le crédit manquant."""
    total = sum(s.weight for s in match.skills) + PRIOR
    weight = match.weights.get("skills", 0)
    steps = []
    for s in match.skills:
        if s.status == "acquired":
            continue
        _, practice, hours = _CATEGORY[SKILLS[s.name].category]
        practice = _SPECIFIC.get(s.name, (None, practice))[1]
        started = s.name in student
        base = f"Vous partez de votre niveau {LEVEL_NAMES[student[s.name]].lower()}." if started else \
            f"Appuyez-vous sur {s.via}, que vous connaissez déjà." if s.via else "Vous partez des bases."
        # Gain si la compétence atteint le niveau intermédiaire (crédit 0,85)
        gain = 100 * weight * s.weight * max(0.0, 0.85 - s.credit) / total
        title, url = resource(s.name)
        steps.append({"skill": s.name, "status": s.status, "gain": round(gain, 1), "why": why(s.name),
                      "start": base, "practice": practice, "hours": round(hours * (0.6 if s.credit else 1)),
                      "objective": f"Atteindre un niveau intermédiaire en {s.name} et pouvoir le montrer sur un exemple.",
                      "resource": title, "url": url, "soft": SKILLS[s.name].is_soft})
    steps.sort(key=lambda x: (x["soft"], -x["gain"], x["hours"], x["skill"]))
    hard = [x for x in steps if not x["soft"]]
    for i, x in enumerate(steps):
        x["priority"] = ("Complémentaire" if x["soft"] else
                         "Haute" if i < max(1, len(hard) / 3) else "Moyenne" if i < 2 * len(hard) / 3 else "Complémentaire")
    return steps
