<?php
declare(strict_types=1);
require __DIR__ . '/lib.php';
require __DIR__ . '/components.php';
require_access();
$a = $_GET['a'] ?? '';

if ($a === 'icon') {                                   // vignette ICON0.PNG d'un dump
    $p = allowed_path((string)($_GET['path'] ?? '') . '/PS3_GAME/ICON0.PNG', false);
    header('Content-Type: image/png'); header('Cache-Control: private, max-age=3600');
    readfile($p); exit;
}

if ($a === 'audio_file' || $a === 'audio_dl') {          // fichier audio temporaire généré par audio_preview / audio_export
    $id = (string)($_GET['id'] ?? '');
    if (!preg_match('/^[a-f0-9]{16}$/', $id)) { fail('Identifiant invalide.'); }
    $f = DATA . '/tmp/' . ($a === 'audio_file' ? "preview-$id.wav" : "export-$id.at9");
    if (!is_file($f)) { fail('Fichier expiré.', 404); }
    $size = filesize($f); $start = 0; $end = $size - 1;
    header('Accept-Ranges: bytes'); header('Cache-Control: private, no-store');
    header('Content-Type: ' . ($a === 'audio_file' ? 'audio/wav' : 'application/octet-stream'));
    if ($a === 'audio_dl') { header('Content-Disposition: attachment; filename="snd0.at9"'); }
    if (isset($_SERVER['HTTP_RANGE']) && preg_match('/bytes=(\d*)-(\d*)/', $_SERVER['HTTP_RANGE'], $m)) {
        if ($m[1] !== '') { $start = (int)$m[1]; if ($m[2] !== '') { $end = min((int)$m[2], $end); } }
        elseif ($m[2] !== '') { $start = max(0, $size - (int)$m[2]); }
        if ($start > $end) { http_response_code(416); header("Content-Range: bytes */$size"); exit; }
        http_response_code(206); header("Content-Range: bytes $start-$end/$size");
    }
    header('Content-Length: ' . ($end - $start + 1));
    $h = fopen($f, 'rb'); fseek($h, $start); $left = $end - $start + 1;
    while ($left > 0 && !feof($h)) { $chunk = fread($h, min(65536, $left)); if ($chunk === false) { break; } echo $chunk; $left -= strlen($chunk); }
    exit;
}

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
if (in_array($a, ['settings', 'scan', 'fw_status', 'fw_download', 'start', 'pkg_list', 'pkg_import', 'verify', 'compat', 'compat_refresh', 'recommend', 'patch_catalog', 'patch_list', 'patch_save', 'audio_preview', 'audio_export', 'pkg_make'], true) && !engine_installed()) {
    fail('Moteur non installé : ouvre « Paramètres » et télécharge-le.', 503);
}
if (in_array($a, ['pkg_list', 'pkg_import', 'verify', 'compat', 'compat_refresh', 'recommend', 'patch_catalog', 'patch_list', 'patch_save', 'audio_preview', 'audio_export', 'pkg_make'], true)) {
    require_engine_version();
}
if ($a === 'start' && !runtime_ready()) {
    fail('Runtime PS5 incomplet : ouvre « Paramètres » et télécharge les fichiers manquants.', 503);
}
$post = $_SERVER['REQUEST_METHOD'] === 'POST';
if ($post) { check_csrf(); }
$in = $post ? (json_decode((string)file_get_contents('php://input'), true) ?: []) : [];

