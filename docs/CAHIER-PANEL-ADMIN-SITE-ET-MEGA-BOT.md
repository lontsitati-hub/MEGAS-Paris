# CAHIER DES CHARGES — PANEL ADMINISTRATEUR MEGA PARIS + MEGA BOT

## Objectif
Un panneau unique permet de piloter le contenu du site MEGA PARIS et de personnaliser le comportement, les contenus et les réglages de MEGA BOT. Les opérations courantes ne nécessitent pas de modifier le code source.

## Accès
Le propriétaire fournira les identifiants ultérieurement. Ne créer aucun identifiant fictif et ne pas intégrer de mot de passe par défaut. Prévoir une configuration initiale sécurisée avec une adresse e-mail (Gmail acceptée) et un mot de passe dédié à MEGA PARIS. Cette authentification ne dépend ni du compte Manus ni du mot de passe Gmail. Ne jamais demander les identifiants dans le chat. Le site public et MEGA BOT restent accessibles sans compte visiteur.

## Modules
1. **Vue générale** : état du site, du bot, services connectés, synchronisations, demandes en attente et journaux récents.
2. **Landing Page** : modifier titres, textes, sections, ordre, visibilité, images, logo, bannières et appels à l'action.
3. **Pronostics** : choisir les pronostics gratuits affichés, gérer publication, visibilité et analyses.
4. **Partenaires** : modifier les URL affiliées 1XBET/MELBET, le code LTAR1, les textes publicitaires et l'ordre des cartes. Aucune API bookmaker et aucun paiement pour ce parcours.
5. **Demandes de déblocage** : consulter les captures, afficher la référence administrateur côte à côte, vérifier les critères, accepter/refuser/demander une nouvelle capture, révoquer ou prolonger un jeton d'accès.
6. **Captures de référence** : ajouter, remplacer, légender et retirer les images qui montrent les éléments attendus. Comparer les critères visibles, sans exiger une identité pixel à pixel.
7. **MEGA BOT — identité** : nom, logo, robot, couleurs, message de bienvenue, textes et descriptions.
8. **MEGA BOT — parcours** : gérer étapes, ordre, questions, champs, choix, textes, validations, conditions et messages d'erreur.
9. **MEGA BOT — IA** : instructions/personnalité éditables, règles de réponse, sujets, marchés, seuils et messages de prudence. Versionner et permettre la restauration.
10. **MEGA BOT — voix** : fournisseur TTS, voix, langue, vitesse, tonalité, format, transcription, lecture manuelle/automatique, conditions et comportement de secours. Les clés seront fournies ultérieurement et stockées de façon sécurisée.
11. **Réseaux et contacts** : gérer plusieurs chaînes WhatsApp/Telegram, numéros, Instagram, Facebook, YouTube et autres liens ; icônes, libellés, ordre, activation et destination.
12. **Médias** : gérer logos, robot, smartphone, drapeaux et logos de clubs importés séparément.
13. **Configuration et sécurité** : état des services, secrets, rôles, journaux, sauvegardes et conservation des captures.

## Design
Reprendre la direction artistique de la maquette : fond clair, blanc, blanc glacé, vert glacé, vert sombre pour les actions et icônes. Interface moderne, responsive, navigation latérale et aperçu des changements. Pas de dashboard sombre ou d'identité graphique concurrente.

## Persistance
Toute modification est sauvegardée et reflétée sur le site ou dans le bot après validation. Journaliser date, administrateur, ancienne valeur et nouvelle valeur. Prévoir aperçu, confirmation, annulation et restauration d'une version précédente.

## Sécurité et confidentialité
Ne jamais demander ou stocker mots de passe, PIN, OTP ou informations bancaires des comptes bookmaker. Limiter l'accès aux captures aux administrateurs autorisés. Définir une durée de conservation et un mécanisme de suppression. Protéger formulaires, sessions, téléversements et secrets.

## Tests d'acceptation
- Modifier un texte du Landing Page et constater le changement côté public.
- Modifier un lien affilié et vérifier sa destination.
- Modifier message d'accueil et étapes de MEGA BOT et constater le changement du parcours.
- Modifier la voix et vérifier qu'un vrai audio est généré lorsque le service est configuré.
- Ajouter une capture de référence et la voir dans l'interface de modération.
- Comparer une capture visiteur à la référence et enregistrer une décision manuelle.
- Vérifier que les identifiants admin ne sont pas codés en dur et que le public ne peut accéder à l'administration.
- Vérifier persistance et journalisation des changements.
