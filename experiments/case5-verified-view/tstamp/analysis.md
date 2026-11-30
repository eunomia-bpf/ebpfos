# Case 5: a test that differs inside and outside the verified view

Question: is there a userspace test whose result differs only because the
verified view publishes a different body of a function the test reaches, and
what do the arms report beside the trusted services?

Setup: frozen kernel c6426300d83284b1a41d6fc039ca20944912e017, the existing
Native and AOT image (neither rebuilt), the retained 1622 publication and the
existing e4 service disk, 4096 MiB, four vCPUs, container overlay/namespace
hook with nginx, trusted peer nginx and PostgreSQL. Three arms ran once each:
2368 aot-out (no publication) 22:57:39-22:58:40 UTC, 2369 aot-census-view
22:58:40-23:02:10, and the control 2423 aot-census-view-frozen
2026-11-29 01:25:58-01:30:39, which publishes the image's own frozen body
through the same path. The last two are run names: both ran `view.py --arm
aot-census-view` and differ only in `--view-package`, `--run` and `--out`.
Two components were compiled by the existing producer with
`tstamp/prepare.py`, in jobs 2366 (fixed body) and 2420 (frozen body), both
receipts rc 0 and every step log in both output trees ending `returncode` 0 --
13 logs each over seven kinds: frontend, lower, codegen, object arguments,
package, source-invariant facts, bound codegen.
The script splices one definition into one flat copy of `fs/inode.c` at the
definition's own span and takes the ordinary binding and packaging steps. The
frozen-body file (`tstamp/timestamp_truncate.frozen.c`) holds that one
function as the tree spells it -- its 9-line doc comment and its 20-line body,
29 lines, every one of them the tree's own -- under a five-line note, with two
blank lines between. Spliced into a flat copy it leaves the translation unit
the tree's file token for token once comments are removed; `diff` against the
whole file reads 7 insertions, of which five are the note and two the blank
lines at the seam (one after the note, one after the function), and 0
deletions.

`tstamp/compare_body.py` reads the compiled `component/timestamp_truncate`
section out of each object (`llvm-objcopy -O binary --only-section`): the
frozen-body component's is **byte-identical** to the one the retained view
already publishes (280 bytes both), while the post-v7.1.8 component's is 264
bytes and differs in 106 of them. Outside that section the two packages still
differ -- 18,624 bytes against 18,576 -- in its relocation, the BTF data and
line info with BTF's own relocation, the symbol table and its string table,
and the definition's source-origin record, which names line 2,846 in the
frozen copy and 2,835 in the fixed one; neither package object is
byte-identical to the retained view's, which weighs 18,472. So the control arm
republishes the image's own machine code, not merely the same source text, and
the two inside arms differ in exactly the comparison the fix changes: the
frozen body compares the clamped seconds against both filesystem limits (`if
r6 == r4`, `if r6 != r3`), while the fixed body compares it against the
original value. Nothing was compiled into the image; each component is a
package published by the loader at boot.

The fixed body is also checked against the patch that shipped it, not just
against my reading of it: `tstamp/verify_fixed_body.py` reads
`55a0c9100064`'s single hunk and asserts that every line it adds appears in
`timestamp_truncate.c` and every line it removes is gone. It passes on the
fixed body (2 added, 1 removed, 0 missing, 0 stale, 0 context lost) and fails
on the frozen body (2 missing, 1 stale), so the check discriminates rather
than always agreeing; `body-verify.csv` carries both rows.

## Selection, by function and commit

`view-selection-20261128/publication-1622.csv` (1,368 verified names, 1,334
bound entries in the retained run) is the actual list. Of the 401 indexed
post-v7.1.8 fixes, 63 touch a name that list publishes. `presence.csv` records,
per fix, two counts over the patch's distinctive lines -- those of at least 24
characters that are not a brace-only line, an include, or a comment's
continuation -- sampled up to the four longest per file and side: how many of
the sampled added lines are present in `kernel/`, and how many of the sampled
removed lines are gone. The sample is a verdict probe, not a census: in 22 of
the 63 fixes it drops added lines. The added side decides, because those lines
exist only if the fix was applied; the removed side alone does not, since many
of these patches were based on newer text than the frozen tree. Over the 63:
45 present none of their added lines and 18 present some. Of the 45, 43 are
`absent` and two add no line at all, so only the removed side can speak for
them -- 214897acc8c2 with its removal applied (`deletion-applied`) and
077ab8985ee2 with it still present (`deletion-absent`). Of the 18, 17 are
`partial` and one, a522dd871024, is `base-absent` on the rule below.

Matching lines are still not proof. a522dd871024 adds all 2 of its lines, which
alone would read "in the image", but its message says `Fixes: 669bb5af15d4` and
that base is one of the 63: it reads partial 1/4, and the frozen `fs/dcache.c`
has no `inode_notify_dead` at all, only the bare `fsnotify_inoderemove()` that
predates 669bb5. The lines match because the fix restores text that existed
before its base changed it. A fix whose declared base is a candidate the image
does not wholly hold is therefore marked `base-absent` (1 here, a522dd871024).
**No forward fix in the set is wholly in the image**; the only wholly-applied
entry is the revert 214897acc8c2.

Chosen: 55a0c91000646b008261e3b1e15d1e774f3026e4, merged 2026-11-05, "vfs:
preserve subsecond timestamps at filesystem time limits"
(`timestamp_truncate`, fs/inode.c, data row 1,283, published from
object-0_3286.o and bound). The frozen body clears `tv_nsec` whenever the
clamped seconds equal `s_time_max` or `s_time_min`; the fix clears it only
when clamping changed the seconds. Reached from `utimensat`/`touch` through
`notify_change` -> `timestamp_truncate` (three call sites, disassembled at
0xffffffff8169a12e/161/18e in the frozen `aot.vmlinux`). No config, capability
or FUSE is needed, and it is observable from an unprivileged program.

