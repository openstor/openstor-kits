#!/usr/bin/env bash
# Copyright 2026 otterIO contributors.
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

if [[ $# != 1 ]]; then
  echo 'Usage: scripts/check-lint.sh module' >&2
  exit 2
fi
module=$1
case "$module" in
  highwayhash|sha256-simd|sio|crc64nvme|md5-simd|md5-simd/_gen) ;;
  *) echo "Unknown module: $module" >&2; exit 2 ;;
esac
repo_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
config="$repo_dir/.golangci.yml"
case "$module" in
  highwayhash|sio) config="$repo_dir/$module/.golangci.yml" ;;
esac
if [[ "$module" == md5-simd/_gen ]]; then
  module_dir="$repo_dir/md5-simd/_gen"
  pattern="./..."
else
  module_dir="$repo_dir"
  pattern="./$module/..."
fi
export GOWORK=off GOTOOLCHAIN=local
export GOFLAGS="${GOFLAGS:-} -mod=readonly"
cd "$module_dir"
printf 'Linting %s with %s\n' "$module" "${config#"$repo_dir"/}"
golangci-lint config verify --config "$config"
golangci-lint run --config "$config" --timeout 5m "$pattern"
if [[ "$module" == highwayhash ]]; then
  # goimports moved from a linter to a formatter in golangci-lint v2.
  # --diff prints the difference and exits nonzero, without modifying files.
  golangci-lint fmt --config "$config" --diff "$pattern"
fi
