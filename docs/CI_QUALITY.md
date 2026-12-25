# Formatting, static checks, and CI versions

The root `quality.yml` contains repository policy checks and package-scoped quality jobs for the five packages of the root module plus the nested `md5-simd/_gen` generator module. Each entry checks formatting of its Go files (`gofmt -l`), `go vet` for its package scope, module paths/dependencies (`scripts/check-modules.sh verify`), and `go mod tidy -diff`. The tidy check does not rewrite committed `go.mod`/`go.sum` files. Steps use `always()` to collect subsequent results within an entry so multiple issues can be fixed together.

Formatting includes generated Go files and files under different build tags. Package jobs format their package directory; `md5-simd` formatting excludes `md5-simd/_gen` because `check-quality.py` skips nested module directories and `_gen` has its own quality matrix entry.

Coverage thresholds are enforced separately by `scripts/check-coverage.py` through `scripts/check-reports.sh coverage` and `.github/workflows/coverage.yml`. See [CI reports](CI_REPORTS.md) for the per-package floors and artifacts. `scripts/check-modules.sh` also enforces the root module with five packages plus one auxiliary nested generator module (`go.mod` and `md5-simd/_gen/go.mod`), matching `go 1.27.5` directives, zero `replace` requirements, and per-package license files.

```sh
python3 scripts/check-quality.py format md5-simd
python3 scripts/check-quality.py format md5-simd/_gen
python3 scripts/check-quality.py vet sha256-simd
python3 scripts/check-quality.py tidy md5-simd/_gen
python3 -m venv /tmp/openstor-ci-python
/tmp/openstor-ci-python/bin/python -m pip install "PyYAML==$(python3 scripts/ci-tool-version.py PyYAML)"
/tmp/openstor-ci-python/bin/python scripts/verify-ci-config.py
/tmp/openstor-ci-python/bin/python -m unittest discover -s scripts/tests -p 'test_*.py'
GOBIN=/tmp/openstor-ci-bin bash scripts/install-ci-tool.sh actionlint
/tmp/openstor-ci-bin/actionlint
```

`.github/ci-tools.json` pins Actions, govulncheck, golangci-lint, actionlint, benchstat, Trivy, and PyYAML. The product Go version comes from the root `go.mod` (Go 1.27.5). Action `uses` references require exact release tags or full 40-character commit SHAs recorded in the manifest; `verify-ci-config.py` checks consistency with the manifest, requires one CodeQL version throughout, and rejects legacy report-action owners outright.

`.github/actions/setup-ci-tool` caches executables separately per tool. Cache keys include the pinned tool version, Go version, runner platform/architecture, cgo and instruction-set settings, and manifest/installer contents, without fallback across versions. Before reuse, the installer reads Go build metadata and checks package path, version, compiler, and target settings. A mismatch causes reinstallation and another check. Cache misses install the pinned version into an isolated `GOBIN` outside library modules; caching does not change module selection, check scope, or required gates.

When changing tools, update the manifest and literal workflow references together, then run actionlint and version validation. actionlint is pinned and uses its built-in shellcheck integration on Linux runners to check expressions, dependencies, matrices, action inputs, and shell commands.

Version validation uses pinned PyYAML's SafeLoader to inspect actual workflow job/step `uses` nodes and composite-action steps. It supports `uses :`, quoted keys, flow mappings, folded scalars, and anchors/aliases. It does not depend on line formatting or treat strings in `run` or environment variables as actions. Go/CLI tool queries must specify full versions; floating queries such as `v1` or `v1.2` are rejected. The Python parser version is also included in the shared manifest and checked.

Historical context (dated 2026-10-09, retained for provenance): early module vetting on Linux AMD64 corrected generated MD5 assembly that wrote to BP by regenerating with pinned Avo v0.6.0 and formatting generated Go files. That history does not change current Go 1.27.5 requirements or the single-module layout.
