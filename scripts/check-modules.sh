#!/usr/bin/env bash
# Copyright 2026 otterIO contributors.
# SPDX-License-Identifier: Apache-2.0
# Check each module in isolation without a repository workspace.
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: scripts/check-modules.sh [layout|verify|test|short|race|race-short|noasm|cross|tools|architectures] [module ...]

  layout  Check all go.mod directories, matching Go directives and license files.
  verify  Check module paths, dependency graphs and cached sums (including tools).
  test    Run the original tests on the host platform (default).
  short   Run upstream short tests (including native Linux/386 checks).
  race    Run the original tests with the race detector on the host platform.
  race-short  Preserve upstream -cpu=1,4 -short race tests for CRC.
  noasm   Test portable implementations where supplied by upstream.
  cross   Build packages and test binaries for linux/arm64; do not run them.
  tools   Generate and compile MD5 assembly in isolation.
  architectures  Run SHA256 upstream build checks for all Go targets/tags.

With no module arguments, test all five release modules. verify also checks
md5-simd/_gen; tools selects only md5-simd/_gen. Every mode checks that the
complete module inventory and five-module workspace match the lists in this
script. Module files are read-only; Go may download dependencies and write its
normal module/build caches.
All selected modules are checked, then a summary and combined exit status are
reported. One failure does not suppress checks of the remaining modules.
Set CROSS_GOOS and CROSS_GOARCH to override the cross-compilation target.
Set TEST_TIMEOUT to override the per-package test timeout (default: 10m).
USAGE
}

mode=${1:-test}
if [[ $# -gt 0 ]]; then
  shift
fi
case "$mode" in
  layout|verify|test|short|race|race-short|noasm|cross|tools|architectures) ;;
  -h|--help|help) usage; exit 0 ;;
  *) usage >&2; exit 2 ;;
esac

repo_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
release_modules=(highwayhash sha256-simd sio crc64nvme md5-simd)
module_directory() {
  case "$1" in
    md5-simd/_gen) printf '%s\n' "$repo_dir/md5-simd/_gen" ;;
    *) printf '%s\n' "$repo_dir" ;;
  esac
}
module_pattern() {
  case "$1" in
    md5-simd/_gen) printf '%s\n' './...' ;;
    *) printf '%s\n' "./$1/..." ;;
  esac
}
# Retain upstream tooling as a nested module, but do not publish it as a library.
# Runtime modules use no local replaces.
auxiliary_modules=(md5-simd/_gen)
modules=("${release_modules[@]}")
if [[ "$mode" == verify ]]; then
  modules+=("${auxiliary_modules[@]}")
elif [[ "$mode" == tools ]]; then
  modules=("${auxiliary_modules[@]}")
