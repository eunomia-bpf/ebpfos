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
receipts rc 0 and every step log in both output trees ending `returncode` 0
(frontend, lower, codegen, object arguments, package, bound codegen): the
script splices one definition into one flat copy of `fs/inode.c` at the
definition's own span and takes the ordinary binding and packaging steps. The
frozen-body file (`tstamp/timestamp_truncate.frozen.c`) is
`kernel/fs/inode.c`'s own text; the spliced translation unit is the tree's
file token for token once comments are removed. Textually it differs in three
ways, none of them code: a five-line comment the splice puts above the
definition, and a blank line at each end of the seam; `diff` reads 7
insertions and 0 deletions.
`tstamp/compare_body.py` reads the compiled `component/timestamp_truncate`
section out of each object (`llvm-objcopy -O binary --only-section`): the
frozen-body component is **byte-identical** to the object the retained view
already publishes (280 bytes both), while the post-v7.1.8 component is 264
bytes and differs in 106 of them. So the control arm republishes the image's
own machine code, not merely the same source text, and the two inside arms
differ in exactly the instruction the fix changes: the frozen body compares the
clamped seconds against both filesystem limits (`if r6 == r4`, `if r6 != r3`),
while the fixed body compares it against the original value. Nothing was
compiled into the image; each component is a package published by the loader at
boot.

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
per fix, two counts: how many of the patch's own distinctive added lines are
present in `kernel/`, and how many of the lines it removes are gone. The added
side decides, because those lines exist only if the fix was applied; the removed
side alone does not, since many of these patches were based on newer text than
the frozen tree. Counting added lines over the 63: 45 add none and 18 add some.
Of the 45, 43 are `absent` and two are deletion-only -- 214897acc8c2 with its
removal applied (`deletion-applied`) and 077ab8985ee2 with it still present
(`deletion-absent`). Of the 18, 17 are `partial` and one, a522dd871024, is
`base-absent` on the rule below.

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
preserve subsecond timestamps at filesystem time limits" (`timestamp_truncate`,
fs/inode.c, row 1284, published from object-0_3286.o and bound). The frozen
body clears `tv_nsec` whenever the clamped seconds equal `s_time_max` or
`s_time_min`; the fix clears it only when clamping changed the seconds.
Reached from `utimensat`/`touch` through `notify_change` -> `timestamp_truncate`
(three call sites, disassembled at 0xffffffff8169a12e/161/18e in the frozen
`aot.vmlinux`). No config, capability or FUSE is needed, and it is observable
from an unprivileged program.

Three other published names have a fix the image lacks and a reproducer in the
patch's own message, so the list above is not "one candidate" but "one
candidate that yields a verdict":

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

The remaining absent fixes need a missing config (below), or change a body a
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
two of those 63 ship one. Both are `set_layers_via_fds.c`. The three
in-message reproducers above are not selftests and none of them was added to
the tree:

- `ca62fc8c6b18` (#18, mount setup `EPERM` when `override_creds` dropped
  CAP_SYS_ADMIN) is confirmed by an upstream test that does fail here:
  `set_layers_via_fds:set_override_creds_nomknod` fails on the frozen image
  (`guest-results-mm-1618.csv`, `reproducers-will-20261124`, 5/7 tests pass),
  and `set_layers_via_detached_mount_fds` fails for `8457ca071fab`'s stale
  `/tmp` expectations. But the body the failure needs is `ovl_fill_super` ->
  `ovl_get_upper`/`ovl_get_layers` in `fs/overlayfs/super.c`, and the census
  has no row for any of them (`all-paths.csv`: zero rows for those three names
  out of 2,424, while it covers all 1,368 published names). The view cannot
  publish a body that is not a definition, so this test answers the same on
  both sides.
- `aaed66fadba2` ships `set_layers_via_fds.c` for `ovl_create_real`/
  `ovl_permission`; its subtest already ran equal inside and outside
  (`inside-outside-1622.csv`), because the view publishes the same text.
  Not `08471914d6bb` (`ns_test.c`): it touches no published name.

## Test program

