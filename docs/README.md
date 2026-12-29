# Documentation

English is the primary language for repository documentation. Keep new and updated guides in English, preserve commands and identifiers exactly, and distinguish current requirements from historical validation results.

## Maintenance and consumption

- [Maintenance](MAINTENANCE.md): daily checks, original history, upstream updates, and selective patches.
- [Internal library consumption](CONSUMPTION.md): main-CI-only policy, commit pseudo-version pins, and clean-consumer checks.
- [Licenses and provenance](LICENSES.md): retained license materials and outstanding source-history notes.

## Continuous integration

- [Module selection](CI_SELECTION.md): change detection and package selection for CI matrices.
- [Quality checks](CI_QUALITY.md): formatting, vet, module metadata, and pinned tools.
- [Module tests](CI_TESTS.md): native tests, generator checks, and extended platforms.
- [Security and lint](CI_SECURITY.md): vulnerability scans, CodeQL, Trivy, and lint checks.
- [Reports](CI_REPORTS.md): coverage thresholds, fuzzing, and performance comparisons.

## Historical records (legacy kits layout)

These records describe work performed on the legacy openstor-kits layout (six libraries and two helper modules) before OpenStor's greenfield reduction. Their module counts, module paths, toolchain versions, CI configuration, and pending items reflect their dated stages. They are retained for provenance only; use the root [README](../README.md), the root `go.mod`, `UPSTREAMS.json` `current_maintenance`, and current guides for today's requirements.

- [Implementation plan](IMPLEMENTATION_PLAN.md): initial import scope and acceptance criteria (2026-10-08).
- [Initial validation](VALIDATION.md): evidence and limitations for initial maintenance commit `31f7ef5` (2026-10-08).
- [Dependency upgrade](UPGRADE.md): subsequent Go/dependency changes and CI fixes (2026-10-08).
- [CI migration mapping](CI_MIGRATION.md): original import-to-root workflow mapping (2026-10, legacy layout).
- [November 2026 module maintenance](releases/2026-11-maintenance.md): dependency audit and patch candidates.
- [November 25 dependency maintenance](releases/2026-11-25-dependencies.md): Go 1.27.4 dependency changes and legacy candidates.

Immutable initial provenance, subsequent maintenance records, current OpenStor maintenance metadata, and removed-module provenance are in [UPSTREAMS.json](../UPSTREAMS.json).
