# OpenStor Kits

<div align="center">

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](./LICENSE) [![Go](https://img.shields.io/badge/Go-1.27.5-00ADD8.svg?logo=go&logoColor=white)](./go.work) [![GitHub](https://img.shields.io/badge/GitHub-openstor%2Fopenstor--kits-181717.svg?logo=github)](https://github.com/openstor/openstor-kits) [![Modules](https://github.com/openstor/openstor-kits/actions/workflows/ci.yml/badge.svg)](https://github.com/openstor/openstor-kits/actions/workflows/ci.yml) [![Quality](https://github.com/openstor/openstor-kits/actions/workflows/quality.yml/badge.svg)](https://github.com/openstor/openstor-kits/actions/workflows/quality.yml) [![Coverage](https://github.com/openstor/openstor-kits/actions/workflows/coverage.yml/badge.svg)](https://github.com/openstor/openstor-kits/actions/workflows/coverage.yml)

</div>

OpenStor Kits is a collection of five independent core Go libraries for hashing, checksums, and streaming encryption, maintained for OpenStor under `github.com/openstor/openstor-kits`. Each library has its own `go.mod`, tests, license materials, and release tags.

> [!IMPORTANT]
> OpenStor Kits is an independent collection of upstream-derived Go libraries and is **not** affiliated with, endorsed by, or sponsored by MinIO, Inc. Original copyright notices and applicable license materials are retained; see [licenses and provenance](./docs/LICENSES.md), [NOTICE](./NOTICE), and [UPSTREAMS.json](./UPSTREAMS.json).

## Libraries

Module paths use `github.com/openstor/openstor-kits/<directory>`. Original package names and public APIs are retained; consumers import the OpenStor paths directly.

- [`highwayhash`](highwayhash/README.md): keyed HighwayHash, imported from `minio/highwayhash v1.0.4`.
- [`sha256-simd`](sha256-simd/README.md): CPU-accelerated SHA-256, imported from `minio/sha256-simd v1.0.1`.
- [`sio`](sio/README.md): DARE streaming encryption, imported from `minio/sio v0.5.1`.
- [`crc64nvme`](crc64nvme/README.md): CRC-64/NVME, imported from `minio/crc64nvme v1.1.1`.
- [`md5-simd`](md5-simd/README.md): parallel MD5, initially imported from `minio/md5-simd v1.1.2` and updated through upstream commit `9079a805` (2025-04-02, unreleased master changes).

## Development and validation

`go.work` declares `go 1.27.5` and includes exactly the five public modules. All five public `go.mod` files and the auxiliary generator module `md5-simd/_gen/go.mod` declare `go 1.27.5` and contain zero `replace` directives. There are exactly six active `go.mod` files; `md5-simd/_gen` is an upstream assembly generator, not a published runtime library and not a member of `go.work`.

Every module builds and tests independently with `GOWORK=off`. CI reads the toolchain version from `go.work` and runs each public module on Linux amd64, macOS arm64, and Windows amd64.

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

The check script runs modules independently with `GOWORK=off`, collects results for all selected modules, and returns an aggregate status. Add a module path after the mode to select one module. `cross` only compiles target packages and test binaries. `tools` runs the MD5 assembly generator into a temporary directory and compiles the generated assembly and stubs without overwriting committed files. Coverage, fuzzing, and benchmark reports are generated as CI artifacts by repository-local scripts without committing badges; see [CI reports](docs/CI_REPORTS.md).

## History, provenance, and releases

Each MinIO upstream was originally imported using a subtree merge without `--squash`, preserving the fixed version's original commit SHAs, authors, and ancestry. OpenStor Kits is independently maintained under [openstor/openstor-kits](https://github.com/openstor/openstor-kits), derived from `soulteary/otterio-kits` at commit `20872dc2aeff94f0edea166fa1c6018da9c923d3`; the legacy module is not a runtime dependency.

[UPSTREAMS.json](UPSTREAMS.json) records upstream and import SHAs for the five retained modules, immutable initial provenance, historical maintenance updates, and the historical provenance of removed modules. Filtering history by the current subdirectory may omit upstream commits; inspect them with `git log <upstream-sha>` or `git show <upstream-sha>:<original-path>`.

Independent release tags use `<directory>/vX.Y.Z`, such as `highwayhash/vX.Y.Z`. Provenance tags under `upstream/<directory>/<upstream-version>`, when present, are not Go module release tags.

English is the primary documentation language. Start with the [documentation index](docs/README.md) for maintenance, CI, release procedures, and historical provenance records.

## Licenses

All five public modules have Apache-2.0 as their primary license. Applicable Go Authors BSD, Intel BSD, and Igneous MIT license materials are also retained. Each independent module distribution includes its own `LICENSE*`, `NOTICE`, and original source attributions. See [licenses and provenance](docs/LICENSES.md) for the inventory and outstanding source-history notes.
