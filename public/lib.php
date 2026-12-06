<?php
declare(strict_types=1);

const ENGINE = __DIR__ . '/../engine';
const DATA = __DIR__ . '/../data';

function cfg(): array {
    static $c = null;
    if ($c === null) { $c = require __DIR__ . '/config.php'; }
    return $c;
}

function python(): string {
    $p = realpath(__DIR__ . '/../.venv/bin/python');
    if (!$p) { fail('Moteur non installé : ouvre « Paramètres → Composants » et clique sur Installer (ou lance setup.sh).', 503); }
    return $p;
}

/** Commande du moteur : binaire autonome (engine-dist) s'il existe, sinon Python + sources (engine/). */
function engine_argv(): array {
    $bin = __DIR__ . '/../engine-dist/ps3web-engine/ps3web-engine';
    if (is_file($bin) && is_executable($bin)) { return [realpath($bin)]; }
    return [python(), '-B', ENGINE . '/web_api.py'];
}

function engine_cmd(array $args): string {
    $cmd = implode(' ', array_map('escapeshellarg', engine_argv()));
    foreach ($args as $a) { $cmd .= ' ' . escapeshellarg((string)$a); }
    return $cmd;
}

function fail(string $msg, int $code = 400): void {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode(['error' => $msg], JSON_UNESCAPED_UNICODE);
    exit;
}

function start_session(): void {
    if (session_status() === PHP_SESSION_NONE) {
        session_set_cookie_params(['httponly' => true, 'samesite' => 'Strict',
            'secure' => !empty($_SERVER['HTTPS'])]);
        session_start();
    }
}

function client_ip(): string { return (string)($_SERVER['REMOTE_ADDR'] ?? '0.0.0.0'); }

/** Écriture atomique, lisible uniquement par l'utilisateur PHP. */
function write_private(string $path, string $content): void {
    $dir = dirname($path);
    if (!is_dir($dir) && !@mkdir($dir, 0700, true)) { throw new RuntimeException("Dossier non inscriptible : $dir"); }
    $tmp = $path . '.' . bin2hex(random_bytes(4)) . '.tmp';
    if (@file_put_contents($tmp, $content, LOCK_EX) === false) {
        throw new RuntimeException("Écriture impossible dans $dir : donne les droits à l'utilisateur PHP sur le dossier data/.");
    }
    @chmod($tmp, 0600);
    if (!@rename($tmp, $path)) { @unlink($tmp); throw new RuntimeException("Écriture impossible : $path"); }
}

/** Hash du mot de passe : config.php (prioritaire) ou data/auth.json (créé au premier démarrage). */
function password_hash_value(): string {
    $h = (string)(cfg()['password_hash'] ?? '');
    if ($h !== '') { return $h; }
    $f = DATA . '/auth.json';
    $j = is_file($f) ? json_decode((string)file_get_contents($f), true) : null;
    return is_array($j) ? (string)($j['hash'] ?? '') : '';
}

function password_is_managed_by_config(): bool { return (string)(cfg()['password_hash'] ?? '') !== ''; }

/** Limitation des essais par IP : 5 échecs => blocage 5 minutes. */
function throttle_check(string $bucket): ?int {
    $f = DATA . "/throttle-$bucket.json";
    $j = is_file($f) ? json_decode((string)file_get_contents($f), true) : [];
    $e = is_array($j) ? ($j[client_ip()] ?? null) : null;
    if ($e && $e[0] >= 5 && time() - $e[1] < 300) { return 300 - (time() - $e[1]); }
    return null;
}
function throttle_fail(string $bucket): void {
    $f = DATA . "/throttle-$bucket.json";
    $j = is_file($f) ? json_decode((string)file_get_contents($f), true) : [];
    $j = is_array($j) ? $j : [];
    $ip = client_ip();
    $e = $j[$ip] ?? [0, time()];
    if (time() - $e[1] >= 300) { $e = [0, time()]; }
    $j[$ip] = [$e[0] + 1, time()];
    foreach ($j as $k => $v) { if (time() - $v[1] > 3600) { unset($j[$k]); } }
    try { write_private($f, json_encode($j)); } catch (Throwable $t) {}
}
function throttle_reset(string $bucket): void {
    $f = DATA . "/throttle-$bucket.json";
    $j = is_file($f) ? json_decode((string)file_get_contents($f), true) : [];
    if (is_array($j) && isset($j[client_ip()])) { unset($j[client_ip()]); try { write_private($f, json_encode($j)); } catch (Throwable $t) {} }
}

/**
 * Contrôle d'accès. Aucun mot de passe défini => seule la page de première configuration est accessible.
 * $api = true : répond en JSON ; sinon redirige (setup.php / login.php).
 */
