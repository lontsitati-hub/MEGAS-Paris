# PROMPT MAÎTRE MANUS — FINALISATION MEGA PARIS + MEGA BOT

Tu interviens sur les fichiers réels fournis dans ce pack. Commence par lire intégralement le prototype KING BOT et son README. Ne prétends jamais qu'une fonction est terminée sans l'avoir exécutée et testée.

## OBJECTIF DE LIVRAISON
Créer une plateforme MEGA PARIS avec un Landing Page reproduisant fidèlement la maquette de référence validée par le client. Le site doit être une vitrine promotionnelle claire, lumineuse et fonctionnelle. Intégrer le module renommé MEGA BOT à partir du prototype fourni, en conservant et améliorant son parcours existant.

## RÈGLE DE FIDÉLITÉ VISUELLE
La maquette de référence visuelle incluse dans le pack est le contrat de composition : respecter sa hiérarchie, ses espacements, proportions, ordre des sections, cartes, visuels, boutons et pied de page. ATTENTION : le logo avec ballon visible dans une ancienne capture de maquette est obsolète et ne doit jamais être repris. Utiliser exclusivement le nouveau logo MEGA PARIS à couronne et monogramme M fourni dans le dossier logo, sans ballon. Ne pas inventer une autre direction graphique. Palette claire uniquement :
- blanc #FFFFFF
- blanc glacé #F3FAF7
- vert glacé #DDF4EB
- vert sombre #073C32 pour les icônes et actions.
Pas de fond global sombre, pas de couleurs criardes, pas de dégradés multicolores.
Le logo MEGA PARIS fourni dans /01-MEGA-PARIS/logo est la nouvelle identité. Ne pas utiliser de ballon dans le logo. Utiliser une vraie image de logo et non un texte/emoji simulant un logo.
Créer/intégrer une illustration originale de robot pour MEGA BOT et une illustration de smartphone affichant une interface football. Ne pas les remplacer par des emojis, des rectangles vides ou des images génériques non pertinentes. Si des visuels finaux ne sont pas inclus, signaler ce manque et demander validation plutôt que prétendre qu'ils existent.

## ARCHIVE DES LOGOS DES CLUBS — ENVOI SÉPARÉ PAR LE CLIENT
IMPORTANT : le client transmettra à Manus, dans un message ou un téléversement séparé, une archive ZIP distincte contenant les logos de tous les clubs. Cette archive n’est volontairement pas incluse dans le présent pack, car elle sera envoyée directement à Manus par le client.

Dès réception de cette archive séparée :
1. Confirmer sa réception et ne pas la confondre avec l’archive des drapeaux de pays déjà fournie dans ce pack.
2. Examiner l’arborescence, les formats, les noms de fichiers, les éventuels identifiants et les licences/conditions d’utilisation.
3. Extraire les logos dans un dossier de ressources dédié au projet, sans modifier les originaux.
4. Construire une table de correspondance club ↔ identifiant du fournisseur sportif ↔ fichier logo. Utiliser les identifiants officiels lorsqu’ils sont disponibles ; sinon créer une correspondance contrôlable dans l’administration.
5. Prévoir les logos manquants, les doublons, les fichiers invalides et les clubs homonymes sans afficher un logo incorrect.
6. Tester l’affichage des logos dans les cartes de matchs, pronostics, analyses, résultats et pages de compétition.
7. Si l’archive n’a pas encore été envoyée, poursuivre le développement avec un emplacement d’import et des données neutres clairement identifiées comme provisoires ; ne pas inventer ni télécharger des logos supposés.
8. Ajouter dans le rapport final le nombre de logos importés, ignorés, en doublon et non associés.

Instruction de séquence : le client enverra d’abord ce pack de projet/prompt à Manus, puis téléversera séparément le ZIP des logos de clubs. Manus doit attendre cette archive pour réaliser l’import définitif des logos, tout en pouvant préparer le mécanisme d’import auparavant.

## TECHNOLOGIES ET ARCHITECTURE — NE PAS IMPOSER DE LANGAGE
Ne pas imposer arbitrairement un langage, un framework ou une technologie. Auditer d'abord les fichiers fournis, identifier la stack réellement présente et choisir l'architecture la plus cohérente, maintenable, sécurisée et compatible avec le déploiement. Justifier les choix et demander validation avant une migration majeure. Séparer le site public, le panneau administrateur, les services du bot, les données et les secrets. Ne jamais exposer de clés ou identifiants dans le navigateur ou le dépôt.

