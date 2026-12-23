"""Assistant conversationnel de StagePilot.

1. Le modèle d'intention (Deep Learning) comprend la demande.
2. Les entités (compétences, domaine, ville, offre citée) sont extraites du message.
3. La réponse est construite à partir des données réelles : catalogue, profil, scores, candidatures.
Aucun modèle génératif n'est utilisé : l'assistant ne peut pas inventer une offre.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache

from chatbot.intents import prepare
from cv_analyzer.feedback import review_cv
from models.inference import REPORTS, intent_model
from preprocessing.skills import SKILLS, extract_skills
from preprocessing.text import normalize
from recommendation import engine
from recommendation.domains import DOMAINS
from recommendation.matching import LABELS, WEIGHTS, Match, match, pct
from recommendation.roadmap import build_roadmap, resource, why

THRESHOLD = 0.42
INTENT_LABELS = {
    "chercher_stage": "Rechercher des stages", "recommandations": "Voir mes recommandations",
    "exigences_offre": "Connaître les exigences", "competences_manquantes": "Analyser mes écarts",
    "parcours_apprentissage": "Apprendre une compétence", "conseils_cv": "Améliorer mon CV",
    "preparer_candidature": "Préparer ma candidature", "preparer_entretien": "Préparer un entretien",
    "suivi_candidatures": "Suivre mes candidatures", "expliquer_score": "Comprendre un score",
    "modele_ia": "Fonctionnement de l'IA", "aide": "Aide", "salutation": "Salutation",
    "remerciement": "Remerciement", "hors_sujet": "Hors sujet",
}
_DOMAIN_WORDS = {
    "Développement logiciel": r"developpement (web|mobile|logiciel|informatique)|developpeu|programmation|informatique|coder|\bcode\b|software",
    "Data & IA": r"\bdata\b|donnees|intelligence artificielle|\bia\b|machine learning|deep learning|business intelligence",
    "Réseaux, systèmes & sécurité": r"reseaux? informatique|cyber|securite informatique|administrat\w+ systeme|support informatique",
    "Design & création": r"\bdesign|graphis|\bux\b|audiovisuel|video",
    "Marketing & communication": r"marketing|en communication|reseaux sociaux|journalis|evenementiel",
    "Commerce & vente": r"commerc|\bvente|business development",
    "Finance & comptabilité": r"financ|comptab|audit|banque|fiscal",
    "Ressources humaines": r"ressources humaines|\brh\b|recrutement de|human resources",
    "Ingénierie & industrie": r"genie|ingenieri|mecani|electri|industri|\bbtp\b",
    "Santé & sciences": r"sante|biolog|chimi|pharma|medic|laborato|infirmi",
    "Juridique": r"\bdroit\b|juridi|avocat",
    "Logistique & opérations": r"logisti|supply|achats|transport",
}
_ORDINALS = [(r"\b(1|premiere?|1ere)\b", 0), (r"\b(2|deuxieme|seconde|2e|2eme)\b", 1), (r"\b(3|troisieme|3e|3eme)\b", 2),
             (r"\b(4|quatrieme|4e)\b", 3), (r"\b(5|cinquieme|5e)\b", 4), (r"\bderniere? (offre|annonce|stage)", -1)]
_ABSENT = ["casablanca", "rabat", "tetouan", "tanger", "marrakech", "fes", "agadir", "meknes", "oujda", "kenitra", "maroc",
           "paris", "lyon", "marseille", "toulouse", "france", "madrid", "espagne", "londres", "bruxelles", "tunis", "alger"]


def classify(text: str) -> tuple[str, float, list[tuple[str, float]]]:
    model = intent_model()
    p = model.predict([prepare(text)])[0]
    order = p.argsort()[::-1]
    return model.labels[order[0]], float(p[order[0]]), [(model.labels[i], float(p[i])) for i in order[:3]]


@lru_cache(maxsize=1)
def _cities() -> list[str]:
    places = {p.split(",")[0].strip() for p in engine.catalog().place}
    return sorted((p for p in places if len(p) > 3 and "united states" not in p and "metropolitan" not in p),
                  key=len, reverse=True)


def entities(text: str) -> dict:
    norm = normalize(text)
    city = next((c for c in _cities() if re.search(rf"\b(a|au|vers|sur|de|in) {re.escape(c)}\b|^{re.escape(c)}$", norm)), None)
    absent = next((c for c in _ABSENT if re.search(rf"\b{c}\b", norm)), None)
    domain = next((d for d, p in _DOMAIN_WORDS.items() if re.search(p, norm)), None)
    order = None
    if re.search(r"\b(offre|stage|annonce|la|le|numero|n)\b", norm):
        order = next((i for p, i in _ORDINALS if re.search(p, norm)), None)
        if re.search(r"\bstage de (un|deux|trois|\d+) mois|\d+ (mois|semaines)", norm):
            order = None
    skills = [s for s in extract_skills(text) if not SKILLS[s].is_soft]
    return {"skills": skills, "domain": domain, "city": city, "absent": absent, "order": order,
            "remote": bool(re.search(r"distance|teletravail|remote", norm))}


class Assistant:
    """`state` conserve l'offre en cours et la dernière liste affichée entre deux messages."""

    def __init__(self, profile: dict, scores: dict[str, Match], applications: list[dict], state: dict,
                 custom: list[dict] | None = None, cv: dict | None = None):
        self.profile, self.scores, self.applications = profile, scores, applications
        self.state, self.cv = state, cv
        self.custom = {o["id"]: o for o in custom or []}

    # --- Accès aux données ---------------------------------------------------
    def offer(self, oid: str | None) -> dict | None:
        return self.custom.get(oid) or engine.by_id().get(oid)

    def score(self, offer: dict) -> Match | None:
        if not engine.has_profile(self.profile):
            return None
        return self.scores.get(offer["id"]) or match(self.profile, offer)

    def current(self, ent: dict) -> dict | None:
        shown = self.state.get("shown", [])
        if ent["order"] is not None and shown and ent["order"] < len(shown):
            self.state["offer"] = shown[ent["order"]]
        return self.offer(self.state.get("offer"))

    def show(self, offers: list[dict]) -> list[str]:
        ids = [o["id"] for o in offers]
        if ids:
            self.state["shown"], self.state["offer"] = ids, ids[0]
        return ids

    # --- Réponse -------------------------------------------------------------
    def reply(self, text: str) -> dict:
        text = text.strip()[:600]
        intent, confidence, top = classify(text)
        ent = entities(text)
        if confidence < THRESHOLD:
            # Une entité claire suffit à lancer une recherche, sinon l'assistant demande une précision
            if ent["skills"] or ent["domain"] or ent["city"]:
                intent = "chercher_stage"
            else:
                options = [INTENT_LABELS[i] for i, _ in top if i not in ("hors_sujet", "salutation", "remerciement")]
                return self._out("Je ne suis pas certain d'avoir compris votre demande. Souhaitez-vous l'une de ces actions ?",
                                 "incertain", confidence, suggestions=options or [INTENT_LABELS["aide"]])
        shown = self.state.get("shown", [])
        if ent["order"] is not None and shown and ent["order"] >= len(shown):
            return self._out(f"La dernière liste ne contient que {len(shown)} offre{'s' if len(shown) > 1 else ''}. "
                             "Laquelle vous intéresse ?", intent, confidence, suggestions=["Décris-moi la première offre"])
        out = getattr(self, f"_{intent}")(text, ent)
        out.update(intent=intent, confidence=round(confidence, 3))
        return out

    @staticmethod
    def _out(text: str, intent: str = "", confidence: float = 0.0, offers=(), page: str | None = None,
             suggestions=()) -> dict:
        return {"text": text, "intent": intent, "confidence": round(confidence, 3), "offers": list(offers),
                "page": page, "suggestions": list(suggestions)}

    def _need_profile(self) -> dict:
        return self._out("Il me faut d'abord votre spécialité et vos compétences. Complétez votre profil ou importez "
                         "votre CV : je pourrai ensuite comparer chaque offre à votre situation.", page="profil",
                         suggestions=["Comment compléter mon profil ?", "Montre-moi des stages en data"])

    def _chercher_stage(self, text: str, ent: dict) -> dict:
        query = text if not (ent["skills"] or ent["domain"]) else " ".join([*ent["skills"], ent["domain"] or ""])
        found = engine.search(query, domains=[ent["domain"]] if ent["domain"] else (), location=ent["city"] or "",
                              skills=ent["skills"][:2], remote=ent["remote"])
        note = ""
        if ent["absent"] and not ent["city"]:
            note = (f"Le catalogue ne contient aucune offre pour « {ent['absent'].title()} » : ses annonces proviennent "
                    "surtout des États-Unis. Vous pouvez ajouter une annonce locale dans « Analyser une offre ». ")
        if found.empty and (ent["domain"] or ent["skills"]):
            found = engine.search(query, location=ent["city"] or "")
            note += "Aucune offre ne remplit tous vos critères, voici les plus proches. " if len(found) else ""
        if found.empty:
            return self._out(note + "Je n'ai trouvé aucune offre correspondante. Essayez un autre domaine ou une autre ville.",
                             suggestions=["Stages à distance", "Montre-moi des stages en marketing"])
        offers = [self.offer(i) for i in found.id.head(4)]
        crit = [c for c in [ent["domain"], ", ".join(ent["skills"]), (ent["city"] or "").title(),
                            "à distance" if ent["remote"] else ""] if c]
        return self._out(f"{note}J'ai trouvé **{len(found)} offre{'s' if len(found) > 1 else ''}**"
                         f"{' pour ' + ' · '.join(crit) if crit else ''}.{' Voici les plus pertinentes.' if len(found) > 1 else ''}",
                         offers=self.show(offers), page="recherche",
                         suggestions=["Quelles compétences me manquent pour la première ?", "Décris-moi la deuxième offre"])

    def _recommandations(self, text: str, ent: dict) -> dict:
        if not engine.has_profile(self.profile):
            return self._need_profile()
        scores = self.scores
        if ent["domain"]:
            scores = {k: m for k, m in scores.items() if self.offer(k)["domain"] == ent["domain"]}
        best = engine.recommend(scores, 4)
        if not best:
            return self._out("Je n'ai pas d'offre à recommander pour ce domaine.", page="recherche")
        offer, m = best[0]
        reason = m.reasons[0] if m.reasons else ""
        return self._out(f"D'après votre profil, je vous conseille d'abord **{offer['title']}** chez {offer['company']}, "
                         f"compatible à **{m.score} %**. {reason}", offers=self.show([o for o, _ in best]),
                         suggestions=["Pourquoi ce score ?", "Quelles compétences me manquent ?"])

    def _exigences_offre(self, text: str, ent: dict) -> dict:
        generic = (ent["domain"] or ent["skills"]) and ent["order"] is None
        offer = None if generic else self.current(ent)
        if offer:
            skills = sorted(offer["skill_counts"], key=lambda s: -offer["skill_counts"][s])
            hard = [s for s in skills if not SKILLS[s].is_soft][:8]
            soft = [s for s in skills if SKILLS[s].is_soft][:4]
            level = {0: "lycée", 1: "études supérieures en cours", 4: "niveau master", 5: "niveau doctorat"}
            lines = [f"**{offer['title']}** · {offer['company']} · {offer['location'] or 'lieu non précisé'}",
                     f"- Domaine : {offer['domain']}",
                     f"- Compétences techniques : {', '.join(hard) or 'aucune repérée dans le texte'}",
                     f"- Savoir-être : {', '.join(soft) or 'non précisé'}",
                     f"- Niveau : {level.get(offer.get('min_years'), 'non précisé')}",
                     f"- Durée : {offer.get('duration') or 'non précisée dans l’annonce'}"]
            return self._out("\n".join(lines), offers=[offer["id"]],
                             suggestions=["Quelles compétences me manquent ?", "Prépare-moi à l'entretien"])
        if ent["skills"] and not ent["domain"]:
            s = ent["skills"][0]
            df = engine.catalog()
            hits = df[df.skill_counts.map(lambda c: s in c)]
            top = ", ".join(hits.domain.value_counts().head(2).index)
            return self._out(f"**{s}** apparaît dans {len(hits)} des {len(df)} offres du catalogue"
                             f"{f', surtout en {top}' if top else ''}. {why(s)}",
                             suggestions=[f"Comment apprendre {s} ?", f"Stages qui demandent {s}"])
        domain = ent["domain"]
        if not domain:
            return self._out("De quelle offre parlez-vous ? Lancez une recherche, ou demandez-moi les exigences d'un domaine.",
                             suggestions=["Compétences demandées en marketing", "Recommande-moi un stage"])
        df = engine.market_skills(domain, 7)
        total = int((engine.catalog().domain == domain).sum())
        lines = [f"- **{r.skill}** : {pct(r.share)} des offres" for r in df.itertuples()]
        return self._out(f"Dans les {total} offres « {domain} » du catalogue, les compétences les plus citées sont :\n"
                         + "\n".join(lines), suggestions=[f"Stages en {domain}", "Quelles compétences me manquent ?"])

    def _best_or_current(self, ent: dict) -> dict | None:
        offer = self.current(ent)
        if not offer:
            best = engine.recommend(self.scores, 1)
            offer = best[0][0] if best else None
            if offer:
                self.state["offer"] = offer["id"]
        return offer

    def _competences_manquantes(self, text: str, ent: dict) -> dict:
        if not engine.has_profile(self.profile):
            return self._need_profile()
        offer = self._best_or_current(ent)
        m = self.score(offer)
        hard = lambda names: [s for s in names if not SKILLS[s].is_soft]
        missing, improve, got = (hard(m.names(k)) for k in ("missing", "improve", "acquired"))
        text = (f"Pour **{offer['title']}** chez {offer['company']} :\n"
                f"- Acquises : {', '.join(got) or 'aucune'}\n- À renforcer : {', '.join(improve) or 'aucune'}\n"
                f"- Manquantes : {', '.join(missing) or 'aucune'}")
        steps = [s for s in build_roadmap(m, self.profile["skills"]) if not s["soft"]]
        if steps:
            text += f"\n\nCommencez par **{steps[0]['skill']}** : gain estimé de {steps[0]['gain']:.0f} points. {steps[0]['why']}"
        return self._out(text, offers=[offer["id"]], page="ecarts",
                         suggestions=[f"Comment apprendre {steps[0]['skill']} ?" if steps else "Prépare-moi à l'entretien",
                                      "Pourquoi ce score ?"])

    def _parcours_apprentissage(self, text: str, ent: dict) -> dict:
        if ent["skills"]:
            s = ent["skills"][0]
            title, url = resource(s)
            known = [r for r in SKILLS[s].related if r in self.profile.get("skills", {})]
            base = f"Vous connaissez déjà {known[0]}, c'est un bon point d'appui. " if known else ""
            n = sum(s in c for c in engine.catalog().skill_counts)
            return self._out(f"Pour apprendre **{s}** : {base}commencez par [{title}]({url}), puis réalisez un petit projet "
                             f"à montrer dans votre CV. {why(s)} Cette compétence est citée dans {n} offres du catalogue.",
                             page="parcours", suggestions=[f"Stages qui demandent {s}"])
        if not engine.has_profile(self.profile):
            return self._need_profile()
        offer = self._best_or_current(ent)
        steps = build_roadmap(self.score(offer), self.profile["skills"])[:4]
        if not steps:
            return self._out(f"Vous couvrez déjà les compétences repérées pour **{offer['title']}**.", page="entretien")
        lines = [f"{i}. **{s['skill']}** ({s['priority'].lower()}, environ {s['hours']} h) : [{s['resource']}]({s['url']})"
                 for i, s in enumerate(steps, 1)]
        return self._out(f"Votre parcours pour **{offer['title']}** chez {offer['company']} :\n" + "\n".join(lines),
                         page="parcours", suggestions=["Pourquoi ce score ?"])

    def _conseils_cv(self, text: str, ent: dict) -> dict:
        if not self.cv:
            return self._out("Je n'ai pas encore lu votre CV. Importez-le en PDF pour obtenir une évaluation détaillée.\n\n"
                             "En attendant, pour un CV de stage : une page, des projets académiques décrits avec les outils "
                             "utilisés, des verbes d'action et au moins un résultat chiffré.", page="cv")
        r = review_cv(self.cv)
        weak = sorted((c for c in r["criteria"] if not c["ok"]), key=lambda c: c["points"] - c["max"])[:3]
        lines = [f"- **{c['label']}** ({c['points']}/{c['max']}) : {c['advice']}" for c in weak]
        return self._out(f"Votre CV obtient **{r['score']}/100**. " +
                         ("Voici les points à travailler en priorité :\n" + "\n".join(lines) if lines
                          else "Tous les critères sont satisfaits.") + f"\n\n{r['length_note']}", page="cv")

    def _preparer_candidature(self, text: str, ent: dict) -> dict:
        offer = self.current(ent)
        if re.search(r"relanc|rappel|repons|retour", normalize(text)):
            return self._out("Relancez une première fois après 7 à 10 jours ouvrés, avec un message de trois phrases : "
                             "rappel de la candidature, une motivation précise, votre disponibilité pour un échange. "
                             "Notez ensuite la relance dans le suivi de vos candidatures.", page="candidatures")
        if offer and engine.has_profile(self.profile):
            m = self.score(offer)
            got = [s for s in m.names("acquired") if not SKILLS[s].is_soft][:3]
            project = next(iter(self.profile.get("projects", []) + self.profile.get("experiences", [])), None)
            name = self.profile.get("name") or "[Votre nom]"
            letter = (f"Objet : Candidature au stage « {offer['title']} »\n\nMadame, Monsieur,\n\n"
                      f"Étudiant(e) en {self.profile.get('specialty') or '[votre formation]'} "
                      f"({self.profile.get('level')}), je vous propose ma candidature au stage « {offer['title']} » "
                      f"au sein de {offer['company']}.\n\n"
                      + (f"Ma formation m'a permis de pratiquer {', '.join(got)}, des compétences citées dans votre annonce. "
                         if got else "[Citez ici deux compétences demandées par l'annonce.] ")
                      + (f"J'ai notamment travaillé sur : {project.rstrip('.')}.\n\n" if project else
                         "[Décrivez ici un projet en lien avec l'offre.]\n\n")
                      + "[Ajoutez une phrase précise sur ce qui vous attire dans cette entreprise.]\n\n"
                      "Je serais heureux(se) d'échanger avec vous lors d'un entretien.\n\nCordialement,\n" + name)
            return self._out(f"Voici une base de lettre pour **{offer['title']}**, construite avec votre profil. "
                             f"Complétez les passages entre crochets.\n\n```text\n{letter}\n```", page="candidatures",
                             suggestions=["Quand relancer le recruteur ?", "Prépare-moi à l'entretien"])
        return self._out("Pour une candidature solide :\n1. Relevez les compétences clés de l'annonce.\n"
                         "2. Adaptez votre CV en plaçant les projets les plus proches en premier.\n"
                         "3. Rédigez une lettre d'une demi-page : contexte, preuve, motivation.\n"
                         "4. Envoyez, puis suivez la réponse dans « Candidatures ».\n\n"
                         "Ouvrez une offre puis demandez-moi une lettre : je la préparerai avec votre profil.",
                         page="candidatures", suggestions=["Recommande-moi un stage"])

    def _preparer_entretien(self, text: str, ent: dict) -> dict:
        from chatbot.interview import build_questions

        offer = self.current(ent)
        m = self.score(offer) if offer else None
        qs = build_questions(offer, self.profile, m, 5)
        lines = [f"{i}. {q['question']}" for i, q in enumerate(qs, 1)]
        return self._out((f"Pour **{offer['title']}**, préparez ces questions :\n" if offer else
                          "Voici des questions adaptées à votre profil :\n") + "\n".join(lines) +
                         "\n\nLe simulateur évalue vos réponses et vous indique les points à compléter.", page="entretien")

    def _suivi_candidatures(self, text: str, ent: dict) -> dict:
        apps = self.applications
        if not apps:
            return self._out("Vous n'avez pas encore enregistré de candidature. Ajoutez une offre depuis la recherche.",
                             page="candidatures", suggestions=["Recommande-moi un stage"])
        counts = Counter(a["status"] for a in apps)
        summary = ", ".join(f"{n} « {s} »" for s, n in counts.items())
        lines = [f"- **{a['title']}** · {a['company']} : {a['status']}" for a in apps[:5]]
        return self._out(f"Vous suivez **{len(apps)} candidature{'s' if len(apps) > 1 else ''}** : {summary}.\n"
                         + "\n".join(lines), page="candidatures", suggestions=["Quand relancer le recruteur ?"])

    def _expliquer_score(self, text: str, ent: dict) -> dict:
        offer = self.current(ent) if engine.has_profile(self.profile) else None
        if not offer:
            weights = ", ".join(f"{LABELS[k].lower()} {pct(w)}" for k, w in WEIGHTS.items())
            return self._out(f"Le score de compatibilité est une moyenne pondérée de cinq critères : {weights}. Un critère sans "
                             "information est retiré et son poids est réparti sur les autres. Aucun score n'est aléatoire.",
                             page="analyse", suggestions=["Recommande-moi un stage"])
        m = self.score(offer)
        lines = [f"- {LABELS[k]} : {pct(m.parts[k])}, soit {100 * w * m.parts[k]:.0f} points sur {100 * w:.0f}"
                 for k, w in m.weights.items()]
        extra = "\n".join(m.reasons[:2] + m.warnings[:2])
        return self._out(f"**{offer['title']}** obtient **{m.score} %** (fiabilité {m.confidence}) :\n" + "\n".join(lines)
                         + f"\n\n{extra}", offers=[offer["id"]], page="analyse",
                         suggestions=["Quelles compétences me manquent ?"])

    def _modele_ia(self, text: str, ent: dict) -> dict:
        from models.selection import NAMES, reports, selected

        kind = selected()
        r = reports()[kind]["results"]["test"]
        intent = json.loads((REPORTS / "intent.json").read_text(encoding="utf-8"))
        ir = intent["models"][intent["selected"]]["results"]["test"]
        return self._out(
            f"J'utilise trois briques distinctes :\n- **Domaine des offres** : {NAMES[kind]}, entraîné sur des annonces "
            f"réelles (F1 macro de {pct(r['f1'], 1)} sur le jeu de test).\n- **Compréhension de vos messages** : classifieur de "
            f"{len(intent['labels'])} intentions (F1 macro de {pct(ir['f1'], 1)}).\n- **Similarité sémantique** : modèle "
            f"pré-entraîné multilingual-e5-small.\n\nLes {len(engine.catalog())} stages viennent du dataset Hugging Face "
            "datastax/linkedin_job_listings : de vraies annonces publiées en mars et avril 2024, donc archivées. "
            "Je ne suis pas un modèle génératif : mes réponses proviennent des données de l'application.", page="modeles")

    def _aide(self, text: str, ent: dict) -> dict:
        return self._out("Je peux chercher des stages, expliquer un score, repérer vos compétences manquantes, proposer un "
                         "parcours, évaluer votre CV, préparer une lettre ou un entretien, et résumer vos candidatures. "
                         "Commencez par compléter votre profil ou importer votre CV.", page="profil",
                         suggestions=["Recommande-moi un stage", "Compétences demandées en data", "Analyse mon CV"])

    def _salutation(self, text: str, ent: dict) -> dict:
        first = (self.profile.get("name") or "").split(" ")[0]
        return self._out(f"Bonjour{' ' + first if first else ''}. Que souhaitez-vous préparer aujourd'hui ?",
                         suggestions=["Recommande-moi un stage", "Où en sont mes candidatures ?", "Prépare-moi à un entretien"])

    def _remerciement(self, text: str, ent: dict) -> dict:
        return self._out("Avec plaisir. Bonne préparation, et à bientôt sur StagePilot.")

    def _hors_sujet(self, text: str, ent: dict) -> dict:
        return self._out("Cette question sort de mon domaine : je suis spécialisé dans la recherche de stage. "
                         "Je peux vous aider sur les offres, votre CV, vos compétences ou vos entretiens.",
                         suggestions=["Que peux-tu faire ?", "Recommande-moi un stage"])