Five other published names have a fix the image lacks and a reproducer in the
patch's own message. Three are races or need a knob to observe; of the two
that are not, 01cbebb42070 needs a loop device, mkfs, tmpfs and ext4 in one
shell script, and 1ab8904ae61b, listed last, is three shell lines whose last
one succeeds on the frozen tree and fails with EINVAL once its one-line fix is
in:

- 528b383dc35d (`__detach_mounts`, published) unhashes a dentry before
  detaching the mounts on it, so a lookup cannot see what the mounts covered.
  Its program needs `open_tree(OPEN_TREE_CLONE)`, `mount()` and `umount2()`,
  i.e. CAP_SYS_ADMIN in a mount namespace, which the container hook has; this
  is a real, untried second candidate. It was not chosen because it is a race
  whose rate is what the patch reports: 528b counts 11,938 of 16,140 unlinks
  hitting it, and its reproducer section says the windows are stretched by a
  debug patch it pastes. The same program's sibling 8189ab688f5a states the
  per-run spread in one table: 27 hits in 60 s with no widening, 3,741 with a
  200 us stretch. A rate is not one pass/fail per arm, which is the shape this
  case's three arms use.
- 8189ab688f5a (`step_into_slowpath`, published) is the refwalk half of that
  race, and upstream withdrew it: 214897acc8c2 reverts it ("this bug class is
  bigger than can be fixed with this simple patch"). `presence.csv` agrees both
  ways: 8189 adds 0 of 4 and removes 0 of 0 of its lines, and the revert,
  which is deletion-only, has all 4 of its removals applied, so the image
  holds the pre-8189 text.
  Publishing 8189's body would publish a text upstream no longer has.
- 7eb84d54fac5 (`__legitimize_mnt`, `mntput_no_expire`) needs
  `/sys/kernel/debug/mnt_get_count_delay_ms` and `# CONFIG_DEBUG_FS is not
  set`; its recovered count is also observed only through that knob.
- 01cbebb42070 (`__detach_mounts`, `clone_mnt`, both published) replaces
  `mnt_stuck_children` with a `mnt_cover` marker and `knullfs`, so an
  unmounted mount no longer stays attached to its parent. Its message gives a
  twelve-line shell script that builds a tmpfs, an ext4 file on it, a loop
  device on that file, and a mount of the loop device back on the tmpfs, then
  rmdirs the tmpfs out from under the namespace. The frozen tree holds the
  pre-fix text: `mnt_stuck_children` is still the field (`fs/mount.h:100`) and
  `cleanup_mnt` walks it (`fs/namespace.c:1306`), and neither `knullfs` nor
  `mnt_cover` appears anywhere under `fs/`. `BLK_DEV_LOOP`, `EXT4_FS` and
  `TMPFS` are `=y` in the config all three arms request, but no arm's scripts
  build a filesystem image (`mkfs`, `losetup` appear in none).
- 1ab8904ae61b (`clone_mnt`, published) copies a mount without its
  `T_UNBINDABLE` bit, so a namespace made by `unshare(CLONE_NEWNS)` gets
  bindable copies of unbindable mounts. Its message gives three shell lines
  and says the last one now succeeds where it used to fail with EINVAL: `mount
  --make-unbindable /mnt`, `unshare -m --propagation unchanged`, `mount --bind
  /mnt /tmp/x`. The frozen tree holds the pre-fix text: the patch adds one
  line, and `clone_mnt` here copies only `mnt->mnt.mnt_flags`, with
  `mnt_t_flags` written nowhere in `kernel/fs/namespace.c`. It was not the one
  built and run: the arms below publish 55a0c9100064's body of
  `timestamp_truncate` and not this one.

All the other absent fixes need a missing config (below), or change a body a
program cannot drive to its changed instruction without an in-message debug
patch; the classes do not share one blocker. The copy-up ones need an xattr
the overlay cannot carry at all: upper and lower sit on `/service-data`, an
ext4 mount, with `# CONFIG_EXT4_FS_SECURITY is not set`, so no
`security.*` handler is registered and `setxattr` fails before
`ovl_copy_xattr` runs. That covers the empty-`security.capability` group, not
every overlayfs fix: 1d27da7de3f7 needs a casefolded directory, 323899b4ed23
a fanotify permission listener, 755b5c5c9277 a FUSE lower that answers
`-ERANGE`, 520ef67f47f6 and eb644ed5c6d9 the index, and 025756ee7b47,
51e7cfbd1051 and aaed66fadba2 only an idmapped overlay mount.

- 077ab8985ee2 ("ovl: fix double end_creating()"), which touches the published
  `ovl_create_real`, needs `CONFIG_UNICODE` to reach the branch; the frozen
  config has `# CONFIG_UNICODE is not set`, so its trigger cannot run here.
- 949f9d8a5580 (`ovl_get_origin_fh`) needs `index=on` plus an LSM that starts
  denying CAP_DAC_READ_SEARCH; the disk is not indexed (also
  `CONFIG_OVERLAY_FS_INDEX` unset) and `CONFIG_BPF_LSM` is unset.
- 50912a17 ("ovl: skip copy up of empty security.capability") needs an empty
  `security.capability` on a lower file, which this config cannot write
  (above), and ca62fc8c6b18 makes the same change as its 13/20 patch.
  1d27da7de3f7 and 520ef67f47f6 reproduce on a tmpfs lower, and
  `CONFIG_TMPFS_XATTR` is unset, so a tmpfs lower carries no `security.*`
  either -- and 1d27da7de3f7 needs casefold on top of that.

Why no `tools/testing/selftests/` program witnesses it: of the 401 indexed
fixes merged after v7.1.8, 63 touch a name the 1622 run publishes, and only
two of those 63 ship a selftest. Both change `set_layers_via_fds.c`, which is
already in the tree at v7.1.8 beside `dev_in_maps.c`: aaed66fadba2 edits one
of its tests, and ca62fc8c6b18 is patch 18/20 of a series whose patch 17/20
rewrites the `/tmp` mountinfo expectations the detached-mount test still fails
on here; neither patch adds the file. aaed66fadba2 also adds a new program,
`idmapped_mounts.c` (501 lines, six subtests), with its own Makefile and
.gitignore lines, and that one needs an idmapped overlay mount. The five
in-message reproducers above are not selftests and none of them was added to
the tree:

- `ca62fc8c6b18` (#18, mount setup `EPERM` when `override_creds` dropped
  CAP_SYS_ADMIN) is confirmed by an upstream test that does fail here:
  `set_layers_via_fds:set_override_creds_nomknod` fails on the frozen image
  (`guest-results-mm-1618.csv`, `reproducers-will-20261124`, 5/7 tests pass),
  and `set_layers_via_detached_mount_fds` fails on expectations that still
  look for `/tmp` paths, which this same series' patch 17/20
  ("selftests/ovl: fix detached layer mountinfo expectations") corrects. But
  the body the failure needs is `ovl_fill_super` ->
  `ovl_get_upper`/`ovl_get_layers` in `fs/overlayfs/super.c`, and the census
  has no row for any of them (`all-paths.csv`: zero rows for those three
  names out of 2,424, while it covers all 1,368 published names). The view
  cannot publish a body that is not a definition, so this test answers the
  same on both sides.
- `aaed66fadba2` ships `set_layers_via_fds.c` for
  `ovl_create_real`/`ovl_permission` -- the same file ca62fc8c6b18 touches,
  the one the reproducer set builds and runs -- and also a whole second
  program, `idmapped_mounts.c`, which nothing here built. The built file's
  result already ran equal inside and outside (`inside-outside-1622.csv`),
  because the view publishes the same text. Not `08471914d6bb` (`ns_test.c`):
  it touches no published name.

## Test program

`tstamp/tstamp_test.c` (built by `view.py --build-reproducers --selftest-group
tstamp`; build returncode 0, `readelf` returncode 0, 16512 B) discovers the
endpoints itself: the largest and smallest seconds values the filesystem keeps
as requested. It then sets each endpoint with `nsec=123456789`, and a
mid-range value with the same nsec to learn the granularity (so a whole-second
filesystem answers `na`). It writes `max_nsec`, `min_nsec`, `mid_nsec` and one
of four `RESULT` values: `kept` and `cleared` are the two verdicts, `na` when
the mid-range request was truncated (whole-second filesystem), and `error`
when a set or read-back itself failed. The exit code carries the same
distinction -- 0 kept, 1 cleared, 2 na, 3 error -- so 0 is returned only for
`kept`. It runs inside the container's cgroup (`0::/case4-nginx`, read back
from `container.cgroup`) from the hook, with its file under `/service-data` on
the same ext4 disk, once per arm under the existing 40 s limit.