function require_access(bool $api = true): void {
    start_session();
    if (password_hash_value() === '') {
        if ($api) { fail('Première configuration requise : ouvre le site dans le navigateur pour créer le mot de passe.', 403); }
        header('Location: setup.php'); exit;
    }
    if (empty($_SESSION['auth'])) {
        if ($api) { fail('Authentification requise.', 401); }
        header('Location: login.php'); exit;
    }
    if (empty($_SESSION['csrf'])) { $_SESSION['csrf'] = bin2hex(random_bytes(16)); }
}

function check_csrf(): void {
    $t = $_SERVER['HTTP_X_CSRF'] ?? '';
    if (!is_string($t) || empty($_SESSION['csrf']) || !hash_equals($_SESSION['csrf'], $t)) {
        fail('Jeton de sécurité invalide, recharge la page.', 403);
    }
}

function roots(): array {
    $out = [];
    foreach (cfg()['roots'] as $r) {
        $rp = realpath($r);
        if ($rp !== false && is_dir($rp)) { $out[] = rtrim($rp, '/'); }
    }
    return $out;
}

/** Retourne le chemin réel s'il se trouve sous une racine autorisée, sinon arrête avec une erreur. */
function allowed_path(string $path, bool $dir = true): string {
    $rp = realpath($path);
    if ($rp === false || ($dir ? !is_dir($rp) : !is_file($rp))) { fail('Chemin introuvable.'); }
    foreach (roots() as $r) {
        if ($rp === $r || strncmp($rp, $r . '/', strlen($r) + 1) === 0) { return $rp; }
    }
    fail('Chemin hors des dossiers autorisés.', 403);
}

function engine_installed(): bool {
    $bin = __DIR__ . '/../engine-dist/ps3web-engine/ps3web-engine';
    return (is_file($bin) && is_executable($bin)) || (bool)realpath(__DIR__ . '/../.venv/bin/python');
}

function run_py(array $args, int $timeout = 120, bool $soft = false): ?array {
    $cmd = engine_cmd($args);
    $env = ['RECOMPILER_DATA' => realpath(DATA) . '/state', 'RECOMPILER_LANG' => cfg()['lang'] ?? 'fr-FR',
            'HOME' => realpath(DATA), 'PATH' => '/usr/bin:/bin'];
    @mkdir($env['RECOMPILER_DATA'], 0700, true);
    $p = proc_open('timeout ' . (int)$timeout . ' ' . $cmd, [1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes, ENGINE, $env);
    if (!is_resource($p)) { if ($soft) { return null; } fail('Impossible de lancer le moteur.', 500); }
    $out = stream_get_contents($pipes[1]); $err = stream_get_contents($pipes[2]);
    fclose($pipes[1]); fclose($pipes[2]); proc_close($p);
    $j = json_decode((string)$out, true);
    if (!is_array($j)) { if ($soft) { return null; } fail('Réponse du moteur invalide : ' . substr(trim($err ?: (string)$out), -400), 500); }
    return $j;
}

function job_dir(string $id): string {
    if (!preg_match('/^[a-f0-9]{16}$/', $id)) { fail('Identifiant de tâche invalide.'); }
    return DATA . '/jobs/' . $id;
}

function pid_alive(int $pid): bool { return $pid > 1 && is_dir('/proc/' . $pid); }

function job_state(string $dir): array {
    $s = is_file("$dir/status.json") ? json_decode((string)file_get_contents("$dir/status.json"), true) : null;
    $s = is_array($s) ? $s : ['state' => 'running', 'message' => 'Démarrage…'];
    $pid = is_file("$dir/pid") ? (int)file_get_contents("$dir/pid") : 0;
    if ($s['state'] === 'running' && $pid && !pid_alive($pid)) {
        $s = ['state' => 'error', 'message' => 'Le processus s\'est arrêté de façon inattendue (voir le journal).'];
    }
    return $s;
}

function any_running(): bool {
    foreach (glob(DATA . '/jobs/*', GLOB_ONLYDIR) ?: [] as $d) {
        if (job_state($d)['state'] === 'running') { return true; }
    }
    return false;
}

function spawn(array $args, string $dir): void {
    $cmd = 'cd ' . escapeshellarg(ENGINE) . ' && RECOMPILER_DATA=' . escapeshellarg(realpath(DATA) . '/state')
        . ' RECOMPILER_LANG=' . escapeshellarg(cfg()['lang'] ?? 'fr-FR') . ' HOME=' . escapeshellarg(realpath(DATA))
        . ' nohup ' . engine_cmd($args);
    $cmd .= ' > ' . escapeshellarg("$dir/stdout.txt") . ' 2>&1 & echo $!';
    $pid = (int)trim((string)shell_exec($cmd));
    file_put_contents("$dir/pid", (string)$pid);
}


/** Lance une commande shell en arrière-plan ; mémorise le PID dans $dir/pid. */
function spawn_raw(string $cmd, string $dir): void {
    $full = 'cd ' . escapeshellarg((string)realpath(DATA)) . ' && HOME=' . escapeshellarg((string)realpath(DATA))
        . ' nohup ' . $cmd . ' > ' . escapeshellarg("$dir/stdout.txt") . ' 2>&1 & echo $!';
    file_put_contents("$dir/pid", (string)(int)trim((string)shell_exec($full)));
}

function http_get(string $url, array $headers = []): string {
    if (!preg_match('#^https?://#i', $url)) { throw new RuntimeException('URL invalide.'); }
    $headers[] = 'User-Agent: ps3web-installer';
    if (function_exists('curl_init')) {
        $ch = curl_init($url);
        curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_FOLLOWLOCATION => true, CURLOPT_TIMEOUT => 25,
            CURLOPT_HTTPHEADER => $headers, CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS]);
        $body = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE); $err = curl_error($ch); curl_close($ch);
        if ($body === false) { throw new RuntimeException("Connexion à GitHub impossible : $err"); }
        if ($code >= 400) { throw new RuntimeException("GitHub a répondu HTTP $code" . ($code === 404 ? ' (aucune release publiée, ou dépôt privé sans jeton)' : '')); }
        return (string)$body;
    }
    $ctx = stream_context_create(['http' => ['header' => implode("\r\n", $headers), 'timeout' => 25, 'ignore_errors' => true]]);
    $body = @file_get_contents($url, false, $ctx);
    if ($body === false) { throw new RuntimeException('Connexion à GitHub impossible.'); }
    $status = (int)(preg_match('#HTTP/\S+ (\d+)#', $http_response_header[0] ?? '', $m) ? $m[1] : 0);
    if ($status >= 400) { throw new RuntimeException("GitHub a répondu HTTP $status"); }
    return $body;
}

