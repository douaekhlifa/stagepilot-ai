# Architecture

```mermaid
flowchart LR
  subgraph Entraînement
    HF[(Hugging Face<br/>123 849 annonces)] --> B[data/build_dataset]
    B --> C[(Corpus<br/>24 796 annonces)]
    B --> I[(1 470 stages)]
    C --> T[TF-IDF, BiLSTM,<br/>Transformer, E5 + tête]
    INT[(Corpus d'intentions<br/>en français)] --> TI[Classifieur<br/>d'intentions]
    T --> R[evaluation/reports]
    TI --> R
  end
  subgraph Application
    T --> IDX[Catalogue indexé]
    I --> IDX
    P[Profil et CV] --> M[Score de compatibilité]
    IDX --> M
    IDX --> S[Recherche sémantique]
    M --> K[Classement final]
    S --> K
    K --> UI[Interface Streamlit]
    TI --> CH[Assistant]
    K --> CH
    CH --> UI
    M --> G[Écarts, parcours, entretien]
    G --> UI
    UI <--> DB[(SQLite)]
  end
```

## Choix techniques

| Choix | Raison |
|---|---|
| Domaines prédits à l'avance | L'application s'ouvre vite, sans recalculer 1 470 prédictions |
| E5 en ONNX int8 | 118 Mo au lieu de 470 Mo, utilisable sans GPU |
| Tête multilingue pour les annonces en français | Le corpus est en anglais ; E5 place les deux langues dans le même espace |
| Pas de modèle génératif | L'assistant ne peut pas inventer une offre, et fonctionne sans clé d'API |
| Comptes isolés, mots de passe hachés (scrypt) | Plusieurs visiteurs peuvent utiliser la version en ligne |

## Parcours d'un message du chatbot

1. Le message est mis en forme puis encodé par E5.
2. La tête neuronale entraînée donne l'une des 15 intentions et sa probabilité.
3. Sous 42 % de confiance, l'assistant demande une précision, sauf si une compétence, un domaine ou une ville est reconnu.
4. Les entités et l'offre en cours sont extraites.
5. La réponse est composée à partir du catalogue, du profil et des candidatures.
