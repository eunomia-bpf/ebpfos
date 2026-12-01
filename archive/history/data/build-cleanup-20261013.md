# `.build/` stale-workstream cleanup, 2026-10-13

Maintainer directive: `/workspaces` at 87% (17 GB free); `.build/` held 34 GB, of
which ~17.5 GB sat in workstream build trees untouched for over 24 hours. Remove a stale
workstream tree when nothing depends on it: no running process uses it (checked via
`/proc/*/fd` and `/proc/*/cwd`) and no committed analysis needs it as the only copy
of a result. A build tree is regenerable and its images are identified by hash in the
analyses. Keep the shared base builds `kernel-x86_64` and `kvm-test-kernel-x86_64`.

## Method

- Candidate = a direct child directory of `.build/`, not a symlink, last modified
  more than 24 h ago.
- Kept: `kernel-x86_64`, `kvm-test-kernel-x86_64` (shared bases); `wk-whole-kernel`
  and `u-scalar-computations` (live — their `initramfs.gz`/`scope.py` were open in
  running QEMU/`kvm_guest.py` processes).
- Dependency check: no process held a candidate as cwd or open file; every committed
  reference to a removed tree (`git grep '\.build/<name>'`) is an analysis-recorded
  command line or image hash, not a sole result copy.

## Result

Removed **116** stale workstream build trees, freeing **13,114,892,288 B (12.21 GiB)**.
Disk went 87% → 78%. The full list is in
[build-cleanup-20261013.csv](build-cleanup-20261013.csv).

Largest removals (MiB): `p-user-window-20261011` 921, `px3-bootstrap-btf-kfunc-20261010-01`
755, `v-core-types` 726, `p-trap-context` 695, `px3-bootstrap-loader-20261010-01` 667,
`u-narrow-gs-xadd` 654, `p-file-user-window-native` 645, `p-irq-export-native` 639,
`u-nullable-store-kernel` 614, `u-cpu-image-172` 491, `u-gs-xadd` 491,
`u-percpu-symbols` 342.

All other trees not listed were either younger than 24 h, one of the two shared
bases, or live at removal time.
