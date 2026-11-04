# INVLPG position and old-page store completion

Question: after a real remote mapping change, does the position of `INVLPG`
around streaming stores change what another CPU can observe at completion?

Setup: one native module in a four-vCPU, 512 MiB KVM Linux guest. It owns
pages A/B and a single 4-KiB `vmap` alias. CPU 1 invalidates and warms that
alias to A with IRQs/preemption disabled. CPU 0 changes its PTE to B, executes
MFENCE and publishes a shared request flag. CPU 1 then writes eight words,
one per 64-byte line, through A's retained direct alias and publishes a
separate release completion flag. CPU 2 acquire-loads completion, snapshots
all eight A words and acknowledges consumption. CPU 3 supplies atomic traffic
while consumption is pending. Three batches run 5,000 trials per variant.
Requests use shared flags; the experiment invokes no SMP callback API.

Direct-alias stores deliberately keep targeting A regardless of whether its
old virtual translation survives. There is no call, clock read or locked
operation between the tested stores/invalidation and completion publication.
After the reader finishes, CPU 1 drains stores with SFENCE, probes the alias,
performs a common cleanup INVLPG, and probes B again. The coordinator restores
the A PTE before each trial. Both pages remain allocated until all workers
exit; all CPUs invalidate the restored alias before unmapping and freeing.

Result: **75,000 trials / 600,000 word observations**, guest exit zero.

| Mode | Tested sequence before completion flag | Trials | Flag with at least one zero A word | Zero words |
|---|---|---:|---:|---:|
| 0 | Ordinary stores → INVLPG | 15,000 | 0 | 0 |
| 1 | MOVNTI; invalidation deferred until cleanup | 15,000 | 14,941 | 118,733 |
| 2 | MOVNTI → INVLPG | 15,000 | 0 | 0 |
| 3 | INVLPG → MOVNTI | 15,000 | 14,943 | 119,353 |
| 4 | MOVNTI → SFENCE → INVLPG | 15,000 | 0 | 0 |

Every nonzero A word matched its trial generation. All warm, physical-value,
post-invalidation B-read, unchanged-B, CPU-binding, timeout and measured
IRQ/preemption boundary checks passed. Before the common cleanup invalidation,
the later alias probe followed B in all 60,000 modes 0/2/3/4 trials. Mode 1's
probe still followed A in 14,900 trials and B in 100; the cause of those fresh
translations is unestablished. These probes happen **after consumption** and
are not snapshots of the translation at the completion flag. B's eight words
were unchanged throughout. CPU 3 performed 3,292,541 atomic increments.

Saved disassembly keeps mode 2's MOVNTI loop at `worker+0x427`, then branches
to INVLPG at `+0x357` and the flag store at `+0x35a`, bypassing the explicit
SFENCE. Mode 3 executes INVLPG at `+0x5ab` before its MOVNTI loop at `+0x5b7`,
then branches directly to the flag store. Mode 4's SFENCE is at `+0x34d`.
Common cleanup SFENCE at `+0x380` follows the consumption wait in every mode.
Thus cleanup did not provide the ordering tested by the reader.

What it teaches: preserving an invalidation opcode while moving it before
old-page stores loses the tested completion ordering. Translation and store
visibility must be reasoned about at their actual source positions. Intel
lists INVLPG as serializing; AMD's earlier Family 10h/12h guide lists it among
events ending write combining. These descriptions give architectural context;
the EPYC/KVM measurements remain bounded evidence on their own.
[Intel SDM, serializing instructions](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-3a-part-1-manual.pdf),
[AMD guide, Table 11](https://www.amd.com/content/dam/amd/en/documents/archived-tech-docs/software-optimization-guides/40546.pdf).
No BPF compiler/verifier/JIT ran. This establishes no generic minimum fence,
freed-page reuse, multi-CPU shootdown completion, latency or reclamation proof.

Identity: existing native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42, dynamic preemption `lazy`.
Guest CPU: `AuthenticAMD`, AMD EPYC 7R12 48-Core Processor. Module GCC 13.3.0
uses frozen `b809cfaaf37b` headers and the image's generated headers. QEMU
8.2.2 runs `-enable-kvm -cpu host -smp 4`. Image/build tools were read in place
at `.build/kvm-test-kernel-x86_64/`; no canonical IR/BTF/image was copied.

Raw: `results/px3-invlpg-completion-order-20261010-01/`, retaining compressed
console, complete guest kernel/CPU logs, module, disassembly, source headers,
configuration and commands. The original archive checksum passes. The
clock-watchdog CPU-1 timeout notice is preserved; batch durations include
coordination and scheduling and are not instruction costs. There were no
host compiler warnings or guest BUG/WARNING records, and no rerun or recovery.
Adjacent [measurements.csv](measurements.csv), **68 rows / 8,129 bytes**,
contains 15 batches, 48 initial stale samples, mapping, result, CPU, notice
and exit. All raw is retained. [Lesson](../../../../../archive/lessons/invalidation-position-versus-store-completion.md).

Reproduce: `python3 experiments/proto/archive/native-abi/invlpg-completion-order/run.py --out
results/px3-invlpg-completion-order-<unique-run>`; `--extract-only` boots no guest.
No whole-image batch or product path changed.
