# Package-scoped reports

Coverage, fuzzing, and performance have separate root workflows. A failing package entry or fuzz target does not cancel the other matrix entries. Each entry uploads its own logs, environment, and result files as CI artifacts, including failed jobs. The normal `Modules` workflow (`ci.yml`) remains the main correctness entry point.

All report generation uses repository-local scripts (`scripts/check-reports.sh` and `scripts/check-coverage.py`) and standard `go test` / `go tool cover` commands. Workflows use `contents: read` (plus `security-events: write` only where CodeQL SARIF upload requires it) and never commit generated badges, Markdown reports, or JSON reports back to the repository.

## Coverage and thresholds

`coverage.yml` runs the five package entries of the root module on Linux with `GOWORK=off`, `-race`, a fresh test run (`-count=1`), and `-covermode=atomic` through `scripts/check-reports.sh coverage`. It runs on pushes to `main`, tag pushes, pull requests, and manual dispatch. Profiles and summaries are uploaded under `coverage-MODULE-RUN_ID-ATTEMPT` with `if-no-files-found: error`. Assembly instructions are not counted by Go's source coverage; a percentage describes instrumented Go statements.

`scripts/check-reports.sh coverage` writes into the module's output directory:

- `environment.txt`: revision, Go version, `go env` summary, OS/arch and CPU information.
- `tests.txt`: verbose race test output.
- `coverage.out`: atomic coverprofile for `./...`.
- `coverage.txt`: per-function coverage from `go tool cover -func`.
- `coverage-summary.json` and `coverage-report.md`: machine-readable and Markdown summaries written by `scripts/check-coverage.py`.

`scripts/check-coverage.py` parses `coverage.out` directly (statement-weighted over all profile blocks across `./...`, ignoring `0`-statement boundary blocks like `go tool cover`) and fails the job when total coverage falls below the module floor or when the profile is missing or malformed. It also rejects unknown or removed module names with a usage error. (`go tool cover -func` sums only statements matched to AST functions, so its printed total can differ slightly; `go test` package lines report per-package percentages.) Current statement floors are set slightly below observed profile baselines on Go 1.27.5 Linux/amd64 race runs so real test deletions fail while minor statement drift and CPU-feature coverage variance do not:

| Module | Minimum coverage | Profile baseline (race, atomic) |
| --- | --- | --- |
| `crc64nvme` | 98.0% | 100.0% (65/65) |
| `highwayhash` | 98.0% | 100.0% (263/263) |
| `md5-simd` | 85.0% | 95.94% on AVX512 hosts; 86.8% on AVX2-only CI runners |
| `sha256-simd` | 96.0% | 98.34% (355/361) |
| `sio` (including `sio/cmd/ncrypt`) | 84.0% | 86.43% (841/973) |

Coverage floors are evaluated per package entry with separate profiles; do not merge CI matrix artifacts into one threshold check. README badges show workflow status and static license/Go badges rather than committed report badges.

## Fuzzing

`fuzz.yml` runs nightly at 02:23 UTC, on manual dispatch, and on pull requests affecting relevant files. Each of `sio`'s five fuzz functions (`FuzzEncryptDecrypt`, `FuzzDecryptMalformed`, `FuzzDecryptBuffer`, `FuzzReaderWriter`, `FuzzPackageBoundaries`) has a separate matrix entry. Every entry validates that the exact target exists (`go test -list` checked for an exact line match) before fuzzing for one minute (`FUZZTIME`) with two workers (`FUZZ_PARALLEL`). Go's eight-minute timeout and the 15-minute job timeout bound initial corpus loading, execution, and minimization.

No network fixtures are downloaded. New regressions in `testdata/fuzz/FuzzTARGET` and discovered inputs in Go's fuzz cache are copied into the target's artifact, along with its log. Recover a failing input, put it back under `sio/testdata/fuzz/FuzzTARGET`, and replay the printed `go test -run` command locally.

Nightly fuzzing is recurring bounded exploration. Promote useful failures into committed regression cases; artifacts expire after 14 days.

## Performance

`benchmarks.yml` runs manually, with a small pull-request smoke run when selected. Reports are separate for the five package entries. The selectors in `scripts/check-reports.sh benchmark` use existing upstream benchmarks:

- `highwayhash`: 1 KiB / 1 MiB hash workloads (`BenchmarkSum64_1K`, `BenchmarkSum256_1K`, `BenchmarkSum256_1M`).
- `sha256-simd`: 1 KiB / 1 MiB `BenchmarkHash` cases.
- `sio`: 64 KiB / 1 MiB `EncryptReader`, `DecryptReader`, `EncryptWriter`, `DecryptWriter`.
- `crc64nvme`: 1 KiB / 1 MiB `BenchmarkCrc64` variants (`asm512`, `asm`, `go`, `stdlib`).
- `md5-simd`: 32 KiB / 1 MiB `Avx2` / `CryptoMd5` cases (requires AVX2 so a benchmark labelled AVX2 cannot report fallback performance).

Benchmark `go test` stderr (such as module download messages) is captured in `diagnostics.txt` and replayed to stderr, while stdout alone is written to `benchmarks.txt` so `benchstat` keys are not split. Pipeline statuses from both `go test` and `tee` propagate. A run that produces zero benchmark lines fails instead of silently succeeding.

Manual runs collect ten samples with 200 ms per benchmark, memory statistics, and one Go CPU worker. Results include the exact revision, Go version, build environment, selected workloads, and runner hardware. These defaults measure bounded representative workloads instead of all upstream stress benchmarks.

The optional `baseline_ref` dispatch input defaults to `main`. Baseline and head are measured consecutively on the same runner using the head's helper, selectors, and Go compiler. Exact-version `benchstat` compares the raw result files and writes the comparison to the run summary. An empty input disables comparison. Ref inputs go through checkout's structured argument, not a shell command. Pull-request smoke runs use one iteration and one sample; they do not claim a performance comparison.

GitHub-hosted hardware and scheduling vary. Interpret within-run comparisons with the reported uncertainty; cross-run results are not a regression threshold. Stable performance gating should use a controlled runner and more samples.

## Local entries

From the repository root, with Go 1.27.5 installed:

```sh
bash scripts/check-reports.sh coverage sio /tmp/openstor-reports/sio
FUZZTIME=10s bash scripts/check-reports.sh fuzz sio FuzzDecryptMalformed /tmp/openstor-fuzz
BENCHTIME=1x BENCH_COUNT=1 bash scripts/check-reports.sh benchmark highwayhash /tmp/openstor-bench
```

`GOWORK=off`, the local Go toolchain (`GOTOOLCHAIN=local`), and readonly module metadata (`-mod=readonly`) are enforced. Cross-compilation does not count as fuzz or benchmark validation.
