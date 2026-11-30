# Unprefixed memory XADD loses increments and repeats tickets

**Question.** Does memory XADD without LOCK provide unique old-value tickets
under four-vCPU contention? What changes with an explicit LOCK prefix?

**Setup.** Four workers, bound before wakeup to CPUs 0–3, each execute
1,024 native XADD +1 operations on one aligned ordinary RAM counter.
There are 16 trials per 32/64-bit width and unprefixed/LOCK control. A start
rendezvous admits all workers; there is no synchronization inside the loop.
Every full returned register is saved in a private worker slice. Release/acquire
completion separates trials, and workers are joined before snapshot export.
A small C++ reader writes the little-endian 64-bit tickets to `tickets.log`;
the compressed guest archive retains every return.

The wide counter starts at zero. The narrow counter starts at
`0xa5a5a5a500000000`, with `0xfeedface00000001` in each input register;
only its low word contributes to addition. Guards surround the counter.
Native C counts returns; independent Python recomputes every aggregate from
the exported words, checks the locked interval `0..4095`, and extracts each
worker's stream summary. Disassembly retains both XADD widths, with and
without F0, and full-register ticket stores. Flags are not measured.
Module-load success enables export; verdicts use recorded failure counts
and independent audit.

GCC/G++ 13.3.0 builds against frozen `b809cfaaf37b` headers. QEMU 8.2.2 runs
real KVM, `-cpu host`, four vCPUs and 512 MiB, reading the existing image
in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. The guest reports
AuthenticAMD, AMD EPYC 7R12. No LLVM replacement, BPF compilation,
verifier admission or BPF JIT ran.

**Result.** One final guest completes 64 trials / 262,144 operations.
Every exported return, native aggregate, guard and context check agrees
with independent analysis. Unlocked races are observed outcomes.

| Control / width | Trials with losses / duplicates | Final counter range | Lost increments | Duplicate returns |
|---|---:|---:|---:|---:|
| Unprefixed / 32 bits | 16 / 16 | 1,024–2,967 | 44,410 | 44,033 |
| Unprefixed / 64 bits | 16 / 16 | 1,024–1,575 | 47,515 | 47,147 |
| LOCK / 32 bits | 0 / 0 | 4,096 | 0 | 0 |
| LOCK / 64 bits | 0 / 0 | 4,096 | 0 | 0 |

Each locked trial returns every integer `0..4095` exactly once. Unprefixed
trials lose 91,925 increments and return 91,180 duplicates. Loss compares
final memory with 4,096; duplicates count repeated returned values. These
are different measurements. Six narrow and ten wide unlocked trials return
values at or above their final counter, totaling 1,050 observations: the
final snapshot does not bound tickets already handed to callers. Wide
worker streams also contain 256 within-worker repeats and four adjacent
decreases. These are measured frequencies, not schedule-independent bounds.
No forced mid-instruction schedule or software load/store expansion is used.

All 131,072 narrow returns clear their initial upper register bits; all
32 narrow trials retain memory's upper `0xa5a5a5a5`. Returns remain in
`0..4095`. Guards/context checks pass: assigned CPUs, preempt count 1,
IRQs enabled, no hardirq, page-fault disable count zero, and equal before/after
state. No final-build warning, guest BUG/WARNING, watchdog notice, probe
timeout or extraction error occurs. All 194 semantic records match the CSV.
Export is exactly 2,097,152 bytes, covering every operation.

| Worker batch median, ns, for 1,024 operations | Unprefixed | LOCK |
|---|---:|---:|
| 32 bits | 19,670 | 42,970 |
| 64 bits | 19,350 | 40,340 |

Times include loops, ticket stores, dispatch, clocks and contention, not
isolated instruction cycles or native/BPF overhead. The faster unlocked
loop gives a different concurrency result. Maximum worker time is 206,840 ns.
Trial medians including wakeup/completion are 65,830/65,120 ns unprefixed
and 118,955/160,940 ns locked (32/64 bits); maximum wait is 4,040,540 ns.
Outlier causes were not traced.

The initial host build stopped at the absent `no_llseek` initializer.
Removing that unused callback produced the final run; seeking was not tested.
Original source and diagnostics remain retained. The first attempt makes
no KVM execution claim.

**What it teaches.** Memory XADD does not inherit XCHG's implicit locking.
A compiler must model opcode, memory form and prefix separately, preserving
the update and returned old value. The
[primary XADD reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=25)
identifies LOCK as the atomic form; the
[earlier XCHG control](../xchg-memory-implicit-lock/analysis.md) tests its
different rule. This is a bounded native AMD observation, not a concurrency
proof. Private or externally synchronized operands are a different situation;
adding LOCK changes effects and costs. Faults, MMIO, other widths,
interrupt entries and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-xadd-memory-ticket-races-20261010-01/` (host build failure,
seven compressed files) and
`results/px3-xadd-memory-ticket-races-20261010-02/` (final KVM run,
15 compressed files, including all tickets and the preceding audit version).
[Measurements CSV](measurements.csv): 71 rows, 13,620 bytes—two initial
diagnostic rows and 69 final rows.
[Worker-stream CSV](ticket-streams.csv): 256 rows, 22,418 bytes.
Raw is compressed, checksums pass and raw is retained. Lessons:
[XADD locking](../../../../../archive/lessons/memory-xadd-needs-lock-for-shared-tickets.md)
and [the existing no_llseek trap](../../../../../archive/lessons/removed-no-llseek-fixture.md).
No canonical IR, BTF or image was copied or changed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/xadd-memory-ticket-races/run.py --out results/px3-xadd-memory-ticket-races-<new-run>
python3 experiments/proto/archive/native-abi/xadd-memory-ticket-races/analyze.py --out results/px3-xadd-memory-ticket-races-<new-run>
```
