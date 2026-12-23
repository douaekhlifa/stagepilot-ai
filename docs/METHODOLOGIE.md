# Méthodologie du score et des recommandations

Le système sépare quatre calculs de nature différente.

| Étape | Technique | Deep Learning ? | Fichier |
|---|---|---|---|
| 1. Domaine de l'offre | Classifieur neuronal entraîné sur le corpus | Oui | `models/`, `training/` |
| 2. Similarité sémantique | Embeddings du modèle pré-entraîné multilingual-e5-small, puis cosinus | Oui, pré-entraîné et non modifié | `recommendation/embeddings.py` |
| 3. Compatibilité | Formule pondérée et dictionnaire de compétences | Non | `recommendation/matching.py` |
| 4. Classement | Combinaison des trois résultats | Non | `recommendation/matching.py` |

## Compatibilité

```
score = 100 × Σ poids(c) × résultat(c)
```

| Critère | Poids | Résultat entre 0 et 1 |
|---|---|---|
| Compétences | 45 % | Couverture pondérée des compétences de l'annonce |
| Formation | 20 % | Affinité entre la spécialité et les domaines prédits |
| Expérience | 15 % | Usage des compétences demandées dans les projets et expériences |
| Préférences | 10 % | Domaine visé et type de stage |
| Localisation | 10 % | Lieu souhaité, distance ou mobilité |

Un critère sans information est retiré. Son poids est réparti sur les autres.

### Compétences

```
résultat = (Σ importance × crédit + 0,5) / (Σ importance + 1)
```

- **Importance** : 1 ; 1,5 si la compétence est dans l'intitulé ou citée deux fois ; 0,35 pour un savoir-être.
- **Crédit** : débutant 0,5 ; intermédiaire 0,85 ; avancé 1 ; compétence voisine 0,3 ; absente 0.
- Les termes « + 0,5 » et « + 1 » sont un lissage. Ils ramènent vers 50 % les annonces qui citent très peu de compétences.

### Formation

`Σ affinité(spécialité, domaine) × probabilité(domaine)`. La table d'affinités est dans `recommendation/domains.py`. Si l'annonce demande un niveau supérieur, le résultat perd 20 % par année manquante, avec un plancher de 40 %.

### Expérience

`0,6 × min(1 ; 1,5 × couverture) + 0,4 × min(1 ; expériences pertinentes / 2)`

### Localisation

Lieu souhaité ou travail à distance accepté : 1. Mobilité acceptée : 0,5. À distance alors que l'étudiant préfère le présentiel : 0,3. Sinon : 0.

## Similarité sémantique

Les cosinus du modèle E5 sont tous proches de 0,8. Ils sont donc ramenés à une échelle relative : 0 pour l'offre médiane du catalogue, 1 pour la moyenne des cinq offres les plus proches.

## Classement final

```
classement = (0,70 × compatibilité + 0,20 × similarité + 0,10 × domaine visé) × fiabilité
```

La fiabilité vaut 1 (élevée), 0,95 (moyenne) ou 0,80 (faible) selon le nombre de compétences techniques citées et de critères renseignés. L'affichage est limité à deux offres par entreprise.

## Recherche

`pertinence = 0,65 × similarité sémantique + 0,35 × correspondance lexicale`, après application des filtres.

## Reproductibilité

Aucun tirage aléatoire n'intervient dans le score : un même profil donne toujours le même résultat. Un test automatique le vérifie. Les poids sont des choix de conception, ils n'ont pas été appris sur des recrutements réels.
