# Maintenance, history checks, and internal-library consumption

## Maintenance entry points

The root `UPSTREAMS.json` records initial upstream provenance for the five retained packages in the root module, plus historical `removed_modules` provenance and dated `maintenance_updates`. Its `current_maintenance` block records the current OpenStor repository URL, root module path, and consumption model. When adding or removing a package, update `UPSTREAMS.json`, `scripts/check-modules.sh`, `scripts/select-ci.py`, and CI. Scripts inspect the root and generator `go.mod` inventory to prevent silent omissions.

The five packages (`highwayhash`, `sha256-simd`, `sio`, `crc64nvme`, `md5-simd`) live in one root module, `github.com/openstor/openstor-kits`, consumed only by OpenStor application repositories. It is an internal library with no independent release flow, release artifacts, or repository version tags; CI runs on `main` only, and consumers pin Go pseudo-versions generated from a concrete commit SHA. The auxiliary generator module `md5-simd/_gen` is an internal tool module and is not part of the root module archive. Both active `go.mod` files declare `go 1.27.5`, and neither contains a `replace` directive.

Before changing an algorithm, run the original tests and save benchmarks. After product integration, run separate regressions against existing data. Record native execution and cross-compilation separately.

```sh
python3 scripts/verify-upstreams.py
bash scripts/check-modules.sh layout
bash scripts/check-modules.sh verify
bash scripts/check-modules.sh test
bash scripts/check-modules.sh tools
```

Scripts use ordinary Go caches by default. If these are not writable, specify writable locations:

```sh
GOMODCACHE=/tmp/openstor-kits-modcache GOCACHE=/tmp/openstor-kits-buildcache \
  bash scripts/check-modules.sh test
```

Run root-module tests and package-scoped checks with `GOWORK=off`:

```sh
GOWORK=off go test ./...
GOWORK=off go test -race -count=1 ./...
GOWORK=off go vet ./...
```

For package-scoped acceptance, run `go mod verify`, `go test -mod=readonly ./<package>/...`, and `go vet ./<package>/...` from the repository root. Record CPU-specific skips and platforms not executed locally.

## Inspecting original history

The pre-import repository commit is `0855462506b24f78b77837ca004ee5043696bfc3`. `UPSTREAMS.json` records each subtree import commit, baseline commit, and provenance reference name. Historical provenance tags may not be fetched in every clone; inspect baseline commits by SHA directly:

```sh
git log --first-parent --oneline main
git log 070ab1a87a76ab3c81950392f2991dc0ba638585
git show 070ab1a87a76ab3c81950392f2991dc0ba638585:highwayhash.go
python3 scripts/verify-upstreams.py
```

Original commits retain upstream root paths. The current `highwayhash/highwayhash.go` location comes from the import merge, so `git log -- highwayhash/` cannot replace inspection by original SHA. Authors, messages, parents, and SHAs are preserved; maintenance commits contain path migrations and license additions.

Subtree imports without `--squash` preserve all reachable ancestors of the fixed tag. Unmerged PRs, other remote branches, and post-tag changes are outside the initial import. A full clone obtains original commits reachable from `main`; fetch provenance tags separately if needed. The history script warns about missing tags and fails when a tag points at the wrong SHA. It also verifies that `removed_modules` baseline and import commits remain ancestors of `HEAD` and still match their recorded trees in Git.

History verification requires a full, non-shallow repository. Module builds may use shallow clones, but the separate history job uses `fetch-depth: 0`.

## Accepting a complete upstream update

For highwayhash, first verify the target version and SHA. Do not import directly from a moving branch.

```sh
# Use the upstream repository URL recorded in UPSTREAMS.json, for example:
# git remote add upstream-highwayhash <upstream-url>
# Skip the previous line if the remote already exists.
git fetch --no-tags upstream-highwayhash \
  refs/tags/v1.0.4:refs/tags/upstream/highwayhash/v1.0.4
```

This fetch reconstructs the original provenance reference. Recover other remote URLs from `UPSTREAMS.json` `modules[].upstream.repository` (the upstream repository URLs are recorded there). For an update, replace both `v1.0.4` values with the verified upstream tag, fetch it into `upstream/<module>/<version>`, inspect the original commit and diff, then run:

```sh
git subtree merge --prefix=highwayhash <verified-upstream-commit-sha>
```

This preserves new upstream history. Resolve conflicts in module paths, README, NOTICE, and other maintenance changes, ensuring the module identity remains the `github.com/openstor/openstor-kits` path. Never add local `replace` directives to `go.mod`.

Existing `upstream` and `import` records are immutable initial provenance. Never replace them with later merge records. A later merged subtree includes local maintenance changes and need not equal the upstream tree; exact tree equality applies to initial imports. Append the new tag/SHA, original tree, history reference, merge SHA, and maintenance differences to the module's `updates`. Run module and relevant product checks. Verify that the new upstream SHA is an ancestor of the merge/HEAD and review differences from the new upstream tree.

## Selectively porting fixes

`cherry-pick` replays changes and normally produces a new SHA. It does not preserve an entire upstream history or automatically relocate root paths into a module directory.

For a fetched, ordinary non-merge fix, generate and apply a directory-prefixed patch:

```sh
git format-patch -1 --stdout <original-fix-sha> > /tmp/highwayhash-fix.patch
git am --directory=highwayhash -3 /tmp/highwayhash-fix.patch
```

Inspect patch scope first, especially root CI, module paths, generated code, and third-party materials. Review adaptations separately. Merge commits require selecting a mainline parent and inspecting the diff; the example does not apply directly. Maintenance commit messages should include the original SHA, upstream PR, and adaptations; update `upstream_patches` too. Check for duplicate patches during later full updates.

## Root module commits and consumption

Repository version tags and release artifacts are not used. Do not create repository tags such as `v1.0.0` or directory-prefixed tags such as `highwayhash/v1.0.5`, and do not create GitHub Releases or release notes for this library. Historical upstream commits and provenance tags under the legacy repositories remain provenance only.

Merge reviewed changes through a PR to `main`; CI runs on `main` only. Original commits reachable from `main` travel with it. Push provenance tags explicitly when needed:

```sh
git push origin refs/tags/upstream/highwayhash/v1.0.4
```

Repeat only for retained packages' provenance tags you need to publish. Avoid `git push --tags`.

Consumers pin a concrete commit from `main` with `go get github.com/openstor/openstor-kits@<commit-sha>`, which generates a Go pseudo-version; never hand-write a bare SHA or fabricate a pseudo-version. Application releases pin a concrete kits commit, record it in their release manifests, and verify `go.mod`/`go.sum` with `GOWORK=off` and a fresh empty `GOMODCACHE`. See [Internal library consumption](CONSUMPTION.md).

Before accepting a consumer pin, check the root module with `GOWORK=off`, retain all root and package LICENSE/NOTICE materials, execute tests on applicable platforms, and verify imports, Go requirements, and license packaging from a clean consumer cache. Breaking major changes follow Go's `/v2` module-path rules for the whole module.

## References

- [Git subtree documentation](https://github.com/git/git/blob/master/contrib/subtree/git-subtree.adoc): imports without squash, merges, and history semantics.
- [Git cherry-pick documentation](https://git-scm.com/docs/git-cherry-pick): replaying commits and recording provenance.
- [Go module pseudo-versions](https://go.dev/ref/mod#pseudo-versions): commit-derived version strings for `go get module@<sha>`.
- [Go module zip files](https://go.dev/ref/mod#zip-files): consumer archive contents and provenance materials.
