<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
require_access();
$a = $_GET['a'] ?? '';

if ($a === 'icon') {                                   // vignette ICON0.PNG d'un dump
    $p = allowed_path((string)($_GET['path'] ?? '') . '/PS3_GAME/ICON0.PNG', false);
    header('Content-Type: image/png'); header('Cache-Control: private, max-age=3600');
    readfile($p); exit;
}

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
if (in_array($a, ['settings', 'scan', 'fw_status', 'fw_download', 'start'], true) && !engine_installed()) {
    fail('Moteur non installé : ouvre « Paramètres → Composants » et clique sur Installer.', 503);
}
$post = $_SERVER['REQUEST_METHOD'] === 'POST';
if ($post) { check_csrf(); }
$in = $post ? (json_decode((string)file_get_contents('php://input'), true) ?: []) : [];

switch ($a) {
case 'roots':
    echo json_encode(['roots' => roots()], JSON_UNESCAPED_UNICODE); break;

case 'settings':
    echo json_encode(run_py(['settings']), JSON_UNESCAPED_UNICODE); break;

case 'components':
    $n = '/engine-dist/ps3web-engine/_internal/assets/native/';
    $root = realpath(__DIR__ . '/..');
    $files = [];
    foreach (['runtime.elf', 'libc.prx', 'spu-llvm-emitter.elf'] as $f) { $files[$f] = is_file($root . $n . $f); }
    $inst = is_file(DATA . '/installed.json') ? json_decode((string)file_get_contents(DATA . '/installed.json'), true) : null;
    $ver = engine_installed() ? run_py(['version'], 20, true) : null;
    echo json_encode([
        'engine' => ['installed' => engine_installed(), 'info' => $ver],
        'runtime' => $files,
        'installed' => is_array($inst) ? $inst : null,
        'repo' => cfg()['github_repo'] ?? '', 'asset' => cfg()['asset_name'] ?? '',
        'private_repo_token' => (string)(cfg()['github_token'] ?? '') !== '',
        'writable' => ['root' => is_writable($root), 'data' => is_writable(DATA)],
        'busy' => any_running(),
        'password_in_config' => password_is_managed_by_config(),
    ], JSON_UNESCAPED_UNICODE); break;

case 'latest':
    echo json_encode(release_info()); break;

case 'install':
    if (!$post) { fail('POST requis.', 405); }
    if (any_running()) { fail('Une tâche est déjà en cours.', 409); }
    $rel = release_info();
    $id = bin2hex(random_bytes(8));
    $dir = job_dir($id); mkdir($dir, 0700, true);
    file_put_contents("$dir/status.json", json_encode(['state' => 'running', 'message' => 'Démarrage…']));
    $tok = (string)(cfg()['github_token'] ?? '');
    if ($tok !== '') { file_put_contents("$dir/token", $tok); chmod("$dir/token", 0600); }
    $url = $tok !== '' ? $rel['api_url'] : $rel['url'];
    spawn_raw('sh ' . escapeshellarg(realpath(__DIR__ . '/../scripts/install_components.sh')) . ' ' . escapeshellarg($dir)
        . ' ' . escapeshellarg((string)realpath(__DIR__ . '/..')) . ' ' . escapeshellarg($url) . ' ' . escapeshellarg($rel['sha256'])
        . ' ' . escapeshellarg($rel['tag']), $dir);
    echo json_encode(['job' => $id]); break;

case 'password':
    if (!$post) { fail('POST requis.', 405); }
    if (password_is_managed_by_config()) { fail('Le mot de passe est défini dans config.php : modifie-le là-bas.', 409); }
    $wait = throttle_check('login');
    if ($wait !== null) { fail("Trop d'essais. Réessaie dans $wait s.", 429); }
    if (!password_verify((string)($in['current'] ?? ''), password_hash_value())) { throttle_fail('login'); usleep(600000); fail('Mot de passe actuel incorrect.', 403); }
    $new = (string)($in['new'] ?? '');
    if (strlen($new) < 10) { fail('Le nouveau mot de passe doit faire au moins 10 caractères.'); }
    if ($new !== (string)($in['confirm'] ?? '')) { fail('Les deux mots de passe sont différents.'); }
    try { write_private(DATA . '/auth.json', json_encode(['hash' => password_hash($new, PASSWORD_DEFAULT), 'changed' => date('c')])); }
    catch (Throwable $t) { fail($t->getMessage(), 500); }
    throttle_reset('login'); session_regenerate_id(true);
    echo json_encode(['ok' => true]); break;

case 'scan':
    $games = [];
    foreach (roots() as $r) {
        $res = run_py(['scan', $r, (int)(cfg()['scan_depth'] ?? 3)], 300);
        foreach ($res['games'] ?? [] as $g) { $games[] = $g; }
    }
    echo json_encode(['games' => $games], JSON_UNESCAPED_UNICODE); break;

case 'fw_status':
    $r = run_py(['fw-status']);
    $r['busy'] = any_running();
    echo json_encode($r); break;

case 'fw_download':
    if (!$post) { fail('POST requis.', 405); }
    if (any_running()) { fail('Une tâche est déjà en cours.', 409); }
    $id = bin2hex(random_bytes(8));
    $dir = job_dir($id); mkdir($dir, 0700, true);
    file_put_contents("$dir/status.json", json_encode(['state' => 'running', 'message' => 'Téléchargement du firmware…']));
    spawn(['fw-download', $dir], $dir);
    echo json_encode(['job' => $id]); break;

case 'start':
    if (!$post) { fail('POST requis.', 405); }
    if (any_running()) { fail('Une tâche est déjà en cours.', 409); }
    $disc = allowed_path((string)($in['disc'] ?? ''));
    $spec = ['disc' => $disc, 'inplace' => true];
    if (empty($in['inplace'])) {
        $out = (string)($in['output'] ?? '');
        if ($out === '') { fail('Indique un dossier de sortie.'); }
        $parent = allowed_path(dirname($out));
        $spec['inplace'] = false; $spec['output'] = $parent . '/' . basename($out);
    }
    foreach (['title', 'ppsa', 'display', 'spu_mode'] as $k) { if (isset($in[$k])) { $spec[$k] = (string)$in[$k]; } }
    if (isset($spec['ppsa']) && $spec['ppsa'] !== '' && !preg_match('/^PPSA[0-9]{5}$/', $spec['ppsa'])) { fail('PPSA invalide (ex. PPSA97117).'); }
    $spec['flags'] = (object)(is_array($in['flags'] ?? null) ? array_map('boolval', $in['flags']) : []);
    foreach (['settings', 'settings_pro'] as $k) {
        if (isset($in[$k]) && is_array($in[$k])) { $spec[$k] = (object)$in[$k]; }
    }
    foreach (['icon0', 'pic0', 'pic1', 'snd0'] as $k) {
        if (!empty($in['art'][$k])) { $spec['art'] = (object)array_merge((array)($spec['art'] ?? []), [$k => allowed_path((string)$in['art'][$k], false)]); }
    }
    $id = bin2hex(random_bytes(8));
    $dir = job_dir($id); mkdir($dir, 0700, true);
    file_put_contents("$dir/job.json", json_encode($spec, JSON_UNESCAPED_UNICODE));
    file_put_contents("$dir/status.json", json_encode(['state' => 'running', 'message' => 'Démarrage…']));
    spawn(['run', $dir], $dir);
    echo json_encode(['job' => $id]); break;

case 'job':
    $id = (string)($_GET['id'] ?? '');
    $dir = job_dir($id);
    if (!is_dir($dir)) { fail('Tâche inconnue.', 404); }
    $st = job_state($dir);
    $log = is_file("$dir/log.txt") ? substr((string)file_get_contents("$dir/log.txt"), -6000) : '';
    echo json_encode(['status' => $st, 'log' => $log], JSON_UNESCAPED_UNICODE); break;

default: fail('Action inconnue.', 404);
}