## LANDING PAGE — TOUT VISIBLE SANS CONNEXION
Construire une page publique responsive contenant les éléments de la maquette :
1. En-tête avec logo MEGA PARIS et navigation.
2. Hero promotionnel avec message clair et boutons réels.
3. Quelques pronostics du jour gratuits, alimentés par les données réelles disponibles. Montrer équipes, drapeaux, compétition, heure, marché et statut. Aucun faux match ou pronostic de démonstration en production.
4. Présentation de MEGA BOT avec son image robot et lien d'accès direct.
5. Visuel smartphone/football.
6. Bloc « Profitez de nos promotions » mettant en avant le code promo exact LTAR1.
7. Cartes partenaires 1XBET et MELBET avec boutons d'inscription ouvrant leurs véritables URL affiliées configurées.
8. Mention claire que les pronostics supplémentaires sont débloqués après confirmation de l'inscription partenaire, seulement si le partenaire fournit une méthode officielle de confirmation. Ne jamais prétendre vérifier une inscription sur la seule base d'une capture non fiable.
9. Footer « Rejoignez-nous » avec petites icônes sombres et visibles. Chaque icône est un lien cliquable : plusieurs chaînes WhatsApp, plusieurs chaînes Telegram, numéros de contact, Instagram, Facebook, YouTube et autres réseaux configurés. Ne pas afficher d'icône sans destination valide.
10. Mentions de risques, âge légal, conditions et confidentialité.

Aucun compte visiteur et aucune connexion obligatoire. L'espace administrateur est séparé et protégé.

## PANNEAU ADMINISTRATEUR CENTRAL — SITE ET MEGA BOT
Créer un panneau administrateur sécurisé, distinct du site public. Le propriétaire transmettra plus tard ses identifiants. Ne pas inventer d'identifiant, mot de passe, compte par défaut ou secret et ne rien coder en dur. Prévoir une configuration initiale sécurisée et une procédure de création du premier administrateur.

Depuis ce panneau unique, l'administrateur doit pouvoir modifier le site et MEGA BOT sans éditer les fichiers sources.

### Réglages du site
- Titres, textes, slogan, logo, illustrations, images et bannières.
- Sections du Landing Page, ordre, visibilité et contenu.
- Pronostics gratuits visibles et contenus éditoriaux.
- Liens affiliés 1XBET et MELBET, code LTAR1 et messages promotionnels.
- Réseaux sociaux, chaînes WhatsApp/Telegram, téléphones et icônes du footer.
- Palette visuelle conforme à la maquette.
- Mentions légales, confidentialité et avertissements.

### Réglages avancés de MEGA BOT
- Nom, logo, avatar/illustration du robot, couleurs et textes d'accueil.
- Instructions/personnalité du bot et messages système éditables avec historique/versionnage.
- Étapes du parcours, ordre, intitulés, descriptions, champs, choix proposés et règles de validation.
- Textes de chaque étape et contenu des réponses.
- Conditions de génération et de lecture automatique d'un vocal.
- Fournisseur vocal, voix, langue, débit, tonalité et format audio selon le service connecté.
- Activation de la lecture automatique, avec respect des restrictions du navigateur.
- Messages vocaux, transcriptions, messages de secours et réponses en cas d'erreur.
- Marchés sportifs présentés, règles, limites et avertissements.
- Paramètres IA, modèle, limites de coût et seuils, sans exposer les clés secrètes.
- Activation/désactivation de fonctions et mode maintenance.
- Journaux et demandes, selon une politique de confidentialité et de conservation configurable.

Toute modification doit être prévisualisable, validée, persistante et réversible si possible. Journaliser qui a modifié quoi et quand. Les réglages sensibles demandent confirmation. Les clés API seront ajoutées ultérieurement par le propriétaire dans une zone sécurisée ; afficher « clé manquante » plutôt que simuler une connexion.

### Captures de référence et demandes de déblocage
L'administrateur peut déposer une ou plusieurs captures de référence qui montrent les éléments attendus pour une demande de déblocage avec LTAR1. Le visiteur transmet sa propre capture. L'interface de modération affiche côte à côte la capture reçue et la référence choisie par l'administrateur, avec une checklist configurable : bookmaker, code LTAR1 visible si présent, état d'inscription et cohérence des éléments non sensibles.
Ne pas exiger une identité pixel pour pixel : les captures réelles varient selon l'appareil, la langue et la version de l'application. Comparer les critères visibles, pas l'égalité binaire des images. L'administrateur accepte, refuse ou demande une nouvelle capture. Ne jamais demander mot de passe, PIN, OTP, informations bancaires ou preuve de dépôt.

