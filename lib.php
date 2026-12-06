<?php
declare(strict_types=1);

const DATA = __DIR__ . '/data';
const BIN = __DIR__ . '/bin';

function cfg(): array {
    static $c = null;
    if ($c === null) { $c = require __DIR__ . '/config.php'; }
    return $c;
}

function engine_path(): string { return BIN . '/ps3web-engine'; }

const ENGINE_MIN = 1.2;

/** Version du moteur installé (ex. 1.2), mise en cache selon la taille/date du fichier ; 0.0 si inconnue. */
function engine_version(): float {
    if (!engine_installed()) { return 0.0; }
    $f = engine_path(); clearstatcache(true, $f);
    $key = filesize($f) . ':' . filemtime($f);
    $cache = DATA . '/state/engine-version.json';
    $c = is_file($cache) ? json_decode((string)file_get_contents($cache), true) : null;
    if (is_array($c) && ($c['key'] ?? '') === $key) { return (float)$c['ver']; }
    $r = run_py(['version'], 30, true);
    $ver = 0.0;
    if (is_array($r) && preg_match('/(\d+\.\d+)\s*$/', (string)($r['engine'] ?? ''), $m)) { $ver = (float)$m[1]; }
    @mkdir(DATA . '/state', 0700, true);
    @write_private($cache, json_encode(['key' => $key, 'ver' => $ver]));
    return $ver;
}

function require_engine_version(float $min = ENGINE_MIN): void {
    $v = engine_version();
    if ($v < $min) {
        fail('Le moteur installé est trop ancien (v' . ($v > 0 ? number_format($v, 1) : '?') . ', v' . number_format($min, 1) . ' requise) : ouvre ⚙ Paramètres et clique « Mettre à jour » (ou « Retélécharger ») sur le moteur.', 409);
    }
}

function engine_installed(): bool { return is_file(engine_path()) && is_executable(engine_path()); }

function runtime_ready(): bool {
    foreach (['runtime.elf', 'libc.prx', 'spu-llvm-emitter.elf'] as $f) { if (!is_file(BIN . "/$f")) { return false; } }
    return true;
}

/** Variables d'environnement du moteur : runtime dans bin/, données dans data/state, fichiers temporaires dans data/tmp. */
function engine_env(): array {
    $d = (string)realpath(DATA);
    @mkdir("$d/state", 0700, true); @mkdir("$d/tmp", 0700, true);
    return ['RECOMPILER_NATIVE' => (string)realpath(BIN), 'RECOMPILER_DATA' => "$d/state", 'RECOMPILER_LANG' => cfg()['lang'] ?? 'fr-FR',
            'HOME' => $d, 'TMPDIR' => "$d/tmp", 'PATH' => '/usr/bin:/bin'];
}

function engine_cmd(array $args): string {
    $cmd = escapeshellarg((string)realpath(engine_path()));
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

function is_private_ip(string $ip): bool {
    if ($ip === '::1' || $ip === '127.0.0.1') { return true; }
    return (bool)filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_IPV4)
        && !filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE);
}

/** Vrai si la requête semble passer par un reverse proxy (l'IP vue par PHP ne serait alors pas celle du client). */
function behind_proxy(): bool {
    foreach (['HTTP_X_FORWARDED_FOR', 'HTTP_X_REAL_IP', 'HTTP_FORWARDED', 'HTTP_CF_CONNECTING_IP', 'HTTP_X_FORWARDED_HOST'] as $h) {
        if (!empty($_SERVER[$h])) { return true; }
    }
    return false;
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

/** Hash du mot de passe : config.php (prioritaire) ou data/auth.php (créé au premier démarrage). */
function password_hash_value(): string {
    $h = (string)(cfg()['password_hash'] ?? '');
    if ($h !== '') { return $h; }
    $f = DATA . '/auth.php';
    $j = null;
    if (is_file($f)) { $raw = (string)file_get_contents($f); $j = json_decode(substr($raw, (int)strpos($raw, "\n") + 1), true); }
    return is_array($j) ? (string)($j['hash'] ?? '') : '';
}

/** Écrit le hash dans data/auth.php : l'en-tête PHP empêche toute lecture via le web, même sans .htaccess (nginx). */
function auth_write(string $password, array $extra = []): void {
    write_private(DATA . '/auth.php', "<?php http_response_code(404); exit; ?>\n" . json_encode(['hash' => password_hash($password, PASSWORD_DEFAULT)] + $extra));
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

/** Dossiers ajoutés depuis l'interface (data/roots.json). */
function user_roots(): array {
    $f = DATA . '/roots.json';
    $j = is_file($f) ? json_decode((string)file_get_contents($f), true) : null;
    return is_array($j) ? array_values(array_filter($j, 'is_string')) : [];
}

function roots(): array {
    $out = [];
    foreach (array_merge(cfg()['roots'], user_roots()) as $r) {
        $rp = realpath($r);
        if ($rp !== false && is_dir($rp)) { $out[] = rtrim($rp, '/'); }
    }
    return array_values(array_unique($out));
}

/** Points de départ de l'explorateur de dossiers : volumes du NAS (/volume1, /volume2…) et dossiers déjà autorisés. */
function browse_bases(): array {
    $b = [];
    foreach (glob('/volume*', GLOB_ONLYDIR) ?: [] as $v) { $rp = realpath($v); if ($rp !== false) { $b[] = rtrim($rp, '/'); } }
    foreach ((array)(cfg()['browse_bases'] ?? []) as $v) { $rp = realpath((string)$v); if ($rp !== false && is_dir($rp)) { $b[] = rtrim($rp, '/'); } }
    return array_values(array_unique(array_merge($b, roots())));
}

function under_bases(string $rp): bool {
    foreach (browse_bases() as $b) { if ($rp === $b || strncmp($rp, $b . '/', strlen($b) + 1) === 0) { return true; } }
    return false;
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

function run_py(array $args, int $timeout = 120, bool $soft = false): ?array {
    if (!engine_installed()) { if ($soft) { return null; } fail('Moteur non installé : ouvre « Paramètres » et télécharge-le.', 503); }
    $p = proc_open('timeout ' . (int)$timeout . ' ' . engine_cmd($args), [1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes, (string)realpath(DATA), engine_env());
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
        $empty = !is_file("$dir/log.txt") || filesize("$dir/log.txt") === 0;
        $s = ['state' => 'error', 'message' => 'Le processus s\'est arrêté de façon inattendue' . ($empty ? ' (journal vide : le moteur est peut-être trop ancien, mets-le à jour dans ⚙ Paramètres).' : ' (voir le journal).')];
    }
    return $s;
}

function any_running(): bool {
    foreach (glob(DATA . '/jobs/*', GLOB_ONLYDIR) ?: [] as $d) {
        if (job_state($d)['state'] === 'running') { return true; }
    }
    return false;
}

/** Lance le moteur en arrière-plan ; le PID est mémorisé dans $dir/pid. */
function spawn(array $args, string $dir): void {
    $env = '';
    foreach (engine_env() as $k => $v) { $env .= $k . '=' . escapeshellarg($v) . ' '; }
    $cmd = 'cd ' . escapeshellarg((string)realpath(DATA)) . ' && env ' . $env . 'nohup ' . engine_cmd($args)
        . ' > ' . escapeshellarg("$dir/stdout.txt") . ' 2>&1 & echo $!';
    file_put_contents("$dir/pid", (string)(int)trim((string)shell_exec($cmd)));
}
