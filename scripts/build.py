"""Build Kivio's public index and independent packages. Do not import plugin code."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit
import zipfile

MiB = 1024 * 1024
LEGACY = {"feishu-cli", "wecom-cli"}
COMPONENTS = {"skills", "commands", "agents", "hooks", "mcpServers"}
FIELDS = {"id", "name", "summary", "welcome", "inputHint", "startPrompt", "icon",
          "version", "channel", "minHostVersion", "repository", "revision"}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}")
TOKEN = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_.-]*")
SECRET = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{55,}|AKIA[A-Z0-9]{16}")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    item = {}
    for k, v in pairs:
        check(k not in item, f"Duplicate JSON property {k}")
        item[k] = v
    return item


def load(data):
    return json.loads(data.decode("utf8"), object_pairs_hook=unique_object,
                      parse_constant=lambda _: check(False, "Non-finite JSON number"))


def valid_path(name):
    for part in name.split("/"):
        if (not TOKEN.fullmatch(part) or part.endswith(".") or
                part.lower() in {".git", ".env", ".ds_store", ".npmrc", "node_modules"} or
                re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", part.split(".")[0], re.I)):
            return False
    return 0 < len(name) <= 240


def read_tree(root):
    check(not root.is_symlink() and root.is_dir(), "Source must be a directory")
    files, seen = {}, set()
    total = 0

    def walk(directory):
        nonlocal total
        for path in sorted(directory.iterdir()):
            name = path.relative_to(root).as_posix()
            info = path.lstat()
            check(valid_path(name) and name.lower() not in seen, f"Invalid or duplicate path {name}")
            seen.add(name.lower())
            if stat.S_ISDIR(info.st_mode):
                walk(path)
                continue
            total += info.st_size
            check(stat.S_ISREG(info.st_mode), f"Symlink or special file {name}")
            check(info.st_size <= 8 * MiB and total <= 100 * MiB and len(files) < 8192, "Resource limit exceeded")
            if path.suffix in {".md", ".json"} and name != "catalog.json":
                check(info.st_size <= MiB, f"Host component exceeds 1 MiB: {name}")
            data = path.read_bytes()
            if path.suffix == ".png":
                check(data.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG {name}")
            else:
                check(b"\0" not in data and not SECRET.search(data), f"Binary or possible secret in {name}")
                data.decode("utf8")
                if path.suffix == ".svg":
                    check(b"<svg" in data and not re.search(rb"<(?:script|foreignobject|!entity)|\son\w+\s*=|javascript:", data, re.I), f"Unsafe SVG {name}")
            files[name] = data
    walk(root)
    return files


def strings(value):
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)


def https(url):
    parsed = urlsplit(url)
    return (url.startswith("https://") and parsed.hostname and not parsed.username
            and not parsed.password and "\\" not in url and not re.search(r"\s", url))


def dependencies(item):
    deps = item["official"]
    check(all(isinstance(deps.get(k, []), list) for k in ("npm", "binaries")), "Invalid dependency array")
    check(item["channel"] == "official" and deps and deps.keys() <= {"archive", "npm", "binaries"}, "Restricted dependencies")
    if "archive" in deps:
        a = deps["archive"]
        check(a.keys() <= {"commit", "paths", "skillRoots", "skillCount"} and
              item["repository"] and re.fullmatch("[0-9a-f]{40}", a["commit"]), "Archive needs pinned repo")
        roots = a.get("skillRoots", [])
        check(strings(a["paths"]) and a["paths"] and strings(roots) and
              all(valid_path(s) for s in a["paths"] + roots) and
              type(a["skillCount"]) is int and a["skillCount"] >= 0 and
              bool(roots) == bool(a["skillCount"]) and
              all(any(r == p or r.startswith(p + "/") for p in a["paths"]) for r in roots), "Invalid archive paths or skill count")
    for pkg in deps.get("npm", []):
        check(pkg.keys() == {"name", "version", "bins"} and
              re.fullmatch(r"(?:@[\w.-]+/)?[a-z0-9][a-z0-9_.-]*", pkg["name"], re.ASCII) and
              re.fullmatch(VERSION.pattern + r"(?:-[a-zA-Z0-9.-]+)?", pkg["version"]) and
              strings(pkg["bins"]) and pkg["bins"] and
              all("/" not in b and valid_path(b) for b in pkg["bins"]), "Invalid npm package or unpinned version")
    for binary in deps.get("binaries", []):
        check(binary.keys() <= {"name", "version", "platforms", "gwscliSkills"} and
              ID.fullmatch(binary["name"]) and binary["version"] and binary["platforms"] and
              ("gwscliSkills" not in binary or (binary["name"] == "gwscli" and binary["gwscliSkills"] is True)), "Invalid binary")
        for asset in binary["platforms"].values():
            check(asset.keys() <= {"url", "entry", "sha256", "checksumUrl"} and https(asset["url"]), "Invalid binary URL")
            if "entry" in asset:
                check(valid_path(asset["entry"]) and asset["url"].endswith((".zip", ".tar.gz")), "Invalid binary entry")
            if "sha256" in asset:
                check("checksumUrl" not in asset and re.fullmatch("[0-9a-f]{64}", asset["sha256"]), "Invalid SHA-256")
            elif "checksumUrl" in asset:
                check(https(asset["checksumUrl"]), "Invalid checksum URL")
            else:
                check(binary["name"] == "gwscli" and asset["url"].startswith("https://dl.google.com/workspace-cli/"),
                      "Digest required for new binary sources")


def mcp_summary(data):
    servers = data.get("mcpServers", data)
    check(isinstance(servers, dict) and servers, "Invalid MCP servers")
    summary = []
    for name, server in servers.items():
        check(isinstance(server, dict) and name.strip(), "Invalid server configuration")
        if "url" in server:
            check(server.get("type", "http") == "http" and https(server["url"]) and "command" not in server, "Invalid MCP URL")
            target = urlsplit(server["url"]).hostname
        else:
            check(server["command"].strip() and strings(server.get("args", [])), "Invalid stdio MCP")
            target = "stdio"
        for kind in ("env", "headers"):
            for key, val in server.get(kind, {}).items():
                if re.search("token|auth|key|password|secret", key, re.I):
                    check(not val or re.fullmatch(r"\$\{[A-Za-z_][A-Za-z_0-9]*\}", val), "Use an empty credential or variable")
        summary.append(f"{name}@{target}")
    return sorted(summary)


def manifest_summary(item, package):
    m = load(package[".kivio-plugin/plugin.json"])
    check(m.keys() <= {"$schema", "schemaVersion", "name", "version", "description", "metadata"} | COMPONENTS and
          type(m["schemaVersion"]) is int and m["schemaVersion"] == 1 and
          m["name"] == item["id"] and m["version"] == item["version"] == item["revision"], "Manifest/version mismatch")
    check(isinstance(m.get("metadata", {}), dict) and
          all(isinstance(m.get(k, ""), str) for k in ("$schema", "description")), "Invalid metadata")
    if item["channel"] == "community":
        check(m["metadata"]["author"].strip() and m["metadata"]["license"].strip(), "Community author and license required")
    defaults = {"skills": "./skills/", "commands": "./commands/", "agents": "./agents/",
                "hooks": "./hooks/hooks.json", "mcpServers": "./.mcp.json"}
    access = {}
    for kind, default in defaults.items():
        value = m.get(kind, default)
        paths = [value] if isinstance(value, str) else value
        check(strings(paths) and len(paths) == len(set(paths)), f"Invalid {kind} paths")
        for path in paths:
            rel = path[2:].removesuffix("/")
            check(path.startswith("./") and valid_path(rel), f"Unsafe {kind} path")
            if rel not in package and not any(f.startswith(rel + "/") for f in package):
                check(kind not in m, f"Missing {path}")
                continue
            access.setdefault(kind, []).append(path)
            if kind == "mcpServers":
                access.setdefault("servers", []).extend(mcp_summary(load(package[rel])))
            elif kind == "hooks":
                config = load(package[rel])
                check(isinstance(config.get("hooks"), dict) and config["hooks"], "Missing hook definitions")
                for event, groups in config["hooks"].items():
                    check(event in {"SessionStart", "UserPromptSubmit", "SubagentStart", "PreToolUse", "PostToolUse"}
                          and isinstance(groups, list) and groups, "Unsupported or empty hook event")
                    for group in groups:
                        handlers = group["hooks"]
                        check(isinstance(handlers, list) and handlers and all(
                            h["type"] == "command" and h["command"].strip() and strings(h.get("args", []))
                            for h in handlers), "Invalid hook command")
                access.setdefault("events", []).extend(sorted(config["hooks"]))
    check("./skills/" in access.get("skills", []) and
          re.search(rb"^name:\s*['\"]?setup['\"]?\s*$", package["skills/setup/SKILL.md"], re.M), "Missing setup Skill")
    return access


def validate(item, categories, files):
    key = item["id"]
    check(all(isinstance(item[k], str) and (item[k].strip() or k == "repository") for k in FIELDS), "Missing catalog fields")
    check(item["channel"] in {"official", "community"} and VERSION.fullmatch(item["version"]) and
          VERSION.fullmatch(item["minHostVersion"]), "Invalid channel or version")
    check(not item["repository"] or (valid_path(item["repository"]) and item["repository"].count("/") == 1), "Invalid repository")
    ids = item["categoryIds"]
    check(strings(ids) and ids and len(ids) == len(set(ids)) and set(ids) <= categories, "Invalid categories")
    icon = item["icon"]
    check(icon in {f"icons/{key}.png", f"icons/{key}.svg"} and icon in files, "Missing or invalid icon")
    allowed = FIELDS | {"categoryIds"}
    if key in LEGACY:
        check(item.keys() == allowed | {"skillId", "entry", "setup", "skills", "iconPath", "unpack"} and
              item["channel"] == "official" and item["version"] == "1.0.0" and
              item["unpack"] == "skills" and item["skills"] == [] and item["skillId"] == key and
              item["entry"] == f"{key}/SKILL.md" and item["setup"] == f"{key}-setup/SKILL.md" and
              re.fullmatch("[0-9a-f]{40}", item["revision"]), "Invalid legacy record")
        package = {item[field]: files[item[field]] for field in ("entry", "setup")}
        return package, {"legacy": True}
    check(item.keys() <= allowed | {"bundled", "official"} and item["bundled"] == f"bundled/{key}", "Unexpected fields or directory")
    if "official" in item:
        dependencies(item)
    prefix = item["bundled"] + "/"
    package = {name[len(prefix):]: data for name, data in files.items() if name.startswith(prefix)}
    return package, manifest_summary(item, package)


def catalog(files):
    source = load(files["catalog.json"])
    categories = set()
    for category in source["categories"]:
        key = category["id"]
        check(ID.fullmatch(key) and key not in categories and category["name"].strip(), "Invalid category")
        categories.add(key)
    records = {}
    used = {"catalog.json", "feishu-logo.svg", "wecom-logo.svg"}
    for item in source["plugins"]:
        key = item["id"]
        check(ID.fullmatch(key) and len(key) <= 64 and key not in records, "Invalid or duplicate plugin ID")
        try:
            package, access = validate(item, categories, files)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise ValueError(f"{key}: {e}") from e
        records[key] = (item, package, access)
        used.add(item["icon"])
        prefix = "" if key in LEGACY else item["bundled"] + "/"
        used.update(prefix + name for name in package)
    check(records and not files.keys() - used, f"Unlisted files: {sorted(files.keys() - used)[:3]}")
    return records


def compare(files, records, prior):
    changed = []
    if prior is not None:
        old = catalog(prior)
        check(not old.keys() - records.keys(), "Removing or renaming a published ID requires migration")
        for key, (item, package, access) in records.items():
            if key not in old:
                changed.append({"id": key, "review": "new", "access": access})
                continue
            prev, old_package, old_access = old[key]
            if prev == item and old_package == package and files[item["icon"]] == prior[prev["icon"]]:
                continue
            check(tuple(map(int, item["version"].split("."))) > tuple(map(int, prev["version"].split("."))),
                  f"{key}: changed plugin needs a higher version")
            reasons = []
            for field in ("official", "channel", "repository", "minHostVersion"):
                if prev.get(field) != item.get(field):
                    reasons.append(field)
            if access != old_access:
                reasons.append("components")
            for name in sorted(old_package.keys() | package.keys()):
                if name == ".kivio-plugin/plugin.json":
                    before = load(old_package[name])
                    after = load(package[name])
                    if before.get("metadata") != after.get("metadata"):
                        reasons.append("metadata")
                    continue
                if old_package.get(name) != package.get(name) and not name.endswith(".md"):
                    reasons.append(name)
            changed.append({"id": key, "review": "boundary" if reasons else "routine",
                            "reasons": reasons, "before": old_access, "access": access})
    return changed


def write_zip(path, entries):
    check(not path.is_symlink(), "Refusing output symlink")
    # STORE keeps the hash identical across Python/zlib builds. Fixed dates and modes.
    with zipfile.ZipFile(path, "w") as z:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(info, data)
    check(path.stat().st_size <= 32 * MiB, "ZIP exceeds 32 MiB")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(source, output, baseline=None):
    check(not output.resolve().is_relative_to(source.resolve()), "Output must be outside source")
    files = read_tree(source)
    records = catalog(files)
    # The comparison baseline may contain pre-registry Google links. Never ship them.
    for item, _, _ in records.values():
        for binary in item.get("official", {}).get("binaries", []):
            for asset in binary["platforms"].values():
                check(asset.get("sha256") or asset.get("checksumUrl"),
                      f"{item['id']}: binary requires a digest or vendor checksum")
    changes = compare(files, records, read_tree(baseline) if baseline else None)
    check(not output.is_symlink() and not (output / "packages").is_symlink() and
          not (output / "report.json").is_symlink(), "Refusing output symlink")
    output.mkdir(parents=True, exist_ok=True)
    packages = output / "packages"
    packages.mkdir(exist_ok=True)
    report = {"changes": changes, "baseline": baseline is not None, "plugins": []}
    for key, (item, package, access) in sorted(records.items()):
        name = f'{key}-{item["version"]}.zip'
        digest = write_zip(packages / name, package)
        report["plugins"].append({"id": key, "version": item["version"], "channel": item["channel"],
                                  "file": "packages/" + name, "sha256": digest, "access": access})
    report["sha256"] = write_zip(output / "catalog.zip", files)
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("plugins"))
    parser.add_argument("--output", type=Path, default=Path("dist"))
    parser.add_argument("--baseline", type=Path, help="Previous approved plugins/ directory")
    args = parser.parse_args()
    try:
        report = build(args.source, args.output, args.baseline)
    except (AttributeError, TypeError, KeyError, OSError, ValueError) as e:
        parser.error(str(e))
    print(f'{len(report["plugins"])} plugins, catalog.zip SHA-256 {report["sha256"]}')
    if report["baseline"]:
        print(json.dumps(report["changes"], indent=2))
