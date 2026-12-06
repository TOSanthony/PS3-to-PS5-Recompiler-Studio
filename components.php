<?php
declare(strict_types=1);
/**
 * Composants binaires téléchargés par PHP dans bin/ (aucun script externe) :
 *  - engine  : binaire autonome du moteur, depuis la dernière release GitHub du dépôt configuré ;
 *  - runtime.elf, libc.prx, spu-llvm-emitter.elf : extraits en PHP de la release officielle Recompiler-Studio.exe
 *    (téléchargée par morceaux, empreintes SHA-256 vérifiées).
 * Les téléchargements se font par tranches (HTTP Range) : chaque requête dure quelques secondes, avec reprise possible.
 */
require_once __DIR__ . '/carchive.php';

const CHUNK = 16 * 1024 * 1024;
const OFFICIAL_EXE = [
    'url' => 'https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO/releases/download/v1.0/Recompiler-Studio.exe',
    'size' => 125820849,
    'sha256' => 'b058b5be3fc9beb73807f5bfdd7269942af2350b104353256ffd9c751087327c',
];

function component_defs(): array {
    return [
        'engine' => ['label' => 'Moteur de préparation', 'file' => 'ps3web-engine', 'kind' => 'github', 'mode' => 0755,
            'desc' => 'Binaire autonome (Python + bibliothèques), depuis la dernière release de ton dépôt GitHub.'],
        'forge' => ['label' => 'Création du PKG PS5 (ps5-dump-forge)', 'file' => 'ps5-dump-forge', 'kind' => 'github', 'mode' => 0755,
            'desc' => 'Outil en ligne de commande statique (Linux x86-64) qui transforme le jeu préparé en .pkg ; dernière release de TOSanthony/ps5-dump-forge.'],
        'runtime' => ['label' => 'Runtime PS5 (runtime.elf)', 'file' => 'runtime.elf', 'kind' => 'exe', 'mode' => 0644,
            'entry' => 'assets/native/runtime.elf', 'size' => 136707524,
            'sha256' => '9c08a8dbb37ad44c7a0f2e27d81792cdf1e9daaf40e6e9383f7f64248b5c57aa',
            'desc' => 'Cœur RPCS3 recompilé pour PS5, extrait de la release officielle de Michele Media.'],
        'libc' => ['label' => 'Module libc (libc.prx)', 'file' => 'libc.prx', 'kind' => 'exe', 'mode' => 0644,
            'entry' => 'assets/native/libc.prx', 'size' => 1284674,
            'sha256' => 'e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036',
            'desc' => 'Module libc embarqué dans le jeu préparé.'],
        'spu' => ['label' => 'Émetteur SPU LLVM', 'file' => 'spu-llvm-emitter.elf', 'kind' => 'exe', 'mode' => 0644,
            'entry' => 'assets/native/spu-llvm-emitter.elf', 'size' => 49895224,
            'sha256' => '9e55aa13ee59001b4e881cb05f5c0a8d1f801fa6bf1abda28f08d01439dfc819',
            'desc' => 'Assistant de compilation SPU (optionnel pour certains jeux, requis par le moteur).'],
    ];
}

function part_dir(): string {
    $d = BIN . '/.part';
    if (!is_dir($d) && !@mkdir($d, 0700, true)) { throw new RuntimeException("Impossible de créer le dossier bin/ : donne à l'utilisateur PHP les droits d'écriture sur le dossier du site."); }
    return $d;
}

function installed_meta(): array {
    $j = is_file(DATA . '/installed.json') ? json_decode((string)file_get_contents(DATA . '/installed.json'), true) : null;
    return is_array($j) ? $j : [];
}

function set_installed_meta(string $id, array $info): void {
    $m = installed_meta(); $m[$id] = $info; write_private(DATA . '/installed.json', json_encode($m));
}

// ---------- HTTP ----------

