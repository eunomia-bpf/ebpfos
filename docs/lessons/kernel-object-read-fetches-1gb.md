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

Two committed callers set it now:
`experiments/measure/paper-host-analyses-20261122/report.py` (`git()` wraps every
kernel query, including `show <rev>:<path>`) and
`experiments/verified-share-1502-1802/compare.py` (one `log -S` pickaxe walk
per source group, run eight at a time). A present-file read and a present
pickaxe query were both re-run after the change: `text_at('v7.1.8', 'Makefile')`
returns `VERSION = 7`, an absent path fails in milliseconds instead of
downloading, and `log -S'do_mmap(' v7.1.8 -- mm/util.c` still returns 96b8e09b0.
A third caller needed no guard because its query disappeared:
`experiments/usecases/update-stream-20261124/packages.py` read each commit's
date with `show -s --format=%ct`, and now takes `commit_unix` from the
retained `continuous-20261128/real-fixes.json` (c119d0d27f). A fourth needed the guard because it reads release tags:
`experiments/usecases/component-composition/alternate.py:release_text` serves
`pair.py`, `probe_release.py` and `relatives.py`, and tags such as `v7.2-rc1`
and `v6.16` are absent from the local store. It now sets the variable; a
present tag still returns the file and an absent one raises in under a
second. The remaining
kernel callers (`tools/aot/tree.py`, `prepare.py`, `recover.py`) run only
`rev-parse`/`checkout`, which read no absent object, and
`four_family.py`'s `show c6426300d8:<path>` reads the checked-out commit.

Location of the current rule: this lesson plus the coordinator's 2026-11-29
03:00 UTC note; no tool enforces it, so each caller sets the variable.

The digest's own token check is
`experiments/measure/paper-host-analyses-20261122/check-digest-tokens.py`: it
counts a token as cited when this repository, the kernel submodule, or a
retained patch file answers, guards every kernel query, and names the one
token the digest itself calls unretainable (`621aff8d1b`, a source-tree
object). 154 tokens, 0 unresolved; a planted dead token fails it.
