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

## Installation (sans ligne de commande Python)
1. Copie le dépôt sur le NAS (ex. `/volume1/web/ps3web`) : `git clone` ou zip GitHub.
2. Web Station : portail/hôte virtuel dont la racine est `ps3web/public` (PHP 7.4+, `proc_open` et `shell_exec` actifs, extension curl conseillée).
3. Droits : l'utilisateur PHP (souvent `http`) doit **écrire dans `ps3web/`** (pour créer `engine-dist/` et `data/`) et dans tes dossiers de jeux.
   Ex. `sudo chown -R http:http /volume1/web/ps3web`.
4. Édite `public/config.php` : `roots` = tes dossiers de jeux.
5. Ouvre le site : la page **Première configuration** te demande de créer le mot de passe. Il faut saisir le code stocké dans
   `data/setup-code.txt` (créé automatiquement, supprimé ensuite ; en SSH : `cat /volume1/web/ps3web/data/setup-code.txt`).
6. **⚙ Paramètres → Installer / mettre à jour depuis GitHub** : télécharge le binaire autonome de la dernière release du dépôt
   (`github_repo` dans `config.php`), vérifie son SHA-256, l'installe dans `engine-dist/`, puis récupère le runtime PS5 depuis la
   release officielle de Michele Media (empreintes vérifiées). Rien d'autre à installer : ni Python, ni Docker.

La release doit contenir `ps3web-engine-linux-x86_64.tar.gz` ; GitHub fournit son empreinte automatiquement, sinon joins un fichier
`ps3web-engine-linux-x86_64.tar.gz.sha256`. Sans empreinte, l'installation est refusée. Dépôt privé : renseigne `github_token` (lecture seule).

**Alternatives en SSH** : `sh setup.sh` (installe depuis un `.tar.gz` placé à côté, ou crée un venv Python >= 3.13 en mode sources ;
il affiche aussi le code de première configuration). Reconstruire le binaire : `sh build_engine.sh`.

## Utilisation
Ouvre le site → « Rechercher les dumps » → « Configurer » → « Préparer le jeu ». Le journal s'affiche en direct.
Le mot de passe est obligatoire (créé au premier démarrage, hashé dans `data/auth.json`, 5 essais puis blocage de 5 minutes par IP). Il se change dans ⚙ Paramètres.

En SSH, sans PHP : `RECOMPILER_DATA=data/state .venv/bin/python engine/web_api.py scan /volume1/games`,
ou `run JOBDIR` avec un `job.json` (voir `public/api.php`).

## Ce qui est modifié par rapport à l'original
Voir `engine/PATCHES.md`. Non repris : import de PKG (updates/DLC), vérification IRD/ISO, base de compatibilité RPCS3,
aperçu/export audio — le moteur les contient, mais l'interface web ne les expose pas encore.

## Limites connues
Testé ici sur un faux dump (EBOOT, profils, DDS BC7, ATRAC9, drapeaux). Pas testé : le téléchargement du firmware Sony
depuis ton Syno, un vrai dump, et l'exécution sur la PS5.
