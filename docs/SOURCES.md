
# Sources utilisées

Vérifications et références conservées pour le lot MEGA PARIS du 16 décembre 2026.

## Rencontres et résultats

La documentation officielle [football-data.org — Match resource](https://docs.football-data.org/general/v4/match.html) décrit la ressource de rencontres utilisée pour récupérer les dates, statuts, compétitions, équipes et scores. La page [football-data.org — Team resource](https://docs.football-data.org/general/v4/team.html) documente les identifiants et écussons d’équipes. Le serveur calcule la forme récente à partir des cinq derniers résultats terminés disponibles pour chaque équipe. Les écussons et drapeaux restent des repères visuels, jamais des variables de prédiction.

## Enrichissement des compétitions

La documentation de [TheSportsDB](https://www.thesportsdb.com/docs_api_guide) et l’[exemple d’API publique](https://www.thesportsdb.com/api/v1/json/123/searchteams.php?t=Arsenal) ont servi à vérifier l’API gratuite utilisant la clé `123`. TheSportsDB enrichit les informations de ligues; il ne remplace pas football-data.org comme source des rencontres.

## Référence d’interface MEGA BOT

La page [BOSS TIFF](https://www.bosstiff.com/) a été fournie par l’utilisateur comme référence visuelle. La hiérarchie retenue est la présentation du bot, son mode d’emploi, les suggestions de questions et la conversation. Les parcours bookmaker, dépôt, promotion, vérification et justificatif sont exclus de MEGA BOT. Aucun tutoriel vidéo n’a été fourni ou annoncé; la page contient un mode d’emploi écrit.

## Contraintes de requêtes vérifiées

La documentation officielle des filtres [Match resource](https://docs.football-data.org/general/v4/match.html) montre l’usage conjoint de `dateFrom` et `dateTo`. Un appel réel à l’API le 16 décembre 2026, pour une période du 16 décembre au 15 janvier, a répondu HTTP 400 avec le message `Specified period must not exceed 10 days.` Les appels de calendrier doivent donc être découpés en fenêtres d’au plus dix jours. La documentation [Competition resource](https://docs.football-data.org/general/v4/competition.html) confirme le sous-endpoint `/competitions/{code}/matches` et les filtres `season` et `status`; l’historique des équipes peut être regroupé par saison et compétition.

## Quotas d’API consultés le 16 décembre 2026

La documentation officielle [football-data.org API](https://www.football-data.org/documentation/api) indique que les clients enregistrés de l’offre gratuite ont une limite de dix requêtes par minute. Le générateur MEGA PARIS demande jusqu’à trois tranches de calendrier de dix jours et consulte au plus six historiques de compétition, soit jusqu’à neuf requêtes sportives pour une génération quotidienne. Un lot Gemini peut analyser jusqu’à cinq rencontres en un seul appel de génération.

La page officielle [Gemini API — Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) précise que les plafonds RPM, TPM et RPD sont appliqués par projet, varient selon le modèle et le niveau d’utilisation, et ne sont pas garantis. Google renvoie à AI Studio pour consulter les quotas actifs du projet; la documentation publique consultée ne permet donc pas d’affirmer un maximum journalier fixe pour la clé Gemini du projet.

## OCR local

Le navigateur utilise [Tesseract.js 6.0.1](https://registry.npmjs.org/tesseract.js/-/tesseract.js-6.0.1.tgz) et [Tesseract.js-core 6.0.0](https://registry.npmjs.org/tesseract.js-core/-/tesseract.js-core-6.0.0.tgz), avec leurs licences Apache-2.0 conservées auprès des fichiers copiés. Le modèle anglais `eng.traineddata.gz` est issu de [Tesseract tessdata 4.0.0](https://tessdata.projectnaptha.com/4.0.0/eng.traineddata.gz). Les fichiers OCR sont servis par le site; aucune image choisie par un visiteur n’est téléversée.
