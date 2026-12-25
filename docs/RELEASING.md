# Releasing OpenStor Kits

OpenStor Kits publishes one Go module, `github.com/openstor/openstor-kits`, containing the packages `crc64nvme`, `highwayhash`, `md5-simd`, `sha256-simd`, and `sio`. A repository release is one annotated semantic version tag on the root module, for example `v1.0.0`. Do not create per-package modules or directory-prefixed release tags. The nested generator module `md5-simd/_gen` is maintainer tooling and is not part of the published module archive.

## Versioning rules

- One root module version covers all five packages. A change to any package is released under the next root module semantic version.
- Use `vMAJOR.MINOR.PATCH` tags directly on the repository root. Patch versions contain compatible fixes; minor versions add backward-compatible APIs; major versions may change public APIs.
- A root module `/vN` path suffix is required only when a future release promotes the whole module to a new major version (for example `v2.0.0` with module path `.../v2`).
- Per-package historical tags from the legacy layout are not current release tags. Do not reuse them for new releases.
- Consumers require the root module and import packages directly:

```go
import (
    "github.com/openstor/openstor-kits/crc64nvme"
    "github.com/openstor/openstor-kits/highwayhash"
    "github.com/openstor/openstor-kits/md5-simd"
    "github.com/openstor/openstor-kits/sha256-simd"
    "github.com/openstor/openstor-kits/sio"
)
```

```go
require github.com/openstor/openstor-kits v1.0.0
```

The root module and the auxiliary generator module both declare `go 1.27.5`; this is the minimum consumer toolchain requirement. No committed `go.mod` contains a `replace` directive, and no repository `go.work` is tracked.

## Preparing and checking a candidate

Select one exact commit on `main` after review. All local checks, remote CI, the tag, and release notes must refer to that commit.

```sh
git fetch origin main
test -z "$(git status --porcelain)"
release_version=v1.0.0
release_tag="$release_version"
release_commit=$(git rev-parse origin/main)
```

Run the repository checks with Go 1.27.5:

```sh
export GOWORK=off
python3 scripts/verify-upstreams.py
python3 scripts/verify-ci-layout.py
python3 scripts/verify-ci-config.py
python3 scripts/check-quality.py format highwayhash
python3 scripts/check-quality.py vet highwayhash
python3 scripts/check-quality.py tidy highwayhash
bash scripts/check-modules.sh layout
bash scripts/check-modules.sh verify
bash scripts/check-modules.sh test
bash scripts/check-modules.sh race md5-simd
bash scripts/check-modules.sh tools md5-simd/_gen
python3 -m unittest discover -s scripts/tests -v
GOWORK=off go test -race -count=1 ./...
GOWORK=off go vet ./...
```

The CI matrices still select package-scoped labels (`crc64nvme`, `highwayhash`, `md5-simd`, `sha256-simd`, `sio`) so platform and specialized checks can run in parallel against the single root module. `md5-simd/_gen` is verified as the nested generator module; it is excluded from the published root module archive. Platform or assembly changes require the relevant extended Linux/macOS/Windows and architecture jobs before tagging.

Push the candidate branch and run the full workflows at its exact SHA:

```sh
git push origin "refs/heads/release-candidate-$release_version:refs/heads/release-candidate-$release_version"
gh workflow run quality.yml --ref "release-candidate-$release_version"
gh workflow run ci.yml --ref "release-candidate-$release_version"
gh workflow run lint.yml --ref "release-candidate-$release_version"
gh workflow run security.yml --ref "release-candidate-$release_version"
gh workflow run coverage.yml --ref "release-candidate-$release_version"
gh run list --branch "release-candidate-$release_version" --event workflow_dispatch \
  --json databaseId,workflowName,headSha,status,conclusion,url
```

Confirm each required run reports `headSha` equal to `release_commit` and conclusion `success`. Record actual platform coverage; do not treat unexecuted platforms as verified.

## Tagging and publishing

Check that the root tag is unoccupied, then create and push only the verified tag:

```sh
git ls-remote origin "refs/tags/$release_tag" "refs/tags/$release_tag^{}"
test -z "$(git ls-remote origin "refs/tags/$release_tag")"
git tag -a "$release_tag" "$release_commit" -m "OpenStor Kits $release_version"
git push origin "refs/tags/$release_tag:refs/tags/$release_tag"
git ls-remote origin "refs/tags/$release_tag" "refs/tags/$release_tag^{}"
```

The dereferenced `^{}` SHA must equal `release_commit`. Never force-move or overwrite a published tag; publish a new patch version for corrections. Avoid `git push --tags`, which could publish provenance tags or unrelated refs. Create a GitHub Release only after the tag exists and is verified; release notes should record the module path/version, commit SHA, upstream baselines and local changes from `UPSTREAMS.json`, Go minimum version, executed CI/platform coverage, and license materials. Historical module-level release notes remain provenance records and are not current tags.

## Verifying a public consumer

Verify the published tag from a clean consumer directory and clean module cache without the local repository or a workspace:

```sh
consumer_dir=$(mktemp -d "${TMPDIR:-/tmp}/openstor-kits-consumer.XXXXXX")
(
  cd "$consumer_dir"
  export GOWORK=off GOTOOLCHAIN=local
  go mod init example.com/openstor-kits-consumer
  go get github.com/openstor/openstor-kits@"$release_version"
  cat > main.go <<'GOEOF'
package main

import (
    "fmt"
    "github.com/openstor/openstor-kits/crc64nvme"
)

func main() {
    fmt.Printf("%016x\n", crc64nvme.Checksum([]byte("openstor")))
}
GOEOF
  go mod tidy
  go build ./...
  go list -m github.com/openstor/openstor-kits
  go mod download -json github.com/openstor/openstor-kits@"$release_version"
)
```

If public proxies are still synchronizing, verify the remote tag and commit directly with `GOPROXY=direct`; never move the tag to force a proxy refresh. Inspect the downloaded module archive: it must include root `LICENSE`, `NOTICE`, and the five package directories with their `LICENSE*`, `NOTICE`, and source/assembly files, and must exclude `md5-simd/_gen`.

## Licensing and consumers

Each package retains its original LICENSE/NOTICE materials and applicable `LICENSE.Golang`, `LICENSE.Intel`, or `LICENSE.Igneous` texts. See [LICENSES.md](LICENSES.md) and [UPSTREAMS.json](../UPSTREAMS.json). Consumers such as OpenStor server, CLI, and SDK update their root module dependency to the published `github.com/openstor/openstor-kits` version and run their own data-plane regressions separately.

## References

- [Go module version numbers](https://go.dev/doc/modules/version-numbers)
- [Publishing Go modules](https://go.dev/doc/modules/publishing)
- [Go module zip files](https://go.dev/ref/mod#zip-files)
- [Go workspaces](https://go.dev/ref/mod#workspaces)
