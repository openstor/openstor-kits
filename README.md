<div align="center">

[![OpenStor Kits — Hashing, Checksums & Streaming Encryption](./.github/openstor-kits-banner.svg)](https://github.com/openstor/openstor-kits)

# OpenStor Kits

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](./LICENSE)
[![Go](https://img.shields.io/badge/Go-1.27.5-00ADD8.svg?logo=go&logoColor=white)](./go.mod)
[![GitHub](https://img.shields.io/badge/GitHub-openstor%2Fopenstor--kits-181717.svg?logo=github)](https://github.com/openstor/openstor-kits)
[![Modules](https://github.com/openstor/openstor-kits/actions/workflows/ci.yml/badge.svg)](https://github.com/openstor/openstor-kits/actions/workflows/ci.yml)
[![Quality](https://github.com/openstor/openstor-kits/actions/workflows/quality.yml/badge.svg)](https://github.com/openstor/openstor-kits/actions/workflows/quality.yml)
[![Coverage](https://github.com/openstor/openstor-kits/actions/workflows/coverage.yml/badge.svg)](https://github.com/openstor/openstor-kits/actions/workflows/coverage.yml)

</div>

OpenStor Kits is one Go module, `github.com/openstor/openstor-kits`, providing five foundational packages for hashing, checksums, and streaming encryption. It is an internal library consumed only by OpenStor application repositories, with no independent release flow, release artifacts, or version tags; CI runs on `main` only. Consumers pin a concrete commit with `go get github.com/openstor/openstor-kits@<commit-sha>`, which generates the Go pseudo-version. The five packages retain their own tests, upstream package names, and license materials.

> [!IMPORTANT]
> OpenStor Kits is an independent collection of upstream-derived Go libraries and is **not** affiliated with, endorsed by, or sponsored by any upstream project. Original copyright notices and applicable license materials are retained; see [licenses and provenance](./docs/LICENSES.md), [NOTICE](./NOTICE), and [UPSTREAMS.json](./UPSTREAMS.json).

## Libraries

Package import paths use `github.com/openstor/openstor-kits/<directory>`. Original package names and public APIs are retained; consumers require the root module and import the OpenStor package paths directly.

- [`highwayhash`](highwayhash/README.md): keyed HighwayHash, based on upstream `highwayhash v1.0.4`.
- [`sha256-simd`](sha256-simd/README.md): CPU-accelerated SHA-256, based on upstream `sha256-simd v1.0.1`.
- [`sio`](sio/README.md): DARE streaming encryption, based on upstream `sio v0.5.1`.
- [`crc64nvme`](crc64nvme/README.md): CRC-64/NVME, based on upstream `crc64nvme v1.1.1`.
- [`md5-simd`](md5-simd/README.md): parallel MD5, initially based on upstream `md5-simd v1.1.2` and updated through upstream commit `9079a805` (2025-04-02, unreleased master changes).

## Development and validation

The root module and the auxiliary generator module `md5-simd/_gen` both declare `go 1.27.5` and contain zero `replace` directives. There are exactly two active `go.mod` files; `md5-simd/_gen` is an internal assembly generator, not a published runtime module. No repository `go.work` is tracked.

The root module builds and tests with `GOWORK=off`; CI selects package-scoped jobs for the five packages and runs them on Linux amd64, macOS arm64, and Windows amd64.

Run these commands from the repository root with Go 1.27.5:

```sh
python3 scripts/verify-upstreams.py
python3 scripts/verify-ci-layout.py
bash scripts/check-modules.sh verify
bash scripts/check-modules.sh test
bash scripts/check-modules.sh noasm
bash scripts/check-modules.sh race
bash scripts/check-modules.sh cross
bash scripts/check-modules.sh tools
python3 -m unittest discover -s scripts/tests -v
python3 scripts/verify-ci-config.py
```

The check script runs package-scoped checks with `GOWORK=off`, collects results for all selected packages, and returns an aggregate status. Add a package name after the mode to select one package. `cross` only compiles target packages and test binaries. `tools` runs the MD5 assembly generator into a temporary directory and compiles the generated assembly and stubs without overwriting committed files. Coverage, fuzzing, and benchmark reports are generated as CI artifacts by repository-local scripts without committing badges; see [CI reports](docs/CI_REPORTS.md).

Consumers do not select a repository version tag. Pin a concrete kits commit with `go get github.com/openstor/openstor-kits@<commit-sha>` so Go records a pseudo-version in `go.mod`, then verify with `GOWORK=off` and a fresh empty `GOMODCACHE`; never hand-write a bare SHA or fabricate a pseudo-version. Application releases record the concrete kits commit in their release manifests.

## History and provenance

Each OpenStor upstream was originally imported using a subtree merge without `--squash`, preserving the fixed version's original commit SHAs, authors, and ancestry. OpenStor Kits is independently maintained under [openstor/openstor-kits](https://github.com/openstor/openstor-kits); provenance for the imported upstream baselines is retained in [UPSTREAMS.json](./UPSTREAMS.json) and [licenses and provenance](./docs/LICENSES.md). Legacy module paths are not runtime dependencies.

[UPSTREAMS.json](UPSTREAMS.json) records upstream and import SHAs for the five retained modules, immutable initial provenance, historical maintenance updates, and the historical provenance of removed modules. Filtering history by the current subdirectory may omit upstream commits; inspect them with `git log <upstream-sha>` or `git show <upstream-sha>:<original-path>`.

Repository version tags and release artifacts are not used. Historical provenance tags under `upstream/<directory>/<upstream-version>`, when present, are not Go module version tags.

English is the primary documentation language. Start with the [documentation index](docs/README.md) for maintenance, CI, internal-library consumption, and historical provenance records.

## Licenses

All five packages have Apache-2.0 as their primary license. Applicable Go Authors BSD, Intel BSD, and Igneous MIT license materials are also retained in the repository and module distribution. Each package keeps its own `LICENSE*`, `NOTICE`, and original source attributions. See [licenses and provenance](docs/LICENSES.md) for the inventory and outstanding source-history notes.
