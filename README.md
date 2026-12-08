# PS3 → PS5 Recompiler — version web pour Synology (sans Docker)

Port Linux + interface PHP de [PS3-TO-PS5-RECOMPILER-STUDIO](https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO)
(Michele Media, GPL-2.0). Il prépare un dump PS3 déjà extrait (dossier contenant `PS3_DISC.SFB` et `PS3_GAME`)
pour l'environnement homebrew PS5 : `eboot.bin`, profils RPCS3, `sce_sys`, images, son.
Tu fournis tes propres dumps ; le firmware PS3 4.93 est téléchargé chez Sony par l'outil.

## Installation (100 % PHP : aucun script à lancer)
1. Copie le dépôt sur le NAS (ex. `/volume1/web/ps3web`) : zip GitHub ou `git clone`.
2. Web Station : crée un portail dont la **racine est le dossier du dépôt** (là où se trouve `index.php`) (PHP 7.4+ ; extensions `curl` et `zlib` ; fonctions `proc_open` et `shell_exec` autorisées).
3. Dans File Station, donne les droits de lecture/écriture au compte **http** sur le dossier du site (pour que PHP crée `bin/` et `data/`)
   et sur tes dossiers de jeux. Choisis ensuite tes dossiers de jeux depuis le site (bouton « Choisir un dossier ») ou, à défaut, dans `config.php` (`roots`).
   Sous **nginx**, les `.htaccess` sont ignorés : bloque `data/`, `engine/`, `tools/`, `docs/`, `lib.php`, `components.php`, `carchive.php` (le hash du mot de passe est de toute façon dans `data/auth.php`, illisible via le web).
4. Ouvre le site (en local ou via ton reverse proxy) : la page *Première configuration* te fait créer le mot de passe. Fais-le tout de suite : tant qu'il n'existe pas, le premier visiteur peut le créer.
5. **⚙ Paramètres** liste les 5 fichiers binaires (4 requis, plus l'outil PKG), chacun avec son bouton **Télécharger** (ou « Tout télécharger ») :
   | Fichier dans `bin/` | Source |
   | --- | --- |
   | `ps3web-engine` | fichier `dist/` de ce dépôt (ou sa dernière release avec `engine_source` = `release`) |
   | `ps5-dump-forge` | CLI statique de la dernière release de `TOSanthony/ps5-dump-forge` (`forge_repo`), pour créer le .pkg |
   | `runtime.elf`, `libc.prx`, `spu-llvm-emitter.elf` | extraits en PHP de la release officielle de Michele Media (`Recompiler-Studio.exe`, téléchargée une fois par morceaux) |

   Les téléchargements se font par tranches de 16 Mo avec reprise, chaque fichier est vérifié par SHA-256 et rejeté s'il diffère.
      Dépôt privé : renseigne `github_token` (lecture seule) dans `config.php`.

Binaire du moteur : il est reconstruit avec `tools/build_engine.sh` (mainteneur uniquement ; nécessite uv).

## Utilisation
Ouvre le site → « Rechercher les dumps » → « Configurer » → « Préparer le jeu ». Le journal s'affiche en direct.
Le mot de passe est obligatoire : créé au premier démarrage (en local ou via le proxy ; le premier arrivé le crée), hashé dans `data/auth.php`, 5 essais puis blocage de 5 minutes par IP. Il se change dans ⚙ Paramètres.

Le moteur est aussi utilisable seul : `RECOMPILER_NATIVE=bin bin/ps3web-engine scan /volume1/games` (voir `engine/web_api.py`).

## Fonctions de l'interface
- **Préparer un jeu** : EBOOT, profils RPCS3 (PS5 base et Pro), images, son, drapeaux, réglages graphiques et système. Le jeu est créé dans le dossier de destination que tu choisis (explorateur du NAS), ou dans le dossier du dump.
- **PKG pour la PS5** : « Créer aussi le .pkg » (ou le bouton « Créer le PKG » d'un jeu déjà préparé) appelle [ps5-dump-forge](https://github.com/TOSanthony/ps5-dump-forge) pour produire un .pkg de débogage (FPKG) placé dans le dossier parent du dossier du jeu (là où se trouve le dossier du jeu). L'outil se télécharge depuis ⚙ Paramètres (5ᵉ fichier de `bin/`), compression réglable.
- **Mises à jour, DLC et licences (PKG)** : cherche les PKG et les `.rap`/`.edat` du jeu dans un dossier, les importe dans `recompiler-data/` ; l'update est intégrée à la préparation.
- **Vérification du disque** : IRD, clé de disque et taille de l'ISO.
- **Compatibilité RPCS3** : note du jeu (index local, actualisable) et réglages graphiques recommandés par la base RPCS3, appliqués au profil en un clic.
- **Patchs RPCS3** : catalogue officiel, choix par jeu et par version, inclus à la préparation.
- **Audio SND0** : écoute (le son d'origine ou ton fichier) et export en ATRAC9.
- Les tâches tournent sur le NAS : tu peux rafraîchir la page ou la fermer, elle se rattache à la tâche en cours.

## Ce qui est modifié par rapport à l'original
Voir `engine/PATCHES.md`. Tout ce que le moteur de l'original sait faire est exposé dans l'interface web ; seul l'import de
fichiers locaux depuis ton ordinateur (navigateur de fichiers Windows) est remplacé par des chemins sur le NAS.

## Limites connues
Testé ici sur un faux dump : EBOOT, profils, DDS BC7, ATRAC9, drapeaux, import de PKG (faux PKG update et DLC), patchs,
vérification ISO, écoute et export audio, rafraîchissement de la page en cours de tâche. Pas testé : le téléchargement du
firmware Sony, de l'index et de la base RPCS3 depuis ton Syno (le réseau de mon bac à sable les bloque), un vrai dump,
une vraie IRD, et l'exécution sur la PS5.

- **Visuels automatiques** : sans visuel choisi à la main, `PS3_GAME/ICON0.PNG` est centré (sans déformation) sur un PNG transparent 512×512 pour `icon0.png`, et `PS3_GAME/PIC1.PNG` sert de `pic0` et `pic1`. Le .pkg reprend ces fichiers. Nécessite le moteur ≥ 1.5.
