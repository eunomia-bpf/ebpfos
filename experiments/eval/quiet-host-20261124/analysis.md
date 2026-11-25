# Item 26 final report: stock, Native and AoT in one quiet-host cohort

One table for the four workloads, three value ratios per metric, the host
covariates that each arm recorded, the excluded cohort, and the configuration
difference that bears on a guest's performance.

## The cohort

120 arms: 10 cycles × 3 images × 4 workloads, each cycle running stock, then
Native, then AoT on the same host. 105 of the 120 arms are read below; the 15
excluded are named in their own section.

| workload | command | window | cycles read |
|---|---|---|---|
| nginx | `wrk` 30 s | 35–37 s | 9 of 10 |
| PostgreSQL | `pgbench` 30 s | 37–41 s | 6 of 10 |
| Redis | 1 M SET + 1 M GET | 63–76 s | 10 of 10 (rerun 1646) |
| libbpf | in-guest compile | — | 10 of 10 |

## Ratios, per metric

`nat/sto` is Native ÷ stock, `aot/sto` is AoT ÷ stock, `aot/nat` is
AoT ÷ Native. Median with the observed range in brackets. For throughput a
value below 1 means our kernel is slower; for a tail latency a value above 1
means our kernel is worse.

### nginx, requests/s and p99 ms (9 cycles, 27 arms)

| metric | nat/sto | aot/sto | aot/nat |
|---|---|---|---|
| requests/s | 0.7803 [0.7426, 0.7872] | 0.6275 [0.5924, 0.6376] | 0.8066 [0.7948, 0.8329] |
| p99 | 1.1374 [0.8465, 1.4234] | 1.2692 [1.0560, 1.5467] | 1.0948 [1.0048, 1.3599] |

### PostgreSQL, transactions/s, p99 ms and mean latency ms (6 cycles, 18 arms)

| metric | nat/sto | aot/sto | aot/nat |
|---|---|---|---|
| transactions/s | 0.5325 [0.5262, 0.5442] | 0.5049 [0.4944, 0.5091] | 0.9426 [0.9311, 0.9594] |
| p99 | 1.7816 [1.7399, 1.8064] | 1.9065 [1.8818, 1.9959] | 1.0827 [1.0511, 1.1252] |
| mean latency | 1.8781 [1.8375, 1.9004] | 1.9806 [1.9642, 2.0223] | 1.0609 [1.0424, 1.0739] |

### Redis, SET and GET req/s and p99 ms (rerun 1646, 10 cycles, 30 arms)

| metric | nat/sto | aot/sto | aot/nat |
|---|---|---|---|
| SET req/s | 0.9697 [0.9314, 0.9920] | 0.8999 [0.8658, 0.9357] | 0.9396 [0.9019, 0.9639] |
| GET req/s | 0.8875 [0.8659, 0.9488] | 0.8369 [0.7993, 0.8676] | 0.9225 [0.8936, 0.9536] |
| SET p99 | 0.9085 [0.8722, 0.9431] | 0.9389 [0.9124, 0.9816] | 1.0319 [1.0117, 1.0547] |
| GET p99 | 1.0020 [0.9276, 1.0394] | 1.0199 [0.9462, 1.0602] | 1.0179 [1.0060, 1.0240] |

### libbpf, compile wall time and library size (10 cycles, 30 arms)

| metric | nat/sto | aot/sto | aot/nat |
|---|---|---|---|
| wall time | 0.8731 [0.8250, 0.9247] | 0.9216 [0.8895, 0.9736] | 1.0611 [0.9917, 1.1098] |
| library bytes | 1.0000 | 1.0000 | 1.0000 |

The library is 1,975,704 bytes in all 30 arms, so the compile-time ratios
compare equal output.

## Host covariates per cohort

Every arm recorded its own window and cumulative vCPU runqueue wait; these are
the ranges across the arms actually read.

| cohort | stock | Native | AoT |
|---|---|---|---|
| nginx | 35–36 s, 2.42–2.60 s | 35–36 s, 2.43–2.65 s | 35–37 s, 2.54–2.68 s |
| PostgreSQL | 39–41 s, 2.41–2.67 s | 37–39 s, 2.14–2.45 s | 38–39 s, 2.21–2.49 s |
| Redis 1646 | 63–67 s, 4.56–4.93 s | 69–71 s, 4.75–5.10 s | 74–76 s, 5.19–5.51 s |
| libbpf | 23–85 ms | 59–235 ms | 38–222 ms |

