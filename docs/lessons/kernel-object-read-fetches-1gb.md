# A missing kernel token starts a 1–1.4 GB download

The `kernel` submodule is a `blob:none` partial clone (`kernel/.git/modules/kernel/config`
records `promisor = true`, `partialclonefilter = blob:none`, and a second promisor
remote for `torvalds/linux`). Any read of an object the local store lacks runs a
lazy fetch from the promisor remote. A `git cat-file -e <sha>^{commit}` for an
upstream commit therefore starts a download of a pack measured at 1–1.4 GB, and
an interrupted one leaves that temporary pack behind; four such packs had
accumulated by 2026-11-29 03:00 with 35 GB free on the volume.

Evidence: `GIT_NO_LAZY_FETCH=1 git -C kernel cat-file -e 647b81ddefc636...`
answers `fatal: Not a valid object name` in 0.015 s; the same call without the
variable ran past 300 s before it was killed. Present objects are unaffected:
the pinned gitlink `c6426300d8` answers `commit` in 0.016 s either way, and
`log -1 --format=%h` on a present commit is equally fast with the guard on.

The rule: any kernel-side object query that may name something absent must carry
`GIT_NO_LAZY_FETCH=1`, and a non-zero exit then means "not in the local store",
not "not a commit". Checks that only need to confirm a token is a kernel commit
still do two lookups (parent repository, then `kernel/`) and treat a guarded
failure as unresolved. Upstream change content comes from the retained patch
files instead of `show`/`log -p`/`diff` against upstream blobs —
`memory-safety-fixes-20261127/discovery/*.patch.gz`, `upstream-diffs/*.patch`,
and the archived VIEW patch records.

Location of the current rule: this lesson plus the coordinator's 2026-11-29
03:00 UTC note; no tool enforces it, so each caller sets the variable.
