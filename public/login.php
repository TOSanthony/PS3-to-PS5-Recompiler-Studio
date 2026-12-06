<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
start_session();
$hash = (string)(cfg()['password_hash'] ?? '');
$err = '';
if ($hash === '') { header('Location: index.php'); exit; }
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    usleep(500000);
    if (password_verify((string)($_POST['password'] ?? ''), $hash)) {
        session_regenerate_id(true); $_SESSION['auth'] = true; header('Location: index.php'); exit;
    }
    $err = 'Mot de passe incorrect.';
}
?><!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Connexion</title><style>body{font:16px system-ui;background:#0f1420;color:#e8ecf4;display:grid;place-items:center;height:100vh;margin:0}
form{background:#182033;padding:24px;border-radius:12px;width:min(320px,90vw)}input,button{width:100%;box-sizing:border-box;padding:10px;margin-top:10px;border-radius:8px;border:1px solid #33415f;background:#0f1420;color:inherit;font:inherit}
button{background:#3b6cff;border:0;cursor:pointer}.e{color:#ff8a8a;margin-top:8px}</style>
<form method="post"><b>PS3 → PS5 Recompiler</b><input type="password" name="password" placeholder="Mot de passe" autofocus required>
<button>Entrer</button><?php if ($err) { echo '<div class="e">' . htmlspecialchars($err) . '</div>'; } ?></form></html>
