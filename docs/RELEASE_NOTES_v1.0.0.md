# v1.0.0 — Version web pour Synology (sans Docker)

Port Linux + interface PHP de PS3-TO-PS5-RECOMPILER-STUDIO (Michele Media, GPL-2.0).

## Fichier à télécharger
- `ps3web-engine-linux-x86_64.tar.gz` : moteur autonome (Python 3.13 + PyAV, Pillow, PyYAML, pycryptodome, etcpak, outils C++ natifs).
  Linux x86_64, glibc >= 2.28 (DSM 7.2 OK), nécessite `libstdc++.so.6` et `libz.so.1` du système.

## Installation rapide
1. Clone ou dézippe le dépôt dans `/volume1/web/ps3web`, puis place le `.tar.gz` à côté de `setup.sh`.
2. `sh setup.sh` (extrait le binaire, télécharge et vérifie le runtime PS5 officiel).
3. Édite `public/config.php`, pointe Web Station sur `public/`, donne à l'utilisateur `http` les droits sur `data/` et tes dossiers de jeux.

## Contenu
- Recherche des dumps PS3, configuration (profils Base/Pro, 120 Hz, SPU, génération d'images), images et son, journal en direct.
- Accès limité au réseau local sans mot de passe ; mot de passe facultatif dans `config.php`.

## Limites
Testé sur un faux dump. Non testé : téléchargement du firmware depuis le Syno, vrai dump, exécution sur PS5.
Non exposé dans l'interface : import de PKG (updates/DLC), vérification IRD/ISO, base de compatibilité RPCS3.

Empreinte SHA-256 du fichier : voir ci-dessous.
`278333f9f1b4ca98eb74dbf05e76568e67dabd4815c6a41aab46508c35b9dc51`
