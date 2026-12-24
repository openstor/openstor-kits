# Per-module releases

OpenStor Kits maintains five independent Go libraries under `github.com/openstor/openstor-kits`. One Git commit may change multiple modules, but each module has its own version, tag, and release notes. Changing `sio` does not require releasing CRC or hashing libraries. There is no root release `go.mod` or root Go module containing all five libraries.

This is a maintainer runbook. Mainline and module CI are available on `openstor/openstor-kits`. Formal tag pushes run module and coverage checks that upload CI artifacts; they do not commit report badges or replace pre-release native, quality, lint, security, and applicable extended checks. Maintainers create tags and GitHub Releases manually after completing checks. Version examples below illustrate format and do not assert that a version is already published; consult the repository's [release history](https://github.com/openstor/openstor-kits/releases) for published releases.

## Module identity and version rules

Module paths are `github.com/openstor/openstor-kits/<directory>`. Go subdirectory-module tags include the directory prefix; consumer version numbers omit it. For example:

```text
module: github.com/openstor/openstor-kits/crc64nvme
Git tag: crc64nvme/v1.0.0
go.mod requirement: github.com/openstor/openstor-kits/crc64nvme v1.0.0
```

The version numbers above are format illustrations only. Tags from the legacy `soulteary/otterio-kits` repository do not publish OpenStor module paths and cannot be consumed as `github.com/openstor/openstor-kits/...` versions.

Semantic versioning applies independently per module: patch for fixes, minor for compatible new APIs, and a new major for incompatible public APIs or promised behavior in stable modules. Retain `v0` maturity where a module has not committed to a `v1` API (`sio` is `v0` at its baseline). For `v2` and later, migrate module/import paths to `/v2` or the corresponding suffix, for example `github.com/openstor/openstor-kits/crc64nvme/v2` with tag `crc64nvme/v2.0.0`.

Original package names are retained; hyphens in paths are not Go identifiers. Example imports follow; actual programs should import only the packages they use:

```go
import (
    highwayhash "github.com/openstor/openstor-kits/highwayhash"
    sha256 "github.com/openstor/openstor-kits/sha256-simd"
    sio "github.com/openstor/openstor-kits/sio"
    crc64nvme "github.com/openstor/openstor-kits/crc64nvme"
    md5simd "github.com/openstor/openstor-kits/md5-simd"
)
```

The five public modules, the auxiliary generator module `md5-simd/_gen`, and `go.work` all declare `go 1.27.5`. This is the minimum consumer Go requirement, not merely a CI compiler preference. Older toolchains cannot use these modules with `GOTOOLCHAIN=local`.

`md5-simd/_gen` is an assembly generator outside `go.work` and the runtime release list; it receives no library release tags. No `go.mod` contains a local `replace`. Go module download archives exclude `md5-simd/_gen` because it has its own nested `go.mod`.

## Preparing a candidate commit

This example prepares a `crc64nvme` release from a merged `main` commit. First merge code, dependencies, necessary generated files, and module release notes through a PR. Confirm that the full SHA is on `main`; a passing older commit does not justify tagging a newer `HEAD`.

From a clean checkout at the repository root, select and record the exact commit:

```sh
git fetch origin main
test -z "$(git status --porcelain)"

release_module=crc64nvme
release_version=v1.0.0
release_tag="$release_module/$release_version"
release_commit=$(git rev-parse origin/main)
candidate_branch="release-candidate-$release_module-$release_version"
```

Check out `$release_commit` on a local candidate branch (or use an existing reviewed release branch pointing to that exact SHA), and record `release_commit`. Local checks, remote CI, the tag, and release notes must all refer to that commit. If validation finds a problem, merge a fix PR into `main`, select a new commit, and repeat validation. Never overwrite a candidate branch that others may be validating without coordination.

## Checking the independent module

Root `go.work` supports joint repository development; consumers cannot rely on it to fill missing dependencies. Checks must disable the workspace. Scripts already enforce `GOWORK=off` and readonly module metadata. For a single candidate, run with Go 1.27.5:

```sh
python3 scripts/verify-upstreams.py
python3 scripts/verify-ci-layout.py
python3 scripts/check-quality.py format "$release_module"
python3 scripts/check-quality.py vet "$release_module"
python3 scripts/check-quality.py tidy "$release_module"
bash scripts/check-modules.sh verify "$release_module"
bash scripts/check-modules.sh test "$release_module"
bash scripts/check-modules.sh race "$release_module"
bash scripts/check-modules.sh noasm "$release_module"
bash scripts/check-modules.sh cross "$release_module"
bash scripts/check-reports.sh coverage "$release_module" "/tmp/openstor-coverage/$release_module"
```