Depuis le tableau de bord admin, permettre de modifier sans code :
- logo, nom, slogan, textes promotionnels, images et ordre/visibilité des sections;
- pronostics gratuits visibles et nombre affiché;
- liens affiliés 1XBET et MELBET;
- code promo LTAR1;
- réseaux sociaux, plusieurs liens WhatsApp/Telegram, téléphones et libellés;
- icônes, ordre, statut actif/inactif;
- réglages MEGA BOT, messages, voix/audio;
- couleurs dans la palette autorisée.
Enregistrer dans MySQL et afficher les modifications sur le Landing. Valider les URL (HTTPS quand applicable), échapper toutes les sorties et protéger les actions admin contre CSRF. Les liens affiliés restent vides tant que le propriétaire ne fournit pas les URLs exactes : ne jamais les inventer.

## AFFILIATION ET DÉBLOCAGE — SANS API BOOKMAKER NI PAIEMENT
Le propriétaire est déjà partenaire 1XBET et MELBET. Ne pas développer ni réclamer d'API 1XBET ou MELBET et ne pas intégrer de passerelle de paiement pour ce parcours. L'administrateur configure uniquement les liens affiliés existants et le code LTAR1.
Le visiteur consulte les pronostics gratuits, clique sur le lien du bookmaker, s'inscrit avec LTAR1, revient sur MEGA PARIS et transmet une capture. La demande est examinée manuellement dans le panneau, en comparant la capture reçue aux références et critères déposés par l'administrateur. Après approbation, attribuer un jeton d'accès anonyme sécurisé, révocable et de durée configurable. Aucun compte visiteur obligatoire. Statuts : en attente, à compléter, approuvé, refusé, expiré et révoqué. Ne jamais prétendre qu'une capture prouve automatiquement une conversion officielle. Ne jamais demander de mot de passe bookmaker, PIN, OTP ou données bancaires.