Two guests were preceded by the prepare path on the host (`view.py ...
--dry-run`) and submitted only when it answered `syntax: passed`: 2368 at
22:54:54 and 2369 at 22:56:30, each stamping its own `preparation/` minutes
ahead of its `run/`. 2423 had no dry-run before its guest and its only one
came at 01:49:56, after the guest ended, its `preparation/` written at
01:50:16; see below. `tstamp/arms.csv` names, per arm, what changed against
the one before it:

- 2368 aot-out: no publication. The only arm without a view.
- 2369 aot-census-view: adds the 1,368-row view with `timestamp_truncate`
  replaced by the post-v7.1.8 body; the view arm also brings four
  `switch-workload.json` fields (`package`, `publication`, `activation`,
  `load_verified_tiers`) and the `launch.sh` split that hands the workers to
  `image-link` through a new `scoped-services.sh`. The ten prepared files it
  shares with 2368 (`container.sh`, `container-files.json`,
  `configuration.json`, `definition-programs.json`, the three `case4-*.sh`,
  the three `*-midrun.sh`) are byte-identical.
- 2423 aot-census-view-frozen: same 1,368-name selection and same receipt as
  2369; the only change is the spliced definition, whose compiled section is
  byte-identical to the one the retained view already publishes, and whose
  whole object still differs from the retained one and from 2369's. The
  receipt alone cannot show this, since both arms list the same object
  basename and the same 1,334/1,368 counts; what separates them is each arm's
  own `switch-workload.json`, whose `package` is `.../view` for 2369 and
  `.../view-frozen` for 2423, and those two packages resolve
  `tstamp-timestamp_truncate.o.gz` to different files.

The gate is re-checked for all three arms at 01:49-01:52, each prepare path
answering `syntax: passed` and naming the package its arm loads (none for
2368, `.../view` for 2369, `.../view-frozen` for 2423). The re-check writes
its prepared files -- `container.sh`, `container-files.json`, `launch.sh`,
`switch-workload.json`, `scoped-services.sh` on the two arms that scope a
package, and the helpers it shares with the other arms -- into the arm's own
directory beside `run/`, not into `run/` itself, which holds only the guest's
output; the text they replace is what regenerates: a replay into a fresh name
reproduces all eleven of 2369's files and the ten of 2368's with no
difference; of 2423's eleven, ten are byte-identical to 2369's and
`switch-workload.json` differs only in its `package`, `.../view-frozen`
against `.../view`. The measured raw output is untouched: each arm's `run/`
stops at its last guest stamp (22:58:40, 23:02:09, 01:30:38) and its
`run-output.tar.gz` keeps the same stamp, 22:58:40, 23:02:08 and 01:30:37.

