# OpenStor Kits Engineering Guide

This file governs `openstor/openstor-kits` and provides durable rules for future contributors.

## 1. Language

English is canonical for AGENTS files, architecture, design, code comments, identifiers, tests, commits, and normative documentation. Localized README files are optional reading aids only. Preserve historical documents in their original language.

## 2. Repository responsibility

Kits maintains only independent modules with real OpenStor consumers:

- `crc64nvme`
- `highwayhash`
- `md5-simd`
- `sha256-simd`
- `sio`

`simdjson-go` and its benchmarks are excluded. Each public module has its own go.mod, tests, and release tag. Do not merge them into a root module or a general-purpose utility package.

## 3. Small, explicit modules are mandatory

1. Each module solves one foundational problem and exposes a small, stable API.
2. Do not add code without a real product consumer.
3. Do not add wrappers, adapters, compatibility layers, or utility functions for hypothetical future users.
4. Removal includes go.work, go.mod/go.sum, source, generators, benchmarks, CI, documentation, and release-tag plans.
5. Preserve upstream package names, LICENSE, NOTICE, copyright, and provenance. Current module paths use `github.com/openstor/openstor-kits/<module>`.

## 4. Removal and extraction

- Prove that the server, SDK, CLI, and other kits have no consumer before deleting a module.
- Move code that still has consumers into a correct domain module before deleting its old home. Never move it into `common`.
- Distinguish generated sources, generated output, and generation tools for assembly, SIMD, checksums, encryption, and generated code.
- Do not remove architecture-specific implementations merely to appear simple. Isolate differences behind clear build tags and a uniform API.

## 5. Verification

- Build and test every module independently with `GOWORK=off`.
- Cover pure Go, applicable assembly, race tests, generator regressions, and real CPU instruction paths. Mark unexecuted platforms as not verified.
- Use fixed vectors and property tests for checksums, ciphertext, hashes, serialization, and architecture compatibility.
- Prove each new tag by running `go get` and compiling a consumer in a clean module/cache.

## 6. Dependencies, licensing, and review

Direct OpenStor dependencies must not point to soulteary/minio. Third-party transitive dependencies remain unchanged. Preserve MinIO, Go Authors, Intel, Igneous, and other license materials and never rewrite historical tags or notices.

Review correctness, architecture safety, test coverage, simplification, and licensing. Completion means five clear module boundaries, no removed-module residue, executed test evidence, and a verified release consumption path.
