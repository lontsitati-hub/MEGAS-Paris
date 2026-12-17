# MEGA PARIS — intégration WebDev

Le projet est attaché à WebDev avec un serveur Python et la base MySQL Manus activés. Le serveur Preview écoute sur `PORT` (3000 dans WebDev). Le site n’est pas publié et la publication automatique est désactivée.

Les clés fournisseurs sont conservées dans le coffre WebDev. Elles ne figurent ni dans le navigateur, ni dans les fichiers du projet. Une clé présente dans le coffre n’est pas considérée comme fonctionnelle avant un appel réel.

## Pages et routes

- `index.html` présente le calendrier réel du jour. Il n’invente ni match, ni score, ni pronostic.
- `mega-bot.html` contient MEGA BOT, assistant d’information pratique distinct des pronostics.
- `assets/js/site.js` appelle les routes serveur pour le calendrier et le chat texte.
- `server.py` fournit `/api/health`, `/api/sports/today`, `/api/sports/leagues`, `/api/bot/chat` et les routes d’administration protégées.
- `manus-routes.json` déclare les pages publiques et d’administration utilisées par Preview.
- `integrations/` regroupe les adaptateurs API et MySQL. Les erreurs renvoyées au navigateur ne contiennent pas les secrets ni les corps bruts des fournisseurs.

## Résultats des tests fournisseurs

Dernier contrôle réel des services actifs : 16 décembre 2026. Les refus d’API-Football et Groq ont été observés le 15 décembre 2026. Les erreurs sont rapportées sans lire ni afficher les valeurs des clés.

| Fournisseur actif | Rôle | Résultat observé |
| --- | --- | --- |
| football-data.org | Source unique des fixtures | Authentification réussie; 13 compétitions reçues. Aucun match n’a été retourné pour la date UTC du test. |
| TheSportsDB | Enrichissement des ligues via l’API publique `123` | 10 ligues reçues. La clé Premium configurée précédemment n’est pas utilisée. |
| Gemini | Moteur unique de MEGA BOT | Génération réussie avec `gemini-flash-lite-latest`; la route HTTP du chat a répondu 200. |

API-Football reste en pause après le refus d’accès/abonnement. Groq reste en pause après HTTP 401. Leurs clés restent dans le coffre WebDev mais le code actif ne les appelle plus. ElevenLabs et la synthèse vocale ont été retirées. MEGA BOT répond uniquement en texte.

Le test live des services actifs est reproductible avec `python3 scripts/check_integrations.py`. Il vérifie football-data.org, TheSportsDB public et Gemini; il n’appelle pas les services mis en pause.

## Base Manus et migrations

`DATABASE_URL` est fourni par WebDev et n’est pas copié dans `.env`. La route `/api/health` exécute `SELECT 1` en lecture seule. La migration initiale a été appliquée et testée sur une base TiDB éphémère vide. Aucune migration ni écriture de schéma n’a été appliquée à la base Manus partagée.

Le schéma est conservé dans `database/migrations/001_initial_schema.sql`. `database/migrate.py` bloque par défaut l’exécution hors de `manus-webdev-test`. N’autorisez pas une migration manuelle sur la base partagée sans validation distincte.

## Lancer et vérifier

Dans la racine du projet, `python3 server.py` respecte le port `PORT`. Pour un serveur local isolé, exécuter `python3 server.py --host 127.0.0.1 --port 8765`.

Contrôles statiques :

```bash
pyright
python3 -m py_compile server.py integrations/*.py database/migrate.py scripts/check_integrations.py tests/test_server.py
node --check assets/js/site.js
```

Migration et tests HTTP sur base temporaire :

```bash
manus-webdev-test run --empty-db \
  --setup "python3 database/migrate.py" \
  --server "python3 server.py" -- \
  python3 -m unittest discover -s tests -t . -v
```

La suite vérifie les pages et ressources publiques, le manifeste JSON, la sonde MySQL isolée, les entrées invalides, la connexion admin, CSRF, le hachage des mots de passe et les cookies HTTPS Preview. Les migrations et tests HTTP ne modifient pas la base Manus partagée.

## Limites présentes

Le calendrier utilise football-data.org comme source active unique. Aucun match n’a été retourné pour la date du dernier test, donc le tableau reste vide plutôt que d’afficher des données fictives.

MEGA BOT utilise Gemini seul et reste textuel. Le panneau admin est informatif : il ne permet pas encore d’éditer le contenu du site ou les réglages du bot. Aucun compte administrateur par défaut n’est créé.

Les liens affiliés 1XBET/MELBET, les réseaux sociaux et les numéros de contact restent à configurer avec les URL officielles du propriétaire. Le ZIP des drapeaux est conservé, mais son import et les associations d’équipes avec les logos ne sont pas terminés. L’inventaire des logos de clubs existe; les correspondances d’identifiants fournisseurs ne sont pas validées.

Ne demandez jamais de mot de passe bookmaker, PIN, OTP, informations bancaires ou preuve de dépôt. N’activez pas l’envoi de captures avant de configurer un stockage privé et une durée de conservation.
