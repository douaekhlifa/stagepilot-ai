# Scénarios de démonstration (environ 10 minutes)

Lancez l'application quelques minutes avant la soutenance : le premier chargement prend plus de temps.

## 1. Comprendre un score (3 min)
1. Cliquez sur « Explorer avec un profil de démonstration ».
2. Sur le tableau de bord, montrez les trois recommandations et la répartition des scores.
3. Ouvrez « Voir l'analyse » : la largeur de chaque segment est son poids, la partie remplie est le résultat.
4. Dans « Et si vous progressiez ? », sélectionnez une compétence et observez le nouveau score.
5. Ouvrez « Comment ces chiffres sont calculés » pour distinguer les quatre étapes.

## 2. Chercher en français des offres en anglais (1 min)
Dans « Rechercher un stage », saisissez « créer des visuels pour une marque ». Les annonces sont en anglais : c'est la similarité sémantique qui les retrouve.

## 3. Analyser une annonce locale (2 min)
Dans « Analyser une offre », collez :

> Intitulé : Stage développeur web. Lieu : Tétouan.
> Nous recherchons un stagiaire pour développer une application web avec Angular, TypeScript et Node.js. Vous participerez à la conception des API REST et aux tests unitaires. HTML et CSS requis. Durée du stage : 3 mois.

Montrez ensuite les écarts, puis le parcours.

## 4. CV (1 min)
Importez `docs/cv_demo.pdf` (CV fictif), puis cliquez sur « Enrichir mon profil ».

## 5. Assistant (2 min)
Posez à la suite :
1. « Je cherche un stage en data à distance »
2. « Quelles compétences me manquent pour la deuxième ? »
3. « Pourquoi ce score ? »
4. « Écris-moi une lettre de motivation »
5. « Raconte-moi une blague » (hors sujet reconnu)

L'intention détectée et sa confiance s'affichent sous chaque réponse.

## 6. Modèles (1 min)
Ouvrez « Modèles et données » : comparaison, courbes, matrices de confusion et limites.

## Questions probables du jury

**Pourquoi TF-IDF obtient-il un meilleur score que le BiLSTM ?** Le domaine d'une annonce dépend surtout de mots clés, et le corpus est modeste pour un réseau entraîné depuis zéro. Nous présentons ce résultat sans le masquer.

**Comment évitez-vous la fuite de données ?** L'intitulé est retiré du texte, une entreprise n'apparaît que dans un jeu, et les stages sont exclus de l'entraînement.

**Les étiquettes sont-elles fiables ?** Elles sont faibles : elles viennent de règles sur l'intitulé. Les métriques mesurent l'accord avec ces règles.

**Le score est-il du Deep Learning ?** Non. C'est une formule explicable, qui utilise les domaines prédits par le modèle.

**Est-ce un ChatGPT ?** Non. Le modèle classe l'intention, puis la réponse est composée avec les données de l'application.
