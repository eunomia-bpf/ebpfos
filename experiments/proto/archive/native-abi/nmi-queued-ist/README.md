# Queued NMI delivery and IST reuse

Question: if a second NMI is queued while an NMI handler holds live words on
IST1, can it reuse that stack before the first handler returns?

Setup: a minimal native x86 KVM guest uses one vCPU, a loaded 64-bit TSS and
an IDT NMI gate selecting IST1 at `0x1e0000`. In each of 64 trials the host
injects an actual `KVM_NMI`. The native assembly entry saves 15 registers and
calls a C++ body with four volatile stack words. That body requests another
actual `KVM_NMI`, performs finite work and checks its live words and delivery
count. It does not wait for the queued handler. Both entries return through
`IRETQ`. A separate assembly-tail I/O checkpoint, after C++ and register
restoration, lets the host observe NMI state while the hardware frame is
still live. The main loop checks that both deliveries completed.

Result: one real KVM run delivers **128 NMIs**, with **maximum C++ depth one**,
all **128 sets of scratch words intact** and zero unexpected failures.

| Observation | Trials | NMI blocked | Pending NMIs |
|---|---:|---:|---:|
| Before the first injection | 64 | 0 | 0 |
| Inside the first body, after queueing the second NMI | 64 | 1 | 1 |
| First assembly tail, before IRETQ | 64 | 1 | 1 |
| Second assembly tail, before IRETQ | 64 | 1 | 0 |
| Main loop after both returns | 64 | 0 | 0 |

Every first body still sees only its own delivery after queueing. Both bodies
use the same scratch address `0x1dff20` in every trial. Each second hardware
frame saves the same interrupted main-loop RSP (`0x1eff88`) and RIP (`0x100c2`)
as the first; none saves an instruction inside the NMI handler. The host's
first-injection RIP is `0x100c0`, the two-byte OUT instruction; saved RIP is
its following instruction. The queued NMI therefore arrives after the first
IRETQ and before that main-loop instruction executes in this run. IF/DF
remain clear at the measured boundaries and in both bodies.

What it teaches: accepting an NMI request does not mean delivering it before
the active handler returns. This ordinary queued case serializes two uses
of the same IST storage, preserving the first invocation's live words.
A C++ depth counter alone would miss the assembly tail after the body has
finished; the pending/blocking observations and saved return frames matter.
Waiting for the second delivery inside the blocked handler would prevent
this return sequence. See the [lesson](../../../../../archive/lessons/nmi-queued-ist-reuse.md).

Scope: native C++/assembly, Clang 18.1.3, KVM API 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. The fixture maps 2 MiB of supervisor RWX
memory and retains one flat-ELF RWX LOAD-segment warning. No Linux guest,
BPF verifier/JIT, private BPF stack, custom JIT or whole-image batch is used.
These explicit I/O boundaries, one queued NMI per trial and nonfaulting
IRETQ returns do not cover exceptions inside NMI, faulting returns, arbitrary
arrival times, request coalescing, timing or a general non-nesting proof.
The next question is whether an exception return inside an active NMI can
allow a queued NMI to arrive while the outer handler still owns its stack.

Raw: `results/px3-nmi-queued-ist-20261010-01/` retains compressed native guest
ELF/binary, host executable, build/disassembly and execution logs, commands
and summary. This README analyzes that run; neighboring
[measurements.csv](measurements.csv) commits all 450 records (43,809 bytes):
64 first injections, 64 queued requests, 128 assembly tails, 64 main returns,
128 body records, guest verdict and host counts. Numeric fields are decimal;
`masked_*`, `pending_*` and `injected_*` are KVM event snapshots before/after
the host action, and body records cover every delivery. Raw remains retained.
Reproduce: `python3 experiments/proto/archive/native-abi/nmi-queued-ist/run.py --out results/<new-run>`.
