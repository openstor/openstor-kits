# Module verification reports

Coverage and race verification cover the five public Go modules in `go.work` independently: `highwayhash`, `sha256-simd`, `sio`, `crc64nvme`, and `md5-simd`. The auxiliary generator module `md5-simd/_gen` is verified by quality, vulnerability, module metadata, and generator tooling checks rather than library coverage.

Each module runs `GOWORK=off` tests with `-race`, `-covermode=atomic`, and `-count=1` through `scripts/check-reports.sh coverage`, which enforces repository-local per-module statement coverage thresholds via `scripts/check-coverage.py` and writes `coverage.out`, `coverage.txt`, `coverage-summary.json`, and `coverage-report.md`.

Workflows upload these files as short-lived CI artifacts and use `contents: read`; they do not commit generated badges or reports to the repository. See [docs/CI_REPORTS.md](../docs/CI_REPORTS.md) for full details.
