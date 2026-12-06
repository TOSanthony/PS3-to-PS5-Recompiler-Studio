<?php
declare(strict_types=1);
/**
 * Lecteur minimal d'archive PyInstaller (CArchive) en PHP pur : permet d'extraire un fichier précis
 * de la release officielle Recompiler-Studio.exe sans Python, avec vérification SHA-256 de la sortie.
 */
const CARCHIVE_MAGIC = "MEI\x0c\x0b\x0a\x0b\x0e";

/** @return array<string,array{off:int,clen:int,ulen:int,flag:int,type:string}> noms normalisés avec « / ». */
function carchive_toc(string $exe): array {
    $f = fopen($exe, 'rb');
    if (!$f) { throw new RuntimeException('Fichier EXE illisible.'); }
    try {
        $size = filesize($exe);
        if ($size < 88) { throw new RuntimeException('EXE trop petit.'); }
        fseek($f, $size - 88);
        $c = unpack('a8magic/Npkg/Ntoc/Ntoclen/Npyver', (string)fread($f, 24));
        if ($c['magic'] !== CARCHIVE_MAGIC) { throw new RuntimeException("Archive PyInstaller introuvable dans l'EXE."); }
        $start = $size - $c['pkg'];
        fseek($f, $start + $c['toc']);
        $data = (string)fread($f, $c['toclen']);
        $toc = []; $p = 0; $n = strlen($data);
        while ($p + 18 <= $n) {
            $len = unpack('N', substr($data, $p, 4))[1];
            if ($len < 18 || $p + $len > $n) { throw new RuntimeException('Table des matières corrompue.'); }
            $e = unpack('Noff/Nclen/Nulen/Cflag/a1type', substr($data, $p + 4, 14));
            $name = rtrim(substr($data, $p + 18, $len - 18), "\0");
            $toc[str_replace('\\', '/', $name)] = ['off' => $start + $e['off'], 'clen' => $e['clen'], 'ulen' => $e['ulen'], 'flag' => $e['flag'], 'type' => $e['type']];
            $p += $len;
        }
        return $toc;
    } finally { fclose($f); }
}

/** Extrait $entry vers $dest (flux, mémoire constante) et vérifie le SHA-256 ; supprime $dest si l'empreinte diffère. */
function carchive_extract(string $exe, array $entry, string $dest, string $sha256): void {
    $in = fopen($exe, 'rb'); $out = fopen($dest, 'wb');
    if (!$in || !$out) { throw new RuntimeException('Fichier inaccessible.'); }
    try {
        fseek($in, $entry['off']);
        $left = $entry['clen'];
        $zl = $entry['flag'] ? inflate_init(ZLIB_ENCODING_DEFLATE) : null;
        $h = hash_init('sha256'); $written = 0;
        while ($left > 0) {
            $chunk = (string)fread($in, min(1 << 20, $left));
            if ($chunk === '') { throw new RuntimeException('EXE tronqué.'); }
            $left -= strlen($chunk);
            $raw = $zl ? inflate_add($zl, $chunk, $left > 0 ? ZLIB_NO_FLUSH : ZLIB_FINISH) : $chunk;
            if ($raw === false) { throw new RuntimeException('Décompression impossible.'); }
            hash_update($h, $raw); $written += strlen($raw);
            if (fwrite($out, $raw) !== strlen($raw)) { throw new RuntimeException('Écriture impossible (disque plein ?).'); }
        }
        if ($zl && ($tail = inflate_add($zl, '', ZLIB_FINISH)) !== '' && $tail !== false) { hash_update($h, $tail); fwrite($out, $tail); $written += strlen($tail); }
        fclose($out); $out = null;
        if ($written !== $entry['ulen'] || !hash_equals($sha256, hash_final($h))) {
            @unlink($dest);
            throw new RuntimeException('Empreinte SHA-256 incorrecte après extraction : fichier rejeté.');
        }
    } finally { fclose($in); if (is_resource($out)) { fclose($out); } }
}
