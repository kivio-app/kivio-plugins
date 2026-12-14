import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build
from create import create


def write(path, obj):
    path.write_text(json.dumps(obj), encoding="utf8")


class Registry(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.source = self.path / "plugins"
        self.source.mkdir()
        (self.source / "icons").mkdir()
        self.cat = self.source / "catalog.json"
        write(self.cat, {"categories": [{"id": "productivity", "name": "Productivity"}], "plugins": []})
        self.plugin = create(self.source, "my-plugin", "Developer")
        self.manifest = self.plugin / ".kivio-plugin/plugin.json"
        self.setup = self.plugin / "skills/setup/SKILL.md"
        self.output = self.path / "output"

    def change(self, **fields):
        index = build.load(self.cat.read_bytes())
        index["plugins"][0].update(fields)
        write(self.cat, index)

    def check_invalid(self, regex):
        with self.assertRaisesRegex(ValueError, regex):
            build.build(self.source, self.output)
        self.assertFalse((self.output / "catalog.zip").exists())

    def test_full_catalog_and_reproducibility(self):
        source = ROOT / "plugins"
        a = build.build(source, self.output)
        b = build.build(source, self.path / "repeat", source)
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertEqual(a["plugins"], b["plugins"])
        self.assertEqual(b["changes"], [])
        with zipfile.ZipFile(self.output / "catalog.zip") as archive:
            self.assertEqual(sorted(archive.namelist()), sorted(build.read_tree(source)))
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(json.loads(archive.read("catalog.json"))["plugins"]), len(a["plugins"]))
        for record in a["plugins"]:
            path = self.output / record["file"]
            self.assertEqual(record["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            if record["id"] not in build.LEGACY:
                with zipfile.ZipFile(path) as archive:
                    self.assertEqual(record["id"], json.loads(archive.read(".kivio-plugin/plugin.json"))["name"])
                    self.assertIn("skills/setup/SKILL.md", archive.namelist())

    def test_new_community_plugin_and_review(self):
        create(self.source, "sample", "Author")
        report = build.build(self.source, self.output)
        self.assertEqual([p["channel"] for p in report["plugins"]], ["community"] * 2)
        before = self.path / "before"
        shutil.copytree(self.source, before)
        self.setup.write_text(self.setup.read_text() + "Additional notes.")
        with self.assertRaisesRegex(ValueError, "higher version"):
            build.build(self.source, self.output, before)
        self.change(version="1.0.1", revision="1.0.1")
        write(self.manifest, {**build.load(self.manifest.read_bytes()), "version": "1.0.1"})
        report = build.build(self.source, self.output, before)
        self.assertEqual(report["changes"][0]["review"], "routine")
        write(self.plugin / ".mcp.json", {"mcpServers": {"demo": {"url": "https://example.org/mcp"}}})
        report = build.build(self.source, self.output, before)
        self.assertEqual(report["changes"][0]["review"], "boundary")
        self.assertEqual(report["changes"][0]["access"]["servers"], ["demo@example.org"])

    def test_plugin_removal_requires_migration(self):
        before = self.path / "before"
        shutil.copytree(self.source, before)
        create(before, "demo", "Author")
        with self.assertRaisesRegex(ValueError, "migration"):
            build.build(self.source, self.output, before)

    def test_mismatched_versions(self):
        self.change(version="2.0.0")
        self.check_invalid("mismatch")

    def test_unknown_manifest_keys_and_paths(self):
        m = build.load(self.manifest.read_bytes())
        for fields in [{"unknown":True}, {"skills":["./../skills"]}, {"commands":["./missing/"]},
                       {"mcpServers": {"cmd": {}}}, {"$schema": 42}, {"schemaVersion": True}]:
            with self.subTest(fields=fields):
                write(self.manifest, {**m, **fields})
                self.check_invalid("my-plugin")

    def test_bad_ids_and_duplicate_keys(self):
        for name in ["a/../b", "a--b", "a/b", "Demo", "0" * 65]:
            with self.assertRaises(ValueError):
                create(self.source, name, "Author")
        self.cat.write_text('{"plugins":[],"plugins":[]}')
        self.check_invalid("Duplicate JSON property")

    def test_unpinned_google_binary_only_allowed_as_historical_baseline(self):
        source = self.path / "release"
        shutil.copytree(ROOT / "plugins", source)
        catalog = source / "catalog.json"
        index = build.load(catalog.read_bytes())
        google = next(item for item in index["plugins"] if item["id"] == "google-workspace")
        del google["official"]["binaries"][0]["platforms"]["linux-x86_64"]["sha256"]
        write(catalog, index)
        build.catalog(build.read_tree(source))
        with self.assertRaisesRegex(ValueError, "binary requires a digest"):
            build.build(source, self.output)

    def test_duplicate_plugin_ids(self):
        index = build.load(self.cat.read_bytes())
        index["plugins"] *= 2
        write(self.cat, index)
        self.check_invalid("duplicate plugin ID")

    def test_sensitive_fields_and_invalid_hooks(self):
        self.change(official={"npm": []})
        self.check_invalid("Restricted")
        self.change(channel="official", official={"npm": [{"name":"demo", "bins":["demo"], "version":"latest"}]})
        self.check_invalid("unpinned")
        self.change(official={"npm": [{"name":"demo", "bins":["demo"], "version":"1.0.0"}]})
        command = self.plugin / ".mcp.json"
        write(command, {"demo":{"url":"https://example.org/mcp", "headers":{"Authorization":"fake-value"}}})
        self.check_invalid("credential")
        command.unlink()
        hooks = self.plugin / "hooks"
        hooks.mkdir()
        write(hooks / "hooks.json", {"hooks":{"Bogus":[{}]}})
        self.check_invalid("hook")

    def test_symlinks_and_case_collisions(self):
        link = self.plugin / "proxy"
        link.symlink_to(self.setup)
        self.check_invalid("Symlink")
        link.unlink()
        for name in ("File.md", "file.md"):
            (self.plugin / name).touch()
        if len(list(self.plugin.glob("*ile.md"))) == 2:
            self.check_invalid("duplicate path")

    def test_size_limits_and_secrets(self):
        with self.setup.open("wb") as stream:
            stream.truncate(8 * build.MiB + 1)
        self.check_invalid("Resource limit")
        self.setup.write_text("-----BEGIN " + "PRIVATE KEY-----")
        self.check_invalid("secret")

    def test_mandatory_setup(self):
        self.setup.write_text("# Setup")
        self.check_invalid("setup")

    def test_does_not_package_stray_files(self):
        (self.source / "temp.txt").touch()
        self.check_invalid("Unlisted")


if __name__ == "__main__":
    unittest.main()