Use the toolchain declared in `go.work` (Go 1.27.5). `tidy` checks metadata with `-diff` and does not rewrite files; do not release while ignoring its failures. `cross` only compiles and does not prove runtime correctness on the target. `noasm` validates portable algorithms where supplied by upstream; `sio` has no `noasm` build tag. Record the hardware capabilities (AVX2, AVX512, SHA extensions, PCLMUL) and platforms actually exercised for specialized assembly paths.

For MD5 generator or generated-assembly changes, also run `bash scripts/check-modules.sh tools md5-simd/_gen` and `bash scripts/check-modules.sh test md5-simd`. Review the selected module's complete CI results: quality, lint, govulncheck, CodeQL, coverage, and native Linux/macOS/Windows tests. Platform or assembly changes also require relevant extended-platform results. See [CI_TESTS.md](CI_TESTS.md) and [CI_SECURITY.md](CI_SECURITY.md).

The five public libraries currently have no `require` dependencies on one another. If such dependencies are introduced, release the dependency first, pin its public version in the dependent module's `go.mod`, and validate with `GOWORK=off` and zero local `replace`. Do not publish relying on `go.work`.

## Manually running CI at the same SHA

Run all required checks before release; coverage artifact generation alone does not establish that the full release gate passed. Push the candidate branch to its explicit remote branch and dispatch checks from it:

```sh
git push origin "refs/heads/$candidate_branch:refs/heads/$candidate_branch"
gh workflow run quality.yml --ref "$candidate_branch"
gh workflow run ci.yml --ref "$candidate_branch"
gh workflow run lint.yml --ref "$candidate_branch"
gh workflow run security.yml --ref "$candidate_branch"
gh workflow run coverage.yml --ref "$candidate_branch"
```

These `workflow_dispatch` entry points select all modules. When platform or assembly changes need extended checks, also dispatch:

```sh
gh workflow run extended.yml --ref "$candidate_branch"
```

Inspect runs with:

```sh
gh run list --branch "$candidate_branch" --event workflow_dispatch \
  --json databaseId,workflowName,headSha,status,conclusion,url
```

For every required workflow, confirm that `headSha` equals the full `release_commit` and wait for success. Passing checks at another SHA do not count, and success for a subset of modules must not be reported as complete validation. Record each run URL and actual platform. Create the formal tag only after the candidate's required checks finish.

## Creating and pushing one formal tag

Complete release notes and license/provenance follow-ups, confirm candidate checks pass, then check whether the version name is occupied on `openstor/openstor-kits`:

```sh
git ls-remote origin "refs/tags/$release_tag" "refs/tags/$release_tag^{}"
git show --no-patch "$release_commit"
```

If the remote tag exists, inspect its release record and choose a new version; do not overwrite it. Create an annotated tag at the explicit verified SHA and push exactly that tag:

```sh
git tag -a "$release_tag" "$release_commit" \
  -m "$release_module $release_version"
git push origin "refs/tags/$release_tag:refs/tags/$release_tag"
git ls-remote origin "refs/tags/$release_tag" "refs/tags/$release_tag^{}"
```

The dereferenced `^{}` SHA in the second query must equal `release_commit`. Avoid `git push --tags`, which may publish other modules or mix in `upstream/*` provenance tags. Manage provenance tags separately; they are not Go module versions. One commit may have several module tags, but verify, push, and record each version independently.

## Verifying a consumer outside the repository

After the formal tag becomes public, create a temporary Go module outside the workspace and download that version through the public proxy. The following installs and compiles one CRC consumer; it does not run the dependency library's tests. Native library validation comes from the earlier exact-commit checks and CI.

```sh
consumer_dir=$(mktemp -d "${TMPDIR:-/tmp}/openstor-kits-consumer.XXXXXX")
(
  cd "$consumer_dir"
  export GOWORK=off GOTOOLCHAIN=local
  go mod init example.com/openstor-kits-consumer
  go get github.com/openstor/openstor-kits/crc64nvme@"$release_version"
  cat > main.go <<'EOF'
package main

import (
    "fmt"
    "github.com/openstor/openstor-kits/crc64nvme"
)

func main() {
    fmt.Printf("%016x\n", crc64nvme.Checksum([]byte("openstor")))
}
EOF
  go build ./...
  go list -m github.com/openstor/openstor-kits/crc64nvme
  go mod download -json github.com/openstor/openstor-kits/crc64nvme@"$release_version"
)
```

