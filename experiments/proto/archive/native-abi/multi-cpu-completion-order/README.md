# Collecting completion from three remote CPUs

Question: after three CPUs invalidate a changed mapping and write the old
page, does collecting all their completion flags make the stores visible?
Can a fence on the collecting CPU replace fences on the writers, and does
changing flags into a shared atomic count change the observed ordering?

Setup: a native module in one four-vCPU, 512 MiB KVM guest owns pages A/B
and one 4-KiB `vmap` alias. Four pinned workers rendezvous each trial with
preemption and IRQs disabled. CPUs 1/2/3 invalidate and warm their portion
of the alias to A. CPU 0 waits for all three, changes the PTE to B, executes
MFENCE and release-publishes a request. Each remote CPU writes eight A words,
one per 64-byte line, through A's retained direct alias; the three ranges
are disjoint. This keeps the writes on A independently of old-TLB eviction.
The variants below change only the tested writer/publication and reader fence
sequence. CPU 0 waits for all three individual flags with acquire loads, or
for the mode-5 shared count to reach zero, then snapshots all 24 words.

Writers wait for a separate consumption acknowledgment before common SFENCE,
a B-alias probe, cleanup INVLPG and another B probe. The coordinator resets
only after all four workers finish. Both pages stay allocated throughout;
workers are joined, the original PTE restored and all CPUs invalidate before
unmapping/freeing. Requests use shared flags, with no SMP callback API/IPI.
There is no writer call, clock read or locked operation between the tested
stores and publication except the mode-5 atomic decrement itself.

Result: **90,000 trials / 2,160,000 word observations**, guest exit zero.
Three batches of 5,000 trials per mode give 15,000 trials / 360,000 words each.
Every row starts after CPU 0 has published B and its request.

| Mode | Writer sequence → completion | Reader after completion | Stale trials | Zero A words |
|---|---|---|---:|---:|
| 0 | Ordinary stores → INVLPG → own release flag | Acquire all flags | 0 | 0 |
| 1 | INVLPG → MOVNTI → own release flag | Acquire all flags | 14,986 | 358,013 |
| 2 | INVLPG → MOVNTI → own release flag | Acquire all flags → MFENCE | 14,912 | 354,090 |
| 3 | INVLPG → MOVNTI → SFENCE → own release flag | Acquire all flags | 0 | 0 |
| 4 | MOVNTI → INVLPG → own release flag | Acquire all flags | 0 | 0 |
| 5 | INVLPG → MOVNTI → atomic decrement of shared count | Acquire-read count zero | 0 | 0 |

Modes 1/2 have 14,941/14,758 trials with at least one stale word from **each**
writer, plus 45/154 with stale words from only one or two writers. Per-writer
stale-trial counts are 14,961/14,964/14,964 in mode 1 and
14,838/14,834/14,823 in mode 2 (CPUs 1/2/3). All nonzero words matched the
trial generation. Warm, alias, unchanged-B, timeout, CPU-binding and measured
IRQ/preemption boundary error counts are zero. All later alias probes read B;
these occur after the complete snapshot and do not describe its exact TLB state.

Saved native disassembly places the reader's additional MFENCE at
`worker+0x178`, after the three flag waits and before the A loads. The common
writer branch has INVLPG at `+0x273`, MOVNTI at `+0x283`, optional mode-3
SFENCE at `+0x29b`, and the individual flag store at `+0x2b4`. Mode 5 branches
to **LOCK DECL** at `+0x43b`, replacing that store. Mode 4's MOVNTI loop at
`+0x52d` precedes INVLPG at `+0x429`. Common cleanup SFENCE at `+0x2da` follows
the consumption wait. These positions separate the tested ordering from cleanup.

What it teaches: collecting every flag and fencing the reader still exposed
remote streaming stores outstanding in this run. Writer fences and a shared
locked completion count changed that result. A compiler must preserve the
actual store kind and the ordering effects of the source completion operation;
replacing an atomic count with individual flags is not merely a change in
bookkeeping for this fixture. The count also serializes writers on one word;
this experiment measures no isolated cost or general minimum protocol.
[Lesson](../../../../../archive/lessons/collecting-completion-versus-remote-store-order.md).

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42. Guest CPU `AuthenticAMD`,
AMD EPYC 7R12 48-Core Processor; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`.
Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers plus the image's generated
headers. The native image/build tools at `.build/kvm-test-kernel-x86_64/`
were read in place; no canonical IR/BTF/image was copied. No BPF compiler,
verifier/JIT or compiled component ran, and no product/kernel path changed.
This is no reclamation, hardware-IPI, weaker-architecture or universal fence proof.

Raw: `results/px3-multi-cpu-completion-order-20261010-01/`, retaining compressed
console, recovered complete kernel/CPU logs, module, disassembly, build log,
headers, config and commands. A shutdown insertion, exactly
`[    7.924673] reboot: Power down`, broke base64 decoding after guest exit zero.
Removing only that insertion recovered a separate archive whose full gzip
checksum passes. The unchanged original console, original decoder error and
recovery metadata remain; no original decoded archive existed and no guest
rerun occurred. The independent clock-watchdog CPU-1 timeout is retained.
No host compiler warnings or guest BUG/WARNING records were found. Batch
elapsed values include coordination/scheduling and are not operation costs.
Adjacent [measurements.csv](measurements.csv) has **74 rows / 11,598 bytes**:
18 batches, 48 initial stale samples, mapping/result, CPU/exit, watchdog and
exact transport notices, original error and recovery. All raw remains retained.

Reproduce: `python3 experiments/proto/archive/native-abi/multi-cpu-completion-order/run.py --out
results/px3-multi-cpu-completion-order-<unique-run>`; `--extract-only` analyzes
an existing run without booting a guest. No whole-image batch ran.
