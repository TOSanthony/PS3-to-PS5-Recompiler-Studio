<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
start_session();
if (password_hash_value() !== '') { header('Location: ' . (empty($_SESSION['auth']) ? 'login.php' : 'index.php')); exit; }

// Création du mot de passe : uniquement depuis le réseau local, en direct (pas via un reverse proxy / Internet).
$allowed = is_private_ip(client_ip()) && !behind_proxy();
$err = '';
if (empty($_SESSION['csrf'])) { $_SESSION['csrf'] = bin2hex(random_bytes(16)); }

if ($allowed && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $pw = (string)($_POST['password'] ?? ''); $pw2 = (string)($_POST['password2'] ?? '');
    if (!hash_equals($_SESSION['csrf'], (string)($_POST['csrf'] ?? ''))) { $err = 'Session expirée, recharge la page.'; }
    elseif (strlen($pw) < 10) { $err = 'Le mot de passe doit faire au moins 10 caractères.'; }
    elseif ($pw !== $pw2) { $err = 'Les deux mots de passe sont différents.'; }
    else {
        try {
            write_private(DATA . '/auth.json', json_encode(['hash' => password_hash($pw, PASSWORD_DEFAULT), 'created' => date('c')]));
            session_regenerate_id(true); $_SESSION['auth'] = true; $_SESSION['csrf'] = bin2hex(random_bytes(16));
            header('Location: index.php'); exit;
        } catch (Throwable $t) { $err = $t->getMessage(); }
    }
}
?><!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Première configuration</title><?php include __DIR__ . '/style.inc.php'; ?>
<?php if (!$allowed): ?>
<div class="box"><b>Première configuration</b>
<div class="e">Pour des raisons de sécurité, le mot de passe ne peut être créé que depuis ton réseau local, en ouvrant le site directement par l'adresse du NAS
(ex. <code>http://192.168.x.x/…</code>), pas via un reverse proxy ni depuis Internet.</div></div>
<?php else: ?>
<form method="post" autocomplete="off"><b>PS3 → PS5 Recompiler · première configuration</b>
<div class="h">Crée le mot de passe qui protège ce site. Il sera demandé à chaque connexion.</div>
<input type="hidden" name="csrf" value="<?= htmlspecialchars($_SESSION['csrf']) ?>">
<input type="password" name="password" placeholder="Nouveau mot de passe (10 caractères min.)" minlength="10" required autofocus>
<input type="password" name="password2" placeholder="Confirme le mot de passe" minlength="10" required>
<button>Créer le mot de passe</button>
<?php if ($err) { echo '<div class="e">' . htmlspecialchars($err) . '</div>'; } ?></form>
<?php endif; ?></html>