## MEGA BOT — REPRISE DU PROTOTYPE FOURNI
Renommer KING BOT en MEGA BOT dans toute l'interface et les textes, sans perdre les étapes ou fonctionnalités pertinentes du prototype. Le prototype actuel contient :
- index.html (page d'entrée),
- admin.html (configuration),
- public.html (parcours public),
- PROMPT_MANi_IA.md et README.
Le parcours public décrit dans le prototype comporte 9 étapes : pays; explications vocales; code promo; bookmaker et statut nouveau/existant; capture du code promo; identifiant joueur; dépôt/capture de solde; récapitulatif/synchronisation; portail VIP PASS. Préserver l'ordre, mais revoir chaque collecte de donnée pour minimiser les données personnelles. Ne jamais demander mot de passe, PIN, code OTP ou identifiants secrets bookmaker. Ne pas collecter ni conserver une preuve de dépôt si elle n'est strictement nécessaire et légalement permise; expliquer toute donnée demandée.
Le prototype utilise actuellement localStorage et des simulations : ne pas confondre cela avec une application backend réelle.

## AUDIO — EXIGENCES CLIENT
MEGA BOT envoie uniquement des messages vocaux sortants; il ne reçoit pas de vocaux utilisateur.
- Générer de vrais fichiers audio via un moteur TTS configurable.
- Lecture manuelle par bouton.
- Lecture automatique quand la condition métier demandée par le bot est effectivement remplie.
- La lecture automatique doit respecter les politiques navigateur/mobile; si elle est bloquée, afficher clairement le bouton lecture.
- Onde sonore animée synchronisée avec le temps réel du lecteur audio, jamais une animation fictive.
- Pause, reprise, progression seekable, durée, vitesse 1x/1.5x/2x, rejouer.
- Transcription écrite disponible sous le vocal.
- États de génération/chargement/erreur et solution de repli.
- L'administrateur peut gérer les textes, voix et fichiers audio.
Ne pas se contenter de speechSynthesis du navigateur pour prétendre produire un fichier vocal téléchargeable ou persistant.

## DONNÉES ET BACKEND
Concevoir un schéma MySQL documenté pour matchs, équipes, compétitions, pays, pronostics, résultats, paramètres du site, liens sociaux, partenaires, conversions d'affiliation, utilisateurs administrateurs, journaux d'audit, messages et médias MEGA BOT. API PHP avec validation serveur, requêtes préparées PDO, sessions sécurisées, hash des mots de passe, CSRF, contrôle d'accès, limitation de débit et journalisation.
Les logos clubs seront fournis séparément par le client directement à Manus. Importer l'archive de logos fournie par le client, analyser son arborescence et ses licences, associer les logos aux équipes par identifiant fournisseur quand possible. Le ZIP drapeaux pays fourni dans /03-RESSOURCES/drapeaux doit être analysé et intégré; utiliser les drapeaux pour pays/compétitions, pas comme logos de clubs.
Les données sportives doivent provenir d'une API sportive configurée. Si aucune clé API n'est fournie, construire l'intégration et l'écran de configuration, mais ne pas inventer de matchs. Les pronostics sont des estimations statistiques, jamais des gains garantis. L'IA ne doit pas inventer statistiques, blessures ou résultats.
Déblocage affiliation : utiliser le processus de capture et de vérification manuelle décrit plus haut. Aucun connecteur API/postback bookmaker n'est demandé. La capture n'est pas une preuve automatique certaine : la décision appartient à l'administrateur.

## SÉCURITÉ DU PANNEAU ADMINISTRATEUR
- Authentification réservée à l'administration ; aucun compte visiteur obligatoire.
- Identifiants fournis ultérieurement par le propriétaire : ne pas les inventer ni les coder en dur.
- Mots de passe hachés, sessions sécurisées, protection CSRF, limitation des tentatives, expiration de session et journal d'audit.
- Permissions par rôle si plusieurs administrateurs sont ajoutés.
- Contrôle des types et tailles de fichiers, stockage protégé et noms de fichiers aléatoires.
- Captures visibles uniquement par les administrateurs autorisés, avec durée de conservation configurable.
- Sauvegarde et restauration des paramètres du site et du bot.

## SÉCURITÉ ET RESPONSABILITÉ
Séparer clairement les liens affiliés et les contenus éditoriaux. Afficher la divulgation de partenariat et les avertissements sur les risques de paris, l'âge légal et les restrictions géographiques. Vérifier les conditions des partenaires et règles applicables dans les territoires visés. Ne pas inciter à déposer ou parier pour déverrouiller un accès si ce n'est pas explicitement autorisé et nécessaire. Pas de garantie de gains.

## AUDIT AVANT DÉVELOPPEMENT
1. Ouvrir et analyser tous les fichiers fournis.
2. Cartographier les fonctions existantes et leur état.
3. Établir ce qui est déjà fonctionnel, simulé ou absent.
4. Proposer le plan d'intégration sans supprimer les fonctions utiles.
5. Sauvegarder le prototype original.
6. Implémenter par lots testables.

## TESTS D'ACCEPTATION OBLIGATOIRES
- Comparaison visuelle du Landing avec la maquette, desktop et mobile.
- Aucun élément visuel important absent; logo sans ballon.
- Chaque bouton et chaque lien mène à une destination valide.
- Les réseaux affichés sont exactement ceux activés par l'admin.
- Modification admin -> persistance MySQL -> affichage public après actualisation.
- Aucun compte visiteur requis; routes admin protégées.
- Les pronostics gratuits proviennent des données réelles et sont identifiés.
- Import ZIP clubs et drapeaux testé; aucune confusion entre logos et drapeaux.
- Parcours MEGA BOT complet avec erreurs et retours arrière.
- Génération d'un vrai fichier audio, lecture manuelle, lecture auto conditionnelle, pause, reprise, progression et fallback autoplay bloqué.
- Les conversions affiliées ne passent à « confirmées » qu'avec preuve officielle.
- Tests sécurité : injections, XSS, CSRF, upload ZIP path traversal, accès admin, isolation données, secrets.
- Tests navigateurs et tailles mobile/tablette/desktop.

## LIVRABLES
Fournir le code source complet, SQL d'installation, .env.example sans secrets, instructions XAMPP, documentation admin, liste des APIs/clefs requises, rapport de tests avec captures, liste des limites restantes et procédure de déploiement. Ne jamais déclarer « terminé » si un service externe ou une clé manque. Toute fonction non connectée doit être étiquetée clairement comme non opérationnelle.

## PRIORITÉ
Fidélité stricte à la maquette > fonctionnement réel > sécurité > finition. Ne pas changer le design sans validation du client.
