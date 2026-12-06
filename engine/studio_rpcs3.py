"""Compatibility links, Wiki configuration database, and game patches from RPCS3."""
from dataclasses import dataclass
from datetime import date
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import studio_core as core


COMPATIBILITY = "https://rpcs3.net/compatibility"
COMPAT_EXPORT = COMPATIBILITY + "?api=v1&export"
RATINGS = frozenset(("Playable", "Ingame", "Intro", "Loadable", "Nothing"))
CONFIG_URL = "https://api.rpcs3.net/config/?api=v1"
PATCH_VERSION = "1.2"
PATCH_URL = f"{COMPATIBILITY}?patch&api=v1&v={PATCH_VERSION}"
DATA_DIR = Path(os.environ.get("RECOMPILER_DATA") or (Path.home() / ".local/share/recompiler-studio"))
MAX_CATALOG = 16 * 1024 * 1024
YAML = core.yaml


def compatibility_url(serial=None):
    return COMPATIBILITY + ("?" + urlencode({"g": serial}) if serial else "")


class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        destination = urlsplit(newurl)
        if destination.scheme != "https" or destination.hostname not in (
                "api.rpcs3.net", "rpcs3.net", "www.rpcs3.net"):
            raise ValueError("RPCS3 ha restituito un reindirizzamento non riconosciuto.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_bounded(stream):
    data = stream.read(MAX_CATALOG + 1)
    if len(data) > MAX_CATALOG:
        raise ValueError("Il catalogo RPCS3 supera la dimensione supportata.")
    return data


def read_file(path):
    with path.open("rb") as stream:
        return read_bounded(stream)


def fetch(url):
    request = Request(url, headers={"User-Agent": "Recompiler Studio/1.0", "Accept": "application/json"})
    with build_opener(OfficialRedirect).open(request, timeout=12) as response:
        data = read_bounded(response)
    result = json.loads(data)
    if not isinstance(result, dict):
        raise ValueError("Risposta RPCS3 non valida.")
    return data, result


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        pending = Path(stream.name)
    try:
        pending.write_bytes(data)
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


@dataclass(frozen=True)
class CompatibilityIndex:
    checked: date
    statuses: dict[str, str]

    @classmethod
    def parse(cls, checked, statuses):
        if not isinstance(statuses, dict) or not statuses or not all(
                re.fullmatch(r"[A-Z0-9]{9}", key) and isinstance(value, str) and value in RATINGS
                for key, value in statuses.items()):
            raise ValueError("Invalid RPCS3 compatibility index")
        return cls(date.fromisoformat(checked), statuses)

    @classmethod
    def from_export(cls, document):
        results = document.get("results")
        code = document.get("return_code")
        if type(code) is not int or code < 0 or not isinstance(results, dict):
            raise ValueError("Invalid RPCS3 compatibility export")
        statuses = {serial: row.get("status") if isinstance(row, dict) else None
                    for serial, row in results.items()}
        return cls.parse(date.today().isoformat(), statuses)

    def save(self, path):
        data = {"checked": self.checked.isoformat(), "statuses": self.statuses}
        atomic_write(path, json.dumps(data, sort_keys=True, separators=(",", ":")).encode())


def local_compatibility():
    newest = None
    for path in (core.ASSETS / "compatibility.json", DATA_DIR / "compatibility.json"):
        try:
            data = json.loads(read_file(path))
            index = CompatibilityIndex.parse(data["checked"], data["statuses"])
        except (OSError, ValueError, TypeError, KeyError):
            continue
        if index.checked <= date.today() and (newest is None or index.checked >= newest.checked):
            newest = index
    return newest


def refresh_compatibility():
    try:
        _, document = fetch(COMPAT_EXPORT)
    except HTTPException as error:
        raise OSError("Incomplete RPCS3 compatibility response") from error
    index = CompatibilityIndex.from_export(document)
    try:
        index.save(DATA_DIR / "compatibility.json")
    except OSError:
        pass  # The downloaded ratings remain usable for the current session.
    return index


def config_games(database):
    if not isinstance(database, dict) or database.get("return_code") != 0 or not isinstance(database.get("games"), dict):
        raise ValueError("Database configurazioni RPCS3 non valido.")
    return database["games"]


def recommendations(database, serial):
    entries = config_games(database)
    if serial not in entries:
        return [], []
    entry = entries[serial]
    if not isinstance(entry, dict) or not isinstance(entry.get("config"), str):
        raise ValueError("Configurazione RPCS3 non valida per questo ID.")
    config = YAML.load(entry["config"], Loader=CatalogLoader)
    if not isinstance(config, dict):
        raise ValueError("Configurazione YAML RPCS3 non valida per questo ID.")
    settings = {setting.key: setting for page in ("Grafica", "Avanzate") for setting in core.SETTINGS[page]}
    results, skipped = [], []
    pending = [("Video", config.get("Video", {}))]
    while pending:
        parent, node = pending.pop()
        if not isinstance(node, dict):
            raise ValueError("Sezione Video del database RPCS3 non valida.")
        for field, value in node.items():
            path = f"{parent}/{field}"
            if path in ("Video/Vulkan", "Video/Performance Overlay", "Video/Shader Loading Dialog"):
                pending.append((path, value))
            elif path in settings:
                try:
                    results.append((settings[path], settings[path].convert(value)))
                except ValueError:
                    skipped.append(path.removeprefix("Video/"))
            else:
                skipped.append(path.removeprefix("Video/"))
    return results, skipped


def load_recommendations(serial, local=None):
    cache = DATA_DIR / "config_database.dat"
    if local:
        source = local
    else:
        try:
            data, database = fetch(CONFIG_URL)
            result = recommendations(database, serial)
            atomic_write(cache, data)
            return *result, False
        except (OSError, ValueError, YAML.YAMLError):
            source = cache
            if not source.is_file():
                raise ValueError("Database RPCS3 non raggiungibile. Puoi scegliere il file config_database.dat locale.") from None
    return *recommendations(json.loads(read_file(source)), serial), True


class CatalogLoader(YAML.BaseLoader):
    """Keep scalar text and support anchor redefinition in RPCS3's catalogue."""
    depth = 0

    def compose_node(self, parent, index):
        event = self.peek_event()
        if event.anchor and not isinstance(event, YAML.events.AliasEvent):
            self.anchors.pop(event.anchor, None)
        if self.depth >= 32:
            raise ValueError("Il catalogo YAML contiene troppe sezioni annidate.")
        self.depth += 1
        try:
            return super().compose_node(parent, index)
        finally:
            self.depth -= 1


def parse_catalog(data):
    document = YAML.load(data, Loader=CatalogLoader)
    if not isinstance(document, dict) or document.get("Version") != PATCH_VERSION:
        raise ValueError("Il catalogo patch deve usare il formato RPCS3 1.2.")
    return document


def download_catalog():
    path = DATA_DIR / "patch.yml"
    url = PATCH_URL
    if path.is_file():
        existing = read_file(path)
        url += "&" + urlencode({"sha256": hashlib.sha256(existing).hexdigest()})
    _, envelope = fetch(url)
    if envelope.get("return_code") == 1 and path.is_file():
        parse_catalog(existing)
        return False
    if envelope.get("return_code") != 0 or envelope.get("version") != PATCH_VERSION or not isinstance(envelope.get("patch"), str):
        raise ValueError("Il server RPCS3 non ha restituito un catalogo patch valido.")
    data = envelope["patch"].encode("utf-8")
    if envelope.get("sha256") != hashlib.sha256(data).hexdigest():
        raise ValueError("L’impronta del catalogo patch RPCS3 non corrisponde.")
    parse_catalog(data)
    atomic_write(path, data)
    return True


@dataclass(frozen=True)
class Patch:
    key: str
    name: str
    game: str
    serial: str
    version: str
    group: str
    notes: str

    @property
    def config_path(self):
        return self.key, self.name, self.game, self.serial, self.version


def matching_patches(document, serial, version):
    rows = []
    for key, entries in document.items():
        if key in ("Version", "Anchors") or not isinstance(entries, dict):
            continue
        for name, patch in entries.items():
            if not isinstance(patch, dict) or not isinstance(patch.get("Games"), dict):
                continue
            for game, titles in patch["Games"].items():
                if not isinstance(titles, dict):
                    continue
                versions = titles.get(serial)
                if not isinstance(versions, list):
                    continue
                match = version if version in versions else "All"
                if match in versions:
                    rows.append(Patch(key, name, game, serial, match, str(patch.get("Group", "")),
                                      str(patch.get("Notes", ""))))
    return sorted(rows, key=lambda row: (row.name.casefold(), row.key, row.game, row.version))


def catalog_path(local):
    if local:
        return local
    cached = DATA_DIR / "patch.yml"
    if cached.is_file():
        return cached
    raise ValueError("Scarica le patch RPCS3 oppure scegli un catalogo patch.yml locale.")


def title_patch_paths(serial, version):
    if not re.fullmatch(r"[A-Z]{4}\d{5}", serial) or (version and not re.fullmatch(r"\d{2}\.\d{2}", version)):
        raise ValueError("ID o versione PS3 non validi per le patch.")
    folder = DATA_DIR / "title-patches" / serial / (version or "unknown")
    return folder / "patch.yml", folder / "patch_config.yml"


def patch_preferences(path):
    if not path.is_file():
        return {}
    doc = YAML.load(read_file(path), Loader=CatalogLoader)
    if not isinstance(doc, dict):
        raise ValueError("Le preferenze patch locali non sono valide.")
    return doc


def preference(config, patch):
    node = config
    for part in patch.config_path:
        node = node.get(part, {}) if isinstance(node, dict) else {}
    return str(node.get("Enabled", "false") if isinstance(node, dict) else node).lower() == "true"


def save_title_patches(paths, catalog, preferences, checked):
    groups = set()
    for patch, enabled in checked:
        if enabled and patch.group:
            group = patch.key, patch.group
            if group in groups:
                raise ValueError(f"Scegli una sola patch del gruppo {patch.group}.")
            groups.add(group)
    for patch, enabled in checked:
        *parents, field = patch.config_path
        node = preferences
        for part in parents:
            node = node.setdefault(part, {})
        existing = node.get(field, {})
        node[field] = {**(existing if isinstance(existing, dict) else {}), "Enabled": str(enabled).lower()}

    from studio_media import publish_files
    folder = paths[0].parent
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".patches-", dir=folder) as temp:
        stage = Path(temp)
        (stage / paths[0].name).write_bytes(catalog)
        (stage / paths[1].name).write_text(YAML.safe_dump(preferences, allow_unicode=True, sort_keys=False),
                                          encoding="utf-8", newline="\n")
        publish_files(stage, folder.resolve(strict=True))