`tstamp/tstamp_test.c` (built by `view.py --build-reproducers --selftest-group
tstamp`, CC0, ELF0, 16512 B) discovers the endpoints itself: the largest and
smallest seconds values the filesystem keeps as requested. It then sets each
endpoint with `nsec=123456789`, and a mid-range value with the same nsec to
learn the granularity (so a whole-second filesystem answers `na`). It writes
`max_nsec`, `min_nsec`, `mid_nsec` and one of four `RESULT` values: `kept` and
`cleared` are the two verdicts, `na` when the mid-range request was truncated
(whole-second filesystem), and `error` when a set or read-back itself failed.
The exit code carries the same distinction -- 0 kept, 1 cleared, 2 na, 3 error
-- so 0 is returned only for `kept`. It runs inside the container's cgroup
(`0::/case4-nginx`, read back from `container.cgroup`) from the hook, with its
file under `/service-data` on the same ext4 disk, once per arm under the
existing 40 s limit.

Two guests were preceded by the prepare path on the host (`view.py ...
--dry-run`) and submitted only when it answered `syntax: passed`: 2368 at
22:54:54 and 2369 at 22:56:30, each stamping its own `preparation/` minutes
ahead of its `run/`. 2423 had no dry-run before its guest and its only one
came at 01:50:16, after the guest ended; see below. `tstamp/arms.csv` names,
per arm, what changed against the one before it:

- 2368 aot-out: no publication. The only arm without a view.
- 2369 aot-census-view: adds the 1,368-row view with `timestamp_truncate`
  replaced by the post-v7.1.8 body; nothing else changes.
- 2423 aot-census-view-frozen: same 1,368-name selection and same receipt as
  2369; the only change is the spliced definition, whose compiled section is
  byte-identical to the object the retained view already publishes. The receipt
  alone cannot show this, since both arms list the same object basename and the
  same 1,334/1,368 counts; what separates them is each arm's own
  `switch-workload.json`, whose `package` is `.../view` for 2369 and
  `.../view-frozen` for 2423, and those two packages resolve
  `tstamp-timestamp_truncate.o.gz` to different files.

The gate is re-checked for all three arms at 01:49-01:52, and each prepare
path answers `syntax: passed` with its package resolved. The re-check writes
its prepared files -- `container.sh`, `container-files.json`, `launch.sh`,
`switch-workload.json`, `scoped-services.sh` and the helpers it shares with
the other arms -- into the arm's own run directory, overwriting them with text
that regenerates: a replay into a fresh name reproduces all eleven of 2369's
files and the ten of 2368's with no difference; of 2423's eleven, ten are
byte-identical to 2369's and `switch-workload.json` differs only in its
`package`, `.../view-frozen` against `.../view`. The measured raw output is
untouched: each arm's `run/` stops at its last guest stamp (22:58:40,
23:02:09, 01:30:38) and its `run-output.tar.gz` keeps the same stamp,
22:58:40, 23:02:08 and 01:30:37.

2423's `preparation/` carries the re-check's 01:50:16 stamp because it records
only the first prepare into that name; 2368 and 2369 had each already written
theirs ahead of their guest. So 2423 alone had no dry-run before its guest and
its gate was only confirmed after. Its answer still rests on the receipt: the
same 1,368 function names in the same order, `tier` and `execution_tier`
verified, `load_error` 0, and a component whose compiled section is
byte-identical to the object the retained view already publishes.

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
mechanism and receipt; the one semantic difference is the spliced definition
(each arm's command also names its own `--view-package`, `--run` and `--out`,
and each package carries the object under its own key, but nothing else in the
selection moves), and only the arm carrying the post-v7.1.8 body changes the
answer. The frozen-text control answers exactly as the arm with no publication
at all, which is what makes the body text the single differing input. The
compiled sections agree with the answers: the frozen-body component's
`component/timestamp_truncate` section is
byte-identical to the retained view's object (`body-compare.csv`,
`compare_body.py`), so that arm republishes the image's own machine code, and
the fixed body is the only one whose instructions differ.

Integrity and workload status: in all three arms container-overlay,
container-root, container-files, container-server, all three client and worker
rc, and the three phase integrity checks are 0; the inside `dmesg` has 0
WARNING/BUG/Oops/panic lines (the two `kernel.log` matches are the command
line). Every wrk/pgbench error field is 0, and each test ran in the container
cgroup (`0::/case4-nginx`).

## Services and host load

| arm | nginx rps | nginx p99 ms | peer rps | peer p99 ms | pg TPS | pg p99 ms | host load1 max | vCPU runqueue wait ms | window s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| aot-out | 10573.31 | 34.99 | 11527.24 | 29.66 | 743.380384 | 21.523 | 8.92 | 172.46 | 30.58 |
| aot-census-view | 9661.85 | 9.67 | 11722.73 | 8.44 | 776.244244 | 20.612 | 8.79 | 27.96 | 30.08 |
| aot-census-view-frozen | 9004.80 | 12.18 | 11353.44 | 9.00 | 713.084398 | 22.438 | 8.95 | 217.57 | 30.11 |

