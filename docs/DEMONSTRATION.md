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

**Pourquoi TF-IDF obtient-il un meilleur score que le BiLSTM ?** Il lit toute l'annonce (87,9 %), alors que nos réseaux s'arrêtent à 200 mots pour rester rapides sans GPU. Limité lui aussi à 200 mots, il obtient 81,7 %, contre 82,7 % pour le BiLSTM. Le détail est en partie 6.4 du rapport.

**Comment évitez-vous la fuite de données ?** L'intitulé est retiré du texte, une entreprise n'apparaît que dans un jeu, et les stages sont exclus de l'entraînement.

**Les étiquettes sont-elles fiables ?** Elles sont faibles : elles viennent de règles sur l'intitulé. Les métriques mesurent l'accord avec ces règles.

**Le score est-il du Deep Learning ?** Non. C'est une formule explicable, qui utilise les domaines prédits par le modèle.

**Est-ce un ChatGPT ?** Non. Le modèle classe l'intention, puis la réponse est composée avec les données de l'application.

**Est-ce un chatbot if/else ?** Non. Un réseau de neurones entraîné prédit l'intention, y compris pour des phrases absentes du corpus. Le programme assemble ensuite la réponse avec les offres, le profil et les scores calculés.

**Qu'est-ce qu'un LSTM bidirectionnel ?** Un réseau récurrent dont les portes décident quoi retenir et quoi oublier. Bidirectionnel : un LSTM lit de gauche à droite, un autre de droite à gauche.

**Quelle différence avec un Transformer ?** Le LSTM lit les mots l'un après l'autre. Le Transformer compare tous les mots entre eux grâce à l'attention.

**Pourquoi le F1 macro ?** Il donne le même poids à chaque domaine, même rare. L'accuracy seule favorise les domaines fréquents.

**À quoi sert la validation ?** À choisir l'époque et le modèle. Le test ne sert qu'à mesurer le résultat final.

**Quel modèle pré-entraîné utilisez-vous ?** intfloat/multilingual-e5-small, sous licence MIT, avec la conversion ONNX de Xenova. Nous n'avons entraîné que les têtes de classification.
