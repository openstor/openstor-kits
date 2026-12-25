#!/usr/bin/env python3
"""Exercise repository-local coverage thresholds and report generation."""

# Copyright 2026 OpenStor contributors.
# SPDX-License-Identifier: Apache-2.0

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[2]
CHECK_COVERAGE = REPO / "scripts" / "check-coverage.py"
CHECK_REPORTS = REPO / "scripts" / "check-reports.sh"

# Hand-derived floors: slightly below measured GOWORK=off race profile coverage
# on Linux/amd64 (crc64nvme 100.0, highwayhash 100.0, sha256-simd 98.34,
# sio 86.43 including cmd/ncrypt); md5-simd floor allows AVX2-only CI
# runners where AVX512 paths are not exercised (~86.8%).
MINIMUMS = {
    "crc64nvme": 98.0,
    "highwayhash": 98.0,
    "md5-simd": 85.0,
    "sha256-simd": 96.0,
    "sio": 84.0,
}


def write_profile(path, covered, uncovered):
    lines = ["mode: atomic"]
    line = 1
    if covered:
        lines.append(f"example.com/pkg/file.go:{line}.1,{line}.10 {covered} 1")
        line += 1
    if uncovered:
        lines.append(f"example.com/pkg/file.go:{line}.1,{line}.10 {uncovered} 0")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class CoverageThresholdTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="openstor-coverage-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def run_checker(self, module, profile):
        return subprocess.run(
            [sys.executable, str(CHECK_COVERAGE), module, str(profile)],
            capture_output=True, text=True,
        )

    def test_each_module_minimum_is_enforced_at_its_boundary(self):
        for module, minimum in MINIMUMS.items():
            with self.subTest(module=module):
                profile = self.root / f"{module}-pass.out"
                covered = int(round(minimum * 10))
                write_profile(profile, covered, 1000 - covered)
                result = self.run_checker(module, profile)
                self.assertEqual(result.returncode, 0, result.stderr)
                summary = json.loads((self.root / "coverage-summary.json").read_text())
                self.assertEqual(summary["module"], module)
                self.assertEqual(summary["status"], "pass")
                self.assertEqual(summary["minimum_percent"], minimum)
                self.assertAlmostEqual(summary["coverage_percent"], minimum, places=2)
                report = (self.root / "coverage-report.md").read_text()
                self.assertIn(module, report)

                failing = self.root / f"{module}-fail.out"
                uncovered = 1000 - covered + 1
                write_profile(failing, 1000 - uncovered, uncovered)
                result = self.run_checker(module, failing)
                self.assertNotEqual(result.returncode, 0, f"{module} accepted below-minimum profile")
                summary = json.loads((self.root / "coverage-summary.json").read_text())
                self.assertEqual(summary["status"], "fail")

    def test_zero_statement_boundary_blocks_are_ignored_like_go_tool_cover(self):
        # go tool cover emits boundary blocks with NumStmt == 0 and nonzero
        # execution counts; they contribute 0 to both covered and total.
        profile = self.root / "with-zero-blocks.out"
        profile.write_text(
            "mode: atomic\n"
            "example.com/pkg/file.go:1.1,1.10 99 5\n"
            "example.com/pkg/file.go:2.1,2.5 0 999\n"
            "example.com/pkg/file.go:3.1,3.10 1 0\n",
            encoding="utf-8",
        )
        result = self.run_checker("crc64nvme", profile)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads((self.root / "coverage-summary.json").read_text())
        self.assertEqual(summary["covered_statements"], 99)
        self.assertEqual(summary["total_statements"], 100)
        self.assertEqual(summary["coverage_percent"], 99.0)

    def test_simdjson_and_unknown_modules_are_rejected(self):
        profile = self.root / "full.out"
        write_profile(profile, 100, 0)
        for module in ("simdjson-go", "unknown", ""):
            with self.subTest(module=module):
                result = self.run_checker(module, profile)
                self.assertEqual(result.returncode, 2, result.stderr)

    def test_malformed_or_missing_profiles_fail_closed(self):
        missing = self.root / "missing.out"
        self.assertNotEqual(self.run_checker("sio", missing).returncode, 0)

        bad_cases = {
            "empty": "",
            "no-mode": "example.com/pkg/file.go:1.1,2.1 1 1\n",
            "bad-line": "mode: atomic\nnot a profile line\n",
            "zero-statements": "mode: atomic\nexample.com/pkg/file.go:1.1,2.1 0 1\n",
        }
        for name, content in bad_cases.items():
            with self.subTest(case=name):
                profile = self.root / f"{name}.out"
                profile.write_text(content, encoding="utf-8")
                self.assertNotEqual(self.run_checker("sio", profile).returncode, 0)

    def test_check_reports_coverage_gates_on_threshold_not_stub_exit(self):
        (self.root / "crc64nvme").mkdir()
        tools = self.root / "bin"
        tools.mkdir()
        go = tools / "go"
        go.write_text(
            f"#!{sys.executable}\n"
            "import os, sys\n"
            "args = sys.argv[1:]\n"
            "if args[0] == 'version':\n"
            "    print('go version go1.27.5 linux/amd64')\n"
            "elif args[0] == 'env':\n"
            "    print('{}')\n"
            "elif args[0] == 'test':\n"
            "    profile = next(a.split('=', 1)[1] for a in args if a.startswith('-coverprofile='))\n"
            "    covered = int(os.environ['MOCK_COVERED'])\n"
            "    with open(profile, 'w') as f:\n"
            "        f.write('mode: atomic\\n')\n"
            "        f.write(f'crc64nvme.go:1.1,2.1 {covered} 1\\n')\n"
            "        remaining = 1000 - covered\n"
            "        if remaining > 0:\n"
            "            f.write(f'crc64nvme.go:3.1,4.1 {remaining} 0\\n')\n"
            "    print('ok example/crc64nvme 0.1s')\n"
            "elif args[:2] == ['tool', 'cover']:\n"
            "    print('total:\\t(statements)\\t100.0%')\n"
            "else:\n"
            "    sys.exit(2)\n",
            encoding="utf-8",
        )
        go.chmod(0o755)
        git = tools / "git"
        git.write_text("#!/bin/sh\nprintf '%040d\\n' 0\n", encoding="utf-8")
        git.chmod(0o755)

        def run(covered):
            output = self.root / f"coverage-{covered}"
            return subprocess.run(
                ["bash", str(CHECK_REPORTS), "coverage", "crc64nvme", str(output), str(self.root)],
                env={**os.environ, "PATH": str(tools) + os.pathsep + os.environ["PATH"],
                     "MOCK_COVERED": str(covered)},
                capture_output=True, text=True,
            ), output

        low_result, low_output = run(500)
        self.assertNotEqual(low_result.returncode, 0, "50% coverage must fail the crc64nvme gate")

        high_result, high_output = run(1000)
        self.assertEqual(high_result.returncode, 0, high_result.stderr)
        self.assertTrue((high_output / "coverage.out").is_file())
        self.assertTrue((high_output / "coverage.txt").is_file())
        self.assertTrue((high_output / "coverage-summary.json").is_file())
        self.assertTrue((high_output / "coverage-report.md").is_file())


if __name__ == "__main__":
    unittest.main()