fi
if [[ $# -gt 0 ]]; then
  modules=("$@")
fi

export GOWORK=off
export GOTOOLCHAIN=local
export GOFLAGS="${GOFLAGS:-} -mod=readonly"
test_timeout=${TEST_TIMEOUT:-10m}
host_os=$(go env GOHOSTOS)
host_arch=$(go env GOHOSTARCH)

if [[ "$mode" == test || "$mode" == short || "$mode" == race || "$mode" == race-short || "$mode" == noasm || "$mode" == tools ]]; then
  if [[ $(go env GOOS) != "$host_os" || $(go env GOARCH) != "$host_arch" ]]; then
    echo "Native test modes require GOOS/GOARCH to match the host. Use cross for compilation." >&2
    exit 2
  fi
fi

scratch_dir=$(mktemp -d "${TMPDIR:-/tmp}/openstor-kits-check.XXXXXX")
trap 'rm -rf "$scratch_dir"' EXIT

require_file() {
  if [[ ! -s "$1" ]]; then
    echo "Required file is missing or empty: $1" >&2
    exit 1
  fi
}

check_layout() {
  local expected_go actual_module inventory module module_dir
  if [[ -e "$repo_dir/go.work" || -e "$repo_dir/go.work.sum" ]]; then
    echo "Repository-level Go workspace files are not tracked; test each package with GOWORK=off." >&2
    exit 1
  fi
  inventory=$(
    find "$repo_dir" -type d \( -name .git -o -name .agents -o -name .codex \) -prune -o -type f -name go.mod -print |
      while IFS= read -r module_file; do
        printf '%s\n' "${module_file#"$repo_dir"/}"
      done | LC_ALL=C sort
  )
  if [[ "$inventory" != $'go.mod\nmd5-simd/_gen/go.mod' ]]; then
    echo "go.mod inventory must contain only the root module and md5-simd/_gen." >&2
    printf 'Discovered:\n%s\n' "$inventory" >&2
    exit 1
  fi
  expected_go=$(cd "$repo_dir" && go mod edit -json | awk -F '"' '/"Go":/ {print $4}')
  actual_module=$(cd "$repo_dir" && go mod edit -json | awk -F '"' '/"Path":/ {print $4; exit}')
  if [[ "$actual_module" != "github.com/openstor/openstor-kits" ]]; then
    echo "Root go.mod module path is $actual_module; expected github.com/openstor/openstor-kits." >&2
    exit 1
  fi
  module_go=$(cd "$repo_dir/md5-simd/_gen" && go mod edit -json | awk -F '"' '/"Go":/ {print $4}')
  if [[ "$module_go" != "$expected_go" ]]; then
    echo "md5-simd/_gen/go.mod uses Go $module_go; expected $expected_go." >&2
    exit 1
  fi
  for module in "${release_modules[@]}"; do
    if [[ ! -d "$repo_dir/$module" ]]; then
      echo "Missing package directory: $module" >&2
      exit 1
    fi
    require_file "$repo_dir/$module/LICENSE"
    require_file "$repo_dir/$module/NOTICE"
    case "$module" in
      sha256-simd|md5-simd)
        require_file "$repo_dir/$module/LICENSE.Golang"
        ;;
    esac
  done
  require_file "$repo_dir/sha256-simd/LICENSE.Intel"
  require_file "$repo_dir/md5-simd/LICENSE.Igneous"
  echo "Layout verified: one root Go module with five packages, one auxiliary generator module, Go $expected_go and per-package license materials."
}

validate_module() {
  local module=$1
  case "$module" in
    highwayhash|sha256-simd|sio|crc64nvme|md5-simd) ;;
    md5-simd/_gen)
      if [[ "$mode" != verify && "$mode" != tools ]]; then
        echo "Auxiliary module $module is available only in verify/tools modes." >&2
        exit 2
      fi
      ;;
    *) echo "Unknown module: $module" >&2; exit 2 ;;
  esac
}

