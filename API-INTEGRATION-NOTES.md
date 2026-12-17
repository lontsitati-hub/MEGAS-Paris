# MEGA PARIS — intégrations API et résultats des contrôles

Dernière vérification live des services actifs : 16 décembre 2026. Les refus d’API-Football et Groq ont été observés le 15 décembre. Les clés restantes restent dans le coffre WebDev; aucun secret n’est présent dans les fichiers, le JavaScript ou les journaux. Les seuls services actifs sont football-data.org, TheSportsDB public et Gemini. ElevenLabs a été retirée du projet.

## Données sportives

- **football-data.org — source unique des fixtures active.** Le projet appelle `/v4/competitions` et `/v4/matches?dateFrom=...&dateTo=...` avec `X-Auth-Token`. Les deux appels ont réussi; 13 compétitions sont revenues et aucun match n’a été retourné pour le 15 décembre 2026 UTC. Référence : [documentation football-data.org](https://www.football-data.org/documentation/api).
- **TheSportsDB — enrichissement des ligues actif.** Le projet utilise seulement la clé publique gratuite documentée `123` sur `/api/v1/json/123/all_leagues.php`. Le test a renvoyé 10 ligues. La clé privée configurée auparavant n’est pas utilisée. Référence : [guide officiel API TheSportsDB](https://www.thesportsdb.com/docs_api_guide).

Les fixtures conservent le nom de leur fournisseur et leur identifiant source. football-data.org est l’unique fournisseur de rencontres actif. TheSportsDB ne sert pas à inventer ou compléter des calendriers.

API-Football est en pause après les refus d’accès/abonnement constatés même après remplacement de la clé. Son adaptateur et ses appels ne sont plus utilisés. La déclaration de clé reste dans le coffre WebDev pour une éventuelle reprise ultérieure.

## Intelligence artificielle

- **Gemini — moteur unique actif.** API Gemini à `https://generativelanguage.googleapis.com/v1beta`, avec `x-goog-api-key`. La liste des modèles et une génération réelles ont réussi avec `gemini-flash-lite-latest`. Un modèle Flash Lite plus ancien listé par l’API renvoyait 404; l’alias `latest` est préféré. Référence : [référence officielle des modèles](https://ai.google.dev/api/models#method:-models.list).

Groq est en pause après HTTP 401, y compris après le remplacement de sa clé. Le code actif ne l’appelle plus; sa déclaration reste dans le coffre WebDev. La route `/api/bot/chat` utilise Gemini directement. MEGA BOT reste un assistant pratique; il ne conseille pas de paris et n’invente pas de faits sportifs.

## Retrait de la synthèse vocale

À la demande du propriétaire, l’adaptateur, l’interface audio, la route `/api/bot/speech`, le test fournisseur et la déclaration de secret ElevenLabs ont été retirés. MEGA BOT répond en texte seulement. Aucun audio de test n’a été produit.

## Base de données et vérification

WebDev fournit `DATABASE_URL` au processus serveur. Les appels MySQL sont TLS pour la base distante; le serveur TiDB temporaire local reste sans TLS. `/api/health` exécute uniquement `SELECT 1` et la connexion est fermée après le test. Le contrôle de santé sur la base Manus a réussi en lecture seule.

La migration initiale a été exécutée sur une base TiDB éphémère vide; la suite HTTP/sécurité a passé 8 tests. Aucune écriture ni migration n’a été faite sur la base Manus partagée.

Pour reproduire les appels des services actifs : `python3 scripts/check_integrations.py`. Ce script teste football-data.org, TheSportsDB public et Gemini; il n’appelle ni API-Football, ni Groq, ni ElevenLabs. Il n’imprime ni les clés, ni les corps d’erreur bruts.
