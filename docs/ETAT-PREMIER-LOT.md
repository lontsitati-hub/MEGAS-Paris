# MEGA PARIS — état du lot local

Mis à jour le 15 décembre 2026. Le projet est dans `/home/ubuntu/MEGA-PARIS`. Webdev n’a pas été activé.

## Éléments implantés

- Accueil adapté à la maquette : navigation, hero, rubrique pronostics, présentation MEGA BOT, offres et contact.
- Navigation mobile avec bouton hamburger accessible et lien « Mon espace ».
- Bloc MEGA BOT en mobile ordonné texte, robot, puis état audio. Une capture Chromium à 375 px de large confirme l’absence de chevauchement du texte et de la carte audio.
- `mega-bot.html` présente le bot comme assistant conversationnel d’aide pratique, séparé des pronostics sportifs. La page indique que le service n’est pas activé.
- Le ZIP de MEGA BOT et le site BOSS TIFF transmis par l’utilisateur ont été consultés. Ils décrivent un parcours d’information et d’accompagnement, notamment des questions fréquentes et l’inscription. La page active ne prétend pas effectuer des vérifications de compte, de dépôt ou d’inscription.
- Logo, visuel d’accueil et robot disponibles en WebP dans `resources/optimized/`. Les trois fichiers WebP totalisent 256 100 octets, contre 3 457 339 octets pour le logo et le visuel robot PNG correspondants, soit environ 92,6 % de réduction sur ces assets.
- 4 765 SVG et 1 PNG de clubs importés, avec catalogue et empreintes SHA-256. L’archive de drapeaux est conservée intacte.
- Le dossier `prototype-original/` a été retiré de la racine du site. Ses fichiers historiques sont préservés dans `/home/ubuntu/MEGA-PARIS-archives/prototype-original-source.zip`.

## Serveur local et accès administrateur

`server.py` sert les fichiers publics depuis une liste blanche et n’expose pas les archives, la documentation ou le schéma SQL. L’ancienne route `/prototype-original/admin.html` répond 404.

Le lien « Mon espace » mène à `/admin`. Une session valide est requise. Sans session, la route redirige vers `/admin/login`. L’API de statut répond 401 sans session. Aucun compte admin n’a été créé pour ce lot ; la page de connexion est donc verrouillée et aucun identifiant par défaut n’existe.

Le propriétaire peut créer le premier compte en exécutant `python3 server.py --set-admin` sur la machine hôte. Le programme demande un identifiant et un mot de passe de 14 caractères minimum. Seul le hachage PBKDF2 est enregistré dans `~/.mega-paris/admin.json`, hors du dossier public. Le tableau de bord actuel montre l’état de l’instance et permet la déconnexion ; il ne modifie pas encore les contenus.

Le serveur applique jetons CSRF, limitation des tentatives, sessions d’une heure et cookies HttpOnly/SameSite. Il ne constitue pas un serveur de production : les sessions sont conservées en mémoire, et un déploiement demanderait HTTPS et un durcissement complémentaire.

## Contrôles effectués

- `node --check assets/js/site.js` : réussi.
- `python3 -m py_compile server.py tests/test_server.py` : réussi.
- `python3 -m unittest discover -s tests -v` : quatre tests d’intégration réussis. Ils couvrent l’accès protégé, CSRF, connexion valide et invalide, session, déconnexion, hachage du mot de passe, cookie Secure derrière HTTPS et liste blanche des routes.
- Contrôle HTTP sur la prévisualisation : accueil, page MEGA BOT, CSS, JavaScript et image robot répondent 200 ; `/admin` redirige vers la connexion ; `/admin/login` répond 200 ; `/admin/api/status` répond 401 sans session ; l’ancienne route d’administration répond 404.
- La configuration admin réelle est absente. Les identifiants temporaires des tests sont supprimés avec leur répertoire de test.
- La capture mobile montre le texte avant le robot et la carte audio en dessous. La page publique garde une mention explicite de l’état inactif du bot et de l’absence de flux sportif configuré.

## Fonctions non activées

Aucune clé Grok, Apple Football ou autre API n’a encore été fournie. Il n’y a pas de données sportives réelles, de pronostics publiés, de moteur conversationnel MEGA BOT, de FAQ dynamique, de service audio, de liens partenaires actifs ni de panneau d’édition de contenu. Le schéma SQL reste une ébauche non exécutée.

Les prochaines étapes sont l’intégration des API côté serveur, puis la conception de la persistance et des fonctions de gestion admin. MEGA BOT doit rester un service d’information distinct des pronostics sportifs. Aucun mot de passe bookmaker, PIN, OTP, donnée bancaire ou preuve de dépôt ne doit être demandé.
