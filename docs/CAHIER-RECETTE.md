# Cahier de recette — MEGA PARIS / MEGA BOT

| ID | Test | Résultat attendu |
|---|---|---|
| MP-01 | Landing desktop/mobile | Reproduit fidèlement la maquette |
| MP-02 | Logo | Logo MEGA PARIS sans ballon |
| MP-03 | Visuels | Robot MEGA BOT et smartphone football présents |
| MP-04 | Prédictions quotidiennes | Chargement automatique sans clic; recherche sur 30 jours; au plus cinq analyses fondées sur cinq résultats récents par équipe; afficher le déficit si les données sont insuffisantes |
| MP-05 | Code promo | LTAR1 visible et cohérent partout |
| MP-06 | Liens 1XBET/MELBET | Ouvrent les URL affiliées réelles configurées |
| MP-07 | Liens absents | Aucun lien inventé ou bouton trompeur |
| MP-08 | Footer social | Icônes sombres, visibles et cliquables |
| MP-09 | Admin réseaux | Ajouter/modifier/désactiver/réordonner et persister |
| MB-01 | Renommage | KING BOT devient MEGA BOT dans l'interface |
| MB-02 | Page MEGA BOT | Accueil, mode d’emploi et questions pratiques; aucune aide aux paris, étape bookmaker ou dépôt |
| MB-03 | Uploads | Validation type/taille, stockage sécurisé |
| MB-04 | TTS | Un vrai fichier audio est généré |
| MB-05 | Lecture manuelle | Lecture/pause/reprise/seek fonctionnent |
| MB-06 | Lecture auto | Se déclenche après condition métier; fallback si bloquée |
| MB-07 | Onde audio | Synchronisée avec currentTime/durée audio |
| MB-08 | Transcription | Texte correspondant au vocal |
| SEC-01 | Admin | Authentification et autorisation serveur |
| SEC-02 | Données | PDO préparé, CSRF, XSS, sessions sécurisées |
| SEC-03 | Secrets | Aucune clé API dans le dépôt public |
| SEC-04 | Affiliation | Confirmation seulement via source officielle |
| SEC-05 | Données sensibles | Aucun mot de passe, PIN ou OTP bookmaker demandé |
| DATA-01 | Drapeaux | ZIP pays importé et correspondances vérifiées |
| DATA-02 | Clubs | ZIP des logos clubs fourni séparément importé par Manus |
| DATA-03 | API sport | Absence de clé affichée comme dépendance, aucun match inventé |
| PR-01 | Analyse séparée | Gemini utilise un prompt et une route distincts de MEGA BOT; l’interface ne demande aucune analyse manuelle par match |
| PR-02 | Résultats récents | Chaque analyse 1/N/2 exige cinq résultats vérifiés par équipe |
| PR-03 | Logos et pays | Écussons/drapeaux correspondent aux données API; aucun asset non associé n’est affiché |
| PR-04 | Limites | Cotes, mises et placement auprès d’un bookmaker absents; résultat non garanti |
| PR-05 | Cache quotidien | Une seule génération par jour UTC et par processus; l’absence de données ne produit ni match ni pronostic fictif |
