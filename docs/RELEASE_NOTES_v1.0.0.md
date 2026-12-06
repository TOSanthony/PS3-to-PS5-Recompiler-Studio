# v1.0.0 — Version web pour Synology (100 % PHP, sans Docker)

Port Linux + interface PHP de PS3-TO-PS5-RECOMPILER-STUDIO (Michele Media, GPL-2.0).

## Fichier à joindre à la release
- `ps3web-engine-linux-x86_64` : moteur autonome (Python 3.13 + PyAV, Pillow, PyYAML, pycryptodome, etcpak, outils C++ natifs).
  Linux x86_64, glibc >= 2.28 (DSM 7.2 OK), nécessite `libstdc++.so.6` et `libz.so.1` du système.
  SHA-256 : `349114449ce558a37fe8eedeea82fff6dfcb203b5fd78389490bb9905af0dcf9`
  (GitHub calcule aussi l'empreinte tout seul ; sinon joins un fichier `ps3web-engine-linux-x86_64.sha256`.)

## Utilisation
Copie le dépôt (index.php à la racine) sur le NAS (Web Station), ouvre le site, crée le mot de passe, puis **⚙ Paramètres** : un bouton télécharge chaque binaire
dans `bin/`. Le moteur vient de cette release ; `runtime.elf`, `libc.prx` et `spu-llvm-emitter.elf` sont extraits en PHP de la release
officielle de Michele Media (SHA-256 vérifiés).

## Limites
Testé sur un faux dump. Non testé : téléchargement du firmware depuis le Syno, vrai dump, exécution sur PS5.