/** Dernière release du dépôt configuré : tag, URL de l'asset, empreinte SHA-256 (champ digest ou fichier .sha256). */
function release_info(): array {
    $repo = (string)(cfg()['github_repo'] ?? '');
    if (!preg_match('#^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$#', $repo)) { fail('github_repo invalide dans config.php.', 500); }
    $api = rtrim((string)(cfg()['github_api'] ?? 'https://api.github.com'), '/');
    $tok = (string)(cfg()['github_token'] ?? '');
    $h = ['Accept: application/vnd.github+json'];
    if ($tok !== '') { $h[] = 'Authorization: Bearer ' . $tok; }
    try {
        $rel = json_decode(http_get("$api/repos/$repo/releases/latest", $h), true);
    } catch (Throwable $t) { fail($t->getMessage(), 502); }
    if (!is_array($rel) || empty($rel['tag_name'])) { fail('Réponse GitHub invalide.', 502); }
    $name = (string)(cfg()['asset_name'] ?? '');
    $asset = null; $sumAsset = null;
    foreach ($rel['assets'] ?? [] as $a) {
        if (($a['name'] ?? '') === $name) { $asset = $a; }
        if (($a['name'] ?? '') === $name . '.sha256') { $sumAsset = $a; }
    }
    if (!$asset) { fail("La release {$rel['tag_name']} ne contient pas le fichier $name.", 404); }
    $sha = '';
    if (!empty($asset['digest']) && preg_match('/^sha256:([0-9a-f]{64})$/', (string)$asset['digest'], $m)) { $sha = $m[1]; }
    if ($sha === '' && $sumAsset) {
        $u = $tok !== '' ? ($sumAsset['url'] ?? '') : ($sumAsset['browser_download_url'] ?? '');
        try { $txt = http_get((string)$u, $tok !== '' ? ['Authorization: Bearer ' . $tok, 'Accept: application/octet-stream'] : []); } catch (Throwable $t) { $txt = ''; }
        if (preg_match('/\b([0-9a-f]{64})\b/i', $txt, $m)) { $sha = strtolower($m[1]); }
    }
    if ($sha === '') { fail("Empreinte SHA-256 introuvable pour $name : joins un fichier $name.sha256 à la release (installation refusée sans vérification).", 422); }
    return ['tag' => (string)$rel['tag_name'], 'name' => $name, 'size' => (int)($asset['size'] ?? 0),
            'url' => (string)($asset['browser_download_url'] ?? ''), 'api_url' => (string)($asset['url'] ?? ''), 'sha256' => $sha,
            'published' => (string)($rel['published_at'] ?? '')];
}