switch ($a) {
case 'roots':
    $cfgRoots = array_map(static fn($r) => (string)realpath($r), cfg()['roots']);
    echo json_encode(['roots' => roots(), 'removable' => array_values(array_diff(array_map(static fn($r) => (string)realpath($r), user_roots()), $cfgRoots))], JSON_UNESCAPED_UNICODE); break;

case 'browse':                                         // explorateur de dossiers du NAS
    $path = (string)($_GET['path'] ?? '');
    if ($path === '' || $path === '/') {
        echo json_encode(['path' => '/', 'parent' => null, 'dirs' => array_map(static fn($b) => ['name' => $b, 'path' => $b], browse_bases()), 'allowed' => false], JSON_UNESCAPED_UNICODE); break;
    }
    $rp = realpath($path);
    if ($rp === false || !is_dir($rp) || !under_bases($rp)) { fail('Dossier inaccessible.', 403); }
    $dirs = [];
    foreach (@scandir($rp) ?: [] as $n) {
        if ($n === '.' || $n === '..' || $n[0] === '.' || $n[0] === '@' || $n === '#recycle' || $n === '#snapshot') { continue; }
        $c = $rp . '/' . $n;
        if (is_dir($c) && !is_link($c)) { $dirs[] = ['name' => $n, 'path' => $c]; }
    }
    $par = dirname($rp);
    $inBases = in_array($rp, browse_bases(), true);
    echo json_encode(['path' => $rp, 'parent' => $inBases ? '/' : $par, 'dirs' => $dirs, 'allowed' => in_array($rp, roots(), true),
                      'readable' => is_readable($rp), 'writable' => is_writable($rp)], JSON_UNESCAPED_UNICODE); break;

case 'roots_add':
    if (!$post) { fail('POST requis.', 405); }
    $rp = realpath((string)($in['path'] ?? ''));
    if ($rp === false || !is_dir($rp) || $rp === '/' || !under_bases($rp) || count(explode('/', trim($rp, '/'))) < 2) { fail('Choisis un dossier à l\'intérieur d\'un volume (ex. /volume1/jeux).'); }
    $list = user_roots();
    if (!in_array($rp, $list, true)) { $list[] = $rp; }
    write_private(DATA . '/roots.json', json_encode(array_values($list), JSON_UNESCAPED_UNICODE));
    echo json_encode(['ok' => true, 'roots' => roots()]); break;

case 'roots_remove':
    if (!$post) { fail('POST requis.', 405); }
    $x = (string)($in['path'] ?? '');
    $list = array_values(array_filter(user_roots(), static fn($r) => $r !== $x && realpath($r) !== $x));
    write_private(DATA . '/roots.json', json_encode($list, JSON_UNESCAPED_UNICODE));
    echo json_encode(['ok' => true, 'roots' => roots()]); break;

case 'settings':
    echo json_encode(run_py(['settings']), JSON_UNESCAPED_UNICODE); break;

case 'components':
    $root = __DIR__;
    $ver = (($_GET['info'] ?? '') === '1' && engine_installed()) ? run_py(['version'], 30, true) : null;
    echo json_encode([
        'components' => components_status(),
        'engine_info' => $ver,
        'repo' => cfg()['github_repo'] ?? '', 'asset' => cfg()['asset_name'] ?? '',
        'ready' => engine_installed() && runtime_ready(),
        'checks' => [
            'bin_writable' => is_dir(BIN) ? is_writable(BIN) : is_writable($root),
            'data_writable' => is_writable(DATA),
            'curl' => function_exists('curl_init'), 'zlib' => function_exists('inflate_init'),
            'shell' => function_exists('proc_open') && function_exists('shell_exec'),
        ],
        'busy' => any_running(),
        'password_in_config' => password_is_managed_by_config(),
    ], JSON_UNESCAPED_UNICODE); break;

case 'latest':
    try { $r = release_lookup(true, 'engine'); try { release_lookup(true, 'forge'); } catch (Throwable $t2) { /* outil PKG facultatif */ } } catch (Throwable $t) { fail($t->getMessage(), 502); }
    echo json_encode($r); break;

case 'comp_step':
    if (!$post) { fail('POST requis.', 405); }
    if (any_running()) { fail('Une tâche est déjà en cours.', 409); }
    try { echo json_encode(component_step((string)($in['id'] ?? '')), JSON_UNESCAPED_UNICODE); }
    catch (Throwable $t) { fail($t->getMessage(), 500); }
    break;

case 'password':
    if (!$post) { fail('POST requis.', 405); }
    if (password_is_managed_by_config()) { fail('Le mot de passe est défini dans config.php : modifie-le là-bas.', 409); }
    $wait = throttle_check('login');
    if ($wait !== null) { fail("Trop d'essais. Réessaie dans $wait s.", 429); }
    if (!password_verify((string)($in['current'] ?? ''), password_hash_value())) { throttle_fail('login'); usleep(600000); fail('Mot de passe actuel incorrect.', 403); }
    $new = (string)($in['new'] ?? '');
    if (strlen($new) < 9) { fail('Le nouveau mot de passe doit faire au moins 9 caractères.'); }
    if ($new !== (string)($in['confirm'] ?? '')) { fail('Les deux mots de passe sont différents.'); }
    try { auth_write($new, ['changed' => date('c')]); }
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
    file_put_contents("$dir/kind", 'fw');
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
    if (!empty($in['make_pkg'])) {
        require_engine_version();
        if (!is_file(BIN . '/ps5-dump-forge')) { fail('Pour créer le PKG, télécharge d\'abord « ps5-dump-forge » dans ⚙ Paramètres.', 503); }
        $spec['make_pkg'] = true;
        $spec['kraken'] = in_array($in['kraken'] ?? 'fast', ['fast', 'balanced', 'smallest', 'stored'], true) ? $in['kraken'] : 'fast';
        $pd = trim((string)($in['pkg_dir'] ?? ''));
        if ($pd !== '') { $spec['pkg_dir'] = allowed_path($pd); }
        elseif (!empty($spec['output'])) { $spec['pkg_dir'] = dirname($spec['output']); }
        else { $spec['pkg_dir'] = dirname($disc); }
    }
    $id = bin2hex(random_bytes(8));
    $dir = job_dir($id); mkdir($dir, 0700, true);
    file_put_contents("$dir/job.json", json_encode($spec, JSON_UNESCAPED_UNICODE));
    file_put_contents("$dir/kind", 'run');
    file_put_contents("$dir/status.json", json_encode(['state' => 'running', 'message' => 'Démarrage…']));
    spawn(['run', $dir], $dir);
    echo json_encode(['job' => $id]); break;

case 'current':
    // Tâche en cours (pour se rattacher après un rafraîchissement de la page).
    $cur = null;
    foreach (glob(DATA . '/jobs/*', GLOB_ONLYDIR) ?: [] as $d) {
        if (job_state($d)['state'] === 'running' && (!$cur || filemtime($d) > filemtime($cur))) { $cur = $d; }
    }
    echo json_encode($cur ? ['job' => basename($cur), 'kind' => is_file("$cur/kind") ? trim((string)file_get_contents("$cur/kind")) : 'run'] : ['job' => null]); break;

case 'pkg_list':
    if (!$post) { fail('POST requis.', 405); }
    $disc = allowed_path((string)($in['disc'] ?? ''));
    $dir = allowed_path((string)($in['dir'] ?? ''));
    echo json_encode(run_py(['pkg-list', $disc, $dir], 180), JSON_UNESCAPED_UNICODE); break;

case 'pkg_import':
    if (!$post) { fail('POST requis.', 405); }
    if (any_running()) { fail('Une tâche est déjà en cours.', 409); }
    $spec = ['disc' => allowed_path((string)($in['disc'] ?? '')), 'pkgs' => [], 'licenses' => []];
    foreach ((array)($in['pkgs'] ?? []) as $x) { $spec['pkgs'][] = allowed_path((string)$x, false); }
    foreach ((array)($in['licenses'] ?? []) as $x) { $spec['licenses'][] = allowed_path((string)$x, false); }
    if (!$spec['pkgs'] && !$spec['licenses']) { fail('Sélectionne au moins un PKG ou une licence.'); }
    if (count($spec['pkgs']) > 64) { fail('64 PKG au maximum.'); }
    $id = bin2hex(random_bytes(8));
    $dir = job_dir($id); mkdir($dir, 0700, true);
    file_put_contents("$dir/job.json", json_encode($spec, JSON_UNESCAPED_UNICODE));
    file_put_contents("$dir/kind", 'pkg');
    file_put_contents("$dir/status.json", json_encode(['state' => 'running', 'message' => 'Analyse des PKG…']));
    spawn(['pkg-import', $dir], $dir);
    echo json_encode(['job' => $id]); break;

case 'verify':
    if (!$post) { fail('POST requis.', 405); }
    $disc = allowed_path((string)($in['disc'] ?? ''));
    $opt = static function (string $k) use ($in): string {
        $v = trim((string)($in[$k] ?? ''));
        return $v === '' ? '-' : allowed_path($v, false);
    };
    echo json_encode(run_py(['verify', $disc, $opt('ird'), $opt('key'), $opt('iso')], 120), JSON_UNESCAPED_UNICODE); break;

case 'compat':
    $serial = (string)($_GET['serial'] ?? '');
    if (!preg_match('/^[A-Z]{4}[0-9]{5}$/', $serial)) { fail('ID invalide.'); }
    echo json_encode(run_py(['compat', $serial], 30), JSON_UNESCAPED_UNICODE); break;

case 'compat_refresh':
    if (!$post) { fail('POST requis.', 405); }
    echo json_encode(run_py(['compat-refresh'], 120), JSON_UNESCAPED_UNICODE); break;

case 'recommend':
    $serial = (string)($_GET['serial'] ?? '');
    if (!preg_match('/^[A-Z]{4}[0-9]{5}$/', $serial)) { fail('ID invalide.'); }
    echo json_encode(run_py(['recommend', $serial], 90), JSON_UNESCAPED_UNICODE); break;

case 'patch_catalog':
    if (!$post) { fail('POST requis.', 405); }
    echo json_encode(run_py(['patch-catalog'], 240), JSON_UNESCAPED_UNICODE); break;

case 'patch_list':
    echo json_encode(run_py(['patch-list', allowed_path((string)($_GET['disc'] ?? ''))], 60), JSON_UNESCAPED_UNICODE); break;

case 'patch_save':
    if (!$post) { fail('POST requis.', 405); }
    $ids = array_values(array_map('intval', (array)($in['ids'] ?? [])));
    echo json_encode(run_py(['patch-save', allowed_path((string)($in['disc'] ?? '')), json_encode($ids)], 120), JSON_UNESCAPED_UNICODE); break;

case 'audio_preview':
case 'audio_export':
    if (!$post) { fail('POST requis.', 405); }
    $src = allowed_path((string)($in['path'] ?? ''), false);
    @mkdir(DATA . '/tmp', 0700, true);
    foreach (glob(DATA . '/tmp/{preview-*.wav,export-*.at9}', GLOB_BRACE) ?: [] as $old) { if (filemtime($old) < time() - 3600) { @unlink($old); } }
    $id = bin2hex(random_bytes(8));
    $prev = $a === 'audio_preview';
    $out = DATA . '/tmp/' . ($prev ? "preview-$id.wav" : "export-$id.at9");
    $r = run_py([$prev ? 'audio-preview' : 'audio-export', $src, $out], 240);
    if (!is_file($out)) { fail(is_array($r) && isset($r['error']) ? (string)$r['error'] : 'Conversion audio impossible.', 500); }
    echo json_encode(['id' => $id, 'url' => 'api.php?a=' . ($prev ? 'audio_file' : 'audio_dl') . '&id=' . $id, 'size' => filesize($out)]); break;

case 'pkg_make':                                       // .pkg d'un jeu déjà préparé
    if (!$post) { fail('POST requis.', 405); }
    if (any_running()) { fail('Une tâche est déjà en cours.', 409); }
    if (!is_file(BIN . '/ps5-dump-forge')) { fail('Télécharge d\'abord « ps5-dump-forge » dans ⚙ Paramètres.', 503); }
    $game = allowed_path((string)($in['game'] ?? ''));
    $pd = trim((string)($in['pkg_dir'] ?? ''));
    $spec = ['game' => $game, 'pkg_dir' => $pd !== '' ? allowed_path($pd) : dirname($game),
             'kraken' => in_array($in['kraken'] ?? 'fast', ['fast', 'balanced', 'smallest', 'stored'], true) ? $in['kraken'] : 'fast'];
    $id = bin2hex(random_bytes(8));
    $dir = job_dir($id); mkdir($dir, 0700, true);
    file_put_contents("$dir/job.json", json_encode($spec, JSON_UNESCAPED_UNICODE));
    file_put_contents("$dir/kind", 'pkgmake');
    file_put_contents("$dir/status.json", json_encode(['state' => 'running', 'message' => 'Création du PKG…']));
    spawn(['pkg-make', $dir], $dir);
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
