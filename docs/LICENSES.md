# Provenance and licenses

This repository publishes one root Go module, `github.com/openstor/openstor-kits`, containing five packages imported from upstream projects originally tracked by the kits repository. `minio-go/v7` is outside its scope. Original source, copyright notices, and primary LICENSE files are retained byte-for-byte; module-path changes do not replace existing licenses.

Each package directory retains its own `NOTICE` containing its upstream URL, fixed baseline, and applicable license inventory for distribution. Both the root `NOTICE` and each package `NOTICE` append an OpenStor provenance paragraph recording derivation from `soulteary/otterio-kits` at commit `20872dc2aeff94f0edea166fa1c6018da9c923d3`; all prior NOTICE text and license files remain unchanged.

Original inventory date: 2026-10-08 (Asia/Shanghai), updated for OpenStor module ownership. This inventory describes fixed-baseline materials for retained packages; it does not claim a complete audit of historical provenance, test data, or transitive dependencies.

## Package license materials

- **`highwayhash`, baseline `v1.0.4`**: primary license Apache-2.0; original Minio Inc. source notices are retained. Sources: [upstream version](https://github.com/minio/highwayhash/tree/v1.0.4), [upstream LICENSE](https://github.com/minio/highwayhash/blob/v1.0.4/LICENSE). Local: [LICENSE](../highwayhash/LICENSE).
- **`sha256-simd`, baseline `v1.0.1`**: primary license Apache-2.0. `sha256_test.go` contains full Go Authors BSD-3-Clause terms, copied into `LICENSE.Golang` with original headers retained. `sha256block_amd64.s` contains Kristofer Peterson's Apache-2.0 notice. Sources: [upstream version](https://github.com/minio/sha256-simd/tree/v1.0.1), [upstream LICENSE](https://github.com/minio/sha256-simd/blob/v1.0.1/LICENSE), [Go BSD source notice](https://github.com/minio/sha256-simd/blob/v1.0.1/sha256_test.go), [Kristofer Peterson notice](https://github.com/minio/sha256-simd/blob/v1.0.1/sha256block_amd64.s). Local: [LICENSE](../sha256-simd/LICENSE), [LICENSE.Golang](../sha256-simd/LICENSE.Golang), [LICENSE.Intel](../sha256-simd/LICENSE.Intel). Intel-derived AVX512 source and generated assembly also carry BSD-3-Clause terms.
- **`sio`, baseline `v0.5.1`**: primary license Apache-2.0; original Minio Inc. source notices are retained. Sources: [upstream version](https://github.com/minio/sio/tree/v0.5.1), [upstream LICENSE](https://github.com/minio/sio/blob/v0.5.1/LICENSE). Local: [LICENSE](../sio/LICENSE).
- **`crc64nvme`, baseline `v1.1.1`**: primary license Apache-2.0; original Minio Inc. source notices are retained. Sources: [upstream version](https://github.com/minio/crc64nvme/tree/v1.1.1), [upstream LICENSE](https://github.com/minio/crc64nvme/blob/v1.1.1/LICENSE). Local: [LICENSE](../crc64nvme/LICENSE).
- **`md5-simd`, baseline `v1.1.2`**: primary license Apache-2.0; upstream `LICENSE.Golang` is retained. `block8_amd64.s` contains the 2018 Igneous Systems copyright and full MIT terms, copied into `LICENSE.Igneous` with the original header retained. Sources: [upstream version](https://github.com/minio/md5-simd/tree/v1.1.2), [upstream LICENSE](https://github.com/minio/md5-simd/blob/v1.1.2/LICENSE), [upstream LICENSE.Golang](https://github.com/minio/md5-simd/blob/v1.1.2/LICENSE.Golang), [Igneous source notice](https://github.com/minio/md5-simd/blob/v1.1.2/block8_amd64.s). Local: [LICENSE](../md5-simd/LICENSE), [LICENSE.Golang](../md5-simd/LICENSE.Golang), [LICENSE.Igneous](../md5-simd/LICENSE.Igneous).

Added `LICENSE.Golang` files contain the full Go Authors BSD-3-Clause text. SHA's text was extracted from its complete test-source notice by removing comment prefixes. These additions do not relicense BSD code as Apache or change ownership. The root `NOTICE` retains historical attribution lines for all originally imported code, including any modules removed from active source, and Git history preserves their original license files.

## Import and modification records

Git history traces code provenance; license files and source headers carry notices in distributions. Preserve both. Repository maintenance records track imports and subsequent patches.

When modifying upstream files, retain original copyright headers and add a clear modification notice, for example:

```text
Updated by OpenStor maintainers on 2026-12-24:
updated module path to github.com/openstor/openstor-kits.
```

Existing historical `Modified by otterio-kits maintainers` notices remain in files as part of their change history. A new notice describes an actual change and does not replace copyright or prior notices. Use the relevant date and description for future changes; do not copy it into unmodified files.

## Distribution materials

The root module distribution includes the root `LICENSE` and `NOTICE` plus all per-package `LICENSE*`, `LICENSE.Golang` / `LICENSE.Igneous` / `LICENSE.Intel`, `NOTICE`, and original source attribution files in the consumed module archive. Root LICENSE and NOTICE files cannot replace package-specific materials.

OpenStor binary/container distributions should provide applicable Apache, BSD, and MIT copyright/license notices in release notes or accompanying materials. Preserve any new upstream NOTICE or license materials when accepting patches and update this inventory. References: [Apache-2.0 section 4](https://www.apache.org/licenses/LICENSE-2.0.txt), [BSD-3-Clause](https://opensource.org/license/bsd-3-clause), [MIT](https://opensource.org/license/mit).

## Outstanding provenance checks

SHA's inherited jocover-derived ARM64 implementation was removed from source and replaced by calls to Go crypto/sha256. Public historical authorization evidence remains incomplete; this change does not assert an absence of private authorization or alter old tags. Intel AVX512 has an explicit BSD redistribution grant retained in source and LICENSE.Intel. The precise Intel revision used by MinIO remains unconfirmed. See [the dated research and implementation record](../sha256-simd/PROVENANCE.md) for immutable sources, scope and remaining limitations.

This inventory does not cover all external Go modules/build tools, trademarks, name registrations, test data, or every historical commit. When upgrading dependencies or adding files, supplement materials based on actual content rather than relying solely on the repository's primary license.
