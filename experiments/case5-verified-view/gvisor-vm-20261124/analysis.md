# Case 5 isolation alternatives on will: gVisor and a stock-kernel VM

Question (todo item 20): the container workload of the verified-view arms,
isolated instead by gVisor or by a VM, with the trusted service beside it.
Container throughput/p99, the trusted service relative to Native, memory.

## Setup

- Workload = `view.py --arm native-out` (USECASE's runner, reused
  read-only): `application_cases.switch_workload --peer-services`, frozen
  Native image (`inputs/native.bzImage`, c6426300d8), 2048 MiB, 4 vCPUs on
  host CPUs 0-3, retained ext4 service disk
  (`raw/will-run-preparation-20261124/service-data/e4/disk.raw`, snapshot).
  Container = selected nginx in cgroup `case4-nginx`, own mount/UTS/IPC
  namespaces, overlay root over `/service-data/nginx`; copy-up,
  write/fsync/mmap, mode and byte check by `view.py
  --guest-file-operations`. Trusted service beside it = peer nginx (:8081)
  and PostgreSQL in `case4-peer`. Clients: 5 s warmup, one concurrent 30 s
  window, `wrk --latency -t4 -c32` per nginx, `pgbench -M prepared -c16
  -j4 -T30`.
- Runner [gvisor_vm.py](gvisor_vm.py): one hook text (view.py's, without
  the six reproducer executables, which run before the windows and are not
  part of this comparison). `--arm gvisor` adds a read-only data disk;
  `--arm vm-stock` only overrides the boot image; `--arm native-control` has
  neither and is the Native baseline under the same runner.
- gVisor data disk, built like the compilation workload's (`mke2fs -d`,
  `readonly=on`, mounted `ro`): official release 20261123.0
  `gvisor.tar.bz2`, sha512 equal to the published `.sha512`, `runsc
  version release-20261123.0` ([gvisor-disk.json](gvisor-disk.json)). The
  `latest/x86_64/runsc` URL now returns 404; releases ship one tarball with
  `runsc` plus sidecars in `gvisor-bin/` (sentry, gofer helpers).
- gVisor container: `runsc --network=host --ignore-cgroups --overlay2=none
  create/start`, OCI bundle on the disk: root `/` (the guest's own nginx
  binary and the overlay-backed html), nginx `-g 'daemon off;'`,
  pid/ipc/uts/mount namespaces, default platform systrap, directfs. The
  guest root is the initramfs, so runsc runs chrooted in a recursive bind of
  `/` (its pivot_root needs a root mount with a parent). The sandbox stays
  in `case4-nginx`.
- VM arm: Ubuntu mainline v7.1.8 `vmlinuz-7.1.8-070108-generic`, item 22's
  binary, same package URL; package sha256 `1ce06240...4fde235c` equals the
  archive CHECKSUMS; vmlinuz 17,478,144 B as in item 22's slot record.
  Passed as `boot_image`; the Native slot is untouched. Item 22's extracted
  `overlay.ko` (`modules-1390`) is insmodded (rc 0) before the hook. Same
  rootfs, hook, clients and disk.
- Host: will, 16 CPUs, concurrent with other lanes' guests (load average
  21-26 during these runs; every guest is pinned to host CPUs 0-3). Absolute
  numbers carry that contention; [results.csv](results.csv) and
  `*/contention.json` record it.

## Results

| Arm | Job | Container nginx req/s | p99 ms | Timeouts | Trusted peer nginx req/s | p99 ms | PostgreSQL tps | p99 ms | Container / peer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| native-out (USECASE, with reproducers) | 1463 | 543.25 | 1,590.00 | 40 | 592.85 | 1,530.00 | 22.98 | 4,159.1 | 0.916 |
| gvisor | 1540 | 97.30 | 1,660.00 | 19 | 2,551.11 | 992.32 | 48.77 | 1,813.8 | 0.038 |
| vm-stock | 1545 | 2,861.47 | 92.92 | 0 | 3,198.13 | 90.72 | 628.26 | 177.4 | 0.895 |
| native-control | 1548 | no-metrics | | | | | | | |

## Correctness in every completed arm

Overlay mount and bind rc 0; copy-up, write, fsync and mmap give the
expected bytes (`bytes_equal` true), mode 0600; all client rc 0; HTTP byte
and `pg_amcheck` integrity rc 0 at mid-run and after the window. Under
gVisor `runsc ps` shows nginx as sandbox pid 1 plus 4 workers, and
`runsc state` reports `running` (gvisor-1540/).

## Memory and startup

- gVisor, at the post-start capture point: `gvisor_sentry` 35.6 MiB RSS,
  gofer 11.7 MiB, plus systrap stub processes: 60,412 KiB RSS summed over
  13 processes (shared pages counted per process). The Native container at
  the same point is the nginx master, 452 KiB (1463); the stock-VM
  container 1,500 KiB (master and one worker).
- Whole-guest qemu peak RSS: 539,332 KiB (gVisor), 556,484 KiB (stock VM),
  453,044 KiB (1463). A VM per container costs one more such guest
  (2048 MiB configured here), which this lane cannot run beside the trusted
  guest under the one-guest rule.
- gVisor startup under this contention: `runsc create` 23:36:49.76, sandbox
  boot 23:36:55.68, systrap platform 23:36:57.34, nginx answered on the third
  0.1 s poll after `start`, `runsc state` 23:36:59.89: about 10 s.

## What these numbers are

- The stable comparison is inside one window: the container nginx and the
  trusted peer nginx use the same binary, configuration and client. Under
  gVisor the container serves 3.8 % of the peer's request rate with p99
  1.66 s and 19 timeouts. In the stock VM it serves 89.5 %, near the
  Native ratio of 91.6 % in USECASE's 1463 and pending in this
  runner's Native control.
- Systrap turns each nginx syscall (accept, epoll, sendfile/writev) into a
  stub/sentry switch; with four pinned host CPUs shared by other guests,
  that cost dominates. These are contended single windows, one per arm,
  not paired causal overhead estimates; absolute rates move up to 5x between
  1463 and 1545 with host load.
- The VM arm is the stock kernel hosting the same container and the trusted
  service in one guest. It gives the VM alternative's container cost on an
  unmodified kernel, not a two-VM deployment.
- gVisor uses host networking (hostinet), its faster network mode; netstack
  (`--network=sandbox`) needs `ip`/`iptables`, absent from the guest.

## Remaining

- Native control 1548 and the repeat arms started by driver.sh: 1548 waits for the queue's memory gate (12 GB available, reserve 12 GB plus guest).
- Two-guest VM deployment (container VM beside a trusted-service VM).
- Same-host comparison with the verified-view inside arm: USECASE's will
  arms record reproducers; the service windows with metrics are the phobos
  2360-2362 runs on another host.
