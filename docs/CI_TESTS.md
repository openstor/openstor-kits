# Module test entry points

`.github/workflows/ci.yml` is the normal test entry point. Every public package (`highwayhash`, `sha256-simd`, `sio`, `crc64nvme`, `md5-simd`) inside the root module `github.com/openstor/openstor-kits` has its own Linux amd64, macOS arm64, and Windows amd64 package-scoped job. This keeps cross-platform native checks, uses the repository's single Go version (Go 1.27.5 from the root `go.mod`), and names failures with both the package entry and platform. The matrix does not cancel other entries when one job fails. A failed `Modules` run whose only failure is a hosted macOS runner acquisition cancellation is automatically retried up to a bounded attempt limit as described in [CI selection](CI_SELECTION.md#hosted-macos-runner-acquisition-retries).

Each job verifies root module metadata (`scripts/check-modules.sh verify`), executes native upstream tests for its package scope, checks the portable `noasm` implementation where one exists, and runs race detection. `crc64nvme` race jobs use upstream short suites (`-cpu=1,4 -short -race`); the other package entries run full `go test -race` suites. Linux also compiles packages and test binaries for Linux arm64 (`cross` mode); that is compilation coverage, not target execution on ARM64 hardware.

Native tests, portable tests, and race checks continue after an earlier check fails, provided setup succeeded and the workflow was not cancelled. The earlier failure still fails the job. Local serial invocations also continue through all selected modules, print a per-module result summary, and fail if any module failed. Each module runs in a fresh Bash process so a successful final command cannot mask an earlier failure.

```sh
bash scripts/check-modules.sh test
bash scripts/check-modules.sh race-short crc64nvme
bash scripts/check-modules.sh noasm highwayhash sha256-simd crc64nvme md5-simd
bash scripts/check-modules.sh cross sio md5-simd
```

The auxiliary generator module `md5-simd/_gen` has a separate named CI job in `ci.yml` (`auxiliary`) and is also included in `quality.yml`, `lint.yml`, and `security.yml` matrices:

- `md5-simd/_gen`: verify module metadata and sums, compile its Go source, run the assembly generator into a temporary directory, then compile both generated assembly and Go declarations for Linux amd64. Retained generated source in `md5-simd` is never overwritten by this check.

```sh
bash scripts/check-modules.sh verify md5-simd/_gen
bash scripts/check-modules.sh tools md5-simd/_gen
```

`.github/workflows/extended.yml` runs weekly, can be started manually, and runs on pull requests affecting selected modules. It runs two extended entries for affected modules:

- `sha256-simd`: upstream `test-architectures.sh` — every target reported by `go tool dist list`, built with `normal`, `noasm`, `appengine`, and combined `noasm,appengine` tag modes (`CGO_ENABLED=0`).
- `crc64nvme`: native Linux 386 short tests (`go test -short`) using the 386 Go toolchain with `CGO_ENABLED=0` (avoiding 32-bit C header dependencies for pure Go/assembly checks).

```sh
bash scripts/check-modules.sh architectures sha256-simd
# On a Linux host with a native 386 Go toolchain:
bash scripts/check-modules.sh short crc64nvme
```

All workflows use the same checkout and setup-go pins, the root `go.mod` supplies the Go version, and `GOTOOLCHAIN=local` / `GOWORK=off` keep module checks independent. Module files are read-only during checks (`GOFLAGS` includes `-mod=readonly`). Coverage thresholds, scheduled fuzzing, and measured performance comparison are maintained in separate workflow entry points with per-module artifacts.
