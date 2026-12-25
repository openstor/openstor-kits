# Module security and lint checks

The root `Security` and `Lint` workflows use `GOWORK=off` for every matrix entry, read Go from the root `go.mod` (Go 1.27.5), and name each job by selected package entry. Both workflows run on PRs, main pushes, and manual dispatch. Security also retains a weekly schedule.

## Tool versions

`.github/ci-tools.json` is the common version manifest. The installer reads fixed Go tool versions from it; `scripts/ci-tool-version.py` supplies the Trivy CLI version. `scripts/verify-ci-config.py` enforces consistent action references across workflows and composite actions.

Current pinned versions come from `.github/ci-tools.json` (currently govulncheck `v1.10.0`, golangci-lint `v2.15.0`, CodeQL Action `v4.39.5` pinned to `915412ff23e8b7659517e607487dbeae018f2934`, Trivy CLI `v0.76.2`, and Trivy Action `v0.36.0` pinned to its full SHA). CodeQL uses the action release's linked tool bundle so all module jobs use the same extractor and query packs. When updating CodeQL, change all init/analyze/upload-sarif references and the manifest together, and verify its Go version support.

Allowed external actions keep their existing pins recorded in `.github/ci-tools.json` (`actions/*` tags as currently pinned, full commit SHAs for `actions/setup-go`, CodeQL, and Trivy Action). Legacy report-generator Actions are explicitly rejected by `verify-ci-config.py` even if added to the manifest.

Primary references:

- [govulncheck command and exit-code documentation](https://github.com/golang/vuln/blob/v1.10.0/cmd/govulncheck/doc.go)
- [golangci-lint v2.15.0 release](https://github.com/golangci/golangci-lint/releases/tag/v2.15.0)
- [CodeQL manual builds](https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/manage-your-configuration/codeql-for-compiled-languages)
- [CodeQL init action at pinned SHA](https://github.com/github/codeql-action/tree/915412ff23e8b7659517e607487dbeae018f2934/init)
- [Trivy Action v0.36.0 at pinned SHA](https://github.com/aquasecurity/trivy-action/tree/ed142fd0673e97e23eac54620cfb913e5ce36c25)

## govulncheck

All five package entries of the root module plus the nested `md5-simd/_gen` generator run `govulncheck -test` for their package/module scope separately on Linux/amd64. This covers every active package and the generator with their test dependencies. Text output intentionally gates reachable vulnerabilities: govulncheck's JSON and SARIF output modes return zero even when they contain findings. Module-only findings that are unreachable remain visible in the console report.

The tool is pinned; the official vulnerability database updates continuously. These scans cover the selected Linux/amd64 Go build. They do not establish the absence of vulnerabilities in native assembly or inactive build-tag paths.

Local reproduction:

```sh
GOBIN=/tmp/openstor-ci-bin bash scripts/install-ci-tool.sh govulncheck
PATH=/tmp/openstor-ci-bin:$PATH bash scripts/check-security.sh sio
```

## CodeQL

CodeQL runs as five package-scoped jobs (`source-root` per selected package directory), all resolving the single root module `github.com/openstor/openstor-kits`. `build-mode: manual` avoids standalone-repository autobuild assumptions, and `go build -a ./...` extracts the selected package scope with the root module dependency metadata. Code scanning categories distinguish each package scope, so one package's SARIF does not overwrite another's. The auxiliary generator module `md5-simd/_gen` is covered by govulncheck, lint, vet, and tests rather than a separate CodeQL database.

Only the CodeQL and SARIF upload jobs receive `security-events: write`; repository `contents` remain `read` and checkouts do not persist credentials. The database build and upload require GitHub Actions because the action's extractor and GitHub code-scanning service are not exercised by a local Go build.

## SIO Trivy scan

The SIO filesystem vulnerability/secret scan and SARIF upload run when `sio` is selected. The scan root is `sio`, rather than the monorepo root. The Trivy action and its CLI both have fixed versions, and the action is pinned to a full commit SHA. Findings retain upstream's report-only policy (`exit-code: '0'` for findings); scanner failures still fail the job. Reachable Go findings are gated by `govulncheck` independently.

## Lint policy

All package entries and the auxiliary generator use one pinned golangci-lint v2 version via `scripts/check-lint.sh`:

- `highwayhash/.golangci.yml` retains misspell, govet, revive, ineffassign, unparam, and unused. Goimports formatting is checked with `golangci-lint fmt --diff`.
- `sio/.golangci.yml` retains its enabled linters and exclusions (with `gomodguard_v2`).
- Modules without an imported lint configuration (`sha256-simd`, `crc64nvme`, `md5-simd`, `md5-simd/_gen`) use the root `.golangci.yml` `govet` baseline. Assembly symbol references and retained upstream helper functions make `unused` a separate policy decision; do not enable it blindly without cleanup.

The SIO package documentation is attached directly to the package declaration so staticcheck package-comment checks pass without suppressions.

```sh
GOBIN=/tmp/openstor-ci-bin bash scripts/install-ci-tool.sh golangci-lint
PATH=/tmp/openstor-ci-bin:$PATH bash scripts/check-lint.sh highwayhash
```

## Verification boundaries

Local script and unit-test runs verify policy logic, workflow YAML consistency, and command wiring. govulncheck database queries, Trivy scanning, golangci-lint execution, CodeQL extraction/upload, and multi-platform GitHub-hosted runs are verified only when those tools or workflows are actually executed; report unexecuted checks as not verified.
