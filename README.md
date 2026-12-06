# PS3 → PS5 Recompiler — version web pour Synology (sans Docker)

Port Linux + interface PHP de [PS3-TO-PS5-RECOMPILER-STUDIO](https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO)
(Michele Media, GPL-2.0). Il prépare un dump PS3 déjà extrait (dossier contenant `PS3_DISC.SFB` et `PS3_GAME`)
pour l'environnement homebrew PS5 : `eboot.bin`, profils RPCS3, `sce_sys`, images, son.
Tu fournis tes propres dumps ; le firmware PS3 4.93 est téléchargé chez Sony par l'outil.

## Installation (SSH sur le Syno)
1. Dézippe ce dossier, par ex. dans `/volume1/web/ps3web`.
2. `cd /volume1/web/ps3web && sh setup.sh`
   (crée un venv avec ton Python >= 3.13 (sinon uv), installe les dépendances télécharge la release officielle de 125 Mo
   pour en extraire `runtime.elf`, `libc.prx` et `spu-llvm-emitter.elf`, vérifie les SHA-256).
3. Édite `public/config.php` : `roots` = tes dossiers de jeux ; mot de passe facultatif.
4. Web Station : crée un portail/hôte virtuel dont la racine est `ps3web/public` (profil PHP 7.4+ ou 8.x ;
   `proc_open` et `shell_exec` ne doivent pas être désactivés).
5. Droits : l'utilisateur PHP (souvent `http`) doit lire le dossier, **écrire dans `data/`** et **écrire dans tes dossiers de jeux**.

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
