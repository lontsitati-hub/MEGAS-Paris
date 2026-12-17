# AUDIT DU ZIP KING BOT FOURNI

## Fichiers présents
- `index.html`
- `admin.html`
- `public.html`
- `README.txt`
- `PROMPT_MANi_IA.md`

## Ce que le prototype permet déjà de voir
- Interface d'administration locale multi-espaces.
- Paramétrage identité, slug, couleurs, avertissement.
- Parcours public de neuf étapes.
- Choix du pays et du bookmaker.
- Code promotionnel configurable (valeur par défaut actuelle dans le prototype : SEL7).
- Champs pour liens d'inscription 1XBET/MELBET et lien boutique VIP.
- Import de captures et aperçu côté navigateur.
- Configuration d'images de référence pour une future reconnaissance.
- Configuration de réponses et voix.
- Lecture audio à partir de données audio configurées, avec recours à `speechSynthesis` du navigateur.

## Limites explicitement indiquées dans le README et le prompt du prototype
- Le prototype est une démonstration interactive côté navigateur.
- Les données sont stockées dans `localStorage`.
- Les contrôles IA, vérifications bookmaker, synchronisations, paiements et activations VIP réels nécessitent un backend sécurisé.
- Le prototype n'est pas une preuve d'inscription ou de dépôt auprès d'un bookmaker.
- Aucun backend PHP/MySQL ni appel API réseau n'a été trouvé dans les trois pages HTML examinées.

## Points de vigilance avant production
1. Le dashboard HTML n'est pas une authentification admin sécurisée.
2. `localStorage` n'est pas une base de données serveur ni un stockage partagé.
3. Les fonctions de vérification IA sont des réglages/écrans de démonstration tant qu'un service réel n'est pas connecté.
4. Le recours à `speechSynthesis` ne remplace pas un service TTS qui génère et stocke de vrais fichiers audio.
5. Les liens externes sont configurables, mais aucun lien affilié réel n'est fourni dans l'archive.
6. Le parcours demande une capture de code promo, un identifiant joueur et une capture de solde : il faut réévaluer la nécessité, la confidentialité et la sécurité de chaque donnée. Ne jamais demander mot de passe, PIN ou OTP.
7. Le code promo par défaut du prototype est `SEL7`; le projet MEGA PARIS a retenu `LTAR1`. Manus doit appliquer `LTAR1` au nouveau projet sans effacer le prototype original.
8. Le thème actuel du prototype est sombre violet/bleu; il doit être adapté à la palette claire MEGA PARIS validée.

## Conclusion
Le ZIP fourni est un prototype front-end utile comme base de parcours et référence de fonctionnalités. Il ne constitue pas encore une application de production. Il faut conserver une copie intacte, puis réaliser le backend, les services externes, la sécurité, l'audio TTS réel et les tests.
