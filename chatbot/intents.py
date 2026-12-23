"""Corpus d'intentions du chatbot, en français.

Corpus rédigé pour ce projet (aucune source externe). Les phrases contenant {d}, {s} ou {v} sont des gabarits
remplis avec des domaines, compétences et villes. Le jeu TEST est écrit séparément, sans gabarit.
"""
SLOTS = {
    "d": ["développement web", "data", "marketing", "finance", "informatique", "design", "comptabilité",
          "ressources humaines", "cybersécurité", "logistique", "génie mécanique", "intelligence artificielle",
          "communication", "droit", "commerce", "biologie"],
    "s": ["Python", "React", "SQL", "Excel", "Java", "Figma", "Power BI", "Docker", "Angular", "machine learning",
          "AutoCAD", "SEO", "JavaScript", "communication", "comptabilité", "PyTorch"],
    "v": ["Boston", "New York", "Chicago", "Casablanca", "Paris", "Austin", "Rabat", "Tétouan", "Seattle"],
}

TRAIN = {
    "chercher_stage": """trouve moi un stage en {d}|je cherche un stage en {d}|je cherche un stage à {v}|stage {d} à {v}
        cherche des offres en {d}|montre moi les stages en {d}|y a-t-il des stages en {d}|liste des stages {d}
        existe-t-il des offres de stage à {v}|je veux faire un stage dans le domaine {d}|stages qui demandent {s}
        quelles offres utilisent {s}|je voudrais un stage avec {s}|des stages à distance en {d}|stage en télétravail
        offres de stage rémunérées|affiche les offres d'entreprises à {v}|recherche stage {s}|un stage de deux mois en {d}
        as-tu des annonces pour un étudiant en {d}|quelles entreprises recrutent des stagiaires en {d}
        quels stages sont disponibles à {v}|j'aimerais travailler dans {d} cet été|stage d'été {d}|offres {d} {v}""",
    "recommandations": """quels stages me recommandes-tu|quelles offres correspondent à mon profil|recommande moi un stage
        quel stage est fait pour moi|donne moi les meilleures offres pour mon profil|qu'est-ce qui me correspond le mieux
        propose moi des stages adaptés à mes compétences|quel est le stage idéal pour moi|tes recommandations pour moi
        quelles sont mes meilleures opportunités|montre mes recommandations|quel stage choisir selon mon profil
        avec mes compétences quel stage puis-je faire|que me conseilles-tu comme stage|classe les offres selon mon profil
        quels stages ont le meilleur score pour moi|suggère moi des offres personnalisées|à quoi puis-je postuler
        selon mon cv quel stage me convient|quelle offre devrais-je viser en priorité""",
    "exigences_offre": """quelles sont les compétences demandées pour ce stage|que demande cette offre|quels sont les prérequis
        quelles compétences faut-il pour un stage en {d}|que faut-il savoir pour travailler en {d}
        quel niveau d'études est exigé|quelles sont les exigences de ce stage|de quoi a-t-on besoin pour un stage {d}
        quels outils sont utilisés dans ce stage|décris moi cette offre|quelles sont les missions du stage
        donne moi les détails de l'offre|quel profil est recherché pour cette offre|combien de temps dure ce stage
        où se déroule ce stage|quelles technologies sont les plus demandées en {d}|est-ce que {s} est demandé en {d}
        compétences les plus recherchées en {d}|quels sont les critères de l'entreprise|que recherche le recruteur
        résume moi cette annonce|quelle est la durée du stage""",
    "competences_manquantes": """quelles compétences me manquent|qu'est-ce qui me manque pour ce stage|quelles sont mes lacunes
        compare mes compétences avec cette offre|que dois-je encore acquérir pour cette offre|analyse mes écarts de compétences
        quels sont mes points faibles pour ce poste|ai-je les compétences requises|est-ce que je suis qualifié pour cette offre
        qu'est-ce que je ne maîtrise pas encore|quelles compétences dois-je améliorer|il me manque quoi pour être pris
        mes compétences suffisent-elles|quel est l'écart entre mon profil et l'offre|suis-je prêt pour ce stage
        quelles sont mes forces et mes faiblesses pour cette offre|montre les compétences manquantes
        ai-je le niveau pour ce stage|qu'est-ce qui bloque ma candidature""",
    "parcours_apprentissage": """comment apprendre {s}|par où commencer pour apprendre {s}|donne moi un plan d'apprentissage
        crée moi un parcours de formation|quelles ressources pour apprendre {s}|comment progresser en {s}
        comment m'améliorer en {s}|quel cours suivre pour {s}|un tutoriel pour {s}|feuille de route pour {d}
        que dois-je apprendre en premier|combien de temps pour apprendre {s}|je veux me former en {d}
        quelles formations suivre pour combler mes lacunes|aide moi à monter en compétences|je débute en {s} que faire
        planifie mon apprentissage|dans quel ordre apprendre ces compétences|recommande des ressources en ligne
        où puis-je apprendre {s}|je veux devenir meilleur en {s}""",
    "conseils_cv": """comment améliorer mon cv|que penses-tu de mon cv|analyse mon cv|corrige mon cv|donne moi des conseils pour mon cv
        mon cv est-il bon|que faut-il mettre dans un cv de stage|comment rédiger un cv|quelle longueur pour un cv
        comment présenter mes projets dans le cv|qu'est-ce qui manque dans mon cv|comment rendre mon cv plus attractif
        faut-il mettre une photo sur le cv|comment décrire mes expériences|quelles rubriques dans un cv
        mon cv est trop long|je n'ai pas d'expérience que mettre dans mon cv|évalue mon cv|quel est le score de mon cv
        comment adapter mon cv à une offre|optimiser mon curriculum vitae""",
    "preparer_candidature": """comment rédiger une lettre de motivation|écris moi une lettre de motivation
        comment postuler à cette offre|aide moi à préparer ma candidature|que mettre dans un mail de candidature
        quand envoyer ma candidature|quels documents faut-il pour postuler|comment relancer un recruteur
        comment contacter l'entreprise|rédige un email pour postuler|comment faire une candidature spontanée
        quand faut-il relancer après une candidature|quelles étapes pour postuler|un modèle de lettre pour {d}
        aide moi à écrire un message au recruteur|comment se démarquer dans une candidature|je veux postuler
        comment convaincre dans ma lettre|que dire dans un message linkedin|prépare mon dossier de candidature""",
    "preparer_entretien": """comment préparer mon entretien|quelles questions pose-t-on en entretien|simule un entretien
        entraîne moi pour un entretien|j'ai un entretien demain|pose moi des questions d'entretien
        comment me présenter en entretien|questions techniques sur {s} en entretien|comment répondre à parlez-moi de vous
        que répondre sur mes défauts|quelles questions poser au recruteur|comment gérer le stress en entretien
        comment s'habiller pour un entretien|je passe un entretien en {d}|préparation entretien {d}
        qu'est-ce que la méthode star|comment réussir un entretien vidéo|teste moi sur {s}
        lance le simulateur d'entretien|exemple de questions pour un entretien en {d}""",
    "suivi_candidatures": """où en sont mes candidatures|combien de candidatures ai-je envoyées|montre mes candidatures
        quel est le statut de ma candidature|quelles candidatures sont en attente|ai-je des candidatures acceptées
        liste de mes candidatures|résumé de mes candidatures|à quelles offres ai-je postulé|suivi de mes demandes
        mes candidatures refusées|quelles entreprises n'ont pas répondu|ai-je reçu des réponses
        état d'avancement de mes candidatures|quelle est ma dernière candidature|bilan de mes candidatures
        combien de réponses positives|quels brouillons me reste-t-il à envoyer""",
    "expliquer_score": """pourquoi ce score|comment est calculé le score de compatibilité|explique moi ce score
        pourquoi cette offre me correspond|que signifie 70 pour cent de compatibilité|pourquoi me recommandes-tu cette offre
        sur quels critères se base le score|pourquoi mon score est faible|comment augmenter mon score
        d'où vient le pourcentage|justifie cette recommandation|quels sont les poids des critères
        pourquoi cette offre est mieux classée que l'autre|détaille la compatibilité|le score est-il fiable
        explique la note de compatibilité|comment fonctionne le matching""",
    "modele_ia": """comment fonctionne ton intelligence artificielle|quel modèle utilises-tu|es-tu basé sur du deep learning
        sur quelles données as-tu été entraîné|quel est le dataset utilisé|quelle est la précision du modèle
        c'est quoi un bilstm|quelle architecture de réseau de neurones|as-tu été entraîné avec pytorch
        quelles sont les performances du modèle|quel est le f1 score du modèle|es-tu un chatgpt
        comment as-tu été entraîné|utilises-tu un transformer|quelles sont les limites du modèle
        combien d'annonces dans la base|d'où viennent les offres|les données sont-elles réelles""",
    "aide": """que peux-tu faire|comment ça marche|aide|aide moi|à quoi sers-tu|quelles sont tes fonctionnalités
        comment utiliser la plateforme|qui es-tu|j'ai besoin d'aide|que sais-tu faire|explique moi l'application
        par où je commence|comment utiliser stagepilot|comment compléter mon profil|présente toi
        quelles questions puis-je te poser|je suis perdu|guide moi""",
    "salutation": """bonjour|salut|bonsoir|hello|coucou|bonjour stagepilot|salut ça va|hey|bonjour comment vas-tu|salam
        bonsoir à toi|bien le bonjour|hello comment ça va|salut toi|re bonjour|yo|bonjour à tous|salam alaykoum""",
    "remerciement": """merci|merci beaucoup|parfait merci|super merci pour ton aide|je te remercie|génial merci|top merci
        merci c'est très utile|au revoir|à bientôt|bonne journée|merci et à plus|c'est parfait|ok merci|bye
        merci infiniment|bonne soirée|excellent merci""",
    "hors_sujet": """quel temps fait-il aujourd'hui|raconte moi une blague|qui a gagné le match|donne moi une recette de tajine
        quelle est la capitale du japon|joue de la musique|qui est le président|combien font 12 fois 8|traduis ce texte en anglais
        quel film regarder ce soir|réserve moi un hôtel à {v}|quel est le prix du bitcoin|parle moi de football
        comment perdre du poids|quelle heure est-il|écris un poème sur la mer|où acheter un téléphone
        quelle est la distance entre la terre et la lune|comment réparer ma voiture|qui a inventé l'électricité
        trouve moi un restaurant à {v}|quel est le sens de la vie|donne moi les résultats de la ligue des champions
        résous cette équation|quelle est la météo à {v}|recommande moi un livre""",
}

