# Case 5: a test that differs inside and outside the verified view

Question: is there a userspace test whose result differs only because the
verified view publishes a different body of a function the test reaches, and
what do the two arms report beside the trusted services?

Setup: frozen kernel c6426300d83284b1a41d6fc039ca20944912e017, the existing
Native and AOT image (neither rebuilt), the retained 1622 publication and the
existing e4 service disk, 4096 MiB, four vCPUs, container overlay/namespace
hook with nginx, trusted peer nginx and PostgreSQL. Two arms ran once each:
2368 aot-out (no publication) 22:57:39-22:58:40 UTC and 2369 aot-census-view
22:58:40-23:02:10. One component was compiled by the existing producer (job
2366, CC/LD/AR 0): `tstamp/prepare.py` splices `tstamp/timestamp_truncate.c`
into one flat copy of `fs/inode.c` at the definition's own span and takes the
ordinary binding and packaging steps. Nothing was compiled into the image; the
component is a package published by the loader at boot.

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

## Result

| item | outside 2368 | inside 2369 |
|---|---|---|
| s_time_max / s_time_min | 15032385535 / -2147483648 | same |
| mid_nsec (granularity=1 ns) | 123456789 | 123456789 |
| max_nsec | 0 | 123456789 |
| min_nsec | 0 | 123456789 |
| RESULT | cleared | kept |
| program rc | 1 | 0 |

The single differing input is the published body: inside, the receipt shows
`timestamp_truncate` loaded as its own entry from `tstamp-timestamp_truncate.o.gz`,
`load_error` 0, `tier`/`execution_tier` verified, target BTF 106547, published
and restored; the arm reports 1,368 verified/0 trusted/0 refused, 1,334
entries published and restored, errors 0. Outside there is no publication: the
same 1,368-body set is absent and the frozen native body answers.

Integrity and workload status: in both arms container-overlay, container-root,
container-files, container-server, all three client and worker rc, and the
three phase integrity checks are 0; the inside `dmesg` has 0 WARNING/BUG/
Oops/panic lines (the two `kernel.log` matches are the command line). Every
wrk/pgbench error field is 0.

## Services and host load

| arm | nginx rps | nginx p99 ms | peer rps | peer p99 ms | pg TPS | pg p99 ms | host load1 max | vCPU runqueue wait ms | window s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| aot-out | 10573.31 | 34.99 | 11527.24 | 29.66 | 743.380384 | 21.523 | 8.92 | 172.46 | 30.58 |
| aot-census-view | 9661.85 | 9.67 | 11722.73 | 8.44 | 776.244244 | 20.612 | 8.79 | 27.96 | 30.08 |

One boot per arm, both windows 30 s, the one shared 4-vCPU guest; the values
are absolute observations, not a paired throughput comparison. The outside
window's higher vCPU runqueue wait is consistent with its higher nginx p99 and
is not attributed to the view.

## Limits

The inside result proves this one replaced definition reaches `utimensat` in
the container scope and changes the answer. It does not prove that every
reached function is verified (1,334 bound rows of 1,368 requested names, other
callees native), that the frozen image is otherwise correct, or that the fix
was merged in v7.1.8 (it merged 2026-11-05, after v7.1.8 and before the
frozen commit's date; the frozen body is the pre-fix one as the test shows).
No runtime check, admission rule, tuning, extra test variant or repeated
cohort was added; the paper, design and the six numbers are untouched. Raw
archives stay under
`/workspaces/store/trees/edit-loop-native/raw/{case5-tstamp-20261128,usecase-applications/case5-tstamp-20261128-*}`.