run_module() {
    local module=$1
    local module_dir pattern
    module_dir=$(module_directory "$module")
    pattern=$(module_pattern "$module")
    cd "$module_dir"
    echo "[$mode] $module ($host_os/$host_arch, $(go env GOVERSION), GOWORK=off)"
    case "$mode" in
      verify)
        if [[ "$module" == md5-simd/_gen ]]; then
          expected_path="github.com/openstor/openstor-kits/md5-simd/_gen"
        else
          expected_path="github.com/openstor/openstor-kits"
        fi
        actual_path=$(go list -m -f '{{.Path}}')
        if [[ "$actual_path" != "$expected_path" ]]; then
          echo "Expected module $expected_path, found $actual_path" >&2
          exit 1
        fi
        go list -deps -test "$pattern" > /dev/null
        go mod verify
        ;;
      tools)
        go test -count=1 -timeout="$test_timeout" ./...
        generated_dir="$scratch_dir/generated-md5"
        mkdir -p "$generated_dir"
        go run gen.go -out "$generated_dir/md5block_amd64.s" \
          -stubs "$generated_dir/md5block_amd64.go" -pkg md5simd
        # Compile the actual output in isolation: generating files alone
        # would not prove that Go accepts both stubs and assembly.
        printf 'module example.com/openstor-generated-md5\n\ngo %s\n' "$(go env GOVERSION | sed 's/^go//')" > "$generated_dir/go.mod"
        (cd "$generated_dir" && GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go test ./...)
        ;;
      test)
        go test -count=1 -timeout="$test_timeout" "$pattern"
        ;;
      short)
        go test -short -count=1 -timeout="$test_timeout" "$pattern"
        ;;
      race)
        CGO_ENABLED=1 go test -race -count=1 -timeout="$test_timeout" "$pattern"
        ;;
      race-short)
        case "$module" in
          crc64nvme) ;;
          *) echo "race-short is reserved for upstream crc64nvme checks." >&2; exit 2 ;;
        esac
        CGO_ENABLED=1 go test -cpu=1,4 -short -race -count=1 -timeout="$test_timeout" "$pattern"
        ;;
      noasm)
        case "$module" in
          highwayhash|sha256-simd|crc64nvme|md5-simd)
            go test -tags=noasm -count=1 -timeout="$test_timeout" "$pattern"
            ;;
          sio)
            echo "Skipping noasm: upstream does not define this build tag; covered by native tests."
            ;;
        esac
        ;;
      architectures)
        if [[ "$module" != sha256-simd ]]; then
          echo "architectures uses sha256-simd's upstream platform/tag build script." >&2
          exit 2
        fi
        (cd "$repo_dir/sha256-simd" && CGO_ENABLED=0 sh ./test-architectures.sh)
        ;;
      cross)
        target_os=${CROSS_GOOS:-linux}
        target_arch=${CROSS_GOARCH:-arm64}
        echo "Compile only: $target_os/$target_arch. No target tests are executed."
        export GOOS="$target_os" GOARCH="$target_arch" CGO_ENABLED=0
        go build "$pattern"
        packages=$(go list "$pattern")
        mkdir -p "$scratch_dir/$module"
        index=0
        for package in $packages; do
          index=$((index + 1))
          go test -c -o "$scratch_dir/$module/$index.test" "$package"
        done
        ;;
    esac
}

# A fresh Bash process keeps errexit active inside every module. Calling a
# function/subshell from an if/! condition would disable errexit in its body,
# potentially hiding failed commands followed by successful commands.
if [[ "${OPENSTOR_CHECK_MODULE_CHILD:-0}" == 1 ]]; then
  if [[ "${#modules[@]}" != 1 ]]; then
    echo "Internal module runner requires exactly one module." >&2
    exit 2
  fi
  validate_module "${modules[0]}"
  run_module "${modules[0]}"
  exit 0
fi

check_layout
if [[ "$mode" == layout ]]; then
  exit 0
fi
for module in "${modules[@]}"; do
  validate_module "$module"
done

failed_modules=()
results=()
for module in "${modules[@]}"; do
  set +e
  OPENSTOR_CHECK_MODULE_CHILD=1 bash "$repo_dir/scripts/check-modules.sh" "$mode" "$module"
  status=$?
  set -e
  if [[ "$status" == 0 ]]; then
    results+=("$module: PASS")
  else
    results+=("$module: FAIL (exit $status)")
    failed_modules+=("$module")
  fi
done
printf '\n[%s] module results:\n' "$mode"
printf '  %s\n' "${results[@]}"
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  summary_path=$GITHUB_STEP_SUMMARY
  if command -v cygpath >/dev/null 2>&1; then
    summary_path=$(cygpath -u "$summary_path")
  fi
  {
    printf '### %s (%s/%s)\n\n' "$mode" "$host_os" "$host_arch"
    printf -- '- %s\n' "${results[@]}"
    printf '\n'
  } >> "$summary_path"
fi
if [[ "${#failed_modules[@]}" != 0 ]]; then
  printf 'Failed modules: %s\n' "${failed_modules[*]}" >&2
  exit 1
fi
