# Downloading and pinning layers

Research for [issue 5](https://github.com/getcoat/coat/issues/5), feeding [issue 16](https://github.com/getcoat/coat/issues/16). Checked in December 2026.

Claims marked **ran** were tested with small made-up repos, git 2.98, uv 0.14, prek 0.6.2, Cargo, Go 1.27, and Python 3.12 and 3.15 on macOS. Everything else was only read in the linked source. Nothing was tested on Windows or Linux.

## What this changes for the decision

1. **Git can download a layer without running anything, but a plain `git clone` can't promise it.** The danger is not code in the layer repo. It is the user's own git config: their hooks run, and the layer's `.gitattributes` can choose which of their filters runs. Fetching into a temporary bare repo and reading the files out of it avoids both. A 35-line prototype passed every bad repo tried below.
2. **A tag alone is not a pin.** A fresh machine gets whatever the tag points to now, and nothing reports the move. uv and Cargo save the tag and the commit together, then use the commit. pre-commit and prek save only `rev`, so with a tag two machines can run different code.
3. **Saving the commit doesn't report a moved tag by itself.** uv and Cargo silently keep using the old commit. If Coat should say "this tag moved", it has to ask the remote and compare.
4. **A commit alone doesn't prove who wrote it.** GitHub serves commits from forks through the original repo's URL. The commit has to come from resolving the tag, or be checked against it, when it is written and when a PR changes it.
5. **A content hash is needed only for some downloads.** With git, the commit already covers every file. With a host's tarball it doesn't, so Coat would need its own hash.
6. **`uvx getcoat` changes version by itself.** The uv docs suggest it stays on the cached version. In the test it moved to the new release as soon as the cached index page expired, which is 10 minutes for PyPI. A project needs its own record of the Coat version.
7. **`coat check` can work without network only if something local says what the files should be.** That is either a cached copy of the layer, or hashes of the generated files saved in the repo. This is a conclusion from the facts below, not something another tool was seen doing for generated files.

## Ways to get the files

| | Fetch and checkout | Fetch, then read objects | Fetch, then `git archive` | Host tarball | PyPI or npm package |
| --- | --- | --- | --- | --- | --- |
| Can run code | Yes: user's hooks and filters | No, with the settings below | Yes: user's filters | No | Wheel no. Building an sdist yes, npm scripts yes |
| Can write outside the folder | Git blocks bad paths, but writes symlinks | Only if Coat's own path check is wrong | Depends on the tar reader | Depends on the tar reader | Depends on the zip or tar reader |
| Needs installed | git | git | git | Nothing | Nothing if Coat downloads it itself, else uv or npm |
| Private repos | User's git login works | Same | Same | A token per host, handled by Coat | A private package index |
| Other hosts | Any git host | Any git host | Any git host | Different URL, login and limits per host | Not tied to a git host, but each release must be published |
| Offline | After the first fetch, if kept | Same | Same | Same | Same |
| Commit proves the content | Yes | Yes | Yes, before attributes change the output | No | No, the index gives a file hash |
| Cost in Coat | Small, but many settings to close | About 35 lines | Same plus safe extraction | One client per host, plus extraction and hashing | Index client plus extraction, and a publish step for layer authors |

A pure Python git library would remove the need for git, but it is a new dependency and was not studied.

### Fetch and checkout

Git's own rule is that cloning an untrusted repo and looking at it is safe, since [hooks and config are not copied][git-boundary]. What stays active is the user's config:

- **Hooks.** `core.hooksPath` or `init.templateDir` in the user's config makes their hooks run. **Ran**: `post-checkout`, `post-index-change` and `reference-transaction` all ran during a clone. `-c core.hooksPath=/dev/null` stopped them, and git [documents that value][git-hookspath] for this. `reference-transaction` runs on [any ref update][git-reftx], so it also ran on `git init` and `git fetch` without a checkout.
- **Filters.** `.gitattributes` in the repo [names a filter][git-filter], and the command comes from the user's config. **Ran**: the filter still ran with hooks off. Setting `GIT_ATTR_SOURCE` to an empty tree stopped it for the clone.
- **LFS.** Git LFS is such a filter. The repo's `.lfsconfig` can also set [`lfs.url`][lfs-config], so a checkout could contact a server the layer chose. `GIT_LFS_SKIP_SMUDGE=1` is what [uv][uv-git] and the [skills CLI][skills-git] set. LFS itself was not tested.
- **Submodules.** They are not fetched unless asked. **Ran**: a clone with `submodule.recurse=true` left the folder empty, and `--recurse-submodules` filled it. Submodules combined with symlinks were behind real bugs that ran code during a recursive clone, such as [CVE-2025-48384][cve-48384]. `--no-recurse-submodules` closes it.
- **File system monitor.** **Ran**: `core.fsmonitor` in the user's config ran a command on `git status`. `-c core.fsmonitor=false` closes it.
- **Symlinks.** **Ran**: a checkout created a symlink to `/etc`. `core.symlinks=false` [writes them as small text files][git-symlinks] instead.
- **Paths.** **Ran**: git refused to check out `../x`, `.git/x` and `/x`. It did write a file called `..\win.txt`, which was not tested on Windows. Of two names differing only in case, one was lost with a warning.

### Fetch, then read objects

Fetch into an empty bare repo in a temp folder, list the files with `git ls-tree -rz`, read each one with `git cat-file blob`, and let Coat write them. There is no checkout, so no filters, symlinks or submodules are ever created. `cat-file` applies filters only [when given `--filters`][git-catfile], and **ran**: without it none ran.

These settings were enough in the tests:

| Setting | Closes |
| --- | --- |
| `git init --bare --template=` | Hooks copied from the user's template |
| `-c core.hooksPath=/dev/null` on every command, `init` too | The user's own hooks |
| `-c core.fsmonitor=false` | The monitor command |
| `-c fetch.fsckObjects=true` | Broken trees. **Ran**: refused `..`, `.git`, `/x` and duplicate names at fetch |
| `fetch --depth=1 --no-tags --no-recurse-submodules --no-auto-maintenance` | Extra downloads and background work |
| `GIT_ALLOW_PROTOCOL=https:ssh:file` | `ext::` URLs, which run a command |
| `--` before the URL | A URL starting with `--upload-pack=`, which runs a command |
| `GIT_TERMINAL_PROMPT=0` | Hanging on a password prompt |
| Removing `GIT_DIR` and [similar variables][precommit-env] | Working on the wrong repo |
| `--git-dir=<path>` instead of `-C <path>` | Failing with `safe.bareRepository=explicit` |

Some of these are easy to miss:

- `coat.toml` holds the URL, so a pull request can change it. **Ran**: without `--`, a URL of `--upload-pack=<command>` ran the command. `ext::` is [off by default][git-protocol], but a user's config can allow it, and `GIT_ALLOW_PROTOCOL` won over that.
- Git sets `GIT_DIR` inside commit hooks. **Ran**: with it set, `git -C <temp> fetch` wrote into the user's repo instead of the temp one.
- `safe.bareRepository=explicit` [becomes the default in Git 3.0][git-bare]. **Ran**: `-C` failed with it, `--git-dir` worked.

Turning off the user's whole git config would be simpler, and Cargo does it for its [local checkout step][cargo-localgit]. For the fetch it would also remove their credential helper, proxy and URL rewrites, so private repos would stop working.

`ls-tree` prints bad paths as they are, so Coat must check them itself:

- Accept only modes `100644` and `100755`. This refuses symlinks (`120000`) and submodules (`160000`).
- Refuse empty, `.`, `..` and `.git` parts in any case, and any `\` or `:`.
- Refuse two paths which differ only in case.
- Limit the file count and size. The prototype didn't do this.

**Ran**: with these checks the prototype refused all six bad repos, also with `fetch.fsckObjects` off. It fetched a public GitHub repo with 110 files in about 2 seconds, starting one git process per file. `cat-file --batch` would need only one.

An LFS file arrives as its small pointer text. Line endings and `export-subst` are not applied, so every machine gets the same bytes.

The same path check is needed again where layer files are written into the project. A layer must not be able to write `.git/hooks/pre-commit`, or go through a symlink already in the project.

### Fetch, then `git archive`

It looks safe as there is no checkout, but **ran**: `git archive` ran the user's filter even in a bare repo, and `GIT_ATTR_SOURCE` didn't stop it. With `--format=tar.gz` it also ran the command from `tar.tar.gz.command`. By default it takes [attributes from the archived tree][git-archive], so a layer can hide files with `export-ignore` or change them with `export-subst`. Go uses this way and [turns both off][go-archive] to get stable hashes.

`git archive --remote` would skip the fetch, but **ran**: GitHub refused it over HTTPS.

### Host tarball

- GitHub promises the [same contents for a commit, but not the same bytes][gh-archives]: the compression can change, with six months' notice. So a hash must cover the files, not the archive.
- The files can differ from the commit because of the export attributes, so the commit can't be checked against them.
- The API is limited to [60 requests an hour][gh-limits] without a token. GitLab's endpoint is limited to [5 a minute][gitlab-archive] on GitLab.com. It has a different URL and token header, and includes LFS files by default.
- GitHub [redirects][gh-tarball] to another address. **Ran**: Python's `urllib` sent the `Authorization` header on to a different host after a redirect, on 3.12 and 3.15. `Request.add_unredirected_header` kept it on the first host.
- Python's `tarfile` is safe by default [only since 3.14][py-tarfile], and Coat supports 3.12. **Ran**: on 3.12 the default wrote `../x` outside the folder, and also wrote through a symlink. `filter="data"` stopped both. Python still says [not to extract untrusted archives without inspection][py-tarfile].

### PyPI or npm package

- A wheel is only unpacked. An sdist has to be built, which runs its build backend. npm runs [install scripts][npm-scripts], and for a git dependency also `prepare`.
- PyPI [never lets a filename be used again][pypi-reuse], so a version can't be moved like a tag. Its index also lists a sha256 per file.
- A layer author has to publish each release, and a private layer needs a private index. Trying a branch means building a package first.
- It also changes the `git` and `tag` source format in `docs/project.md`.

### Local folder

It needs no git and no network. It has no commit, so there is nothing to pin, and another machine or CI may not have it. A branch does have a commit, and can be locked the same way as a tag.

## Moved tags and commits

- A repo which already has the tag keeps it. **Ran**: `git fetch --tags` failed with `would clobber existing tag`, and a plain `git fetch` said nothing. A fresh temp repo has no old tag, so it can't notice.
- `git ls-remote <url> refs/tags/v1 'refs/tags/v1^{}'` shows where a tag points without downloading. An annotated tag has its own id, and the `^{}` line is the commit. **Ran**: the two ids differ, so comparing the tag's own id with a saved commit always looks like a move.
- Git's docs call moving a published tag [the insane thing][git-retag]. GitHub can lock a tag with [immutable releases][gh-immutable], but the layer author has to turn it on, and it covers only GitHub.
- Fetching by commit works after a move while the server still has it. **Ran**: protocol version 2 [allows any object][git-v2], version 0 refused a commit no ref pointed to, and after the server cleaned up, the commit couldn't be fetched at all. Tagging every release and never moving a tag avoids this.
- **Ran**: a commit which existed only in a fork, with no branch, tag or PR in the original repo, was fetched through the original repo's URL on GitHub. zizmor calls these [impostor commits][zizmor]. So a changed commit in a lock file needs a check that the tag really points to it.
- Git's ids are SHA-1, with [detection of known collision attacks since 2.13][git-sha1].

## Private repos

This part was only read, no private repo was tested.

- Plain git uses the user's SSH keys and credential helpers, for any host. uv and Cargo [document the same][uv-auth] and keep [credentials out of the lock file][uv-auth].
- In GitHub Actions the default token works [only for the repo running the workflow][gh-token]. A private layer repo needs a deploy key, app token or personal token. This is true for every option.
- With tarballs Coat would have to find, send and hide tokens itself, for each host.

## How other tools save the pin

| Tool | Saved | When the tag moves | When the file and lock disagree |
| --- | --- | --- | --- |
| uv | `?tag=v1#<commit>` in `uv.lock` | **Ran**: keeps the locked commit, `uv lock --check` passes. `uv lock -P` moves it | **Ran**: a changed tag name fails `--check` |
| Cargo | `?tag=v1#<commit>` in `Cargo.lock` | **Ran**: keeps the locked commit until [`cargo update`][cargo-git] | **Ran**: a changed tag name fails with `--locked` |
| Go | Version in `go.mod`, content hash in `go.sum` | **Ran**: changed content on a clean cache is a `SECURITY ERROR`. With the old cache nothing is noticed | The hash wins, the build stops |
| pre-commit | `rev` only, or a commit with a `# frozen: v1` comment | [Assumes `rev` never changes][precommit-rev], and [caches by repo and `rev`][precommit-store] | No check found in the source |
| prek | Same | **Ran**: the old cache ran the old hook, a fresh cache ran the new one. It warned that a tag can move | **Ran**: `prek update` warned that the comment and commit differ, `prek run` didn't |
| skills CLI | `ref`, `commit` and a hash of the files in `skills-lock.json` | [Installs the saved commit][skills-lock] | `--frozen-lockfile` fails if the hash differs |

Public Go modules are also checked against a [shared checksum database][go-sumdb], which catches a tag moved before you first downloaded it. The others trust the first download.

What each way of saving would give Coat:

| | Same files everywhere | Moved tag noticed | Readable | Updating |
| --- | --- | --- | --- | --- |
| Tag only | No | Never | Yes | Change one line |
| Tag and commit in `coat.toml` | Yes | If Coat asks the remote | Longer line | Both values change together, by hand it's awkward |
| Tag in `coat.toml`, commit in a lock file | Yes | If Coat asks the remote | Yes | `coat sync` has to run after the tag changes |
| Any of these plus a hash of the files | Yes | Also works for tarballs | One more value | Same |

Renovate matters here. Its regex manager can [update a version and a commit in the same match][renovate-regex], and it [reads the commit behind an annotated tag][renovate-gittags]. So it can update both in `coat.toml` without running Coat. A separate lock file needs a command run in the PR, but so do the generated files.

## Pinning Coat itself

- The uv docs say `uvx` takes the latest version on the first run and [then the cached one][uv-tools]. They also say [HTTP caching headers are respected][uv-cache]. **Ran**: with a test index, a new release was ignored until the index page expired, and used right after. PyPI sends `max-age=600`.
- An older version installed with `uv tool install` [is used instead][uv-tools] of the latest. So two machines can differ even in the same minute.
- `uvx getcoat@1.2.3` is exact. **Ran**: with an expired index and no network it failed, and with `--offline` it worked from the cache.
- `uvx` pins only the named package. This is a full pin while Coat has no dependencies. If it gets some, their versions could change.
- In a Python project, `getcoat` can be a dev dependency run with `uv run coat`. Then `uv.lock` has the version and hash. It doesn't fit a repo without Python.
- The npm launcher already runs `uvx getcoat@<its own version>`, so pinning it in `package.json` pins both.

How other tools handle different versions on two machines:

| Tool | What the repo says | On a mismatch |
| --- | --- | --- |
| [dist][dist-config] | Exact `cargo-dist-version`, written by `dist init` | [Error][dist-error] which says how to update |
| [Ruff][ruff-required], [uv][uv-required] | `required-version`, exact or a range | Error |
| [prek][prek-min] | `minimum_prek_version` | Only a minimum |
| [Copier][copier-min] | The template sets `_min_copier_version` | Error if older, warning if the major version is newer |
| [OpenAPI Generator CLI][openapi] | Exact version in `openapitools.json`, saved on first run | Downloads and runs that version |
| [Bazelisk][bazelisk], [Go][go-toolchain] | `.bazelversion`, or the version in `go.mod` | Gets a matching version. For Go the line is a minimum |

dist is the closest match, as it also writes CI files into the repo and checks they are current. A minimum doesn't give the same files on two machines. Switching version automatically makes a tool download and run another copy of itself, so it's more to build and needs network.

## Not established

- Behaviour on Windows, with old git versions, and with git-lfs installed.
- Private repos, in practice.
- Whether other hosts serve a commit which no ref points to. The skills CLI docs say [GitHub and GitLab do][skills-lock].
- How long a host keeps a commit after its tag moves.

[git-boundary]: https://github.com/git/git/blob/b8df996a24bc06948c56486b388fbc1434fcb18b/Documentation/gitsecurityboundary.adoc
[git-hookspath]: https://git-scm.com/docs/git-config#Documentation/git-config.txt-corehooksPath
[git-symlinks]: https://git-scm.com/docs/git-config#Documentation/git-config.txt-coresymlinks
[git-reftx]: https://git-scm.com/docs/githooks#_reference_transaction
[git-filter]: https://git-scm.com/docs/gitattributes#_filter
[git-catfile]: https://git-scm.com/docs/git-cat-file
[git-protocol]: https://git-scm.com/docs/git-config#Documentation/git-config.txt-protocolallow
[git-bare]: https://github.com/git/git/blob/b8df996a24bc06948c56486b388fbc1434fcb18b/Documentation/config/safe.adoc
[git-archive]: https://git-scm.com/docs/git-archive#ATTRIBUTES
[git-retag]: https://git-scm.com/docs/git-tag#_on_re_tagging
[git-v2]: https://git-scm.com/docs/protocol-v2#_fetch
[git-sha1]: https://git-scm.com/docs/hash-function-transition
[cve-48384]: https://github.com/git/git/blob/b8df996a24bc06948c56486b388fbc1434fcb18b/Documentation/RelNotes/2.43.7.adoc
[lfs-config]: https://github.com/git-lfs/git-lfs/blob/main/docs/man/git-lfs-config.adoc#lfsconfig
[uv-git]: https://github.com/astral-sh/uv/blob/26bb5c78b06c26b55bf29f766eeb5ab703ad0f1d/crates/uv-git/src/git.rs
[uv-auth]: https://docs.astral.sh/uv/concepts/authentication/git/
[uv-tools]: https://docs.astral.sh/uv/concepts/tools/#tool-versions
[uv-cache]: https://docs.astral.sh/uv/concepts/cache/#dependency-caching
[uv-required]: https://docs.astral.sh/uv/reference/settings/#required-version
[skills-git]: https://github.com/vercel-labs/skills/blob/cf40f6eb937e8ec9212250622e95d59b276f6802/src/sources/git.ts
[skills-lock]: https://github.com/vercel-labs/skills/blob/cf40f6eb937e8ec9212250622e95d59b276f6802/README.md#lock-file-content-hash
[cargo-localgit]: https://github.com/rust-lang/cargo/blob/547f5f31a464845475af9b51faf3260e3c292762/src/sources/git/cli.rs
[cargo-git]: https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html#specifying-dependencies-from-git-repositories
[go-archive]: https://github.com/golang/go/blob/9affd0ffedd88def8409d99a04ac54a53fec1dc1/src/cmd/go/internal/modfetch/codehost/git.go
[go-sumdb]: https://go.dev/ref/mod#checksum-database
[go-toolchain]: https://go.dev/doc/toolchain
[precommit-env]: https://github.com/pre-commit/pre-commit/blob/e2d26b6868e6eeb7cced42d72e49efb5530876d4/pre_commit/git.py
[precommit-store]: https://github.com/pre-commit/pre-commit/blob/e2d26b6868e6eeb7cced42d72e49efb5530876d4/pre_commit/store.py
[precommit-rev]: https://pre-commit.com/#using-the-latest-version-for-a-repository
[prek-min]: https://prek.j178.dev/reference/configuration/#minimum_prek_version
[renovate-regex]: https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/manager/custom/regex/readme.md
[renovate-gittags]: https://github.com/renovatebot/renovate/blob/f9ee0f07010bbb1d12c10a3119d24c4d916ff114/lib/modules/datasource/git-refs/base.ts
[gh-archives]: https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives
[gh-tarball]: https://docs.github.com/en/rest/repos/contents#download-a-repository-archive-tar
[gh-limits]: https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
[gh-immutable]: https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases
[gh-token]: https://docs.github.com/en/actions/concepts/security/github_token
[gitlab-archive]: https://docs.gitlab.com/api/repositories/
[zizmor]: https://docs.zizmor.sh/audits/#impostor-commit
[py-tarfile]: https://docs.python.org/3/library/tarfile.html#extraction-filters
[npm-scripts]: https://docs.npmjs.com/cli/v11/using-npm/scripts
[pypi-reuse]: https://github.com/pypi/warehouse/blob/7dc151045aed016c70239bed93aee5b565e17406/docs/user/publishing/troubleshooting.md
[dist-config]: https://github.com/axodotdev/cargo-dist/blob/96b686daf95ec7cefa58e1a4a83d3772ccbe4f91/book/src/reference/config.md#cargo-dist-version
[dist-error]: https://github.com/axodotdev/cargo-dist/blob/96b686daf95ec7cefa58e1a4a83d3772ccbe4f91/cargo-dist/src/errors.rs
[ruff-required]: https://docs.astral.sh/ruff/settings/#required-version
[copier-min]: https://copier.readthedocs.io/en/stable/configuring/#min_copier_version
[openapi]: https://github.com/OpenAPITools/openapi-generator-cli/blob/d5a9ccafff0405703e77fcb6c160b1b477371f95/apps/generator-cli/src/README.md
[bazelisk]: https://github.com/bazelbuild/bazelisk/blob/c79cd8f11a03c36b22a53e67f10aa3d1ff7c8528/README.md
