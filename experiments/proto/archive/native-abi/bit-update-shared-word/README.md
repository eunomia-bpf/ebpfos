# Concurrent bit updates can lose changes to distinct bits

**Question.** Do four native BTS/BTR/BTC memory updates, with and without
LOCK, produce memory and returned carry bits consistent with one indivisible
execution order? Does choosing distinct bits avoid interference?

**Setup.** Four workers are bound before wakeup to CPUs 0–3. After a start
rendezvous, each executes one 64-bit register-indexed instruction followed
immediately by SETC. Workers either all select bit 0 or select bits 0–3
respectively, in the same aligned ordinary RAM word. BTS and BTC start with
target bits clear; BTR starts with them set. Other bits initially contain
`0xa5a5a5a500000000`. Guards surround the word. There are 128 trials per
opcode/domain/prefix combination: 1,536 trials and 6,144 operations.

Release/acquire completion separates trials; workers are joined before
module removal. Native C and independent Python enumerate all 24 worker
orders and compare both the complete final word and all four old-bit carries.
The disassembly retains six actual instruction forms, each followed by SETB
(the encoding of SETC). No software read/write expansion or forced overlap
inside an instruction is used. Only CF is measured; other flags are not.
Module-load success enables log export; recorded failures and independent
analysis supply verdicts.

GCC 13.3.0 builds a small native module against frozen `b809cfaaf37b`
headers. QEMU 8.2.2 uses real KVM, `-cpu host`, four vCPUs and 512 MiB,
reading the existing image in place: Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built
2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. The guest reports
AuthenticAMD, AMD EPYC 7R12. No LLVM replacement, BPF compilation,
verifier admission or BPF JIT ran.

**Result.** All 768 LOCK trials fit at least one complete serial order.
Three of 768 unprefixed trials fit none:

| Unprefixed control | Trials | No serial order | Memory mismatch | Median operation window, ns |
|---|---:|---:|---:|---:|
| BTS / shared bit | 128 | 0 | 0 | 820 |
| BTS / distinct bits | 128 | 0 | 0 | 760 |
| BTR / shared bit | 128 | 0 | 0 | 790 |
| BTR / distinct bits | 128 | 1 | 1 | 750 |
| BTC / shared bit | 128 | 2 | 2 | 720 |
| BTC / distinct bits | 128 | 0 | 0 | 780 |

BTR/distinct trial 104 starts with low bits `1111`, and all four carries
are 1 as expected, yet the final low bits are `1001`, retaining bits 0 and 3.
Every worker attempted its own distinct clear; two changes are absent.
BTC/shared trials 36 and 48 start at zero, finish at one after four toggles,
and return only one carry of 1 instead of the two in any serial execution.
The CSV retains the worker assignments and all carries for these cases.

The 765 other unprefixed trials fit an order; that is a bounded observation,
not an atomicity guarantee. No trial has correct final memory with an
impossible carry history. Shared BTS/BTR admit six compatible orders and
shared BTC four; all successful distinct-bit trials admit all 24. The test
does not infer a unique order where observations leave several possible.

All 1,536 guard, unrelated-bit and context checks pass: assigned CPU,
preempt count 1, IRQs enabled, no hardirq, page-fault disable count zero,
and equal before/after context. Failure count is zero; unprefixed races are
observations rather than failed expectations. All 4,610 semantic records
match the CSV. No build warning, guest BUG/WARNING, watchdog notice,
probe timeout or extraction error occurs.

LOCK operation-window medians are 780/710 ns (BTS shared/distinct),
690/660 ns (BTR), and 665/670 ns (BTC). These windows include dispatch,
SETC, clocks and contention, not isolated instruction cycles or native/BPF
entry overhead. Individual windows range from 0 to 26,760 ns; zero readings
limit timing resolution. Trial wait medians range from 42,610 to 47,815 ns,
with a maximum of 263,800 ns. Causes of timing outliers were not traced;
these data do not establish a speed ranking.

**What it teaches.** Different logical bits can still share the memory
read-modify-write footprint. Correct old-bit results do not establish that
all bit changes survived. A compiler must preserve opcode, prefix, selected
bit, old-bit result and shared memory effects together. The
[primary instruction reference](https://cdrdv2-public.intel.com/812383/253666-sdm-vol-2a.pdf#page=242)
describes CF as the old selected bit and LOCK as the atomic form. Adding
LOCK to an unlocked source changes its effects; external synchronization
or private storage is a different situation. This small AMD sample does
not establish other schedules, widths, faults, MMIO, interrupt entries,
general memory ordering or compiled replacement behavior.

**Evidence.** This README analyzes
`results/px3-bit-update-shared-word-20261010-01/`: one successful KVM run,
12 compressed raw files including full guest logs, build diagnostics,
disassembly and independent audit. The adjacent
[measurements CSV](measurements.csv) has 1,540 rows and 323,806 bytes,
retaining every trial's memory, carries, timings, guards and verdicts.
Raw checksums pass and raw remains retained. The
[lesson](../../../../../archive/lessons/distinct-bit-updates-share-a-memory-word.md)
records the distinct-bit interference. No canonical IR, BTF or image was
copied or changed; no whole-image batch ran.

```sh
python3 experiments/proto/archive/native-abi/bit-update-shared-word/run.py --out results/px3-bit-update-shared-word-<new-run>
python3 experiments/proto/archive/native-abi/bit-update-shared-word/analyze.py --out results/px3-bit-update-shared-word-<new-run>
```
