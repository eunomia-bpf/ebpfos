# W1 parallel directory operations (RQ2)

## Question and selected series

The host task identifies an unmerged directory-operation protocol, separates
already merged preparation, and lists its composition boundary. No kernel,
image, Native, producer or guest is run; CC/LD/AR are0/0/0.

Selected study input: NeilBrown's
[pdirops-next at d92c3d7e9857](https://github.com/neilbrown/linux/tree/d92c3d7e9857cdb53fd59d527bd345d50e77335b).
The dependency interval has110 commits above mainline base89a312991dc6:
seven preparation commits through pdirops tip e2b106f9e15b, then103 follow-up
commits. [series.csv](series.csv) gives the ordered parent chain and touched
files; evidence/ retains all110 commit/patch responses. The API reports110
branch-only commits against both v7.3 and pinned November23 mainline.
Ancestry alone is not a semantic merge test, so release source was inspected.

This selects the unmerged VFS/dcache name-lock and rename protocol for W1
study, not a ready ext4 parallel-writer package. The final
[lock-movement patch](https://github.com/neilbrown/linux/commit/b2b7ee29443180ded1c1cc06382c19de11e289aa)
still locks the parent inode immediately around filesystem modification
callbacks, including create/unlink/mkdir and rename. It also records an
unfinished audit in its message. Ext4 internal writer locking remains a
further requirement; no new performance benefit is inferred.

## Release membership

[features.json](features.json) and [release-matrix.csv](release-matrix.csv)
retain selected source lines at immutable revisions. The later-mainline
snapshot is8d7fe9885c62, dated November23. All725 reads succeeded. The
existing producer scanner parsed source in memory; no second source tree
or checkout was created. The large v7.2 ancestry comparison exceeds API
presentation limits and is not used as a complete changed-file inventory.

| Interface/protocol |v7.1.8|v7.2-rc1|v7.3|mainline Nov23|Selected branch|
|---|---|---|---|---|---|
|start_creating/start_removing/start_dirop preparation|present|present|present|present|present|
|vfs_lookup_open|absent|absent|present|present|present|
|d_alloc_trylock/d_duplicate preparation|absent|absent|absent|present|present|
|LOOKUP_SHARED intermediate protocol|absent|absent|absent|present|removed by follow-up|
|DCACHE_PRIVATE bit|absent|absent|absent|present|present|
|DCACHE_LOCKED and dentry_lock_two|absent|absent|absent|absent|present|
|Per-superblock s_rename_lock|absent|absent|absent|absent|present|
|Added d_version declaration|absent|absent|absent|absent|present|
|inc_nlink_dir in fs/inode.c|absent|absent|absent|absent|present|

These establish observed interfaces, not equivalence of every patch body.
Ordinary parallel lookup/d_alloc_parallel already exists in the baseline;
it is not the concurrent directory modification sought by W1. Some
preparation has merged independently. The full name-lock/rename protocol
remains unmerged in the inspected later snapshots, so the instruction to
substitute a different unmerged series is not triggered.

The2024 shared-inode-operation and2025 async proposals are earlier attempts,
not the selected code. The maintainer's
[September2026 preparation thread](https://lore.landau.one/lkml/20260904215142.1060510-3-neilb%40ownmail.net/T/)
also separates preparation from further locking work. The pinned branch
and release snapshots supply the reproducible comparison.

## Functions and component boundary

[functions.csv](functions.csv) lists710 changed-function rows across commits,
61 macro-generated wrappers and159 file-scope/unresolved rows. These are
not unique-function or executed-code counts. Source paths, old/new
coordinates and unparsed declarations/table changes remain explicit.
[components.csv](components.csv) groups the actual names.

| Group | Representative changed functions/interfaces |
|---|---|
|VFS name operations|start_dirop/end_dirop, lookup_open/atomic_open, start_renaming family, vfs_create/mkdir/unlink/rmdir/link/symlink/rename|
|dcache|d_alloc_parallel, dentry_matches, dentry_lock/dentry_lock_two, dentry_unlock, d_splice_alias, lookup/hash/reclaim and child iterators|
|Path/superblock lifetime|d_path/prepend helpers, alloc_super, ancestor and rename sequence handling|
|Inode link counts|set_nlink/inc_nlink/drop_nlink and inc_nlink_dir protocol|
|Ext4 name operations|ext4_add_nondir, ext4_rename, generated ext4_lookup_unlocked and ext4_dir_inode_operations.lookup|
|Other participants|libfs, fsnotify, audit, NFS/AFS/SMB, autofs, btrfs and the remaining groups in components.csv|

Ext4's branch changes are its lookup wrapper/table adaptation and link
counts. They do not supply htree/leaf-block writer locking. WRAP_DIR_LOOKUP
takes the shared parent lock in the generated filesystem wrapper after
VFS lock ownership moves. Generated names are separate from C definitions.

[component-membership.csv](component-membership.csv) joins exact function
spellings to declared members of the retained842-entry Native ext4 package.
This has no source-file identity or physical-copy census. VFS/dcache roots
and new wrappers are not established by that ext4-only transport; missing
mappings remain named. No compiler component IDs are invented.

## Shared objects and scope agreement

[shared-protocol.csv](shared-protocol.csv) lists nine classes and existing
loader obligation names. The boundary is the shared object/protocol:

- One directory inode needs one parent-lock ownership, link-count and
  create/remove/rename protocol across every accessing scope.
- One dentry/name needs coherent lookup/instantiate, alias, rename, waiter
  wakeup and lifetime rules. Old VFS plus the new wrapper can duplicate
  lock ownership; new VFS plus an old callback can omit required protection.
- Global hash buckets can contain entries from different directories.
  Separate directories do not isolate old readers from a changed indexing
  or list representation.
- A superblock connects rename writers, path readers and audit observers.
  Per-superblock sequencing and ancestor exclusion extend beyond one
  directory, especially when rename crosses two directories/scopes.
- Child lists, RCU/refcount users, filesystem-private dentry fields and
  operation tables cross these boundaries too. Deferred observers can
  remain after the initiating task returns.
- Ext4 buffers, htree state and journal transactions still need coherent
  filesystem writer locking; VFS changes alone do not establish it.

Different task scopes therefore cannot simply select unrelated locking
protocols for one shared directory. The standalone report still needs
dependency closure, shared-effect/invariant contracts, layout compatibility,
operation decisions and reference/drain evidence for the affected set.
This inventory supplies no missing contract or pipeline refusal.

## Freeze feasibility and results

The selected WIP adds/uses shared fields such as s_rename_lock and changes
d_time/d_fsdata/d_version interpretation and dentry hashing. No candidate
BTF layout, compatible migration with inverse, or side-table port is
provided. It cannot be assumed to implement new declarations against
unchanged frozen headers. This is host preparation, not a claim of a
drop-in function-only update.

1280 scanned725 source versions with0 errors.1281 added wrapper/member
collection;1282 corrected the summary to distinguish61 generated rows
from159 file-scope rows. All return0 and retain raw results/receipts.
Final710/61/159 populations are static records. Compilation and guest
counts are0; no guest safety result is claimed.

The host research step is complete: an unmerged protocol is named, merged
preparation separated, changed functions grouped, and shared-object
conditions listed. W1 execution and an ext4 writer-locking port remain open.
Next is item21. Either restored marker takes priority for Native retirement.

## Functional producer continuation on will (RQ2)

Coordinator18:42 allows functional work alongside loop discovery1400. The
existing update_stream projection adapter reads the110 retained patches
against the actual c642 source. Job1410 returns0:46 patch stages apply,
64 have exact zero-fuzz context failures; only the first documentation
stage is a complete prefix. Full stage records and every missing patch
context remain in will-projection-1410,with all raw flat source artifacts
under the shared tree's raw/w1-parallel-directory-20261124. No checkout,
source copy or kernel build is created.

The existing lower-stage producer preview selects9 enabled changed TUs,
540 original image function roots: namei153,dcache101,libfs88,shmem87,
mark30,overlay readdir29,overlay namei24,fsnotify16,d_path12. It applies the
retained partial overlay and records the64 unresolved prior stages. This
is a real compiler-input trial,not a claim that the selected pdirops
protocol has been ported or that new shared layouts are compatible.
The unchanged image and Native are the ABI/layout context. Four independent
TU workers share the existing producer. Actual frontend/lowering results
and any composed component remain pending; image CC/LD/AR0/0/0.

[will-source-1411/analysis.md](will-source-1411/analysis.md) now records the
actual producer trial:540 original roots,328 compiled units,204 producer
errors across libfs/shmem/overlay readdir,and8 missing extraction names.
Nine candidate C frontend attempts run; image CC/LD/AR0/0/0. The64 patch
context gaps persist and explain undeclared d_add/d_duplicate/d_alloc_trylock.
No complete W1 component,verified label or runtime result is claimed.

[will-head-source-1423/analysis.md](will-head-source-1423/analysis.md) removes
partial-hunk ambiguity:1422 reads131 exact branch C/header files with0
errors,then1423 attempts26 TUs/1293 roots. All26 stop at the common missing
later-baseline fop_flags_t declaration context; compiled/composed0. Actual
frontend logs and every missing root remain. W1 remains a porting task,
with shared-layout/protocol checks and runtime unexecuted. No second kernel
or image is built; image CC/LD/AR0/0/0.

## The two header gaps that stop the frontend, and one of them is now proven fixed (USECASE, 2026-11-25)

The stage-110 frontend failures were recorded as "all 26 TUs stop at the common
missing later-baseline `fop_flags_t` declaration context". Checked against the
files, that is two distinct gaps, both in headers the overlay replaces, and
neither is in the frozen kernel:

**1. `fop_flags_t` - the overlay's `fs.h` lacks its typedef.** The base
`kernel/include/linux/fs.h` has, at 1931, `typedef unsigned int __bitwise
fop_flags_t;` immediately before `struct file_operations` (1933). The overlay
file `stage-110/inputs/0115-fs.h` puts `struct file_operations` at 1919 with
`fop_flags_t fop_flags;` at 1921 and **contains no `typedef ... fop_flags_t` at
all** (`grep -c` = 0). So the branch's header was taken from a base where the
typedef sat elsewhere, and the overlay dropped it.

Proof it is the only blocker for a TU that needs nothing else: copying the
overlay and adding that one line, then running the TU's own recorded frontend
command (`producer.json['frontend']`, `-ivfsoverlay` pointed at the copy),

| unit | errors before | errors after the one-line typedef |
|---|---|---|
| `fs/d_path.c` | 2 (both `fop_flags_t`) | **0**, rc 0 |
| `fs/dcache.c` | 7 (2 `fop_flags_t`, 5 `lockref_is_dead*`) | 5, all `lockref_is_dead*` |

**2. `lockref_is_dead` / `lockref_is_dead_or_zero` - new helpers the branch
calls and the overlay's `lockref.h` does not define.** The base has only
`__lockref_is_dead` (`include/linux/lockref.h:58`) and never calls
`lockref_is_dead` without the underscore; the branch's `dcache.c` calls it six
times (lines 437, 924, 1502, 1546, 1573, ...). The overlay carries no
definition, so these five remaining `dcache.c` errors are this gap, not a
different one.

Both are additions to a header the overlay supplies, so both are porting work in
the W1 overlay - not a kernel or image change, and not a new mechanism. The
`fop_flags_t` one is verified fixed on a copy; the `lockref` one is located but
not yet written. Nothing about W1's admission or a runtime result changes from
this; it narrows the porting task from "26 TUs, unknown context" to two named
header lines.

**Where the typedef fix already lives.** A later merge stage already carries it:
`raw/w1-parallel-directory-rebased-20261124/stage-110/inputs/0115-fs.h` and
`raw/w1-parallel-directory-rebased-added-20261124/stage-110/inputs/0115-fs.h`
both have `typedef unsigned int __bitwise fop_flags_t;` at line 1931, in the
same place the base has it. `rebased-added`'s `summary.json` records
`merged: 115, added: 2` of 131 source files. So the `fop_flags_t` gap is
already closed in the newest rebased inputs; what has never run is the
**frontend** on them - those stages hold `inputs/`, `projection.json` and
`source-overlay.json` only, with no `producer/` and no `frontend.log`. The next
W1 step is therefore one producer run against `rebased-added`'s inputs, not a
new patch, and the `lockref` helpers noted above are the remaining header
addition to check after it.

## `fs/dcache.c` now passes the frontend with zero errors (USECASE, 2026-11-25)

The `lockref_is_dead` gap closed the last two errors. Three facts, each
checked against the files rather than inferred:

**1. The `rebased` and `rebased-added` inputs carry an unresolved merge.**
`stage-110/inputs/0114-dcache.h` in both has three `<<<<<<< image` /
`||||||| series-base` / `=======` / `>>>>>>> series-head` blocks (lines 123, 223,
289). The same file in the `head` set has none and is the `series-head` side
(`DCACHE_LOCK_WAITERS`, `struct lockdep_map lock_map`, two-argument
`d_alloc_parallel`). Since the branch's `dcache.c` calls the two-argument form,
`series-head` is the side that belongs in the overlay.

**2. `rebased` also lacks content the branch needs.** `dget_alias_ilocked`
appears in the `head` set's `0114-dcache.h` (1x) and `0032-dcache.c` (1x), and
in neither file of the `rebased-added` set, though `dcache.c:1133` calls it.
Both sets are projections of the same commit (`d92c3d7e9857`, 131 roots), so
this is a defect in how the rebased set was produced, not a different source.

**3. Neither set defines `lockref_is_dead` / `lockref_is_dead_or_zero`.** The
branch puts them in `include/linux/lockref.h` with its own
`__LOCKREF_DEAD_VAL == -128` (base `lockref.h` has no such constant, only
`__lockref_is_dead`, which tests `< 0`). No `lockref.h` root exists in any of
the three overlays, so the definitions have to ride in a header the overlay does
replace. `dcache.h` is that header: it defines `struct dentry`, includes
`lockref.h`, and is what `dcache.c` gets both through.

With all three handled in the overlay copies only, the recorded frontend
command for `fs/dcache.c` returns **rc 0, 0 errors** (`build/`,
`-ivfsoverlay` at the patched copy):

| overlay | errors |
|---|---|
| `rebased-added` as produced | 20 (3 conflict markers, `lockref_is_dead*`, `dget_alias_ilocked`, `s_roots_lock`, ...) |
| `head` set, conflict-free | 2 (both `fop_flags_t`) |
| `head` set + `fop_flags_t` typedef + `lockref_is_dead*` in `dcache.h` | **0, rc 0** |

The overlay `name` entries must use the literal `/workspaces/repository/kernel/`
prefix, not `/workspaces/store/trees/edit-loop-native/kernel/` (a symlink to the
same directory): clang matches a VFS overlay root by path string, so the
symlinked spelling silently overrides nothing.

### The same gap class repeats, one header at a time

With `fs/dcache.c` clean, the next units separate into two groups. Four pass
with no further change, using only the two overlay fixes above:

| unit | errors |
|---|---|
| `fs/dcache.c` | 0, rc 0 |
| `fs/d_path.c` | 0, rc 0 |
| `fs/libfs.c` | 0, rc 0 |
| `fs/inode.c` | 0, rc 0 |

`fs/namei.c` does not, and its 20 errors are a third instance of the same
class: identifiers the branch adds in a header the overlay does not replace.

| missing identifier | count | where the branch defines it | in the 131 overlay roots? |
|---|---|---|---|
| `LEASE_BREAK_DIR_CREATE` | 7 | `include/linux/filelock.h` | no |
| `LEASE_BREAK_DIR_DELETE` | 3 | `include/linux/filelock.h` | no |
| `__O_REGULAR` | 3 | `include/linux/filelock.h` | no |
| `LEASE_BREAK_DIR_RENAME` | 1 | `include/linux/filelock.h` | no |
| `EFTYPE` | 2 | new errno (`uapi/asm-generic/errno-base.h`) | no |

The base kernel's `include/linux/filelock.h` has none of these, so this is not
a file the branch modified in place - it is a header whose new content the
overlay has to carry, exactly like `lockref.h`. The remaining errors
(`too many arguments to function call, expected 2, have 3`, 3x) are a
signature the overlay's header still has at the old arity.

This makes the W1 fix a per-header task with one shape: find the header that
defines what the branch's C files call, and if the overlay does not replace it,
add the branch's copy to the overlay roots. The number of such headers is
bounded by the identifiers the failing units report.

### `fs/namei.c` reaches zero as well, with three headers

Adding the branch's own copies of the headers it changed, in place of the
base's, closes `fs/namei.c` in two steps:

| overlay | errors |
|---|---|
| two fixes (`fop_flags_t`, `lockref_is_dead*`) | 20 |
| + branch `include/linux/filelock.h` | 5 (`__O_REGULAR` 3, `EFTYPE` 2) |
| + branch `include/linux/fcntl.h` and `uapi/asm-generic/errno.h` | **0, rc 0** |

So five units now pass the recorded frontend command with zero errors:
`fs/dcache.c`, `fs/d_path.c`, `fs/libfs.c`, `fs/inode.c`, `fs/namei.c`. Every
one of them was closed by giving the overlay the branch's copy of a header the
base does not have (or has at an older shape) - `filelock.h`, `fcntl.h`,
`errno.h`, `dcache.h`, plus the two inline helpers - and by nothing else. No
source file changed, no check was added, and the kernel tree and image are
untouched.

The working overlay is `/var/tmp/uc-w1-lockref/overlay-head.json` (134 roots:
the 131 from the `head` set, the patched `dcache.h`/`fs.h`, and the three
added headers), with the patched copies beside it. It is scratch, not a build
product: the producer run that uses it builds into the tree's own `units/`.

## The 1700 producer run: 26/26 frontend failures, and the input is why

`run-rebased-added-lower.sh` (job 1700) ran the producer over the
`rebased-added` stage-110 inputs and reported **26 translation units, all
`producer_error`**, covering all 1293 source functions (the `port` run it was
meant to improve on had 655 compiled / 619 producer_error / 19 source_missing).
The input set records exactly why: of its 131 files, `source_rebase.records`
says **115 `merged`, 14 `merge_conflict`, 2 `series_added_file`**, and the
conflicted set is `fs/dcache.c`, `fs/namei.c`, `include/linux/dcache.h` and
eleven other `fs/*` files. The producer was run over inputs that the rebase
itself reports as unresolved, so all 26 units that include one of them fail.
This is the designed behaviour of `rebase_source_projection`
(`update_stream.py:96-105`: "Merge the series delta into the frozen source,
retaining every conflict ... A conflict is an observed input-port result"), not
a defect in the units:

- Every one of the 26 frontend logs begins with
  `error: version control conflict marker in file` - 87 occurrences across the
  logs. The overlay's `fs.h` and `dcache.h` still contain
  `<<<<<<< image` / `=======` / `>>>>>>> series-head` blocks.
- The errors after that are consequences of the broken headers
  (`rename_lock`, `error`, `d_lookup_done`, arity mismatches), because clang
  compiles a header with literal `<<<<<<<` lines as garbage.

`fs/d_path.c` is itself `merged` (not conflicted), which is why it shows the 3
marker errors of the headers it includes rather than a marker in its own body.
It gives **3 conflict-marker errors** through 1700's overlay and **0 errors, rc 0** through the `head`-set overlay with the two
helper fixes and the three added headers. So 1700's number is a property of the
`rebased-added` input set, not of the branch:

| inputs | `fs/d_path.c` frontend |
|---|---|
| `rebased-added` overlay as generated (1700) | 3 errors (conflict markers) |
| `head` overlay + `fop_flags_t` + `lockref_is_dead*` + `filelock.h`/`fcntl.h`/`errno.h` | 0, rc 0 |

So 1700 is the measurement of the input set *as it stands*, and its number is
correct for that. To get compiled units out of these inputs, the 14 conflicts
have to be resolved; the `head` set's projection of the same commit
(`d92c3d7e9857`, 131 roots) has no markers, so resolving to the `series-head`
side - which is what the branch's own C files expect - is the correct
resolution.

### Resolving the recorded conflicts: 15 of 16 units pass

`resolve_conflicts.py` resolves each `merge_conflict` file to its `series-head`
side (the branch's own text), then the same two inline-helper additions and the
three branch headers go into the overlay. Nothing else changes.

| state of the stage-110 inputs | units passing the frontend |
|---|---|
| as recorded (14 `merge_conflict`, 14 `merged`, 2 `series_added_file`) | 6 of 16 |
| + 14 conflicts resolved to `series-head` + `fop_flags_t` + `lockref_is_dead*` in `dcache.h` + branch `filelock.h`/`fcntl.h`/`errno.h` | **15 of 16** |

The one that does not is `fs/tracefs/event_inode.c`, with 2 errors
(`call to undeclared function 'd_add'`). `d_add` is not declared in either the
branch's `dcache.h` or the base's, and `event_inode.c` is a
`series_added_file`, so it is a separate, single-unit gap - the same class
again, one header away, and not a failure of the resolution.

Two operational facts cost most of the debugging time and are worth recording:

- **Overlay roots match by literal path string.** clang compares a VFS overlay
  root against the path it is about to open. A root spelled
  `/workspaces/store/trees/edit-loop-native/kernel/...` does not match a header
  reached through `-I/workspaces/repository/kernel/include`, even though the two
  are the same directory through a symlink. A wrong spelling silently overrides
  nothing and every error returns unchanged.
- **A conflict marker in a `.c` file breaks every header it includes.** After
  resolving, the errors that remain are real missing declarations; before, most
  were consequences of the `<<<<<<<` lines.

The 16 units with a `proposal.json` are the ones the producer reached this
iteration; the other 10 of the 26 are units whose proposal was not written,
and are not counted as passing.

## The remaining headers, after `d_add` and `O_EMPTYPATH`

Two more of the same class were closed, and each was checked by re-running the
unit's own frontend command from `frontend.log`:

- **`d_add`**: the base `include/linux/dcache.h` declares it (line 297), the
  branch's does not, and `fs/tracefs/event_inode.c` is a `series_added_file`
  written against the base. `extern void d_add(struct dentry *, struct inode *);`
  next to `d_add_ci` in the overlay's `dcache.h` takes that unit from 2 errors
  (and 5 before the conflict resolution) to **0**.
- **`O_EMPTYPATH`**: `fs/open.c` reported 3 uses of an identifier that no
  commit of this kernel tree defines; the branch `fcntl.h` in the overlay was
  the only place it appeared, inside `VALID_OPEN_FLAGS`. Removing that single
  word takes `fs/open.c` from 3 errors to **0**.

Unit by unit, before -> after the resolved overlay:

| unit | errors before | errors after |
|---|---|---|
| `fs/d_path.c` | 3 | 0 |
| `fs/tracefs/event_inode.c` | 5 | 0 |
| `fs/open.c` | 3 | 0 |
| `fs/dcache.c` | 19 | 8 |
| `fs/namei.c` | 19 | 19 |
| the other 11 | 0 | 0 |

## What the last two units still show, and why it is the input's own defect

The 8 errors in `fs/dcache.c` are not header mistakes of the overlay; they are
the branch's own source calling things it expects its own headers to provide:

```
1474: call to undeclared function '__move_to_shrink_list'
1548, 3493: call to undeclared function 'unlink_secondary_root'
1428, 1473, 1499: assigning to 'bool' from incompatible type 'void'
1567: container_of() pointer type mismatch: struct hlist_bl_node vs hlist_nulls_node
2130: passing 'struct hlist_nulls_node *' to parameter of type 'struct hlist_bl_node *'
```

Both helper definitions are present in the retained pinned upstream and
series-base inputs:head fs/dcache.c649 defines static unlink_secondary_root,
1048 defines bool __move_to_shrink_list,and dcache.h299 declares the latter.
They are absent from the partially merged resolved input,which retains their
calls. Searching only the image repository history cannot establish their
absence from this external branch. The d_add_waiter body is also mixed:head
returns bool,while the resolved input keeps void with boolean callers.

The hlist diagnostic concerns dentry.d_hash and the root-list operations at
resolved dcache.c1567/2130:the header supplies hlist_nulls_node d_hash while
those bodies use hlist_bl operations. The earlier attribution to the
hlist_node d_sib declaration was inaccurate. Head's secondary-root helper
operates on d_sib. Restoring matching fields/operations is a shared-protocol
port,not just a declaration repair.

Namei's call arities and missing out/retry labels similarly show mixed
participant function bodies. Resolving conflict hunks to the series side
leaves nonconflicting image/base text intact;it does not reconstruct complete
series-head functions or their dependency closure. The retained counts remain
24/26 frontend units passing and1021 compiled/254 producer_error/18
source_missing among1293 selected roots. Closing the last two units needs
coherent helper,caller,control-flow and shared-list inputs. No successful
frontend result alone establishes runtime layout/invariant compatibility.

The full frontend census (`producer-final2`, one run of `release_units` over
the resolved projection, 8 jobs):

| unit | errors | unit | errors |
|---|---|---|---|
| `fs/d_path.c` | 0 | `fs/proc/base.c` | 0 |
| `fs/tracefs/event_inode.c` | 0 | `fs/proc/fd.c` | 0 |
| `fs/tracefs/inode.c` | 0 | `fs/proc/proc_sysctl.c` | 0 |
| `fs/open.c` | 0 | `fs/ramfs/inode.c` | 0 |
| `fs/ext4/namei.c` | 0 | `fs/super.c` | 0 |
| `fs/inode.c` | 0 | `kernel/auditsc.c` | 0 |
| `fs/kernfs/dir.c` | 0 | `kernel/bpf/inode.c` | 0 |
| `fs/libfs.c` | 0 | `mm/shmem.c` | 0 |
| `fs/notify/fsnotify.c` | 0 | `security/apparmor/apparmorfs.c` | 0 |
| `fs/notify/mark.c` | 0 | `security/inode.c` | 0 |
| `fs/overlayfs/dir.c` | 0 | **`fs/dcache.c`** | **8** |
| `fs/overlayfs/export.c` | 0 | **`fs/namei.c`** | **19** |
| `fs/overlayfs/namei.c` | 0 | | |
| `fs/overlayfs/readdir.c` | 0 | | |

Every unit produced its objects, so the 24 passing units give 1405 candidate
objects in all.

### The same measurement as job 1700, before and after

`release-selection.json`'s `producer_results` carries one row per source
function with its `stage`, so the counts are directly comparable across runs:

| run | source functions | compiled | producer_error | source_missing |
|---|---|---|---|---|
| `port` (the run this series was meant to improve on) | 1293 | 655 | 619 | 19 |
| job 1700, `rebased-added` inputs as recorded | 1293 | 0 | 1293 | 0 |
| this run: same inputs, 14 conflicts resolved, headers closed | 1293 | **1021** | **254** | **18** |

Unit by unit the same two runs are 26 `producer_error` -> 24 units passing
(2 failing), each passing unit emitting its objects (1405 in all). Both runs
use `release_units` with `--jobs 8`, `native_entry_abi=True`, over the same
plan and source commit; only the projection (raw vs resolved) differs.

The 254 functions that still fail are those of the two units whose branch
headers are absent (`fs/dcache.c`, `fs/namei.c`); the 18 `source_missing`
are one function each, the same class of gap in the input set.


## What P2 and P3 of item 23 need, and why they are not on this image

Item 23's remaining two bullets are the TCP loss-recovery policy (P2) and a
lock-algorithm policy (P3). The frozen loop package
(`raw/final-real-components/loop/candidate/image.tsv`, 1026 objects) contains
no TCP function and no lock function. Counting the 1026 entries by function
name: `tcp` matches 5, all `/proc` table helpers
(`proc_tcp_available_congestion_control`, `proc_tcp_congestion_control`,
`proc_tcp_ehash_entries`, `proc_tcp_fastopen_key`,
`proc_tcp_available_ulp`) - not the input, recovery or ACK path; `rwsem`
matches 0.

The retained loop package does not include these targets. That alone does
not establish their absence from the frozen Native kernel or its binding
surface,and cannot establish that an image rebuild is required. A new
component version follows the existing producer,standalone item19 report
and loader route. Target/BTF binding,producer results,normal verdicts and
shared-layout/contracts must be read for the actual chosen functions.
P2/P3 remain unstarted in this report,not tried and failed;their runtime
feasibility is unresolved rather than ruled out by the loop inventory.
## Retained input closure correction (2026-11-26,RQ2)

input-closure-20261126 retains the actual producer-final2 release-selection,
26 frontend logs,effective overlays,actual projection,and flat changed-input
archive. The authoritative projection is projection-resolved.json;the older
raw stage's frontend logs describe the earlier conflicted run and are not
substituted for final2. The counts1021/254/18 agree with that retained selection.
Five gap classes and exact source lines are in dependency-gaps.csv and
source-lines.json. Upstream helper text is already available locally,so its
absence in the resolved inputs is a port closure gap rather than a need to
obtain an unknown header. All earlier raw records remain.

Next use the existing update_stream adapt_source_projection/input-port route
to restore matching participant implementations and declarations from the
pinned source while retaining the frozen image ABI. Focused frontend work
covers the two remaining units;other units and shared layout/provider/
invariant/migration obligations still need their own evidence. No new
compiler run,producer,guest,pipeline check,refusal,or kernel/image change is
made by this diagnosis. Image CC/LD/AR=0/0/0.

## Coherent participant input port,planned before execution (RQ2)

closure-port-plan.json records complete donor helper/caller definitions for
the retained five gap classes,plus the exact root-list/lock declaration and
constructor initialization. It does not replace either entire upstream C
file. Nonparticipant image-specific input text stays in place. Matching
s_roots/s_roots_lock declarations and alloc_super initialization extend the
focused subset to three changed units:dcache,namei and super. Full source
layout/invariant/migration obligations remain open;no guest is proposed.

The existing resolve_conflicts.py gains --closure-plan:restore the archived
flat inputs into the persistent tree's raw data,retain the old projection,
use alternate.scan for the manifest's complete definition spans,and produce
an ordinary patch for existing update_stream.adapt_source_projection. It
records full/focused projections and all participants. This is manual source
proposal preparation,outside admission/publication;it adds no compiler,
verifier or runtime rule. Source bodies and declaration fragments come from
the already-retained pinned branch. New compiler/guest/image runs at this
plan's commit are0;image CC/LD/AR=0/0/0.

1795 completes only input preparation rc0:134 flat inputs restored,the
existing adapter projects a five-file patch(189 insertions/81 deletions),
with26 selected definitions and3 declaration/constructor fragments. No
compiler or guest runs. Source review before the frontend excludes ancestor
RCU ownership changes in dput_to_list/d_prune_aliases and the unrelated
alias helper choice in d_splice_alias_ops;the image's fast_dput/dput path
stays coherent. It also adds the full open_last_lookups caller,paired with
lookup_open's changed signature and moved lock/write/delegation ownership.
This prevents a compile-only arity repair from leaving caller/callee locking
mixed. The original1795 projection and patch remain as preparation evidence;
the reviewed plan produces a separate input variant before any frontend.

1796 projects the reviewed five-file variant rc0(183 insertions/112 deletions),
with24 complete definitions and3 declaration/constructor fragments. Before
frontend execution,interface review also closes the frozen create callback:
branch inode_operations.create has four parameters;the frozen image and
retained providers have five(including exclusive). Keep that existing
provider/declaration ABI. The restored vfs_create caller passes the image's
original true,and lookup_open passes its original open_flag & O_EXCL. These
two exact value expressions are retained from kernel/fs/namei.c;no placeholder
argument or callback cast is introduced. The preceding input projection stays
raw preparation evidence. A separate final input variant includes this API
port before the first focused frontend. All image CC/LD/AR remain0/0/0.

1797 completes the final reviewed input projection rc0:24 complete-definition
rows and5 explicit declaration/constructor/frozen-callback fragments across
five files. All old archive inputs remain in the persistent tree's raw data;
other providers are retained. The existing lower-stage dry-run selects
fs/dcache.c101,fs/namei.c153 andfs/super.c68 original roots(322 total),three
parallel TUs. The focused-source plan precedes submission. No compiler or
guest has run for this variant yet. Full26-unit confirmation,composition,
normal verification and publication are separate and unclaimed.

Focused existing producer1798/trial1795689407462077363 is submitted after actual dry-run0 and committed reviewed inputs. It targets only the three changed TUs/322 original roots with3 workers,12GiB process address-space cap and memory reference12GiB;host available22GiB at submission. No source-lowering outcome,composition or runtime result is claimed at submission. Image CC/LD/AR=0/0/0.

1798 completes focused Source generation rc0 in99.34s. All three frontends
finish0. Of322 selected original roots,295 are compiled Source,27
source_missing and0 producer_error:dcache86/15,namei141/12,super68/0
(compiled/missing). The corresponding prior failed subset was68 compiled
and254 producer_error among the same322 roots. This closes the observed
frontend error classes;27 exact missing names remain in focused-1798/missing.csv,
not converted to success or silently supplied by old bodies. It is not a
295-entry runtime or normal-verifier verdict.

Actual frozen Native BTF is retained too:super_block1344B has s_roots as
hlist_bl_head at byte168 and no s_roots_lock;dentry192B has hlist_bl_node
hash at byte8 and no waiters/d_version members. The create callback's actual
Native BTF has five parameters,matching the retained image source expressions.
The proposed new root-lock/field protocols therefore still require layout,
state/invariant,ownership and inverse/migration evidence before any safety
claim. Source generation does not discharge those obligations.

The focused job's observed tree RSS peak is3904606208B/PSS2414593024B;
aggregate budget observation did not exceed12GiB. The observer is not a
cgroup memory limit;the separate per-process address-space cap is recorded.
The one full26TU/1293-root confirmation now has an actual dry-run0 and a
committed plan,using the same final input port with8 workers. It is needed
because shared declarations affect the previously passing units. No full
result,component composition,normal load or guest is claimed at this point.
Image CC/LD/AR=0/0/0;component frontends ran only in the focused producer.

The one full confirmation1799/trial1795689941392829640 is submitted after its real dry-run0:26 TUs/1293 original roots,8workers,the same final reviewed input proposal. Host available25GiB at submission;memory reference16GiB is observational and each process has12GiB address-space cap. No full Source outcome is recorded in this submission. This job performs no component composition,normal verifier replay,guest or image build;all image CC/LD/AR remain0/0/0.

## Full Source confirmation1799 (2026-11-26,RQ2)

The same reviewed input port completes the single full confirmation in361.28s.
All26 C frontends return0. Of1293 original roots,1248 produce Source,45 are
source_missing and0 are producer_error. The prior same-population result was
1021/18/254 respectively:227 more roots now produce Source and all254
frontend-error rows are closed. The45 absent exact roots remain in
closure-port-20261126/full-1799/missing.csv;none is filled with an old body
or removed from the denominator. units.csv accounts for every original root,
including missing ones,per translation unit. Full frontend/lowering logs,
selection,proposal/effective overlays and queue receipts are retained.

Observed tree RSS peaks at10911125504B and sampled PSS at5620884480B;
seven processes use the observer's fallback. The16GiB reference was not
exceeded;this is observation,not an aggregate cgroup limit. Each process
had a separate12GiB address-space cap. Component C frontends26;image
CC/LD/AR0/0/0. No new normal verifier load,component composition or guest.

The next step reuses these exact Source units with the existing component
producer to obtain actual dependency/type diagnostics. No further full
frontend confirmation is needed. Source success does not establish the
new shared layouts,old-object acceptance,field authority or migration
inverse against the frozen Native BTF. Those premises remain open.

Read-only inspection of retained final Source IR and candidate C separates
the45 missing-root observations:7 generated init stubs,6 original names
whose unsuffixed definition exists in the final TU,4 C bodies without a
separate exact IR definition,and28 with no same-named definition found in
the candidate C file or final TU. The latter28 still need header/macro and
replacement-protocol correspondence;this is not an upstream absence claim.
For the4 present C bodies,__d_add is static inline;ext4_lookup,
kernfs_iop_lookup and empty_dir_lookup are wrapped by WRAP_DIR_LOOKUP and
the operations tables select their _unlocked entries. The6 emitted names
are set_root,init_once,p_next,p_start,p_stop and remove_one. These are
observations,not six granted aliases or four discharged entry obligations.
All45 remain open in missing-review.csv,with exact source lines and emitted
definition lists. No C frontend,Source transformation or publication reruns
were performed for this inspection. The actual compiler discovery1800
reads all26 original TU roots next;its catalog is not replaced by ext4's
older saved entries.

## Actual W1 holder discovery1800 (RQ2)

The existing reader finishes in301.23s with queue rc0. The selected frozen
image graph has872 components(694 function,178 operations),3538 unique
members and1452 unique entries;the872 groups repeat98913 member instances.
This is the actual26-TU/1293-original-root selection,not the earlier loop or
ext4 holder catalog. root-catalog.json.gz retains full discovery metadata,
including inline gaps and native-range limits. Sampled RSS9228091392B/PSS
9118921728B;the12GiB observation reference is not an aggregate cgroup cap.

The reused Source/provider index has577 missing files among selected members;
absent-inputs.csv separates proposed roots from unchanged provider files.
Exact original unit directories are sent to the coordinator's existing
units-request.txt service and retained in this result directory. This input
inventory is a report,not a pre-compiler refusal or replacement with old
proposed bodies. The committed composition plan invokes the same producer
with the actual catalog and --reuse-source-units. The actual dry-run returns0;
4 parallel workers retain each sibling diagnostic. No C frontend,normal
verifier load,guest or image build is included. Image CC/LD/AR0/0/0.

## Encoded Source layout evidence (RQ2)

Read-only BTF decoding of the actual1799 Source objects now replaces the
previous source-text-only layout uncertainty. __d_alloc's object encodes
super_block.s_roots as hlist_head at168B,s_roots_lock at176B and s_mounts
at184B. The frozen Native has hlist_bl_head at168B,no s_roots_lock,and
s_mounts at176B. Both total sizes are1344B;equal total size does not make
the layouts equal. alloc_super's object contains both new(type77)and old
(type463)super_block records,so a first same-name match would hide this
difference. It also encodes dentry size184B,d_hash hlist_nulls_node at8B
and d_sib at144B,against Native192B,hlist_bl_node at8B and d_sib at152B.
The new superblock rename waitqueue/lock replace the old rename mutex too.
All relevant full/anonymous member records and original two Source objects
are retained in encoded-layout. These are pre-composition objects,not a
loaded version;no dynamic access or relocation outcome is inferred.

The unchanged-layout alternative is contradicted by these encoded records.
The full shared-layout obligation remains open:the candidate package and
actual access mappings,existing-object migration with saved inverse,old
state acceptance and field/operation contracts have not been supplied.
Source generation and actual holder discovery do not discharge them. No
new frontend,compiler rule,verifier load,guest or image build was needed
for this inspection;image CC/LD/AR0/0/0.

## Actual component production1801 (RQ2)

The existing producer completes in807.43s,queue rc0,with no new C frontend.
All872 selected groups are accounted for:495 emit526 entries(348 text
targets,178 operations entries),377 stop at composition,and0 are classified
as BPF backend exceptions. First terminating diagnostics are228 absent
unchanged provider files,53 absent proposed roots,60 source function type
mismatches(__SCT__WARN_trap),29 shared data type mismatches(24 nop_mnt_idmap,
5 init_user_ns),6 ABI mismatches(2 logfc,2 inode_init_owner,1 mode_strip_sgid,
1 __request_module),and1 multiply-defined d_scan_positives. These categories
are the compiler's observed first failure,not a prediction of success after
restoring the named file. Full diagnostics per group,all metadata,actual
entry maps/binding logs and queue evidence are retained in composition-1801.

The job samples RSS1364107264B/PSS1303363584B with two PSS fallback processes;
its16GiB reference is observational,not an aggregate cgroup cap. The separate
per-process address-space cap remains12GiB. Source frontends0;image
CC/LD/AR0/0/0. No normal verifier or guest ran. All45 missing Source roots
remain explicit,including those only encountered through a larger holder;
27 original roots have no retained holder in this discovery. The emitted
subset is not the full W1 version. Shared-layout migration and inverse,
state acceptance and field/protocol contracts remain open.

Read-only type-diagnosis retains the exact unit signatures and global type
records behind the remaining non-input failures. The6 ABI failures expose
parameter zeroext on declarations and its omission on the relevant definitions
for inode_init_owner,mode_strip_sgid,logfc and __request_module;no argument
count change is inferred. The inspected nop_mnt_idmap imports are external
.ksyms declarations with opaque versus concrete mnt_idmap views. init_user_ns
uses named C records and literal initializer-derived views. __SCT__WARN_trap
LLVM declarations are void(ptr,...),with differing Source metadata presence;
that alone does not explain the observed source-type comparison. Actual
d_scan_positives definitions occur in both dcache_dir_lseek and dcache_readdir
units. No comparison is relaxed and no alias/contract is granted.

The next committed identity-control plan uses the existing Native ABI retained
input route on the actual1484-member operations:sys_call_table component.
Every original source.bc is present,so it is independent of the532 requested
missing-provider restores. Its unchanged original Source goes through the
existing all-member adaptation and compose-only path,with no C frontend.
Its actual result will separate a producer matching limit from any premise
change the W1 code makes;it cannot discharge W1's new shared layouts.

Identity-control1802 finishes queue0 in25.00s,but all1484 members return2
before Source transformation:make cannot find native-unused-formals.json
because the closed record was retained as .json.xz. This is an invocation
input defect,not a type verdict or1484 code failures. The submission did
not check this fact-file representation before starting;the actual logs
and every sibling result are retained in native-identity-1802. No C frontend
or image build ran. Before correcting the run,all overwritten diagnostics
are archived through the existing preserve_producer_records helper. The
existing restore_retained helper restores the exact .xz data to its named
path;the decoded original facts are retained in Git. A corrected invocation
uses the same original Source and compiler settings,with this named input
defect removed. No unrelated version or performance rerun is proposed.

Control1803 also yields0 products/all1484 make2 in36.65s. Its restored
formal fact is now found,but native-pointer-fields was passed relative to
the repository and emitted verbatim into a make running inside tree/build.
The file existed at the caller;the generated prerequisite named a different
location. This second input-path defect still provides no type verdict.
All failure logs,selection and generated make recipes are retained before
updating them. Existing runtime/link/source_proposal.py now resolves the
three optional identity/formal/pointer-field fact paths at its caller
boundary,so dependencies and actual commands use the same absolute names.
No compiler comparison,verifier rule,admission or publication changes. The
same unchanged-code retained-input control exercises this path repair;
no C frontend or image rebuild is needed.

## Corrected retained-input control1804 (RQ2)

The corrected job completes in1266.58s with all1484 original retained
Source members returning0 and1484 products. No C frontend ran. This
validates the fact-path repair through the real producer. Final composition
of the original operations:sys_call_table still stops at an ABI mismatch
for entry_program_address;no composed control or normal verdict is claimed.
The mismatch occurs with unchanged original code,so this production path
has a boundary/representation limitation independent of W1. It does not
explain every other W1 mismatch or establish the new branch's contracts.

All member results,unit index,complete metadata/log records and queue
evidence are retained in native-identity-1804. Original generated recipes
and IR remain in the canonical raw producer pool;the completed metadata
archive records every diagnostic. RSS1442693120B/PSS1432765440B,three PSS
fallbacks,12GiB observation reference not exceeded,per-process AS12GiB.
Image CC/LD/AR0/0/0,no guest. The resulting Native ABI pool can now be
supplied to the existing W1 producer for its96 previous type/ABI/duplicate
failures,while every proposed row(including all45 missing placeholders)
continues to override that pool. This is a focused recomposition,not a
second full frontend run. The532 requested original provider files are
still absent at this observation and are kept separate.

The focused recomposition plan selects exactly the96 previous type/ABI/
duplicate-symbol failures and uses the actual1804 Native ABI pool. Its
metadata/index hard links reference the single1799 Source products;no C
source or compiler/build tree is copied. New diagnostic output is separate
from the full1801 raw runtime package,which stays unchanged. Actual dry-run
selects96. The pool contains old original units for two previously missing
proposed roots;the existing producer's full1293-row candidate overlay
keeps both missing placeholders. They are not restored with old bodies.
The532 missing unchanged files and281 first-missing-input groups are not
replayed. A new first diagnostic may appear after a type mismatch is closed.
The result will describe this96-group subset;the original495 success rows
are not silently assumed to pass with another provider pool.

## Focused Native-provider recomposition1805 (RQ2)

The96-group focused job completes in44.56s,queue0,but all96 fail
composition and0 entries are emitted. Every group's first terminating
diagnostic is identical to its1801 diagnostic:60 __SCT__WARN_trap source
types,24 nop_mnt_idmap data types,5 init_user_ns data types,6 ABI attributes
and1 duplicate d_scan_positives. The existing Native ABI pool therefore
does not recover this subset. The original full selection remains the
reported495 emitted/377 failures;results from different provider pools are
not added into a new full count. All1293 proposed unit selections,including
45 missing placeholders,continue to override the original provider pool.
No Source/C frontend,normal verifier or guest ran. Complete first-cause
correspondence and raw diagnostics are in native-recomposition-1805.
Sampled RSS1031016448B/PSS898294784B,one PSS fallback,12GiB observation
reference not exceeded;per-process AS12GiB,image CC/LD/AR0/0/0.

The unchanged1804 control's entry_program_address failure is now localized
further without compiling:its definition and two original callers all use
fastcc void(ptr,i1,ptr,ptr),but the callers declare parameter2 zeroext and
the definition omits that attribute. Exact declarations/definition are in
type-diagnosis/entry-program-address-unchanged.json. This is the same
ABI-attribute pattern observed in the6 W1 cases,not a claim that any
frozen comparison has been repaired or that register behavior was measured.

This closes this host recomposition attempt. W1 has a complete26-frontend
Source result with45 explicit absent roots,and an actual872-group producer
result with377 explicit first failures. The532 unchanged provider files
remain requested for restoration. The new root/hash/rename layouts require
existing-object migration/inverse and shared-state/field contracts;none
is inferred from Source or emission. There is no whole W1 runtime result.
Another identical provider-pool replay would add no evidence;remaining
work requires restored inputs,a concrete producer-input change,or an
upstream candidate whose layout/protocol fits the frozen image.
