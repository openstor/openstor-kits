# CI module selection

The repository has eight gated root CI entry points, the reusable `.github/workflows/changes.yml` selector workflow, and a narrow non-gated retry workflow for hosted macOS runner acquisition failures. For PRs and mainline pushes, `changes.yml` runs `scripts/select-ci.py` to create check jobs only for affected packages. The selector uses the Python standard library and adds no external Action.

## Selection rules

- Select five package-scoped runtime entries independently: `highwayhash`, `sha256-simd`, `sio`, `crc64nvme`, and `md5-simd`. They all belong to the single root module `github.com/openstor/openstor-kits`.
- Select one auxiliary nested tool module independently: `md5-simd/_gen`, the MD5 assembly generator. It has its own `go.mod` and is not part of the published root module archive.
- A `md5-simd/_gen` change also selects the `md5-simd` package entry (via `DEPENDENTS`) to cover consumers of generated code. A runtime-only MD5 change does not rerun the generator.
- Match package directories by longest prefix first. Tests, assembly, dependencies, configuration, and documentation within a package select that package entry.
- Changes to root `.github/`, `scripts/`, or `UPSTREAMS.json` select everything (`ALL_MODULES`: 5 package entries + 1 auxiliary entry = 6 CI entries). Unclassified paths also conservatively select everything, including stray paths from removed modules, new packages, root LICENSE/NOTICE, and code under `docs/`.
- Changes limited to root Markdown files and Markdown under `docs/` (without code or unclassified files) skip CI matrix checks. Quality still runs repository policy, workflow validation, Python policy tests, and original-history checks.

Quality, lint, and govulncheck cover selected package entries and the auxiliary generator (up to 6 CI entries). Three-platform tests, coverage, CodeQL, and benchmark smoke/measurement jobs cover selected package entries (up to 5). Trivy runs only when `sio` is selected. The generator check runs through its auxiliary entry point. Extended checks select affected entries from SHA256's architecture matrix and CRC64's Linux 386 short tests. Fuzzing selects SIO's five fuzz targets. PR benchmarks remain single-iteration smoke tests; manual runs retain same-runner baseline comparisons.

## Comparison scope and scheduled checks

PRs compare `merge-base(base.sha, head.sha)..head.sha`, covering all PR commits. Pushes compare event `before..after`, covering every commit in the push. Full `git diff --name-only --no-renames -z` output retains deleted paths and treats cross-directory renames as deletion/addition so both modules are checked. The selector does not use GitHub's file-list API, avoiding file-count truncation.

Missing comparison commits, all-zero SHAs for new branches, unavailable merge bases, and Git diff failures explicitly log a reason and select everything rather than treating failure as an empty change. Invalid event JSON fails the selection job. Scheduled and manual runs always select everything and do not depend on the previous commit's paths. Daily fuzzing, weekly security scans, and weekly extended-platform checks retain their schedules.

## Use fixed gates as required checks

Each gated entry point has a fixed aggregate job name: `Quality gate`, `Modules gate`, `Lint gate`, `Security gate`, `Coverage gate`, `Extended platforms gate`, `Fuzz gate`, and `Benchmarks gate`. Configure the gates you want to enforce as required checks in GitHub rulesets or branch protection. Avoid dynamic names such as `module / platform`, `Quality / module`, or `CodeQL / module` as required checks.

Aggregate jobs always run and require successful selection. Checks for nonempty selections must actually succeed; only empty selections permit the corresponding checks to be skipped. Failures, cancellations, unexpected skips, and missing selection outputs fail the gate. Quality gate additionally requires repository policy success, so documentation changes remain subject to common policy checks.

Workflow-level `paths` filters can leave required checks Pending, while job-condition skips report success. This repository avoids PR workflow-level path filtering and always starts the lightweight selector and fixed gates. Empty dynamic matrices skip through job conditions evaluated before matrix expansion. See [workflow syntax and comparison scope](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#git-diff-comparisons) and [job conditions and skipped status](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions).

## Hosted macOS runner acquisition retries

GitHub-hosted macOS arm64 capacity shortages can cancel a queued job before a runner is assigned and before any step runs. `.github/workflows/retry-macos-runner.yml` runs after a failed `Modules` workflow and invokes `scripts/retry-macos-runner.py`. The script retries failed jobs only when the macOS job was cancelled with no runner, no executed steps, and GitHub's "not acquired by Runner of type hosted" annotation; the run is still at or below the bounded attempt limit; the only other failed job is the dependent `Modules gate`; and the tested commit is still the current branch head or open pull request head. Code failures, stale commits, manual cancellations, and other cancellations are never retried. The `Modules gate` remains unchanged and still requires a successful macOS job, so retries cannot weaken the check.

When adding packages or generator dependencies, update the selector inventory, consumer relationships, specialized matrices, and `check-modules.sh` inventory in the same PR. Shared-script changes automatically trigger full validation. `scripts/tests/test_ci_selection.py` uses temporary real Git repositories to cover comparison scope, renames, deletions, large file sets, helper dependencies, failure fallback, and aggregate gates. Quality's repository job runs these regressions.
