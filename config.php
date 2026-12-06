<?php
// Configuration de PS3 → PS5 Recompiler (version web / Synology)
return [
    // Dossiers dans lesquels l'interface a le droit de chercher et de modifier des dumps PS3.
    // Adapte-les à ton NAS (chemins absolus, sans lien symbolique sortant).
    'roots' => [
        '/volume1/games',
    ],
    // Facultatif : dossiers de départ de l'explorateur « Choisir un dossier » (par défaut : /volume1, /volume2…).
    // 'browse_bases' => ['/mnt/disque'],
    // Le mot de passe se crée au premier démarrage (page « Première configuration ») et est stocké hashé dans data/auth.php.
    // Facultatif : forcer un hash ici (prioritaire ; le changement depuis l'interface est alors désactivé).
    // php -r "echo password_hash('ton-mot-de-passe', PASSWORD_DEFAULT);"
    'password_hash' => '',
    // Dépôt GitHub d'où l'interface télécharge le binaire autonome : par défaut le fichier versionné dans dist/ (branche github_branch),
    // sinon, avec 'engine_source' => 'release', la dernière release (fichier asset_name).
    'engine_source' => 'repo',
    'github_branch' => 'main',
    'github_repo' => 'TOSanthony/PS3-to-PS5-Recompiler-Studio',
    'asset_name'  => 'ps3web-engine-linux-x86_64',
    // Outil de création de .pkg (CLI statique) : dernière release de ce dépôt.
    'forge_repo'  => 'TOSanthony/ps5-dump-forge',
    // Seulement si le dépôt est privé : jeton GitHub en lecture seule (Contents/Releases). Reste sur le NAS.
    'github_token' => '',
    'github_api'   => 'https://api.github.com',
    // Profondeur maximale de recherche des dumps dans chaque dossier racine.
    'scan_depth' => 3,
    // Langue des libellés (fr-FR, en-US, it-IT, ...).
    'lang' => 'fr-FR',
];
