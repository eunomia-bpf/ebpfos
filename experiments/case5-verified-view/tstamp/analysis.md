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
through the same path. Two components were compiled by the existing producer
with `tstamp/prepare.py`, in jobs 2366 (fixed body) and 2420 (frozen body)
with CC/LD/AR 0 each: the script splices one definition into one flat copy of
`fs/inode.c` at the definition's own span and takes the ordinary binding and
packaging steps. The frozen-body file
(`tstamp/timestamp_truncate.frozen.c`) is `kernel/fs/inode.c`'s own text; the
spliced translation unit equals the tree's file at statement level and differs
only by the seam blank line. `tstamp/compare_body.py` reads the compiled
`component/timestamp_truncate` section out of each object
(`llvm-objcopy -O binary --only-section`): the frozen-body component is
**byte-identical** to the object the retained view already publishes (280 bytes
both), while the post-v7.1.8 component is 264 bytes and differs in 106 of
them. So the control arm republishes the image's own machine code, not merely
the same source text, and the two inside arms differ in exactly the
instruction the fix changes: the frozen body compares the clamped seconds
against both filesystem limits (`if r6 == r4`, `if r6 != r3`), while the fixed
body compares it against the original value. Nothing was compiled into the
image; each component is a package published by the loader at boot.

The fixed body is also checked against the patch that shipped it, not just
against my reading of it: `tstamp/verify_fixed_body.py` reads
`55a0c9100064`'s single hunk and asserts that every line it adds appears in
`timestamp_truncate.c` and every line it removes is gone. It passes on the
fixed body (2 added, 1 removed, 0 missing, 0 stale, 0 context lost) and fails
on the frozen body (2 missing, 1 stale), so the check discriminates rather
than always agreeing; `body-verify.csv` carries both rows.

## Selection, by function and commit

`view-selection-20261128/publication-1622.csv` (1,368 verified names, 1,334
bound entries in the retained run) is the actual list. On the container paths
the only published function that also has a post-v7.1.8 fix reaching
userspace without a missing config is `timestamp_truncate` (fs/inode.c, row
1284, published from object-0_3286.o and bound):

- 55a0c91000646b008261e3b1e15d1e774f3026e4, merged 2026-11-05, "vfs:
  preserve subsecond timestamps at filesystem time limits". The frozen body
  clears `tv_nsec` whenever the clamped seconds equal `s_time_max` or
  `s_time_min`; the fix clears it only when clamping changed the seconds.
  Reached from `utimensat`/`touch` through `notify_change` -> `timestamp_truncate`
  (three call sites, disassembled at 0xffffffff8169a12e/161/18e in the frozen
  `aot.vmlinux`). No config, capability or FUSE is needed, and it is observable
  from an unprivileged program.
- 077ab8985ee2 ("ovl: fix double end_creating()"), which touches the published
  `ovl_create_real`, needs `CONFIG_UNICODE` to reach the branch; the frozen
  config has `# CONFIG_UNICODE is not set`, so its trigger cannot run here.
- 949f9d8a5580 (`ovl_get_origin_fh`) needs `index=on` plus an LSM that starts
  denying CAP_DAC_READ_SEARCH; the disk is not indexed (also
  `CONFIG_OVERLAY_FS_INDEX` unset) and `CONFIG_BPF_LSM` is unset.
- 50912a17 ("ovl: skip copy up of empty security.capability") and the other
  retained overlayfs fixes change `ovl_copy_xattr`/`ovl_permission` bodies but
  ship no userspace test; their kernelside triggers would be programs I write,
  not an upstream test.

Why no upstream-shipped test program witnesses it: of the 401 indexed fixes
merged after v7.1.8, 63 touch a name the 1622 run publishes, and only two of
those 63 ship a `tools/testing/selftests/` program. Both are
`set_layers_via_fds.c`:

