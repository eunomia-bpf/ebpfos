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
  rootfs, hook, clients and disk. After the runs the package and vmlinuz
  were removed again (one kernel per Workspace); `stock-sha256.txt` and
  `stock-CHECKSUMS.txt` hold the hashes, and `gvisor_vm.py --arm vm-stock`
  needs them re-fetched to the default path before another run.
- Host: will, 16 CPUs, concurrent with other workstreams' guests and the AOT
  census. These guests' vCPUs are pinned to host CPUs 0-3 (`pinning.json`).
  Host load and the summed vCPU run-queue wait in each window are in
  [results.csv](results.csv) (from `*/contention.json`): absolute numbers
  carry that contention.

## Results

| Arm | Job | Container nginx req/s | p99 ms | Timeouts | Trusted peer nginx req/s | p99 ms | PostgreSQL tps | p99 ms | Container / peer |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| native-out USECASE with reproducers | 1463 | 543.25 | 1,590.00 | 40 | 592.85 | 1,530.00 | 22.98 | 4,159.1 | 0.916 |
| gvisor | 1540 | 97.30 | 1,660.00 | 19 | 2,551.11 | 992.32 | 48.77 | 1,813.8 | 0.038 |
| vm-stock | 1545 | 2,861.47 | 92.92 | 0 | 3,198.13 | 90.72 | 628.26 | 177.4 | 0.895 |
| native-control | 1548 | 859.34 | 1,030.00 | 0 | 802.46 | 1,280.00 | 43.67 | 2,184.5 | 1.071 |
| gvisor | 1560 | 89.69 | 1,710.00 | 54 | 1,714.17 | 1,160.00 | 52.74 | 2,103.2 | 0.052 |
| native-control | 1562 | 390.65 | 1,610.00 | 78 | 505.84 | 1,670.00 | 20.12 | 6,058.9 | 0.772 |
| vm-stock | 1565 | 2,220.72 | 128.39 | 0 | 1,931.80 | 123.04 | 338.28 | 329.5 | 1.150 |
| gvisor | 1570 | 68.69 | 1,720.00 | 42 | 1,358.34 | 1,080.00 | 33.69 | 2,794.5 | 0.051 |
| native-control | 1577 | 566.26 | 1,150.00 | 32 | 589.73 | 1,080.00 | 16.24 | 10,725.1 | 0.960 |
| vm-stock | 1579 | 2,241.66 | 124.15 | 0 | 2,440.83 | 131.22 | 422.97 | 282.5 | 0.918 |
| gvisor | 1581 | 109.98 | 1,570.00 | 55 | 2,484.21 | 1,040.00 | 52.43 | 2,001.3 | 0.044 |
| native-control | 1584 | 866.86 | 1,360.00 | 18 | 1,199.48 | 1,410.00 | 52.89 | 2,047.1 | 0.723 |
| vm-stock | 1585 | 1,742.95 | 137.26 | 0 | 1,768.87 | 141.87 | 318.93 | 347.9 | 0.985 |
| gvisor | 1586 | 74.65 | 1,840.00 | 56 | 1,434.43 | 1,100.00 | 50.03 | 2,127.3 | 0.052 |
| native-control | 1587 | 591.73 | 1,640.00 | 80 | 460.24 | 1,660.00 | 25.60 | 6,403.0 | 1.286 |
| vm-stock | 1588 | 3,056.74 | 88.68 | 0 | 3,332.91 | 87.75 | 715.83 | 159.6 | 0.917 |
| gvisor | 1589 | 76.19 | 1,870.00 | 51 | 1,299.59 | 1,440.00 | 43.59 | 2,959.7 | 0.059 |
| native-control | 1590 | 376.95 | 1,570.00 | 75 | 365.31 | 1,670.00 | 38.09 | 4,595.4 | 1.032 |

Relative to the mean of this runner's Native control runs 1548, 1562, 1577, 1584, 1587, 1590 (same runner, same hours; each arm a single contended window):

| Arm | Job | Container req/s | Container p99 | Trusted peer req/s | Trusted peer p99 | PostgreSQL tps | PostgreSQL p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| gvisor | 1540 | 0.160 | 1.191 | 3.902 | 0.679 | 1.488 | 0.340 |
| vm-stock | 1545 | 4.701 | 0.067 | 4.891 | 0.062 | 19.172 | 0.033 |
| native-control | 1548 | 1.412 | 0.739 | 1.227 | 0.876 | 1.333 | 0.409 |
| gvisor | 1560 | 0.147 | 1.227 | 2.622 | 0.794 | 1.609 | 0.394 |
| native-control | 1562 | 0.642 | 1.156 | 0.774 | 1.143 | 0.614 | 1.136 |
| vm-stock | 1565 | 3.649 | 0.092 | 2.955 | 0.084 | 10.323 | 0.062 |
| gvisor | 1570 | 0.113 | 1.234 | 2.077 | 0.739 | 1.028 | 0.524 |
| native-control | 1577 | 0.930 | 0.825 | 0.902 | 0.739 | 0.496 | 2.010 |
| vm-stock | 1579 | 3.683 | 0.089 | 3.733 | 0.090 | 12.908 | 0.053 |
| gvisor | 1581 | 0.181 | 1.127 | 3.799 | 0.712 | 1.600 | 0.375 |
| native-control | 1584 | 1.424 | 0.976 | 1.835 | 0.965 | 1.614 | 0.384 |
| vm-stock | 1585 | 2.864 | 0.099 | 2.705 | 0.097 | 9.732 | 0.065 |
| gvisor | 1586 | 0.123 | 1.321 | 2.194 | 0.753 | 1.527 | 0.399 |
| native-control | 1587 | 0.972 | 1.177 | 0.704 | 1.136 | 0.781 | 1.200 |
| vm-stock | 1588 | 5.022 | 0.064 | 5.097 | 0.060 | 21.845 | 0.030 |
| gvisor | 1589 | 0.125 | 1.342 | 1.988 | 0.985 | 1.330 | 0.555 |
| native-control | 1590 | 0.619 | 1.127 | 0.559 | 1.143 | 1.162 | 0.861 |

