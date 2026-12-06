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
    if (!$p) { fail('Environnement Python absent : lance setup.sh (voir README).', 500); }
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

function is_private_ip(string $ip): bool {
    if ($ip === '::1' || $ip === '127.0.0.1') { return true; }
    return (bool)filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4)
        && !filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE);
}

function start_session(): void {
    if (session_status() === PHP_SESSION_NONE) {
        session_set_cookie_params(['httponly' => true, 'samesite' => 'Strict',
            'secure' => !empty($_SERVER['HTTPS'])]);
        session_start();
    }
}

function require_access(bool $api = true): void {
    start_session();
    $hash = (string)(cfg()['password_hash'] ?? '');
    if ($hash === '') {
        if (!is_private_ip($_SERVER['REMOTE_ADDR'] ?? '')) {
            fail('Accès refusé : sans mot de passe, seul le réseau local est autorisé.', 403);
        }
    } elseif (empty($_SESSION['auth'])) {
        if ($api) { fail('Authentification requise.', 401); }
        return;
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

function run_py(array $args, int $timeout = 120): array {
    $cmd = engine_cmd($args);
    $env = ['RECOMPILER_DATA' => realpath(DATA) . '/state', 'RECOMPILER_LANG' => cfg()['lang'] ?? 'fr-FR',
            'HOME' => realpath(DATA), 'PATH' => '/usr/bin:/bin'];
    @mkdir($env['RECOMPILER_DATA'], 0700, true);
    $p = proc_open('timeout ' . (int)$timeout . ' ' . $cmd, [1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes, ENGINE, $env);
    if (!is_resource($p)) { fail('Impossible de lancer Python.', 500); }
    $out = stream_get_contents($pipes[1]); $err = stream_get_contents($pipes[2]);
    fclose($pipes[1]); fclose($pipes[2]); proc_close($p);
    $j = json_decode((string)$out, true);
    if (!is_array($j)) { fail('Réponse Python invalide : ' . substr(trim($err ?: (string)$out), -400), 500); }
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