- `ca62fc8c6b18` (#18, mount setup `EPERM` when `override_creds` dropped
  CAP_SYS_ADMIN) is confirmed by an upstream test that does fail here:
  `set_layers_via_fds:set_override_creds_nomknod` fails on the frozen image
  (`guest-results-mm-1618.csv`, `reproducers-will-20261124`, 5/7 tests pass),
  and `set_layers_via_detached_mount_fds` fails for `8457ca071fab`'s stale
  `/tmp` expectations. But the body the failure needs is `ovl_fill_super` ->
  `ovl_get_upper`/`ovl_get_layers` in `fs/overlayfs/super.c`, and the census
  has no row for any of them (`all-paths.csv`: zero hits; 0 of the 1,368
  published names). The view cannot publish a body that is not a definition,
  so this test answers the same on both sides.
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
`max_nsec`, `min_nsec`, `mid_nsec` and `RESULT=kept|cleared|na`, returns 0
only for `kept`. It runs inside the container's cgroup (`0::/case4-nginx`,
read back from `container.cgroup`) from the hook, with its file under
`/service-data` on the same ext4 disk, once per arm under the existing 40 s
limit.

Each guest was preceded by the prepare path on the host (`view.py ... --dry-run`),
and submitted only when that passed; `tstamp/arms.csv` names, per arm, what
changed against the one before it:

- 2368 aot-out: no publication. The only arm without a view.
- 2369 aot-census-view: adds the 1,368-row view with `timestamp_truncate`
  replaced by the post-v7.1.8 body; nothing else changes.
- 2423 aot-census-view-frozen: same view and same receipt as 2369; the only
  change is the spliced definition, whose compiled section is byte-identical
  to the object the retained view already publishes.

The gate was re-checked for all three arms after the fact: each prepare path
answers `syntax: passed` with its package resolved, and it writes a fresh
`preparation/` (it refuses to reuse a finished arm's, which is why the replay
ran under throwaway run names). 2423's outputs still carry their original
01:30 timestamps.

## Result

Three arms, one boot each. The third is the control that separates "the text
differs" from "the row is republished": it publishes the frozen image's own
body of `timestamp_truncate`, taken verbatim from `kernel/fs/inode.c` at
c6426300d8, through the same component path and the same view.

| item | outside 2368 | inside, fixed body 2369 | inside, frozen body 2423 |
|---|---|---|---|
| published body for `timestamp_truncate` | none | 55a0c9100064 | c6426300d8 (image's own) |
| s_time_max / s_time_min | 15032385535 / -2147483648 | same | same |
| mid_nsec (granularity=1 ns) | 123456789 | 123456789 | 123456789 |
| max_nsec | 0 | 123456789 | 0 |
| min_nsec | 0 | 123456789 | 0 |
| RESULT | cleared | kept | cleared |
| program rc | 1 | 0 | 1 |

All three arms show `timestamp_truncate` loaded as its own entry and published
and restored, `load_error` 0, `tier`/`execution_tier` verified, target BTF
106547, with 1,368 verified / 0 trusted / 0 refused, 1,334 entries published
and restored, errors 0. The two inside arms are therefore identical in
mechanism and receipt; only the spliced text differs, and only the arm
carrying the post-v7.1.8 body changes the answer. The frozen-text control
answers exactly as the arm with no publication at all, which is what makes the
body text the single differing input. The compiled sections agree with the
answers: the frozen-body component's `component/timestamp_truncate` section is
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

One boot per arm, three 30 s windows, the one shared 4-vCPU guest; the values
are absolute observations, not a paired throughput comparison. The two arms
with the higher vCPU runqueue wait (172.46 and 217.57 ms) also have the higher
nginx p99 (34.99 and 12.18 ms) and the lower nginx rps, but host load alone
does not order the three, so nothing here is attributed to the published body.
The frozen-text arm sits between the other two on every service number, which
is what one expects if the publication path itself, not the body, carries the
service-side cost.

## Limits

The inside result proves this one replaced definition reaches `utimensat` in
the container scope and changes the answer, and the frozen-text control shows
the changed text, not the publication, is what changes it: republishing the
image's own body through the same component and view answers exactly as no
publication at all. It does not prove that every reached function is verified
(1,334 bound rows of 1,368 requested names, other callees native), that the
frozen image is otherwise correct, or that the fix was merged in v7.1.8 (it
merged 2026-11-05, after v7.1.8 and before the frozen commit's date; the
frozen body is the pre-fix one as the test shows). The arms are single boots,
so the service columns are observations, not a paired comparison.
No runtime check, admission rule, tuning, extra test variant or repeated
cohort was added; the paper, design and the six numbers are untouched. Raw
archives stay under
`/workspaces/store/trees/edit-loop-native/raw/{case5-tstamp-20261128,usecase-applications/case5-tstamp-2026112*}`.
