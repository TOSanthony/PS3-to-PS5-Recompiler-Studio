# PS3 → PS5 Recompiler — version web pour Synology (sans Docker)

Port Linux + interface PHP de [PS3-TO-PS5-RECOMPILER-STUDIO](https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO)
(Michele Media, GPL-2.0). Il prépare un dump PS3 déjà extrait (dossier contenant `PS3_DISC.SFB` et `PS3_GAME`)
pour l'environnement homebrew PS5 : `eboot.bin`, profils RPCS3, `sce_sys`, images, son.
Tu fournis tes propres dumps ; le firmware PS3 4.93 est téléchargé chez Sony par l'outil.

## Téléchargement
Le binaire autonome (Python + dépendances, Linux x86_64, glibc >= 2.28) est publié dans les
[Releases](https://github.com/TOSanthony/PS3-to-PS5-Recompiler-Studio/releases) :
`ps3web-engine-linux-x86_64.tar.gz` (≈ 62 Mo). Place-le à côté de `setup.sh` avant de lancer l'installation.
Il ne contient ni le runtime PS5 ni aucun jeu : `setup.sh` récupère le runtime depuis la release officielle de Michele Media
et vérifie ses empreintes SHA-256.

## Installation (SSH sur le Syno)
**Mode recommandé : binaire autonome (aucun Python requis)**
1. Dézippe ce dossier, par ex. dans `/volume1/web/ps3web`, et place à côté de `setup.sh` le fichier
   `ps3web-engine-linux-x86_64.tar.gz` (Python + dépendances compilés, Linux x86_64, glibc >= 2.28).
2. `cd /volume1/web/ps3web && sh setup.sh` : extrait le binaire, télécharge la release officielle (125 Mo)
   pour en extraire `runtime.elf`, `libc.prx` et `spu-llvm-emitter.elf` (SHA-256 vérifiés).
   Le binaire a besoin de `libstdc++.so.6` et `libz.so.1` du système (présents sur DSM 7.2).

**Mode sources** (sans le tar.gz) : `setup.sh` crée un venv avec ton Python >= 3.13 (ex. 3.14 ; sinon uv).

Ensuite, dans les deux modes :
3. Édite `public/config.php` : `roots` = tes dossiers de jeux ; mot de passe facultatif.
4. Web Station : portail/hôte virtuel dont la racine est `ps3web/public` (PHP 7.4+ ; `proc_open` et `shell_exec` actifs).
5. Droits : l'utilisateur PHP (souvent `http`) doit lire le dossier, **écrire dans `data/`** et **dans tes dossiers de jeux**.

Reconstruire le binaire : `sh build_engine.sh` (nécessite uv, accès GitHub/PyPI).

## Utilisation
Ouvre le site → « Rechercher les dumps » → « Configurer » → « Préparer le jeu ». Le journal s'affiche en direct.
Sans mot de passe, seules les IP du réseau local sont acceptées. N'expose pas ce site sur Internet sans mot de passe fort.

En SSH, sans PHP : `RECOMPILER_DATA=data/state .venv/bin/python engine/web_api.py scan /volume1/games`,
ou `run JOBDIR` avec un `job.json` (voir `public/api.php`).

## Ce qui est modifié par rapport à l'original
Voir `engine/PATCHES.md`. Non repris : import de PKG (updates/DLC), vérification IRD/ISO, base de compatibilité RPCS3,
aperçu/export audio — le moteur les contient, mais l'interface web ne les expose pas encore.

## Limites connues
Testé ici sur un faux dump (EBOOT, profils, DDS BC7, ATRAC9, drapeaux). Pas testé : le téléchargement du firmware Sony
depuis ton Syno, un vrai dump, et l'exécution sur la PS5.
