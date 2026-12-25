#!/usr/bin/env python3
"""Enforce per-module statement coverage thresholds and write local reports."""

# Copyright 2026 OpenStor contributors.
# SPDX-License-Identifier: Apache-2.0

import json
import math
from pathlib import Path
import re
import sys


# Statement-weighted floors over all blocks in the coverprofile for ./...,
# measured with GOWORK=off, -race and -covermode=atomic on Go 1.27.5 linux/amd64.
# md5-simd coverage depends on CPU features: AVX512-capable hosts report ~95.9%
# while GitHub ubuntu-latest runners without AVX512 report ~86.8%. Its floor is
# set below that portable CI baseline; the other floors match local baselines:
# crc64nvme 100.0%, highwayhash 100.0%, sha256-simd 98.34%, sio (including
# cmd/ncrypt) 86.43%.
# (go tool cover -func reports slightly different totals because it sums only
# statements matched to AST functions.)
THRESHOLDS = {
    "crc64nvme": 98.0,
    "highwayhash": 98.0,
    "md5-simd": 85.0,
    "sha256-simd": 96.0,
    "sio": 84.0,
}

BLOCK = re.compile(r"(.+):(\d+)\.(\d+),(\d+)\.(\d+) (\d+) (\d+)")
MODES = {"set", "count", "atomic"}


def parse_profile(path):
    with path.open(encoding="utf-8") as stream:
        lines = [line.strip() for line in stream if line.strip()]
    if not lines or not lines[0].startswith("mode: "):
        raise ValueError("coverage profile is missing a mode header")
    if lines[0][len("mode: "):] not in MODES:
        raise ValueError(f"unsupported coverage mode: {lines[0]}")

    covered = 0
    total = 0
    blocks = 0
    for line in lines[1:]:
        match = BLOCK.fullmatch(line)
        if not match:
            raise ValueError(f"malformed coverage profile line: {line!r}")
        num_stmt = int(match.group(6))
        count = int(match.group(7))
        # go tool cover emits boundary blocks with num_stmt == 0; they add 0 to
        # both covered and total. Only negative counts are malformed.
        if num_stmt < 0:
            raise ValueError(f"negative statement count in line: {line!r}")
        blocks += 1
        total += num_stmt
        if count > 0:
            covered += num_stmt
    if blocks == 0 or total <= 0:
        raise ValueError("coverage profile contains no statement blocks")
    percent = 100.0 * covered / total
    if not math.isfinite(percent):
        raise ValueError("coverage percentage is not finite")
    return covered, total, round(percent, 4)


def write_reports(directory, summary):
    summary_path = directory / "coverage-summary.json"
    report_path = directory / "coverage-report.md"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    lines = [
        f"# Coverage report: {summary['module']}",
        "",
        f"- Covered statements: {summary.get('covered_statements', 0)} of {summary.get('total_statements', 0)}",
        f"- Total coverage: {summary['coverage_percent']:.2f}%",
        f"- Minimum required: {summary['minimum_percent']:.2f}%",
        f"- Status: {summary['status']}",
    ]
    if "error" in summary:
        lines.append(f"- Error: {summary['error']}")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) != 3:
        print("Usage: scripts/check-coverage.py MODULE PROFILE", file=sys.stderr)
        return 2
    module, profile_arg = sys.argv[1], sys.argv[2]
    if module not in THRESHOLDS:
        print(f"Unknown coverage module: {module}", file=sys.stderr)
        return 2

    profile = Path(profile_arg)
    minimum = THRESHOLDS[module]
    try:
        covered, total, percent = parse_profile(profile)
    except (OSError, UnicodeError, ValueError) as error:
        summary = {
            "module": module,
            "coverage_percent": 0.0,
            "minimum_percent": minimum,
            "status": "fail",
            "error": str(error),
        }
        write_reports(profile.parent, summary)
        print(f"Coverage check failed for {module}: {error}", file=sys.stderr)
        return 1

    passed = percent >= minimum
    summary = {
        "module": module,
        "covered_statements": covered,
        "total_statements": total,
        "coverage_percent": round(percent, 2),
        "minimum_percent": minimum,
        "status": "pass" if passed else "fail",
    }
    write_reports(profile.parent, summary)
    print(f"{module}: coverage {percent:.2f}% (minimum {minimum:.2f}%) -> {summary['status']}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
