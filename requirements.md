# Exigences produit — MEGA PARIS

## Exigences existantes à préserver

- Le site public et MEGA BOT sont accessibles sans compte visiteur; l’administration reste séparée et protégée, sans identifiants par défaut.
- La page d’analyses affiche au plus deux pronostics du jour sans justificatif. Les autres sont déverrouillés pour la journée après un contrôle OCR local détectant 1xBet ou Melbet et le code LTAR1 sur une capture.
- La capture reste sur l’appareil et n’est ni envoyée au serveur ni conservée. Le serveur reçoit uniquement la marque et le code lus, puis délivre un accès éphémère limité au jour UTC. Ce contrôle vérifie le texte visible, pas la réalité d’une inscription, et peut être contourné.
- Le Landing présente d’abord MEGA PARIS et son rôle, puis le code promo LTAR1 et les cartes partenaires, puis les analyses du jour; le calendrier reste après les analyses.
- Le bouton « Voir plus » se trouve sous les analyses visibles. La consigne de capture apparaît seulement après son activation et demande une image montrant une inscription 1XBET ou MELBET avec LTAR1.
- Les boutons partenaires portent uniquement le libellé « S’inscrire » et ouvrent directement l’URL HTTPS enregistrée par l’administrateur. Aucune URL fictive ou valeur par défaut n’est utilisée; sans URL configurée, le bouton est inactif.
- L’administration utilise une adresse e-mail et un mot de passe dédié au site, indépendants de Manus et du mot de passe Gmail. Aucun compte par défaut n’est créé; les identifiants ne sont pas demandés dans le chat.
- L’interface avertit de ne pas inclure de mot de passe, code à usage unique, donnée bancaire ou information personnelle dans la capture. Le parcours de capture appartient à la page d’analyses, jamais à MEGA BOT.
- La page utilise les ressources et la palette claire du lot fourni. Aucun faux match, résultat ou pronostic de démonstration ne doit être publié.
- MEGA BOT reste un assistant d’information pratique, distinct des pronostics. Il ne fournit aucune aide pour choisir, préparer ou placer un pari, ni conseil, stratégie, cote ou mise. Il ne demande jamais de mot de passe bookmaker, PIN, OTP, données bancaires ou preuve de dépôt, et ne promet aucun gain.
- Les analyses de matchs sont une fonction publique distincte de MEGA BOT, avec une route, un prompt et une interface séparés. Elles ne sont jamais accessibles depuis la conversation pratique du bot.
- Ne jamais afficher un lien partenaire inventé; le code promo prévu par le lot est `LTAR1`.
- Les clés des fournisseurs sont conservées côté serveur uniquement. Les valeurs ne sont ni affichées, ni journalisées, ni copiées dans Git.

## Intégrations demandées

1. football-data.org est la source active pour les rencontres et les cinq derniers résultats par équipe; aucun autre fournisseur non vérifié n’est appelé.
2. TheSportsDB utilise l’API publique gratuite `123` pour l’enrichissement des ligues; il ne fournit pas le calendrier.
3. Gemini reste le moteur de MEGA BOT et l’analyse sportive principale. OpenRouter fournit une deuxième analyse indépendante et Groq une troisième, uniquement dans la fonction sportive distincte, à partir du même lot de faits vérifiés. Les trois sorties restent séparées, ne sont pas fusionnées automatiquement et l’échec d’un moteur secondaire ne masque pas les autres. OpenRouter utilise le routeur gratuit `openrouter/free`, sans modèle de secours payant; Groq utilise un seul modèle configuré, sans fallback payant. Aucun moteur n’effectue de recherche Web autonome dans cette intégration; ils doivent raisonner à partir des données fournies, sans se limiter à les paraphraser ni inventer des faits.
4. API-Football reste en pause et Grok (xAI) n’est pas utilisé. OpenRouter remplace Grok pour la deuxième analyse sportive et Groq fournit maintenant la troisième. Ne pas confondre OpenRouter, Grok (xAI) et Groq.
5. MEGA BOT fonctionne en texte; aucune synthèse vocale ni clé ElevenLabs n’est requise.
6. La persistance applicative utilise la base MySQL Manus activée pour le projet.
7. À l’ouverture de la page, le site déclenche automatiquement l’analyse des rencontres à venir sur les 30 prochains jours et vise cinq prédictions quotidiennes. L’ordre du Landing est présentation du site, code promo et partenaires, analyses, puis calendrier consultable par date dans cette même fenêtre. Chaque équipe doit avoir cinq résultats récents vérifiés. Si moins de cinq matchs remplissent ces critères, le site affiche seulement les analyses étayées et explique le manque au lieu d’inventer.
8. Les écussons de clubs et drapeaux de pays sont des repères visuels issus des données fournisseur; ils ne constituent pas des variables de prédiction. L’application n’invente ni logo ni correspondance.
9. Le module affiche en format compact le résultat 1/N/2, le total de buts supérieur/inférieur à 2,5 et « les deux équipes marquent », uniquement à partir des scores vérifiés. La source gratuite actuelle ne fournit pas de statistiques vérifiées de cartons ou de corners; ces marchés ne sont pas inventés ni ajoutés via un forfait payant sans demande explicite. Aucune cote, mise ou action bookmaker n’est affichée.

## Vérification et limites d’exploitation

- Chaque fournisseur doit avoir un statut distinct : clé absente, test réel réussi ou échec technique; « clé configurée » ne signifie pas à elle seule « service vérifié ».
- Le site n’invente pas de données lorsqu’un fournisseur est vide ou indisponible. Les libellés de source et l’heure de génération ne sont pas affichés dans la présentation des analyses du Landing; la traçabilité reste côté serveur et dans les outils d’administration.
- Les appels IA restent bornés à MEGA PARIS. MEGA BOT ne donne aucune aide aux paris; l’analyse sportive séparée utilise les faits vérifiés transmis par le serveur comme base de raisonnement. Les sorties Gemini, OpenRouter et Groq sont indépendantes et affichées séparément; l’échec d’un moteur secondaire ne doit pas bloquer les autres. Les services gratuits restent soumis à leurs limites et disponibilités.
- Les tests de migration, d’écriture MySQL et de parcours HTTP sont exécutés dans l’environnement isolé Manus, car le développement et la publication partagent la base gérée.
- Le premier lot d’intégration ne prétend pas livrer l’ensemble du panneau éditorial, des audits ou de la gestion des médias demandés dans les documents maîtres.