/** Télécharge les octets [$from,$to] de $url et les ajoute à $dest. Retourne le nombre d'octets écrits. */
function http_range_append(string $url, int $from, int $to, string $dest, array $headers = []): int {
    if (!preg_match('#^https?://#i', $url)) { throw new RuntimeException('URL invalide.'); }
    $headers[] = 'User-Agent: ps3web-installer';
    $headers[] = "Range: bytes=$from-$to";
    if (function_exists('curl_init')) {
        $out = fopen($dest, 'ab'); if (!$out) { throw new RuntimeException('Écriture impossible dans bin/.'); }
        $ch = curl_init($url); $got = 0;
        curl_setopt_array($ch, [CURLOPT_FOLLOWLOCATION => true, CURLOPT_MAXREDIRS => 5, CURLOPT_CONNECTTIMEOUT => 15, CURLOPT_TIMEOUT => 300,
            CURLOPT_HTTPHEADER => $headers, CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
            CURLOPT_WRITEFUNCTION => function ($c, $data) use ($out, &$got) { $n = fwrite($out, $data); $got += strlen($data); return $n === false ? 0 : $n; }]);
        $ok = curl_exec($ch); $code = (int)curl_getinfo($ch, CURLINFO_RESPONSE_CODE); $err = curl_error($ch); curl_close($ch); fclose($out);
        if ($ok === false) { throw new RuntimeException("Téléchargement interrompu : $err"); }
        if ($code !== 206) {
            if ($f = @fopen($dest, 'r+b')) { ftruncate($f, $from); fclose($f); }   // on retire un éventuel corps non demandé
            throw new RuntimeException("Le serveur a répondu HTTP $code (attendu 206 : reprise par tranches non supportée ou accès refusé).");
        }
        return $got;
    }
    $ctx = stream_context_create(['http' => ['header' => implode("\r\n", $headers), 'timeout' => 300, 'ignore_errors' => true, 'follow_location' => 1, 'max_redirects' => 5]]);
    $body = @file_get_contents($url, false, $ctx);
    $status = (int)(preg_match('#HTTP/\S+ (\d+)#', end($http_response_header) ?: '', $m) ? $m[1] : 0);
    foreach ($http_response_header ?? [] as $h) { if (preg_match('#^HTTP/\S+ (\d+)#', $h, $mm)) { $status = (int)$mm[1]; } }
    if ($body === false || $status !== 206) { throw new RuntimeException("Téléchargement impossible (HTTP $status). Active l'extension PHP curl dans Web Station."); }
    file_put_contents($dest, $body, FILE_APPEND);
    return strlen($body);
}

function http_get_text(string $url, array $headers = []): string {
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
    return $body;
}

// ---------- Release GitHub du moteur ----------

