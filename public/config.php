<?php
// Configuration de PS3 → PS5 Recompiler (version web / Synology)
return [
    // Dossiers dans lesquels l'interface a le droit de chercher et de modifier des dumps PS3.
    // Adapte-les à ton NAS (chemins absolus, sans lien symbolique sortant).
    'roots' => [
        '/volume1/games',
    ],
    // Mot de passe de l'interface. Vide = accès limité aux adresses du réseau local (192.168.x.x, 10.x.x.x, 172.16-31.x.x).
    // Si tu exposes le site sur Internet, mets OBLIGATOIREMENT un mot de passe long (ou ne l'expose pas).
    // Pour générer le hash : php -r "echo password_hash('ton-mot-de-passe', PASSWORD_DEFAULT);"
    'password_hash' => '',
    // Profondeur maximale de recherche des dumps dans chaque dossier racine.
    'scan_depth' => 3,
    // Langue des libellés (fr-FR, en-US, it-IT, ...).
    'lang' => 'fr-FR',
];