One boot per arm, three 30 s client runs (nginx, peer, pgbench) inside the
one shared 4-vCPU guest; the values are absolute observations, not a paired
throughput comparison. Runqueue wait and nginx p99 agree on their top two: the
two arms waiting longest (217.57 and 172.46 ms) are also the two with the
worst nginx p99 (34.99 and 12.18 ms). They do not agree on nginx rps, where
those same two arms hold the lowest and the highest values. Neither do the
remaining numbers: aot-census-view is highest on peer rps and pg TPS, lowest
on pg p99 and load1, second on nginx rps and lowest on nginx p99. Host
conditions alone do not order the three, so nothing here is attributed to the
published body.

The frozen-text arm does not sit between the other two on every number: it is
last on nginx rps, peer rps and pg TPS, and first on pg p99 and load1. It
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
could reach": 528b383d (`__detach_mounts`) is a second, reachable one that was
not run, and its result would be a race rate rather than a verdict; the
selection argument is why this one is the verdict-shaped candidate, not that
the others cannot be reached.
No runtime check, admission rule, tuning, extra test variant or repeated
cohort was added; the paper, design and the six numbers are untouched. Raw
archives stay under a single brace-expanded path,
`/workspaces/store/trees/edit-loop-native/raw/{case5-tstamp-20261128,usecase-applications/case5-tstamp-2026112*}`.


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
mechanism and receipt; the one semantic difference is the spliced definition
(each arm's command also names its own `--view-package`, `--run` and `--out`,
and each package carries the object under its own key, but nothing else in the
selection moves), and only the arm carrying the post-v7.1.8 body changes the
answer. The frozen-text control answers exactly as the arm with no publication
at all, which is what makes the body text the single differing input. The
compiled sections agree with the answers: the frozen-body component's
`component/timestamp_truncate` section is
byte-identical to the retained view's object (`body-compare.csv`,
`compare_body.py`), so that arm republishes the image's own machine code, and
the fixed body is the only one whose instructions differ.

Integrity and workload status: in all three arms container-overlay,
container-root, container-files, container-server, all three client and worker
rc, and the three phase integrity checks are 0; the inside `dmesg` has 0
WARNING/BUG/Oops/panic lines (the two `kernel.log` matches are the command
line). Every wrk/pgbench error field is 0, and each test ran in the container
cgroup (`0::/case4-nginx`).

## Services and host load

| arm | nginx rps | nginx p99 ms | peer rps | peer p99 ms | pg TPS | pg p99 ms | host load1 max | vCPU runqueue wait ms | window s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| aot-out | 10573.31 | 34.99 | 11527.24 | 29.66 | 743.380384 | 21.523 | 8.92 | 172.46 | 30.58 |
| aot-census-view | 9661.85 | 9.67 | 11722.73 | 8.44 | 776.244244 | 20.612 | 8.79 | 27.96 | 30.08 |
| aot-census-view-frozen | 9004.80 | 12.18 | 11353.44 | 9.00 | 713.084398 | 22.438 | 8.95 | 217.57 | 30.11 |

One boot per arm, three 30 s client runs (nginx, peer, pgbench) inside the
one shared 4-vCPU guest; the values are absolute observations, not a paired
throughput comparison. Runqueue wait and nginx p99 agree on their top two: the
two arms waiting longest (217.57 and 172.46 ms) are also the two with the
worst nginx p99 (34.99 and 12.18 ms). They do not agree on nginx rps, where
those same two arms hold the lowest and the highest values. Neither do the
remaining numbers: aot-census-view is highest on peer rps and pg TPS, lowest
on pg p99 and load1, second on nginx rps and lowest on nginx p99. Host
conditions alone do not order the three, so nothing here is attributed to the
published body.

The frozen-text arm does not sit between the other two on every number: it is
last on nginx rps, peer rps and pg TPS, and first on pg p99 and load1. It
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
could reach": 528b383d (`__detach_mounts`) is a second, reachable one that was
not run, and its result would be a race rate rather than a verdict; the
selection argument is why this one is the verdict-shaped candidate, not that
the others cannot be reached.
No runtime check, admission rule, tuning, extra test variant or repeated
cohort was added; the paper, design and the six numbers are untouched. Raw
archives stay under a single brace-expanded path,
`/workspaces/store/trees/edit-loop-native/raw/{case5-tstamp-20261128,usecase-applications/case5-tstamp-2026112*}`.