/** Dernière release du dépôt : tag, URL de l'asset, taille, SHA-256 (champ digest ou fichier .sha256). Mise en cache 10 min. */
function release_lookup(bool $force = false, string $id = 'engine'): array {
    $cache = DATA . '/state/' . ($id === 'engine' ? 'release.json' : "release-$id.json");
    if (!$force && is_file($cache)) {
        $c = json_decode((string)file_get_contents($cache), true);
        if (is_array($c) && time() - (int)($c['fetched'] ?? 0) < 600 && ($c['repo'] ?? '') === ($id === 'forge' ? (cfg()['forge_repo'] ?? '') : (cfg()['github_repo'] ?? ''))) { return $c; }
    }
    $repo = (string)(cfg()[$id === 'forge' ? 'forge_repo' : 'github_repo'] ?? '');
    if (!preg_match('#^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$#', $repo)) { throw new RuntimeException('github_repo invalide dans config.php.'); }
    $api = rtrim((string)(cfg()['github_api'] ?? 'https://api.github.com'), '/');
    $tok = (string)(cfg()['github_token'] ?? '');
    $h = ['Accept: application/vnd.github+json'];
    if ($tok !== '') { $h[] = 'Authorization: Bearer ' . $tok; }
    // 1) Fichier versionné dans le dépôt (dist/engine.json + dist/<fichier>), 2) à défaut : dernière release GitHub.
    if ($id === 'engine' && (cfg()['engine_source'] ?? 'repo') === 'repo') {
        $branch = (string)(cfg()['github_branch'] ?? 'main');
        $raw = rtrim((string)(cfg()['github_raw'] ?? 'https://raw.githubusercontent.com'), '/') . "/$repo/$branch/dist";
        try {
            $m = json_decode(http_get_text("$raw/engine.json", $tok !== '' ? ['Authorization: token ' . $tok] : []), true);
            if (is_array($m) && preg_match('/^[0-9a-f]{64}$/', (string)($m['sha256'] ?? '')) && (int)($m['size'] ?? 0) > 0 && preg_match('/^[A-Za-z0-9._-]+$/', (string)($m['file'] ?? ''))) {
                $info = ['repo' => $repo, 'fetched' => time(), 'tag' => 'v' . (string)($m['version'] ?? '?'), 'name' => (string)$m['file'], 'size' => (int)$m['size'],
                         'url' => "$raw/" . $m['file'], 'sha256' => (string)$m['sha256'], 'published' => ''];
                @write_private($cache, json_encode($info));
                return $info;
            }
        } catch (Throwable $t) { /* repli sur les releases */ }
    }
    $rel = json_decode(http_get_text("$api/repos/$repo/releases/latest", $h), true);
    if (!is_array($rel) || empty($rel['tag_name'])) { throw new RuntimeException('Réponse GitHub invalide.'); }
    $name = (string)(cfg()['asset_name'] ?? 'ps3web-engine-linux-x86_64');
    $asset = null; $sumAsset = null;
    foreach ($rel['assets'] ?? [] as $a) {
        $an = (string)($a['name'] ?? '');
        if ($id === 'forge') {
            if (preg_match('/^ps5-dump-forge-cli-.+-linux-x86-64$/', $an)) { $asset = $a; $name = $an; }
            if ($an === 'SHA256SUMS') { $sumAsset = $a; }
        } else {
            if ($an === $name) { $asset = $a; }
            if ($an === $name . '.sha256') { $sumAsset = $a; }
        }
    }
    if (!$asset) { throw new RuntimeException("La release {$rel['tag_name']} ne contient pas le fichier attendu ($name)."); }
    $sha = '';
    if (!empty($asset['digest']) && preg_match('/^sha256:([0-9a-f]{64})$/', (string)$asset['digest'], $m)) { $sha = $m[1]; }
    if ($sha === '' && $sumAsset) {
        $u = $tok !== '' ? ($sumAsset['url'] ?? '') : ($sumAsset['browser_download_url'] ?? '');
        try { $txt = http_get_text((string)$u, $tok !== '' ? ['Authorization: Bearer ' . $tok, 'Accept: application/octet-stream'] : []); } catch (Throwable $t) { $txt = ''; }
        if ($id === 'forge') {
            if (preg_match('/^([0-9a-f]{64})\s+\*?(?:.*\/)?' . preg_quote($name, '/') . '\s*$/mi', $txt, $m)) { $sha = strtolower($m[1]); }
        } elseif (preg_match('/\b([0-9a-f]{64})\b/i', $txt, $m)) { $sha = strtolower($m[1]); }
    }
    if ($sha === '') { throw new RuntimeException("Empreinte SHA-256 introuvable pour $name : installation refusée sans vérification."); }
    $info = ['repo' => $repo, 'fetched' => time(), 'tag' => (string)$rel['tag_name'], 'name' => $name, 'size' => (int)($asset['size'] ?? 0),
             'url' => $tok !== '' ? (string)($asset['url'] ?? '') : (string)($asset['browser_download_url'] ?? ''), 'sha256' => $sha,
             'published' => (string)($rel['published_at'] ?? '')];
    @write_private($cache, json_encode($info));
    return $info;
}

// ---------- Étapes d'installation ----------

function is_installed(string $id): bool {
    $d = component_defs()[$id];
    $f = BIN . '/' . $d['file'];
    if (!is_file($f)) { return false; }
    return $d['kind'] === 'exe' ? filesize($f) === $d['size'] : true;
}

/** Télécharge une tranche vers $part ; retourne [octets_faits, total]. */
function download_step(string $url, int $total, string $part, array $headers): array {
    clearstatcache(true, $part);
    $have = is_file($part) ? filesize($part) : 0;
    if ($have > $total) { @unlink($part); $have = 0; }
    if ($have < $total) {
        $to = min($have + CHUNK, $total) - 1;
        $want = $to - $have + 1;
        $got = http_range_append($url, $have, $to, $part, $headers);
        if ($got !== $want) { clearstatcache(true, $part); throw new RuntimeException("Tranche incomplète ($got/$want octets), réessaie."); }
        $have += $got;
    }
    return [$have, $total];
}

function install_file(string $part, string $id): void {
    $d = component_defs()[$id];
    @chmod($part, $d['mode']);
    if (!@rename($part, BIN . '/' . $d['file'])) { throw new RuntimeException("Impossible d'écrire bin/{$d['file']} (droits ?)."); }
}

