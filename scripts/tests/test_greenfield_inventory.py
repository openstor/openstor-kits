#!/usr/bin/env python3
"""Verify the OpenStor greenfield kits module and CI action inventory."""

import json
from pathlib import Path
import re
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_PACKAGES = ("crc64nvme", "highwayhash", "md5-simd", "sha256-simd", "sio")
EXPECTED_GO_MODS = {
    ".": "github.com/openstor/openstor-kits",
    "md5-simd/_gen": "github.com/openstor/openstor-kits/md5-simd/_gen",
}
BANNED_ACTIONS = (
    "soulteary/" + "go-test-report-action",
    "soulteary/" + "goreportcard-action",
)


class GreenfieldInventoryTests(unittest.TestCase):
    def test_no_repository_go_work_is_tracked(self):
        for name in ("go.work", "go.work.sum"):
            self.assertFalse((ROOT / name).exists(), f"{name} must not be tracked")
        tracked = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "go.work", "go.work.sum"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        self.assertEqual(tracked, "", "go.work files must not be tracked")

    def test_root_and_generator_go_mod_files_with_expected_paths_and_go_version(self):
        actual_files = sorted(
            path.relative_to(ROOT).as_posix()
            for path in ROOT.rglob("go.mod")
            if ".git" not in path.relative_to(ROOT).parts
        )
        expected_files = sorted(
            "go.mod" if directory == "." else f"{directory}/go.mod"
            for directory in EXPECTED_GO_MODS
        )
        self.assertEqual(actual_files, expected_files)
        for package in PUBLIC_PACKAGES:
            self.assertTrue((ROOT / package).is_dir(), f"missing package directory: {package}")
            self.assertFalse((ROOT / package / "go.mod").exists(), f"unexpected nested module: {package}")

        for directory, module_path in sorted(EXPECTED_GO_MODS.items()):
            with self.subTest(module=directory):
                go_mod = ROOT / "go.mod" if directory == "." else ROOT / directory / "go.mod"
                result = subprocess.run(
                    ["go", "mod", "edit", "-json", str(go_mod)],
                    check=True, capture_output=True, text=True,
                )
                data = json.loads(result.stdout)
                self.assertEqual(data.get("Module", {}).get("Path"), module_path)
                self.assertEqual(data.get("Go"), "1.27.5")
                self.assertFalse(data.get("Replace"), f"{directory}/go.mod has replace directives")
                text = go_mod.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"(?m)^\s*replace\b", text))
                self.assertNotIn("github.com/soulteary/", text)

    def test_no_simdjson_directory_remains(self):
        self.assertFalse((ROOT / "simdjson-go").exists(), "simdjson-go directory still exists")
        found = [
            path.relative_to(ROOT).as_posix()
            for path in ROOT.rglob("*")
            if ".git" not in path.relative_to(ROOT).parts and path.name == "simdjson-go"
        ]
        self.assertEqual(found, [])

    def test_no_soulteary_report_actions_in_ci_or_scripts(self):
        offenders = []
        targets = []
        for directory in (ROOT / ".github", ROOT / "scripts"):
            targets.extend(path for path in directory.rglob("*") if path.is_file())
        for path in targets:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for action in BANNED_ACTIONS:
                if action in text:
                    offenders.append(f"{path.relative_to(ROOT)}: {action}")
        self.assertEqual(offenders, [])

    def test_go_sources_do_not_import_legacy_module_paths(self):
        offenders = []
        for path in ROOT.rglob("*.go"):
            if ".git" in path.relative_to(ROOT).parts:
                continue
            if "github.com/soulteary/otterio-kits" in path.read_text(encoding="utf-8"):
                offenders.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(sorted(offenders), [])


if __name__ == "__main__":
    unittest.main()