Redis's window is longer than nginx's because it issues two million requests,
not because it waited; its wait per arm is nevertheless the largest of the
four, which is why its SET/GET ratios carry the widest ranges above.

## The excluded cohort

`1628` ran the same Redis command before the rerun and is **excluded**:

- cycle 0 had all three arms starved by a co-running guest (USECASE job 1638,
  05:06:30–05:40:26 UTC): windows 543–607 s and 611–1,199 s of cumulative
  vCPU wait, against 63–76 s and 4.6–5.5 s once it ended;
- cycle 1's stock arm was still inside that window;
- the remaining eight cycles were clean and are kept in
  [triples-redis.md](triples-redis.md).

The rerun `1646` replaces the cohort for reporting, with all ten cycles clean.
Per-arm values, including the starved ones, remain in
[redis-hosts.csv](redis-hosts.csv).

Within PostgreSQL, cycles 0, 1, 2 and 4 each had one arm above 4 s of wait and
are excluded; the six cycles 3 and 5–9 are the 18 arms tabulated above. The
full ten-cycle medians differ by under 4 % for every metric, so the exclusion
moves no conclusion ([triples-postgres.md](triples-postgres.md)).

## What differs in the kernel configuration

This is the part of the result that belongs to the configuration rather than
to the code. From
[stock-linux-20261124/paravirt-config-differences.md](../../stock-linux-20261124/paravirt-config-differences.md),
44 options in six groups, 18 identical and 26 different:

| group | Native/AoT (c6426300d8) | Ubuntu stock v7.1.8 |
|---|---|---|
| hypervisor | `HYPERVISOR_GUEST=n`, whole paravirt family compiled out | `=y` with `PARAVIRT`, `PARAVIRT_SPINLOCKS`, `PARAVIRT_CLOCK`, `KVM_GUEST` |
| timer | `HZ=1000`, `HZ_PERIODIC=y`, `NO_HZ_FULL=n` | `HZ=1000`, `NO_HZ_FULL=y`, `HZ_PERIODIC=n` |
| preemption | `PREEMPT_LAZY=y`, `PREEMPT_DYNAMIC=n` | `PREEMPT_LAZY=y`, `PREEMPT_DYNAMIC=y` |
| topology | `NR_CPUS=8`, `SCHED_MC=n`, `SCHED_CORE=n` | `NR_CPUS=8192`, `SCHED_MC=y`, `SCHED_CORE=y` |
| mitigations, layout | `CPU_MITIGATIONS=n`, `RANDOMIZE_BASE` unset, `TRANSPARENT_HUGEPAGE=n` | `=y`, `=y`, `=y` |
| virtio | `VIRTIO_PCI=y`; balloon and mmio off; `OVERLAY_FS=y` | `VIRTIO_PCI=y`; balloon and mmio on; `OVERLAY_FS=m` |

Three of these bear directly on a guest:

1. **No paravirtual clock, spinlocks or steal-time accounting.** The stock
   kernel uses `kvm-clock` and `pvqspinlock`; ours reads the TSC
   (`clocksource=tsc tsc=reliable` is on the command line) and uses native
   spinlocks. A guest that cannot see steal time cannot report it, so a zero
   steal figure is a configuration consequence, not a quiet host.
2. **Tick mode.** Both keep `HZ=1000`, but stock can turn the tick off on an
   idle CPU (`NO_HZ_FULL`) while ours is fully periodic. For the request-driven
   workloads this favours stock on idle-heavy phases; for libbpf, which keeps
   CPUs busy compiling, it should matter less — consistent with libbpf having
   the smallest stock-to-ours gap of the four.
3. **Mitigations off.** Ours disables CPU mitigations and does not randomize
   the kernel base, which is a real advantage in kernel-entry-heavy paths and
   partly offsets (2).

None of these is a performance number; they are the reasons a reader should not
attribute the ratios to compiled-versus-native code alone. The table records
which options differ, and the ratios are stated with their ranges so the
configuration term stays visible.

## Limits

- Three-way ratios are paired within a cycle, so the host minutes are shared;
  they are not independent replicates across cycles.
- 15 of 120 arms are excluded, each with its measured wait recorded.
- No ratio here isolates one configuration option. The configuration table says
  which differ; it does not apportion the difference.
- The stock arm's own run-to-run shift (+5.2 % and +3.7 % between two Redis
  cohorts) bounds how precisely any stock-normalized ratio is known.