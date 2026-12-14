"""Generate a working local Skill package in a registry checkout."""
import argparse
import json
from pathlib import Path
import shutil

from build import ID, check

ROOT = Path(__file__).resolve().parents[1]


def create(source, name, author):
    check(ID.fullmatch(name) and len(name) <= 64, "Use lowercase words separated by hyphens")
    check(author.strip(), "Author required")
    index = source / "catalog.json"
    catalog = json.loads(index.read_text(encoding="utf8"))
    icon = source / f"icons/{name}.svg"
    package = source / "bundled" / name
    check(not package.exists() and not icon.exists() and
          all(item["id"] != name for item in catalog["plugins"]), "Plugin already exists")
    shutil.copytree(ROOT / "templates/basic", package)
    shutil.copyfile(ROOT / "templates/basic-icon.svg", icon)
    path = package / ".kivio-plugin/plugin.json"
    manifest = json.loads(path.read_text(encoding="utf8"))
    manifest["name"] = name
    manifest["metadata"]["author"] = author
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    catalog["plugins"].append({
        "id": name, "channel": "community", "name": name, "summary": manifest["description"],
        "version": manifest["version"], "minHostVersion": "4.0.7", "revision": manifest["version"],
        "welcome": "把会议记录发给我，我来提取决定和待办。", "inputHint": "粘贴会议记录",
        "startPrompt": f"使用 {name}:summarize，整理以下会议记录。",
        "icon": f"icons/{name}.svg", "categoryIds": ["productivity"],
        "bundled": "bundled/" + name, "repository": "",
    })
    index.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return package


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--author", required=True)
    args = parser.parse_args()
    try:
        print(create(ROOT / "plugins", args.name, args.author))
    except ValueError as error:
        parser.error(str(error))
