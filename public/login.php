<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
start_session();
$hash = password_hash_value();
if ($hash === '') { header('Location: setup.php'); exit; }
if (!empty($_SESSION['auth'])) { header('Location: index.php'); exit; }
$err = '';
if (empty($_SESSION['csrf'])) { $_SESSION['csrf'] = bin2hex(random_bytes(16)); }
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $wait = throttle_check('login');
    if (!hash_equals($_SESSION['csrf'], (string)($_POST['csrf'] ?? ''))) { $err = 'Session expirée, recharge la page.'; }
    elseif ($wait !== null) { $err = "Trop d'échecs. Réessaie dans $wait s."; }
    elseif (password_verify((string)($_POST['password'] ?? ''), $hash)) {
        throttle_reset('login');
        session_regenerate_id(true); $_SESSION['auth'] = true; $_SESSION['csrf'] = bin2hex(random_bytes(16));
        header('Location: index.php'); exit;
    } else { throttle_fail('login'); usleep(600000); $err = 'Mot de passe incorrect.'; }
}
?><!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Connexion</title><?php include __DIR__ . '/style.inc.php'; ?>
<form method="post"><b>PS3 → PS5 Recompiler</b>
<input type="hidden" name="csrf" value="<?= htmlspecialchars($_SESSION['csrf']) ?>">
<input type="password" name="password" placeholder="Mot de passe" autofocus required>
<button>Entrer</button><?php if ($err) { echo '<div class="e">' . htmlspecialchars($err) . '</div>'; } ?></form></html>
