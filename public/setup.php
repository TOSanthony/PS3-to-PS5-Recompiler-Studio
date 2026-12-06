<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
start_session();
if (password_hash_value() !== '') { header('Location: ' . (empty($_SESSION['auth']) ? 'login.php' : 'index.php')); exit; }

$codeFile = DATA . '/setup-code.txt';
$err = '';
try {
    if (!is_file($codeFile)) { write_private($codeFile, bin2hex(random_bytes(5)) . "\n"); }
} catch (Throwable $t) { $err = $t->getMessage(); }
if (empty($_SESSION['csrf'])) { $_SESSION['csrf'] = bin2hex(random_bytes(16)); }

if ($err === '' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $wait = throttle_check('setup');
    if (!hash_equals($_SESSION['csrf'], (string)($_POST['csrf'] ?? ''))) { $err = 'Session expirée, recharge la page.'; }
    elseif ($wait !== null) { $err = "Trop d'essais. Réessaie dans $wait s."; }
    else {
        $code = trim((string)@file_get_contents($codeFile));
        $pw = (string)($_POST['password'] ?? ''); $pw2 = (string)($_POST['password2'] ?? '');
        if ($code === '' || !hash_equals($code, trim((string)($_POST['code'] ?? '')))) { throttle_fail('setup'); usleep(800000); $err = 'Code de première configuration incorrect.'; }
        elseif (strlen($pw) < 10) { $err = 'Le mot de passe doit faire au moins 10 caractères.'; }
        elseif ($pw !== $pw2) { $err = 'Les deux mots de passe sont différents.'; }
        else {
            try {
                write_private(DATA . '/auth.json', json_encode(['hash' => password_hash($pw, PASSWORD_DEFAULT), 'created' => date('c')]));
                @unlink($codeFile);
                throttle_reset('setup');
                session_regenerate_id(true); $_SESSION['auth'] = true; $_SESSION['csrf'] = bin2hex(random_bytes(16));
                header('Location: index.php?first=1'); exit;
            } catch (Throwable $t) { $err = $t->getMessage(); }
        }
    }
}
?><!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Première configuration</title><?php include __DIR__ . '/style.inc.php'; ?>
<form method="post" autocomplete="off"><b>PS3 → PS5 Recompiler · première configuration</b>
<div class="h">Crée le mot de passe qui protège ce site. Pour prouver que tu as accès au NAS, saisis le code stocké dans
<code>data/setup-code.txt</code> (affiché par <code>setup.sh</code> ; ex. <code>cat data/setup-code.txt</code> en SSH).</div>
<input type="hidden" name="csrf" value="<?= htmlspecialchars($_SESSION['csrf']) ?>">
<input name="code" placeholder="Code de première configuration" required autofocus>
<input type="password" name="password" placeholder="Nouveau mot de passe (10 caractères min.)" minlength="10" required>
<input type="password" name="password2" placeholder="Confirme le mot de passe" minlength="10" required>
<button>Créer le mot de passe</button>
<?php if ($err) { echo '<div class="e">' . htmlspecialchars($err) . '</div>'; } ?></form></html>
