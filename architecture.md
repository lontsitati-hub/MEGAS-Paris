# Architecture — MEGA PARIS

## Socle existant

Le projet fourni est un site statique en HTML/CSS/JavaScript servi par un serveur Python standard (`server.py`). L’intégration conserve ce socle léger et les pages, ressources, tests et protections d’administration existants. Le serveur écoute sur le port WebDev `PORT` (3000 par défaut) et `0.0.0.0` dans le runtime Cloud.

## Frontend et style

Le navigateur appelle uniquement des routes relatives du backend; il ne reçoit jamais les clés fournisseurs. Le Landing présente d’abord le site, puis le code promo et les cartes partenaires, puis les analyses et le calendrier. Les cartes d’analyse restent compactes et n’affichent pas de libellé de source ou d’heure de génération. Elles privilégient des badges pour le résultat 1/N/2, le total de buts et les deux équipes qui marquent.

## Accès aux analyses quotidiennes

L’API `/api/predictions/daily` ne renvoie que deux pronostics tant qu’un cookie d’accès éphémère pour le jour UTC n’est pas présent. Un bouton « Voir plus » est présenté sous les pronostics visibles; la consigne de capture et le formulaire restent cachés jusqu’au clic. La page utilise Tesseract.js 6.0.1 avec des fichiers versionnés hébergés par le projet pour lire l’image localement. L’image n’est jamais envoyée au backend ou à Gemini; après l’OCR, le champ de fichier est vidé, le worker arrêté et les références de l’image libérées. Seuls la marque reconnue et le code LTAR1 sont transmis à `/api/predictions/unlock`.
La CSP permet la compilation WebAssembly au moyen de `wasm-unsafe-eval`, sans autoriser `unsafe-eval` pour JavaScript.

Le serveur conserve le jeton d’accès en mémoire pendant au plus 24 heures et le borne au jour UTC courant. La validation détecte uniquement du texte visible; elle ne prouve pas l’inscription et peut être contournée en appelant l’endpoint directement. Le mécanisme est donc un verrou d’interface léger, pas une preuve d’affiliation ni une protection contre un utilisateur technique.

## Services côté serveur

- `integrations/` regroupe les adaptateurs HTTP serveur, la normalisation des réponses et la vérification minimale des fournisseurs.
- Données sportives : football-data.org est l’unique source active des rencontres. TheSportsDB utilise l’API publique gratuite pour les ligues et ne remplace pas un calendrier.
- MEGA BOT : Gemini répond seulement aux questions pratiques grâce à une route et un prompt dédiés; aucune aide aux paris n’y est permise. Grok n’est jamais appelé par MEGA BOT.
- Analyses sportives : route et prompt séparés de MEGA BOT. Au premier chargement de la page chaque jour UTC, le serveur recherche des rencontres futures sur 30 dates, en tranches de dix jours, puis regroupe les cinq derniers scores vérifiés par équipe. Le même lot, limité à cinq matchs, est analysé indépendamment par Gemini, OpenRouter (`openrouter/free`) et Groq (un modèle configuré, sans fallback payant). Les trois analyses restent séparées; la panne d’un moteur secondaire ne bloque pas les autres. Les moteurs raisonnent sur les scores vérifiés plutôt que de les paraphraser, sans ajouter d’événements ou de faits absents. Les cartes compactes montrent le résultat 1/N/2, le total de buts supérieur/inférieur à 2,5 et si les deux équipes marquent. La source gratuite actuelle ne fournit pas de statistiques vérifiées de cartons ou de corners; ces marchés ne sont pas générés. Les résultats sont mis en cache en mémoire pour la journée et moins de cinq matchs sont affichés si les données sont insuffisantes. Aucun pari, cote ou mise n’est transmis à un bookmaker.
- MEGA BOT fournit uniquement des réponses textuelles; le serveur ne déclare ni n’appelle de service TTS.
- API-Football et Grok (xAI) ne sont pas appelés par le flux actif. Les clés OpenRouter et Groq restent côté serveur et sont transmises uniquement comme Bearer. OpenRouter utilise `openrouter/free`; Groq utilise `openai/gpt-oss-20b` par défaut, configurable par environnement. Aucun fallback payant n’est prévu; les quotas et disponibilités gratuites peuvent changer.
- Les requêtes fournisseur ont des délais bornés, des erreurs expurgées et aucun journal ne contient les corps contenant des secrets.

## Persistance

La base MySQL gérée par Manus est la source de persistance. `DATABASE_URL` est fourni par la plateforme et ne doit pas être ajouté à `.env` ou au dépôt. Les migrations sont versionnées, répétables et conservées dans `database/`. Les écritures et migrations de validation sont exécutées dans `manus-webdev-test`; le MySQL géré est partagé entre développement et publication et ne doit pas être utilisé comme base de test modifiable. Le cache quotidien des analyses reste en mémoire et ne crée aucune écriture en base.

## Secrets, tests et exploitation

Les variables fournisseur sont déclarées dans le coffre WebDev et lues à l’exécution par le processus serveur. Aucun secret n’est réaffiché, transmis au JavaScript ni enregistré en base. Les tests unitaires isolent les services externes; un script de vérification effectue des appels réels uniquement lorsque l’exploitant le lance. Le serveur fournit une route de santé qui distingue présence de configuration et vérification réseau réelle.

Les identifiants administrateur ne sont pas créés par défaut. Les captures sensibles, journaux de conversation et fichiers audio ne sont pas persistés par cette première intégration sans stockage privé et règles de conservation.

## Administration et liens partenaires

L’accès administrateur est indépendant de Manus : une adresse e-mail et un mot de passe propre au site sont vérifiés côté serveur. Le mot de passe est haché avec PBKDF2; formulaires, sessions, CSRF et limites de tentatives restent actifs. Aucune valeur par défaut n’est créée. Les URLs 1XBET/MELBET sont conservées dans `affiliate_partners`; seuls des liens HTTPS de domaine public sont acceptés. `/api/partners` ne renvoie que les destinations actives, et les boutons publics restent inactifs si le stockage ou la configuration est absent.