## Correctness in every completed arm

Overlay mount and bind rc 0; copy-up, write, fsync and mmap give the
expected bytes (`bytes_equal` true), mode 0600; all client rc 0; HTTP byte
and `pg_amcheck` integrity rc 0 at mid-run and after the window. Under
gVisor `runsc ps` shows nginx as sandbox pid 1 plus 4 workers, and
`runsc state` reports `running` (gvisor-1540/).

## Memory and startup

- gVisor, at the post-start capture point: `gvisor_sentry` 35.6 MiB RSS,
  gofer 11.7 MiB, plus systrap stub processes: 60,412 KiB RSS summed over
  13 processes (shared pages counted per process). The Native control
  container at the same point, nginx master and 4 workers, is 4,700 KiB
  (1548): gVisor adds about 55 MiB for this container. (1463 captured only
  the master, 452 KiB; the stock VM master and one worker, 1,500 KiB.)
- Whole-guest qemu peak RSS: 539,332 KiB (gVisor), 556,484 KiB (stock VM),
  454,140 KiB (Native control 1548), 453,044 KiB (1463). A VM per container costs one more such guest
  (2048 MiB configured here), which this workstream cannot run beside the trusted
  guest under the one-guest rule.
- gVisor startup under this contention: `runsc create` 23:36:49.76, sandbox
  boot 23:36:55.68, systrap platform 23:36:57.34, nginx answered on the third
  0.1 s poll after `start`, `runsc state` 23:36:59.89: about 10 s.

## What these numbers are

- The stable comparison is inside one window: the container nginx and the
  trusted peer nginx use the same binary, configuration and client.
  Container/peer request-rate ratio per run: gVisor 0.038 (1540), 0.052 (1560), 0.051 (1570), 0.044 (1581), 0.052 (1586), 0.059 (1589); stock
  VM 0.895 (1545), 1.150 (1565), 0.918 (1579), 0.985 (1585), 0.917 (1588); Native control 1.071 (1548), 0.772 (1562), 0.960 (1577), 0.723 (1584), 1.286 (1587), 1.032 (1590) (USECASE's
  1463: 0.916). gVisor runs also show nginx timeouts in every window.
- Normalised by the Native control's mean ratio, the gVisor container keeps
  5 % of Native's container throughput; its p99 is
  1,570-1,870 ms with 19-56 timeouts per
  window (Native control 1,030-1,640 ms,
  0-80).
- Trusted service beside the gVisor container, against the Native control
  mean over interleaved rounds: peer nginx 1.99-3.90x requests/s
  and 0.68-0.99x p99, PostgreSQL 1.03-1.61x tps and
  0.34-0.55x p99. The trusted service is not slowed; the
  sandboxed container serves far fewer requests, consistent with the peer
  getting more of the shared guest CPUs.
- Stock VM: container 2.86-5.02x, trusted peer
  2.71-5.10x, PostgreSQL 9.73-21.84x of the Native
  control, in every interleaved round. That is the kernel, not an isolation
  cost: the stock config has HYPERVISOR_GUEST, PARAVIRT, KVM_GUEST,
  PARAVIRT_SPINLOCKS and PARAVIRT_CLOCK, the Native config none of them;
  the stock guest reports 0.685-0.798 steal time in
  these windows, Native reports 0 (no steal accounting). Under this host
  oversubscription the paravirtualised kernel runs the same co-located
  workload much faster. Inside the stock guest the container/peer ratio
  stays near 1, as in Native.
- Systrap turns each nginx syscall (accept, epoll, sendfile/writev) into a
  stub/sentry switch; with four pinned host CPUs shared by other guests,
  that cost dominates. Each run is one contended 30 s window; rounds
  interleave gVisor, Native control and stock VM, so drift in host load
  affects all three arms alike.
- The VM arm is the stock kernel hosting the same container and the trusted
  service in one guest. It gives the VM alternative's container cost on an
  unmodified kernel, not a two-VM deployment.
- gVisor uses host networking (hostinet), its faster network mode; netstack
  (`--network=sandbox`) needs `ip`/`iptables`, absent from the guest.

## Remaining

- All 17 jobs listed in driver.log ended Success. driver2.sh was stopped at 00:23 UTC because /workspaces fell to 23 GB free (others' data; this workstream holds about 300 MB), so round 06 has gVisor and Native control only.
- Every window ran beside other workstreams' guests and the AOT census on will (stock guests report 69-80 % steal); a quiet-lock cohort would give absolute numbers without that contention.
- gVisor netstack (`--network=sandbox`, needs `ip`/`iptables` in the guest) and the KVM platform were not run.
- Two-guest VM deployment (container VM beside a trusted-service VM).
- Same-host comparison with the verified-view inside arm: USECASE's will
  arms record reproducers; the service windows with metrics are the phobos
  2360-2362 runs on another host.