2423's `preparation/` carries the re-check's 01:50:16 stamp because it records
only the first prepare into that name; 2368 and 2369 had each already written
theirs ahead of their guest. So 2423 alone had no dry-run before its guest and
its gate was only confirmed after. Its answer still rests on the receipt: the
same 1,368 function names in the same order, `tier` and `execution_tier`
verified, `load_error` 0, and a component whose compiled section is
byte-identical to the one the retained view already publishes (though the
object carrying it is not).

## Result

Three arms, one boot each. The third is the control that separates "the text
differs" from "the row is republished": it publishes the frozen image's own
body of `timestamp_truncate`, taken verbatim from `kernel/fs/inode.c` at
c6426300d8, through the same component path and the same 1,368-name selection.

| item | outside 2368 | inside, fixed body 2369 | inside, frozen body 2423 |
|---|---|---|---|
| published body for `timestamp_truncate` | none | 55a0c9100064 | c6426300d8 (image's own) |
| s_time_max / s_time_min | 15032385535 / -2147483648 | same | same |
| mid_nsec (granularity=1 ns) | 123456789 | 123456789 | 123456789 |
| max_nsec | 0 | 123456789 | 0 |
| min_nsec | 0 | 123456789 | 0 |
| RESULT | cleared | kept | cleared |
| program rc | 1 | 0 | 1 |

Both inside arms show `timestamp_truncate` loaded as its own entry and published
and restored, `load_error` 0, `tier`/`execution_tier` verified, target BTF
106547, with 1,368 verified / 0 trusted / 0 refused, 1,334 entries published
and restored, errors 0. The outside arm publishes nothing, so it has no entry,
counts or receipt to report. The two inside arms are therefore identical in
mechanism and receipt apart from the spliced definition: same package shape,
same `--scope-from-start` and `--load-verified-tiers`, the same `publication`,
`activation` and `load_verified_tiers` in `switch-workload.json`, the same
three workloads, and a byte-identical `launch.sh`; each arm's command names
its own `--view-package`, `--run` and `--out`, and each package carries the
object under its own key, but nothing else in the selection moves, and only
the arm carrying the post-v7.1.8 body changes the answer. The outside arm
differs in more than the body it publishes: `switch-workload.json` changes in
four fields (`package`, `publication`, `activation`, `load_verified_tiers`),
its `publication.rc` carries the exit of a `midrun` snapshot rather than of
`image-link`, and its `launch.sh` mounts `/service-data` and starts the three
workers itself, where the inside arms hand the same work to `image-link`: the
published view is applied to `case4-nginx` before the command starts, then
`scoped-services.sh` moves itself to `case4-controller`, mounts the disk and
starts the three workers under `case4-nginx`. That follows from the missing
package, so the pairing that carries the causal claim is the inside one, with
the outside arm as the no-publication answer the control reproduces. The
frozen-text control answers exactly as the arm with no publication at all,
which is what makes the body text the single differing input. The compiled
sections agree with the answers: the frozen-body component's
`component/timestamp_truncate` section is byte-identical to the retained
view's, 280 bytes either way (`body-compare.csv`, `compare_body.py`), so that
arm republishes the image's own machine code. The fixed body's section is 264
bytes and differs from the retained one in 106 of them, so it is the only
body whose instructions differ.

Integrity and workload status: in all three arms container-overlay,
container-root, container-files, container-server, all three client and worker
rc, and the three phase integrity checks are 0; the inside `dmesg` has 0
WARNING/BUG/Oops/panic lines (the two `kernel.log` matches are the command
line). Every wrk/pgbench error field is 0, and each test ran in the container
cgroup (`0::/case4-nginx`).

## Services and host load

| arm | nginx rps | nginx p99 ms | peer rps | peer p99 ms | pg TPS | pg latency ms | host load1 max | summed vCPU runqueue wait ms | host sampling span s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| aot-out | 10573.31 | 34.99 | 11527.24 | 29.66 | 743.380384 | 21.523 | 8.92 | 172.46 | 30.58 |
| aot-census-view | 9661.85 | 9.67 | 11722.73 | 8.44 | 776.244244 | 20.612 | 8.79 | 27.96 | 30.08 |
| aot-census-view-frozen | 9004.80 | 12.18 | 11353.44 | 9.00 | 713.084398 | 22.438 | 8.95 | 217.57 | 30.11 |

One boot per arm, three client runs of 30.04-30.11 s (nginx, peer, pgbench)
inside the one shared 4-vCPU guest, with the host sampled 28 times over
30.08-30.58 s; the values are absolute observations, not a paired throughput
comparison. The runqueue column sums each arm's four vCPU threads' `schedstat`
run-queue delays over its own sampling span, so it is a total, not a
per-thread mean or a maximum. The summed wait, nginx p99 and pg mean latency
agree on their top two: the two arms waiting longest (217.57 and 172.46 ms)
are also the two with the worst nginx p99 (34.99 and 12.18 ms) and the two
highest pgbench averages (22.438 and 21.523 ms). The pgbench p99, which the
run also records, has the same two on top (93.89 and 87.21 ms) with the view
arm lowest (82.83 ms), but swaps their order, and is about 4x the mean. They
do not agree on nginx rps, where those same two arms hold the lowest and the
highest values. Neither do the remaining numbers: aot-census-view is highest
on peer rps and pg TPS, lowest on pg latency and load1, second on nginx rps
and lowest on nginx p99. Host conditions alone do not order the three, so
nothing here is attributed to the published body.

The frozen-text arm does not sit between the other two on every number: it is
last on nginx rps, peer rps and pg TPS, and first on pg latency and load1. It
carries as much service-side variation as a differing body would. The two view
arms differ from each other on every service number, and yet the frozen replay
reproduces aot-out's `cleared` result while the fixed body does not, so the
service columns hold no body effect to attribute -- only run-to-run host
variation.

## Limits

The inside result proves this one replaced definition reaches `utimensat` in
the container scope and changes the answer, and the frozen-text control shows
the changed text, not the publication, is what changes it: republishing the
image's own body through the same component and view answers exactly as no
publication at all. It does not prove that every requested function was reached
(34 of the 1,368 names carry `bound=0` here, which is exactly the 34 whose
publication record is null: not republished in the run, though still `verified`
in the list, not native), or that the frozen image is otherwise correct. The
frozen tree is `v7.1.8-1113-gc6426300d`, 1,113 commits past v7.1.8, and it
still carries the pre-fix body, which `presence.csv` records as absent (0 of
55a0c910's two added lines, 0 of its one removed line): the fix is not in the
frozen tree even though the tree is far past the tag. The patch dates itself
2026-11-01 in its author header and is indexed as merged 2026-11-05. The arms
are single boots, so the service columns are observations, not a paired
comparison. The choice of this function is not "the only published body a test
could reach": 528b383d (`__detach_mounts`) is a reachable one that was not run
and whose result would be a race rate rather than a verdict, and 1ab8904ae61b
(`clone_mnt`) is a deterministic one that was not run either. Only this one
was built and measured; the selection argument is that it is reachable,
single-answer, and cheap to observe, not that the others cannot be reached.

No runtime check, admission rule, tuning, extra test variant or repeated
cohort was added; the paper, design and the six numbers are untouched. Raw
archives stay under one brace-expanded path:
`/workspaces/store/trees/edit-loop-native/raw/{case5-tstamp-20261128,usecase-applications/case5-tstamp-2026112*,usecase-applications/case5-dryreplay-*}`.
It covers the arm and prepare trees and the two review trees the replays were
written to.


## 2026-11-30 publication-source inventory

The retained 2026-11-28 index covers 401 commits from 26 requested paths;
63 records name a published function. Those are the historical selection
numbers above. Publication 1622 contains 1,368 verified names originating
in 315 distinct source files. The 26-path index does not cover that full
source set.

The existing tools.eval.views upstream-index entry now defaults to all
315 publication source files. Its cutoff is explicit and each listing
cache includes the cutoff date. The configured GitHub CLI supplies API
requests through its existing login; no credential is copied or printed.
The 2026-11-30 inventory is written under the persistent tree's
raw/case5-upstream-20261130, preserving the retained index and patches.
Its host dry run reports functions=1368, source_files=315, guest=false,
build=false; the single-path override reports source_files=1.

Job 2970 returns 1 after a patch-download timeout: all 315 listings and
500 patches are retained. Job 2975 returns 0 after patch retrieval uses
the authenticated API: 1,297 single-parent commits, with 139 records whose
hunk context names a published function. The listing also contains 159
merges, for 1,456 distinct listing entries. Omitting merges misses the
associated overlayfs test series present in the historical selection.
The index now decomposes merge patch series into individual commit ids.

Job 2980 returns 1 when the API cannot generate a large merge patch
(HTTP 422). Its 1,416 patch files remain. Parsing those cached files finds
13,239 distinct member commits and 183 published-function hunk contexts;
40 listing merges still have no generated patch. These cache counts do
not establish a complete post-v7.1.8 fix set. Job 2981 uses paginated
parent comparisons for the affected merges, reusing cached member patches.
The API's diff response is available for the observed merge (38,480,387
bytes), while the comparison reports 9,815 members; a combined diff does
not assign a change to its individual fix commit.

The initial [test table](../upstream-tests.csv) contains 9 source/test or
configuration records. Two changed-component pairs are complete and both
differ: timestamp_truncate jobs2368/2369 return1/0; clone_mnt jobs2945/2957
return0/1. Both inside publications report1368 verified and0 trusted.
The table carries each arm's nginx and peer requests/s and p99, PostgreSQL
transactions/s and p99, load1 maximum and summed vCPU runqueue delay.
These separate arm windows do not establish a causal service speedup.
All earlier arms remain in their original CSVs, including job2946's
1367 verified/1 trusted and the three loop setup results (2916/2917/2918,
rc3 each). No new guest runs are part of this inventory step.

Hunk context is a candidate locator, not evidence that the named body was
changed:15da1e4978dd adds a new protection-path helper after the published
mem_cgroup_calculate_protection and changes shrink_one;CONFIG_LRU_GEN is
unset. Likewise01cbebb42070's clone_mnt hunk actually changes cleanup_mnt;
its __detach_mounts change depends on new mount-cover fields and helpers.
The table names the observed source prerequisites rather than assigning
runtime exit codes to unexecuted components.

The remaining observed prerequisites are explicit:CONFIG_DEBUG_FS is
unset for7eb84d54fac5;CONFIG_UNICODE is unset for077ab8985ee2;528b383dc35d
and8189ab688f5a use an image delay patch for their reported observation.
The21b9aa3b8025 ovl_permission fix has idmapped_mounts.c in its merge series
(test commit1ec284f38b9f), but the frozen ovl_fs_type.fs_flags only contains
FS_USERNS_MOUNT, without FS_ALLOW_IDMAP. Replacing its permission body alone
does not enable an idmapped overlay mount. The retained layer-FD program
returns1 outside1618 and inside1622 with frozen definitions; its separate
selftest update is not itself a published kernel function replacement.
Further rows need their own source/test and runtime evidence before
contributing to the difference count; the full inventory is in progress.


The next component preparations cover six retained production changes:
528b383dc35d (__detach_mounts),8189ab688f5a (step_into_slowpath),
7eb84d54fac5 (__legitimize_mnt and mntput_no_expire),01cbebb42070
(__detach_mounts),077ab8985ee2 (ovl_create_real),and21b9aa3b8025
(ovl_permission):six fix versions and seven requested entry bodies.
Their source-<commit>.patch inputs beside mount/results.csv contain only
the selected production translation-unit diff. The three patch path
headers use the source basename, matching the existing producer's flat
projection input. Original upstream evidence stays in the retained patch
files; test-message delay patches are not proposal inputs. Namespace and
overlayfs headers remain the frozen inputs, so header/layout dependencies
will appear as actual preparation results. These are host component jobs;
the table's guest exit-code cells stay unchanged until a guest runs.


Job2981 returns1 on a nonzero patch request for ff7c73fca793. Its raw
cache contains2854patches and30comparison pages. The same API request
subsequently returns0 and3265bytes; job2987 resumes with the retained
cache. An intermediate cache scan finds18614member commits and185
published hunk-context candidates, with the same3inline C and4shell
program matches. These are intermediate inventory numbers.

The six committed source proposals pass their existing producer CLI host
dry runs and enter the heavy queue as2989(528b383dc35d),2990(8189ab688f5a),
2991(7eb84d54fac5,two roots),2992(01cbebb42070),2993(077ab8985ee2),and
2994(21b9aa3b8025). Each exact trial request names laneVIEW and its own
source patch; the requested memory reference is4GiB and observed available
memory before submission is24GiB. Their receipts are pending at this
record. The table has separate preparation job, return code, entry count
and stage columns; it still contains2measured guest pairs and2differences.


Component receipts2989/2990/2993/2994 return0; each preparation.json
contains1entry and the bound package exists. They prepare __detach_mounts,
step_into_slowpath,ovl_create_real andovl_permission respectively.
2991 returns1 with20frontend error diagnostics:the frozen mnt_pcp lacks
mnt_gets/mnt_puts.2992 returns1 before compilation:the forward projection
produces no new/namespace.c,then source.py raises FileNotFoundError.
No package is reported for either failure; both rows retain their inputs
and raw output. These host results carry no runtime tier or test verdict.

Index2987 returns1 on patch requestaca39607c173;4619patches and71comparison
pages remain. Its final index is still the earlier1297-record version.
The14:30 backlog puts guest test pairs before further index work.


### idmapped_mounts, jobs3005 and3006

Build3003 returns0:the unmodified upstream1ec284f38b9f program extracted
from retained seriesaaed66fadba2 compiles with the frozen selftest headers
and utils.c. Build and ELF return codes are0/0;the binary is58944bytes.
Both host arm preparations pass before guest submission. Each arm uses
4vCPUs and4096MiB through the existing runner;only ovl_permission is
replaced in the inside arm's1368-row publication request.

| Arm/job | Program rc | TAP pass/fail | nginx req/s / p99 ms | Peer req/s / p99 ms | PostgreSQL tps / p99 ms | Load1 max | vCPU runqueue ms |
|---|---:|---|---|---|---|---:|---:|
| Outside3005 |1|0/6|7811.73 /28.55|8107.64 /29.60|379.441766 /178.982|5.39|32527.828389|
| Inside3006 |1|0/6|7363.65 /126.32|9097.24 /88.19|483.819885 /233.858|16.04|21024.244337|

Both queue receipts return0. All six subtests fail while applying the
idmap:five report ovl_idmap returning-1,and the userns case reports
mount_setattr:Invalid argument. They do not reach the ownership assertions
that follow. This is the measured result for the frozen overlay support,
including the absence of FS_ALLOW_IDMAP;the permission body alone does
not supply that support.

Inside3006 actually loads ovl_permission as verified,execution_tier
verified,verified_error0,target-binding error0,published/restored true.
The view has1368verified/0trusted/0native,1334linked/restored entries,
publication/restoration errors0,refused0,pipeline_bugs0. Launch,container
overlay/root/server/files and publication rc are0 in both arms;all HTTP
error counters are0. Host windows are31.071777996s/28samples outside and
30.614568459s/26samples inside. The different host load and scheduling
windows remain part of the record;no causal service-speedup claim follows.

The table now contains3measured changed-component program pairs with
2different program exit codes. The prior timestamp,clone and preparation
records remain. Raw output is under raw/usecase-applications/
case5-idmap-20261130-aot-{out,view};the guest rc1 is separate from the
runner receipts'rc0.

Index3014 returns1 on the patch API request for8fd2b30d187f.
Its persisted partial index has6086records,161with published-function
hunk contexts. At inspection the cache contains6169patch files and118
comparison pages. A direct repetition of that request returns0 with6744
bytes. Job3028 resumes the same315-source inventory,cutoff
2026-11-30T23:59:59Z,and persistent output directory;its exact request is
/workspaces/store/queue/job-3028/trials/1796052947000882312/request.json,
laneVIEW,heavy,memory reference4GiB. Its receipt is pending at this record.

A parallel read-only scan of the retained patch cache identifies21830
member commits and186published-function hunk-context candidates. The
broad shell-pattern scan also matches20a6a9ec19e5,75f4197f1e11,
ba985ce08471,c206cdfee6c0,andeb644ed5c6d9. Each has0mount/umount/unshare
option lines,0shell-prompt lines and0numbered command lines in its patch
message;these broad matches do not establish an additional supplied test
program. The initial9-row test table remains3measured changed-component
pairs and2different exit-code pairs. This continuation adds0guest runs,
0component builds and0runtime outcomes;all prior measurements remain.
The index and cache counts above describe partial progress,not a complete
post-v7.1.8 fix inventory.

Index3028 returns1 on the e761a88cedeb patch API request. Its cache
contains6599patch files and125comparison pages;the persisted index remains
6086records/161published hunk contexts. Repeating that request returns0
with58650bytes.

The existing upstream-index action now retries transient HTTP429/500/502/
503/504 and transport failures,up to4requests with1/2/4second delays.
Other HTTP failures retain their existing path,including the422merge-member
fallback. Parallel patch requests are collected in submission order;each
failed request is recorded while successful requests continue into the
persisted index,and the action still returns nonzero if any request fails.
The prior completed index records remain inputs to the next invocation.
Five focused host diagnostics pass:503then success,502exhaustion,422without
retry,transport timeout then success,and parallel collection with1failure
and3retained records including a prior record. The production CLI dry run
reports1368functions/315source files. These are host diagnostics;this change
adds0guest runs and0new runtime verdicts. The measured table remains
3changed-component pairs with2different exit-code pairs.

### Completed source inventory, job 3032

Job 3032 returns 0 after the request/collection repair. All 315 published
source files have their dated listing cache: 1,456 unique listed commits,
including 159 merges. All 1,297 directly listed single-parent commits occur
in the resulting index (0 missing). Merge-member expansion produces 22,947
unique member records. The retained cache has 7,286 patch files and 145
comparison pages. These are inventory counts, not runtime verdicts.

Of the indexed members, 1,705 modify a published source file, and 186 have
a published function in a hunk heading. A hunk heading still does not prove
that the named function's body changed. The inline-C detector identifies
the same 3 existing candidates. Ten commits modify both a published source
file and selftest files (20 distinct selftest paths); their production
changes are attributed below rather than counted as published-body tests.

| Commit | Production change attribution | Published-body test pairs established |
|---|---|---:|
| 08471914d6bb | alloc_mnt_ns; setup_net | 0 |
| ec274bb4665c | __bpf_prog_free; bpf_timed_may_goto_save/restore | 0 |
| 695e1408eb90 | ____dev_forward_skb | 0 |
| bed1986a1932 | bpf_prog_ksym_set_name | 0 |
| 9cfc28c9a8e6 | bpf_jit_supports_large_stack; bpf_prog_stack_limit | 0 |
| 7f0f66c069ae | bpf_jit_supports_callx | 0 |
| 4532e525b286 | EXPORT_SYMBOL_GPL declarations | 0 |
| 8d75c338f0bc | NUMA/schedstats configuration handlers | 0 |
| b54aa0edf059 | per-CPU global declarations | 0 |
| c0e091f30f0d | bpf_sys_bpf_proto; bpf_kallsyms_lookup_name_proto | 0 |

No additional supplied program pair is established by this inventory.
The existing 9-row table retains 3 measured changed-component pairs,
2 different exit-code pairs, and 6 rows without a measured pair. Their
source-layout, source-configuration, source-prerequisite and
published-context-only observations remain as recorded. This continuation
adds 0 guest runs, 0 component builds and 0 runtime outcomes. The completed
inventory step does not turn the 6 remaining rows into executed tests.

### Functional source-file batch, coordinator 16:30

The new instruction expands the functional batch to actual changed
functions in the ten source/selftest coincidences, including functions
outside the original 1,368-name publication. The table now has 19 rows;
its prior 9 rows and all runtime numbers remain. Seven production-only
translation-unit inputs retain the upstream hunks, with basename path
headers for the existing flat-source producer. They select 9 roots across
08471914d6bb, ec274bb4665c, 695e1408eb90, bed1986a1932 and 7f0f66c069ae.
All 7 existing producer CLI dry runs return 0. A prepared package is still
required before any inside arm can have an actual tier or publication result.

The other five rows retain their actual kinds: 4532e525b286 removes core.c
exports; 8d75c338f0bc changes selftest configuration files; b54aa0edf059
changes softirq.c global declarations and a selftest header; c0e091f30f0d
changes syscall.c helper-prototype data. They do not supply changed function
bodies in those published source files. The stack-limit policy in
9cfc28c9a8e6 is recorded separately under the current invariant against
raising verifier budgets. No kernel, image or verifier setting changes.
This preparation step adds 0 guest runs and establishes 0 new runtime pairs.

Functional preparation jobs 3039–3045 each return 1 before C compilation.
The exact trials remain in upstream-tests.csv. Forward zero-fuzz patch
probes fail with hunk counts 1/1/2/1/1/1/1 in submission order. Every
producer then reports FileNotFoundError for projection/new/<source>.c;
0 changed translation units reach the frontend and 0 packages are produced.
These 7 preparation outcomes remain separate from runtime results; no guest
is submitted for them. Source configuration/header facts remain unchanged.

The frozen BTF identifier function still contains the two pre-fix
__btf_name_char_ok calls, and the frozen symbol-name function contains the
original snprintf/return sequence. Their upstream production edits can be
represented through the producer's existing function-definition input,
without requiring surrounding translation-unit hunks to match. That next
input form keeps the same frozen headers and native-entry ABI. It is a
changed proposal input, not a rerun of a completed guest pair.

For bed1986a1932, the existing definition-input route retains the frozen
btf_name_valid_identifier body with exactly its two upstream condition
replacements, and the frozen bpf_prog_ksym_set_name body with the upstream
four-line sanitizing loop and ctype include. The two inputs have 20 and
42 lines respectively. Both existing producer CLI dry runs return 0.
The source-patch failures 3043/3044 remain recorded; this input form changes
only these proposed C definitions and uses the same frozen recipe/headers.
No new verifier rule or compiler transformation is introduced.

Definition jobs 3050 and 3051 return 0, with one bound entry and package
for btf_name_valid_identifier and bpf_prog_ksym_set_name respectively.
Their exact trial paths remain in upstream-tests.csv. Both preparations
use the frozen recipe and headers. The earlier source-patch jobs 3043 and
3044 remain rc1 with zero entries. These host packages establish no actual
load tier or functional result; this step adds zero guests.

The BTF functional runner uses the upstream union ?foo BTF payload and
expected acceptance from bed1986a1932, the upstream nonprintable FWD
payload (INT plus __\7skb FWD, expected Invalid name), and a plain-name
control. post718-20261128/btf_names.c issues BPF_BTF_LOAD directly for
these three assertions; it is a focused extraction, not the complete
upstream test_progs suite. It does not exercise symbol sanitization in
bpf_prog_ksym_set_name. The existing case5 builder/stager accepts this
BTF group. The existing retained-view helper can append absent functions
with a verified request; actual loader tiers remain guest results.

BTF userspace build 3057 returns 0 (ELF inspection 0), producing a
16,280-byte binary. The retained-view helper appends the two BTF entries:
1,370 requested rows, with the original 1,368 rows unchanged. This is a
request count, not a verified-execution count. The core preparation marks
bpf_prog_ksym_set_name text_target=false; the BTF identifier entry is a
text target. Neither host observation proves guest admission/publication.
Both application-arm host dry runs return 0. Before KVM submission,
available host memory is 28 GiB. Jobs 3058 (outside, exact trial
1796057369769350813) and 3059 (inside, exact trial1796057370708955012)
request 4096 MiB guests and the unchanged trusted services. Both requests
are verified as VIEW. Exit codes, tiers and service metrics remain pending;
no previously completed cohort is repeated.

Outside job 3058 returns runner rc0 and btf_names rc1: plain control
loads, upstream ?foo returns -1/EINVAL with Invalid name, and the
nonprintable FWD returns -1/EINVAL as expected (2 pass, 1 fail).
Nginx is 8472.82 requests/s, p99 25.20 ms; peer is 8713.63 requests/s,
p99 25.96 ms; PostgreSQL is 541.159503 TPS, p99 144.561 ms. All HTTP
error counters are zero. Host load1 maximum is 4.33, vCPU runqueue wait
26128.227794 ms, over 31.166067385 seconds and 28 samples. This arm
publishes nothing. The inside result remains pending; these are outside
observations, not a completed changed-component comparison.

Inside job 3059 returns runner rc0 and btf_names rc0: plain and ?foo
load, nonprintable FWD returns EINVAL, giving 3 pass/0 fail versus
outside 3058's 2 pass/1 fail and program rc1. The identifier definition
is published/restored at BTF id 74650, target-binding error0, load error0.
Its verified admission returns -13 (R3 invalid scalar memory access), so
actual execution is trusted. bpf_prog_ksym_set_name also loads trusted,
verified error -13 (R6 rdonly_untrusted_mem_or_null), with BTF id0 and no
text publication; the focused program does not test its sanitization.
The view has 1368 verified/2 trusted/0 native, 1335 entries linked/restored,
0 publication/restoration errors, 0 refused and 0 pipeline bugs. This
functional difference uses a trusted changed body; it is recorded separately
from the two differing pairs whose changed bodies execute verified.

Inside nginx is 9750.07 requests/s, p99 9.52 ms; peer is 12439.43
requests/s, p99 8.33 ms; PostgreSQL is 711.251776 TPS, p99 96.581 ms.
HTTP error counters are zero. Host load1 maximum is 3.76, vCPU runqueue
wait 17.949190 ms, over 30.562891787 seconds and 28 samples. Launch,
container root/overlay/server/files, database integrity and all three HTTP
integrity phases return0. The two windows retain their measured host loads;
the service numbers are observations without an isolated performance-cause
claim. The 19-row table now has 4 measured changed-component program pairs,
3 with differing exits: 2 verified changed-body differences and this trusted
changed-body difference. All earlier preparation failures and runs remain.

For 08471914d6bb, frozen alloc_mnt_ns contains ns_tree_gen_id(new_ns),
and setup_net assigns net_cookie with ns_tree_gen_id(net). The production
edits can use the existing definition-input route: remove that allocation
call from alloc_mnt_ns, and read to_ns_common(net)->ns_id in setup_net.
The two definitions contain 34 and 33 lines; both host CLI dry runs return0.
The earlier source-patch failures3039/3040 remain recorded. No namespace
header, kernel, image, Native or compiler change is made. The upstream
ns_test.c assertions inspect nonzero namespace IDs in Landlock denial audit
and trace events. CONFIG_SECURITY_LANDLOCK is unset in the frozen isolation
configuration, so these source preparations alone cannot enable that
upstream runtime test. Host packages and actual runtime tiers remain pending.

Definition preparations3061 (alloc_mnt_ns, exact trial1796058639902970911)
and3062 (setup_net, exact trial1796058640816119126) are queued as VIEW
heavy jobs with 4GiB memory references. Available host memory is28GiB before
submission. Both read the committed definitions and frozen recipes/headers.
No new guest is submitted, and no runtime exit or tier is inferred from
these requests. The original source-patch jobs3039/3040 remain rc1.

Both definition preparations finish rc0:3061 and3062 each produce one
bound entry and package. Their original source-patch attempts3039/3040
remain rc1 with zero entries. No guest arm is added: the frozen image has
CONFIG_SECURITY_LANDLOCK unset, and the upstream runtime assertions require
Landlock denial audit/trace events. The packages establish compilation and
binding only; execution tier and publication remain unmeasured. The runtime
table stays at4 measured program pairs/3 different exits, including the
trusted BTF pair, with no completed cohort repeated.

Source attribution for the remaining functional batch is separate from
runtime observations. In695e1408eb90 the modified body is
__dev_forward_skb2; ____dev_forward_skb is its unchanged callee in the
hunk context. The table now names that actual body. For7f0f66c069ae,
the frozen core.c already defines bpf_jit_supports_callx returning false
and accepts the callx opcode in bpf_opcode_in_insntable; the upstream weak
function addition is not a missing changed definition here. Forec274bb4665c,
frozen include/linux/bpf.h contains zero timed_may_goto occurrences and
core.c has neither newly added save nor restore definition. A replacement
of __bpf_prog_free alone does not provide the new auxiliary field and
callback state. These are source observations, not guest test outcomes;
all original projection failures and the completed runtime rows remain.
