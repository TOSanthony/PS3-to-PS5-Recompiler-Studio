# PS3 → PS5 Recompiler — version web pour Synology (sans Docker)

Port Linux + interface PHP de [PS3-TO-PS5-RECOMPILER-STUDIO](https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO)
(Michele Media, GPL-2.0). Il prépare un dump PS3 déjà extrait (dossier contenant `PS3_DISC.SFB` et `PS3_GAME`)
pour l'environnement homebrew PS5 : `eboot.bin`, profils RPCS3, `sce_sys`, images, son.
Tu fournis tes propres dumps ; le firmware PS3 4.93 est téléchargé chez Sony par l'outil.

## Installation (100 % PHP : aucun script à lancer)
1. Copie le dépôt sur le NAS (ex. `/volume1/web/ps3web`) : zip GitHub ou `git clone`.
2. Web Station : crée un portail dont la **racine est le dossier du dépôt** (là où se trouve `index.php`) (PHP 7.4+ ; extensions `curl` et `zlib` ; fonctions `proc_open` et `shell_exec` autorisées).
3. Dans File Station, donne les droits de lecture/écriture au compte **http** sur le dossier du site (pour que PHP crée `bin/` et `data/`)
   et sur tes dossiers de jeux. Édite `config.php` : `roots` = tes dossiers de jeux.
   Sous **nginx**, les `.htaccess` sont ignorés : bloque `data/`, `engine/`, `tools/`, `docs/`, `lib.php`, `components.php`, `carchive.php` (le hash du mot de passe est de toute façon dans `data/auth.php`, illisible via le web).
4. Ouvre le site **depuis ton réseau local** (adresse IP du NAS) : la page *Première configuration* te fait créer le mot de passe.
5. **⚙ Paramètres** liste les 4 fichiers binaires requis, chacun avec son bouton **Télécharger** (ou « Tout télécharger ») :
   | Fichier dans `bin/` | Source |
   | --- | --- |
   | `ps3web-engine` | dernière release de ce dépôt (`github_repo` / `asset_name` dans `config.php`) |
   | `runtime.elf`, `libc.prx`, `spu-llvm-emitter.elf` | extraits en PHP de la release officielle de Michele Media (`Recompiler-Studio.exe`, téléchargée une fois par morceaux) |

   Les téléchargements se font par tranches de 16 Mo avec reprise, chaque fichier est vérifié par SHA-256 et rejeté s'il diffère.
   La release de ce dépôt doit contenir `ps3web-engine-linux-x86_64` (GitHub fournit son empreinte, sinon joins `ps3web-engine-linux-x86_64.sha256`).
   Dépôt privé : renseigne `github_token` (lecture seule) dans `config.php`.

Binaire du moteur : il est reconstruit avec `tools/build_engine.sh` (mainteneur uniquement ; nécessite uv).

## Utilisation
Ouvre le site → « Rechercher les dumps » → « Configurer » → « Préparer le jeu ». Le journal s'affiche en direct.
Le mot de passe est obligatoire : créé au premier démarrage (uniquement depuis le réseau local, hors reverse proxy), hashé dans `data/auth.php`, 5 essais puis blocage de 5 minutes par IP. Il se change dans ⚙ Paramètres.

Le moteur est aussi utilisable seul : `RECOMPILER_NATIVE=bin bin/ps3web-engine scan /volume1/games` (voir `engine/web_api.py`).

## Ce qui est modifié par rapport à l'original
Voir `engine/PATCHES.md`. Non repris : import de PKG (updates/DLC), vérification IRD/ISO, base de compatibilité RPCS3,
aperçu/export audio — le moteur les contient, mais l'interface web ne les expose pas encore.

## Limites connues
Testé ici sur un faux dump (EBOOT, profils, DDS BC7, ATRAC9, drapeaux). Pas testé : le téléchargement du firmware Sony
depuis ton Syno, un vrai dump, et l'exécution sur la PS5.
