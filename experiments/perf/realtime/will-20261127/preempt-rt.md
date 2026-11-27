# Case 3: the ROS 2 control loop on an official PREEMPT_RT kernel (RQ7)

Coordinator, 2026-11-27. The PREEMPT_RT comparison row of case 3: the unchanged ROS 2 arm of the pair control (1725: ros2_control at 1000 Hz with simulated hardware, pgbench and stress-ng as interfering load, 4 GiB guest, 4 vCPUs pinned to host CPUs 0–3, 10 s window) booted on Debian's PREEMPT_RT build of the same release instead of our Native image.

## Inputs

- Kernel: `linux-binary-7.1.8+deb13-rt-amd64` 7.1.8-1~bpo13+1 from Debian trixie-backports (SHA256 matching the Packages index); config and System.map from `linux-base` of the same build through snapshot.debian.org (hash matched). Staged at `/workspaces/store/stock-rt-7.1.8-20261127/` with `README.md`, `SHA256SUMS` and `config-highlights.txt`. Nothing compiled. The guest reports `7.1.8+deb13-rt-amd64 #1 SMP PREEMPT_RT Debian 7.1.8-1~bpo13+1`.
- Configuration differences from our Native: PREEMPT_RT=y, HZ 250 (Native 1000), NO_HZ_FULL=y, PARAVIRT and KVM_GUEST on (Native has HYPERVISOR_GUEST off). The guest runs from its initramfs and exports through `/proc/self/pagemap`, so no module is loaded.
- Runner: `experiments/perf/realtime/run.py --boot-image` (a979f5037b), the 1725 command without `--map-create-package` (our retained map_create holder applies to our image only). Job 2009, run `20261127-coord-case3-preempt-rt`, one run.

## Result beside the two Native arms

| Arm | Execution median / p99 / p999 / max (us) | Over the 1000 us period | Completion interval p99 / p999 / max (ms) | Missing attempts | Joint | pgbench TPS (p99 ms) | Host load1 max |
|---|---|---|---|---|---|---|---|
| PREEMPT_RT 7.1.8, official build (2009) | 51.93 / 189.99 / 1,007.85 / 6,154.69 | 20 of 18,555 (0.108%) | 1.245 / 4.024 / 130.785 | 4,074 | 1.0 | 962.42 (218.92) | 3.41 |
| Native, control (1725) | 66.47 / 873.79 / 2,991.61 / 6,538.95 | 143 of 18,849 (0.759%) | 3.782 / 6.595 / 896.456 | 2,981 | 1.0 | 265.19 (976.40) | 7.60 |
| Native, global component arm (1704) | 101.05 / 258.29 / 3,125.60 / 4,351.91 | 20 of 15,394 (0.130%) | 1.311 / 4.168 / 6.195 | 88 | 1.0 | 748.83 (89.12) | 6.96 |

- On the PREEMPT_RT kernel the controller misses its period in 0.108% of updates, against 0.759% for the Native control and 0.130% for the Native global component arm; its execution p99 is 190 us against 874 us and 258 us.
- Its worst completion gap is 130.8 ms (one logged overrun of 129.9 ms), and it records the most missing attempts (4,074).
- The host was lighter during this run (load1 max 3.41 against 7.60 and 6.96; vCPU run-queue wait 1,685 ms against 13,386 ms and 1,674 ms), and the kernels differ in more than the preemption model (tick rate, paravirtualisation), so the rows are absolute observations, not paired estimates.
- The per-process scoped arm on our image stays blocked by the publication fault in `ebpfos_ptview_bind` (fe05ea8655); a fix needs a kernel rebuild, which the freeze excludes.

Raw output: `raw/realtime/20261127-coord-case3-preempt-rt/pilot-native/` (metrics.json, run-output.tar.gz, run-serial.log.gz).