TEST = {
    "chercher_stage": """je suis à la recherche d'un stage en développement mobile|tu peux me trouver quelque chose à San Francisco
        y aurait-il une place de stagiaire en audit|envie d'un stage dans le secteur de la santé|offres pour analyste de données
        des boîtes qui prennent des stagiaires en design|montre des annonces full remote|un stage où on code en C++""",
    "recommandations": """dis-moi quelles annonces collent à mon profil|sélectionne les trois meilleurs stages pour moi
        vers quel poste devrais-je m'orienter|qu'est-ce que tu me proposes vu mon parcours|le top des offres pour moi
        laquelle de ces offres me va le mieux|trouve ce qui me ressemble""",
    "exigences_offre": """c'est quoi les conditions pour ce poste|il faut connaître quoi pour un stage en data
        l'annonce demande quel diplôme|quelles seront mes tâches dans ce stage|quels logiciels faut-il maîtriser en design
        dis m'en plus sur cette offre|quelles qualifications attend l'employeur""",
    "competences_manquantes": """qu'est-ce que je dois encore travailler pour décrocher ce poste|suis-je assez compétent pour cette annonce
        où sont mes lacunes|est-ce que mon profil est suffisant|quelles connaissances me font défaut
        mes manques par rapport à l'offre|je corresponds à combien de compétences demandées""",
    "parcours_apprentissage": """je veux apprendre Kubernetes rapidement|un bon cours pour débuter en statistiques
        quel programme suivre pour maîtriser Django|comment devenir bon en négociation|établis un planning de formation
        des tutos pour TypeScript|j'aimerais me perfectionner en Excel""",
    "conseils_cv": """mon curriculum est-il convaincant|quelles erreurs éviter dans un cv|relis mon cv s'il te plaît
        comment mettre en valeur mes stages passés dans mon cv|un cv d'une page suffit-il
        quels mots clés ajouter à mon cv|que changer dans mon cv""",
    "preparer_candidature": """génère une lettre pour cette entreprise|comment écrire au responsable du recrutement
        que joindre à ma demande de stage|je n'ai pas eu de retour dois-je envoyer un rappel|astuces pour une bonne lettre de motivation
        objet du mail pour demander un stage|comment envoyer ma candidature""",
    "preparer_entretien": """je rencontre un recruteur la semaine prochaine|fais-moi passer un faux entretien
        quelles sont les questions pièges des recruteurs|comment parler de mes points faibles à l'oral d'embauche
        interroge moi comme un recruteur|conseils pour un entretien par visio|que dire quand on me demande de me présenter""",
    "suivi_candidatures": """est-ce qu'une entreprise m'a accepté|fais le point sur mes candidatures|j'ai postulé où déjà
        nombre de candidatures en cours|rappelle moi les stages auxquels j'ai candidaté|quelles candidatures ont été rejetées""",
    "expliquer_score": """comment tu calcules la compatibilité|pourquoi seulement 45 %|qu'est-ce qui fait baisser ma note
        sur quoi repose le pourcentage affiché|pourquoi cette annonce arrive en premier|la compatibilité prend en compte quoi""",
    "modele_ia": """quelle technologie se cache derrière toi|tes réponses viennent d'un réseau de neurones|avec quel corpus as-tu appris
        quel est ton taux de réussite|de quand datent les annonces|c'est du machine learning ou des règles""",
    "aide": """explique ce que tu sais faire|je ne sais pas comment utiliser ce site|tu sers à quoi exactement
        quelles sont les possibilités ici|montre moi comment démarrer|c'est quoi stagepilot""",
    "salutation": """bonjour à toi|coucou ça va|hello stagepilot|salut l'assistant|bonsoir comment allez-vous|hey salut""",
    "remerciement": """un grand merci|merci pour ces conseils|c'est gentil merci|super bonne journée à toi|à la prochaine|nickel merci""",
    "hors_sujet": """il va pleuvoir demain|quelle est la population de la Chine|conseille moi une série|comment faire un gâteau au chocolat
        qui a peint la Joconde|combien coûte un billet d'avion|donne moi le score du Barça|calcule la racine carrée de 144""",
}


def prepare(text: str) -> str:
    """Mise en forme commune à l'entraînement et à l'utilisation : casse, tirets et ponctuation finale."""
    text = text.lower().replace("’", "'").replace("-", " ")
    return " ".join(text.split()).strip(" ?!.,;:")


def _split(block: str) -> list[str]:
    return [p.strip() for line in block.splitlines() for p in line.split("|") if p.strip()]


def train_examples(per_template: int = 6) -> list[tuple[str, str, str]]:
    """(phrase, intention, gabarit). Les valeurs des gabarits sont tirées de façon déterministe."""
    out = []
    for intent, block in TRAIN.items():
        for k, template in enumerate(_split(block)):
            if "{" not in template:
                out.append((template, intent, template))
                continue
            for i in range(per_template):
                values = {slot: v[(i * 5 + k * 3 + j) % len(v)] for j, (slot, v) in enumerate(SLOTS.items())}
                out.append((template.format(**values), intent, template))
    return out


def test_examples() -> list[tuple[str, str]]:
    return [(p, intent) for intent, block in TEST.items() for p in _split(block)]


INTENTS = list(TRAIN)
