# Item 26: ext4 Native within-boot comparison (job 1651, complete)

The last of item 26's four commands, and the one item 26 asks for separately
from the application table: an ext4 Native comparison taken from alternating
segments of a **single boot**, so the host minutes are shared by construction
rather than by pairing across boots.

## Setup

`experiments/perf/driver-upgrade/network.py` with the committed config in
[`config.json`](config.json) (`ext4-within-boot`), kernel
`inputs/native.bzImage`, 2,048 MiB / 4 vCPU, CPU0–3 pinned, `clocksource=tsc
tsc=reliable`, one 30 s segment per variant. The held-version package is
`ext4/upstream-native-2470` with `map_create` from the register-ABI package;
the capture programs are `ext4_alloc_inode` and `ext4_destroy_inode`.

Job 1651 ran 08:20:39–08:50:31 UTC and returned 0.

## Switch plan executed in full

| | value |
|---|---|
| planned segments | 11 |
| observed complete segments | 11 |
| planned adjacent pairs | 10 |
| segments observed | 10 adjacent pairs |
| guest log parse errors | 0 |

Every segment lasted its full window (29.8–30.1 s, median 30.0 s) and the
variants alternate `image, upstream, image, …` eleven times, so the boot
carries the whole switch plan without a restart.

## Switch gap between segments

The gap between one segment's end marker and the next segment's begin marker,
which bounds the switch stall the workload sees:

| switch | guest gap (s) | host gap (s) |
|---|---:|---:|
| 0→1 | 0.306 | 0.50 |
| 1→2 | 0.418 | 0.01 |
| 2→3 | 0.029 | 0.00 |
| 3→4 | 0.075 | 0.51 |
| 4→5 | 0.036 | 0.01 |
| 5→6 | 0.024 | 0.00 |
| 6→7 | 0.018 | 0.00 |
| 7→8 | 0.013 | 0.01 |
| 8→9 | 0.048 | 0.00 |
| 9→10 | 0.014 | 0.01 |

The first switch pays 0.31–0.42 s, the rest settle to 13–75 ms. The host gap
is the UART boundary as the host sees it and carries scheduling uncertainty of
up to about 0.5 s; the guest gap is the tighter number.

## Ratios, upstream over image, ten adjacent pairs

| metric | median | min | max |
|---|---:|---:|---:|
| http selected throughput | 0.9794 | 0.8257 | 1.3466 |
| http selected p99 | 1.0884 | 0.8584 | 1.4048 |
| http peer throughput | 0.9572 | 0.8930 | 0.9963 |
| http peer p99 | 1.1289 | 0.9691 | 1.4858 |
| postgres throughput | 0.8358 | 0.7872 | 1.0680 |
| postgres p99 | 1.2730 | 0.9543 | 1.9637 |
| postgres median latency | 1.1459 | 0.8495 | 1.3095 |
| redis selected throughput | 0.8299 | 0.7841 | 0.9262 |
| redis selected p99 | 1.5124 | 1.2753 | 2.2360 |
| redis-get selected throughput | 0.8312 | 0.7828 | 0.9240 |
| redis-get selected p99 | 1.5856 | 1.2854 | 2.2919 |
| build throughput | 0.6716 | 0.6648 | 1.5012 |
| build p99 | 1.1060 | 0.7074 | 1.2028 |
| build median | 1.0625 | 0.9261 | 1.1920 |

Direction: a value above 1 means the upstream-variant segment did better. The
upstream variant is slower on throughput for PostgreSQL (−16 %), Redis
(−17 %), redis-get (−17 %) and the in-guest compilation (−33 %), and its p99
is worse on every application except http selected and build; the peer
container's throughput is almost unchanged (0.957) while its p99 is 13 %
worse. HTTP on the selected container is the one application where the two
variants are within noise of each other on throughput.

## Reading it honestly

- Adjacent pairs share segments, so the ten pairs are **not** independent
  replicates; the summary records this scope explicitly. The min–max range is
  the observed spread of ten overlapping comparisons, not a confidence
  interval.
- Requests are assigned by issue time and late completions are retained, and
  host-received UART boundaries carry scheduling uncertainty of up to about
  0.5 s, which is why the guest-side gap is quoted beside the host one.
- The build row's maximum (1.50) sits far from its median (0.67), so that
  row's eleven-segment mean is dominated by one segment.
- This is a Native-only comparison in one boot; it does not produce an AoT
  number and is not the cross-image table.

## Why this result is usable while case 3 is blocked

Case 3's timed group (job 1640) dies in `copy_table` → `ebpfos_ptview_bind`
before its first timed arm ([record](../../../perf/realtime/will-20261124/ros2-qualify-native-r3-fault.md)).
This run is a different mechanism — the ext4 Native held-version switch, not
the rule bind — and it completed all eleven segments with zero parse errors,
so item 26's ext4 same-boot requirement does not depend on that fault.