# EduKids-English
Plateforme éducative pour apprendre l'anglais aux enfants du primaire.

## Deployer sur Vercel

1. Importer ce dépôt dans Vercel.
2. Ajouter les variables d’environnement dans **Project Settings > Environment Variables** :
   - `SECRET_KEY` : une chaîne secrète aléatoire longue.
   - `GEMINI_API_KEY` : la clé API Google Gemini.
   - `GEMINI_MODEL` : facultatif, par défaut `gemini-3.5-flash-lite`.
3. Déployer normalement avec les paramètres par défaut.

Le point d’entrée serverless est `api/index.py`. Le projet initialise automatiquement les tables SQLite nécessaires.

Important : SQLite sur `/tmp` est éphémère sur Vercel. Les comptes et les progrès peuvent être réinitialisés entre les déploiements ou les redémarrages des fonctions. Pour une utilisation durable, remplacer SQLite par une base externe (PostgreSQL, par exemple).