Use Go 1.27.5 or later. `GOTOOLCHAIN=local` exposes minimum-version problems directly. Check the path/version from `go list -m`, provenance in download output, and the module's `LICENSE*` and `NOTICE` inside `Dir`/`Zip`. Successful public-proxy resolution also puts the version in the module index. If synchronization is pending, verify the remote tag, path, and full SHA, then wait or retry without moving the tag.

Consumers need only depend on the modules they import. For pre-tag `GOWORK=off` integration verification, build a local file-based Go module proxy from reviewed commits with pseudo-versions and point `GOPROXY` at `file:///...` with a clean `GOMODCACHE`; keep committed `go.mod` files free of `replace` and `go.work` out of the consumer environment.

For each release, write an external consumer example using that module's package/API and run it on the target CPU when validating SIMD instruction paths.

## Release notes, provenance, and subsequent fixes

A Go version is determined by its module path, directory-prefixed tag, and tagged code. GitHub Releases describe that version. Verify the public tag before creating its Release; do not let a Release command implicitly create an unverified tag. GitHub's automatic source archives are full repository snapshots at the Git commit; Go download archives are scoped to individual module directories.

Each module's release notes should include its module path, version, and full SHA; upstream baseline and adapted patches; minimum Go version; actual successful CI and hardware/platform coverage; behavior, API, performance, and dependency changes; and applicable license materials. Refer to immutable initial provenance and subsequent maintenance records in [UPSTREAMS.json](../UPSTREAMS.json). Do not overwrite the upstream baseline with the new release version.

Save reviewed release notes in a separate file, substitute its actual path below, and create the corresponding Release:

```sh
release_notes_file=/absolute/path/to/crc64nvme-release-notes.md
gh release create "$release_tag" --verify-tag --latest=false \
  --title "$release_module $release_version" \
  --notes-file "$release_notes_file"
```

`--verify-tag` requires the tag to exist remotely. `--latest=false` prevents one component's version from appearing as a repository-wide Latest release; Go still selects versions by each module's tags.

Each module retains its LICENSE, applicable LICENSE.Golang / LICENSE.Igneous / LICENSE.Intel, NOTICE (with the appended OpenStor provenance paragraph), and original source attribution. For SHA, review [the provenance record](../sha256-simd/PROVENANCE.md): the current tree removes inherited jocover-derived ARM64 assembly and retains Intel BSD terms for AVX512.

Never delete, force-move, or overwrite public tags. Publish a new patch version for corrections. If an older version should no longer be selected, explain it with `retract` in a new module version and publish that version. Retain old tags/source for reproducibility.

After recording CI links, the formal tag, and the Release, retain candidate branches or remove them when maintainers confirm they are no longer needed. Removing a candidate branch does not affect its published tag.

Finally, prepare separate dependency-update changes in OpenStor consumers (such as the server and CLI repositories) that explicitly switch imports to `github.com/openstor/openstor-kits/<module>` and pin published versions. Publishing kits tags does not automatically replace consumer `github.com/minio/*` dependencies. Run product regressions separately for disk checksums and existing ciphertext.

## Official rules

- [Go multi-module repositories](https://go.dev/doc/modules/managing-source): subdirectory modules, tag prefixes, and consumer versions.
- [Go version numbers](https://go.dev/doc/modules/version-numbers): stability declarations and semantic versions.
- [Publishing Go modules](https://go.dev/doc/modules/publishing): public tags, proxy indexing, and immutable versions.
- [Go workspaces](https://go.dev/ref/mod#workspaces): avoiding hidden independent-dependency problems.
- [Go minimum-version directives](https://go.dev/ref/mod#go-mod-file-go): minimum toolchain requirements.
- [Go module archives](https://go.dev/ref/mod#zip-files): subdirectory scope and nested-module exclusion.
- [Go retract directives](https://go.dev/ref/mod#go-mod-file-retract): withdrawing recommendations while retaining versions.
- [Manually running GitHub workflows](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/manually-running-a-workflow): `workflow_dispatch` and branch selection.
- [GitHub CLI release creation](https://cli.github.com/manual/gh_release_create): `--verify-tag`, release-note files, and Latest flags.
