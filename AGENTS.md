# OpenStor Kits Engineering Guide

This file governs `openstor/openstor-kits` and provides durable rules for future contributors.

## 1. Language

English is canonical for AGENTS files, architecture, design, code comments, identifiers, tests, commits, and normative documentation. Localized README files are optional reading aids only. Preserve historical documents in their original language.

## 2. Repository responsibility

Kits maintains one published Go module with packages that have real OpenStor consumers:

- `github.com/openstor/openstor-kits/crc64nvme`
- `github.com/openstor/openstor-kits/highwayhash`
- `github.com/openstor/openstor-kits/md5-simd`
- `github.com/openstor/openstor-kits/sha256-simd`
- `github.com/openstor/openstor-kits/sio`

`simdjson-go` and its benchmarks are excluded. The repository maintains one root module, `github.com/openstor/openstor-kits`, consumed only by OpenStor application repositories (`openstor`, `openstor-cli`, `dashboard`, and migrator E2E). It is an internal library with no independent release flow, release artifacts, release images, or version/release tags; CI runs on `main` only. Do not create per-package modules, per-package tags, or repository version tags. Consumers pin `github.com/openstor/openstor-kits` in `go.mod` with Go pseudo-versions generated from a concrete commit SHA (`go get github.com/openstor/openstor-kits@<commit-sha>`); never hand-write a bare SHA or fabricate a pseudo-version. Application releases pin a concrete kits commit, record it in their release manifests, and verify `go.mod`/`go.sum` with `GOWORK=off` and a fresh empty `GOMODCACHE`. The auxiliary generator under `md5-simd/_gen` remains an unpublished nested tool module and is not part of the root module archive.

## 3. Small, explicit packages are mandatory

1. Each package solves one foundational problem and exposes a small, stable API.
2. Do not add code without a real product consumer.
3. Do not add wrappers, adapters, compatibility layers, or utility functions for hypothetical future users.
4. Removal includes workspace files, module metadata, source, generators, benchmarks, CI, documentation, and notices.
5. Preserve upstream package names, LICENSE, NOTICE, copyright, and provenance. Current import paths use `github.com/openstor/openstor-kits/<package>`.

## 4. Removal and extraction

- Prove that the server, SDK, CLI, and other kits have no consumer before deleting a module.
- Move code that still has consumers into a correct domain module before deleting its old home. Never move it into `common`.
- Distinguish generated sources, generated output, and generation tools for assembly, SIMD, checksums, encryption, and generated code.
- Do not remove architecture-specific implementations merely to appear simple. Isolate differences behind clear build tags and a uniform API.

## 5. Verification

- Build and test the root module and every package with `GOWORK=off`.
- Cover pure Go, applicable assembly, race tests, generator regressions, and real CPU instruction paths. Mark unexecuted platforms as not verified.
- Use fixed vectors and property tests for checksums, ciphertext, hashes, serialization, and architecture compatibility.
- Verify consumption by pinning a concrete commit from a clean module directory with `go get github.com/openstor/openstor-kits@<commit-sha>`, compiling with `GOWORK=off` and a fresh empty `GOMODCACHE`, and checking the generated `go.mod`/`go.sum`; never hand-write a bare SHA or fabricate a pseudo-version.

## 6. Dependencies, licensing, and review

Direct OpenStor dependencies must not point to soulteary/minio. Third-party transitive dependencies remain unchanged. Preserve MinIO, Go Authors, Intel, Igneous, and other license materials and never rewrite historical provenance tags or notices.

- Go dependency checksums (`go.sum`) regenerated or verified against the public module proxy with a fresh empty `GOMODCACHE`; never derive or hand-edit checksums from a warm local cache, workspace checkout, or another repository. Module proxies omit symlinks and other non-module files, so local cache archives can disagree with proxy output.

Review correctness, architecture safety, test coverage, simplification, and licensing. Completion means five clear package boundaries within one root module, no removed-module residue, executed test evidence, and a verified pseudo-version consumption path with `GOWORK=off` and a fresh empty `GOMODCACHE`.