/** Une étape d'installation du composant $id. Retourne un tableau d'état pour l'interface. */
function component_step(string $id): array {
    $defs = component_defs();
    if (!isset($defs[$id])) { throw new RuntimeException('Composant inconnu.'); }
    $d = $defs[$id];
    @mkdir(DATA . '/state', 0700, true);
    $lock = fopen(DATA . '/state/lock-' . $id, 'c');
    if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) { return ['state' => 'busy', 'message' => 'Une étape est déjà en cours pour ce fichier.']; }
    try {
        @set_time_limit(0);
        $pd = part_dir();
        if ($d['kind'] === 'github') {
            $rel = release_lookup(false, $id);
            $part = "$pd/$id.part"; $metaf = "$pd/$id.meta";
            $meta = is_file($metaf) ? json_decode((string)file_get_contents($metaf), true) : null;
            if (!is_array($meta) || ($meta['sha256'] ?? '') !== $rel['sha256']) { @unlink($part); write_private($metaf, json_encode(['sha256' => $rel['sha256']])); }
            $tok = (string)(cfg()['github_token'] ?? '');
            [$done, $total] = download_step($rel['url'], $rel['size'], $part, $tok !== '' ? ['Authorization: Bearer ' . $tok, 'Accept: application/octet-stream'] : []);
            if ($done < $total) { return ['state' => 'downloading', 'done' => $done, 'total' => $total, 'message' => "Téléchargement ({$rel['tag']})"]; }
            if (!hash_equals($rel['sha256'], hash_file('sha256', $part))) { @unlink($part); @unlink($metaf); throw new RuntimeException('Empreinte SHA-256 différente de celle de la release : fichier rejeté.'); }
            install_file($part, $id); @unlink($metaf);
            set_installed_meta($id, ['tag' => $rel['tag'], 'sha256' => $rel['sha256'], 'time' => gmdate('c')]);
            return ['state' => 'installed', 'message' => "Installé ({$rel['tag']})"];
        }
        // kind exe : EXE officiel (téléchargé une fois, par morceaux) puis extraction du fichier demandé
        $exe = "$pd/official.exe"; $ok = "$pd/official.ok";
        if (!is_file($ok)) {
            [$done, $total] = download_step(OFFICIAL_EXE['url'], OFFICIAL_EXE['size'], $exe, []);
            if ($done < $total) { return ['state' => 'downloading', 'done' => $done, 'total' => $total, 'message' => 'Téléchargement de la release officielle (partagée par les 3 fichiers du runtime)']; }
            if (!hash_equals(OFFICIAL_EXE['sha256'], hash_file('sha256', $exe))) { @unlink($exe); throw new RuntimeException("Empreinte SHA-256 de la release officielle incorrecte : fichier rejeté."); }
            file_put_contents($ok, '1');
        }
        $toc = carchive_toc($exe);
        if (!isset($toc[$d['entry']])) { throw new RuntimeException("Fichier {$d['entry']} absent de l'archive officielle."); }
        $part = "$pd/{$d['file']}.part";
        carchive_extract($exe, $toc[$d['entry']], $part, $d['sha256']);
        install_file($part, $id);
        $all = true; foreach ($defs as $k => $x) { if ($x['kind'] === 'exe' && !is_installed($k)) { $all = false; } }
        if ($all) { @unlink($exe); @unlink($ok); }
        return ['state' => 'installed', 'message' => 'Extrait et vérifié'];
    } finally { flock($lock, LOCK_UN); fclose($lock); }
}

function components_status(): array {
    $meta = installed_meta(); $out = [];
    foreach (component_defs() as $id => $d) {
        $rel = null;
        if ($d['kind'] === 'github') {
            $cache = DATA . '/state/' . ($id === 'engine' ? 'release.json' : "release-$id.json");
            if (is_file($cache)) { $c = json_decode((string)file_get_contents($cache), true); $rel = is_array($c) ? $c : null; }
        }
        $row = ['id' => $id, 'label' => $d['label'], 'file' => $d['file'], 'desc' => $d['desc'], 'installed' => is_installed($id),
                'size' => $d['size'] ?? ($rel['size'] ?? 0), 'update' => false];
        if ($d['kind'] === 'github') {
            $row['tag'] = $meta[$id]['tag'] ?? null;
            $row['latest'] = $rel ? $rel['tag'] : null;
            $row['update'] = $row['installed'] && $rel && ($meta[$id]['sha256'] ?? '') !== $rel['sha256'];
            if ($id === 'engine' && $row['installed'] && engine_version() < ENGINE_MIN) { $row['update'] = true; $row['latest'] = $row['latest'] ?: 'v' . number_format(ENGINE_MIN, 1); }
        }
        $out[] = $row;
    }
    return $out;
}
