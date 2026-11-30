# Exception return inside an active NMI

Question: can an exception's IRETQ admit a queued NMI before an outer NMI
handler returns, and what happens to a fixed IST stack with live locals?

Setup: one minimal native x86 guest binary runs in 32 fresh, single-vCPU
KVM carriers per mode, each with 2 MiB of memory, one at a time. Actual
KVM_NMI enters through IST1, top `0x1e0000`, saves 15 registers and calls
a native C++ body holding four volatile stack words. The outer body saves
its 20-word register/hardware frame in globals and executes UD2. A real #UD
handler uses separate IST2, top `0x1c0000`; the host queues another actual
KVM_NMI there. That handler advances its saved RIP by UD2's two bytes and
returns through IRETQ. The nested NMI also returns through IRETQ.

Mode 0 leaves IST1's top unchanged. Mode 1 moves its TSS pointer to separate
storage at `0x1d0000` before UD2. After the nested return, the outer body
measures its live words and saved frame, then switches to an independent
report stack and halts. Neither mode returns through the outer NMI frame:
the fixture deliberately stops before a damaged frame could affect return.
It does not repair that frame or claim successful outer-handler completion.

Result: **128 actual NMIs and 64 #UD exceptions**, with maximum C++ NMI
depth **two** and resumed outer depth **one** in every carrier. Negative
corruption is expected; there are zero unexpected failures.

| IST1 policy | Trials | Outer scratch words changed per trial | Saved-frame words changed per trial | Hardware-frame subset changed |
|---|---:|---:|---:|---:|
| Fixed top | 32 | 4 of 4 | 12 of 20 | 2 of 5 |
| Separate top before UD2 | 32 | 0 of 4 | 0 of 20 | 0 of 5 |

All 64 exception tails report NMI blocked=1, pending=1. All nested NMI
tails report blocked=1, pending=0. At the outer body's resume checkpoint,
both are zero. Every nested frame saves RIP `0x103c1`, the instruction after
UD2 at `0x103bf`, and RSP `0x1dff30`, the outer body's live stack. Thus the
second NMI arrives after #UD's IRETQ, before the outer's next instruction,
while the outer invocation still owns its stack. IF/DF are clear at all
recorded boundaries and in both C++ bodies.

With fixed IST1, both bodies use scratch address `0x1dff30`: the second
body's own words remain intact while it overwrites all four outer words.
Across 32 trials this changes 128 outer scratch words and 384 saved-frame
words, including 64 hardware-frame words. With the separate top, nested
scratch is `0x1cff30`; all 64 bodies retain their words and the outer saved
frame remains unchanged. The saved-frame region contains 15 software-saved
registers plus RIP, CS, RFLAGS, RSP and SS; differing-word counts do not
measure store sizes or enumerate every modified byte in the guest.

What it teaches: the earlier [ordinary queued-NMI control](../nmi-queued-ist/analysis.md)
does not justify treating an entire NMI handler as non-nesting. An exception
return inside it can permit another NMI to select the same IST storage while
the first invocation is live. A changed IST pointer isolates this two-level
fixture; it is not a complete Linux entry protocol. See the
[lesson](../../../../../archive/lessons/gs-and-nmi-entry-state.md#nmi-exception-return-live-stack).

Scope: native C++/assembly with Clang 18.1.3; KVM API 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. Supervisor RWX mappings and one flat-ELF RWX
LOAD-segment warning are retained. No Linux guest entry, BPF verifier/JIT,
private BPF stack, custom JIT, canonical image copy or whole-image batch.
This deliberate UD2 recovery and one nested NMI per carrier do not cover
faulting IRETQ, deeper nesting, arbitrary arrival points, restoration of the
TSS pointer, outer-handler completion, Linux's NMI protocol or latency.

Raw: `results/px3-nmi-exception-return-20261010-01/` retains compressed guest
ELF/binary, host executable, build/disassembly and execution logs, commands
and per-carrier summaries. This README analyzes the run; neighboring
[measurements.csv](measurements.csv) commits all 576 records (59,281 bytes):
five host checkpoints, two bodies, a guest verdict and host counts for each
of 64 carriers. Numeric fields are decimal. KVM event fields are snapshots
before/after the host action; every carrier is represented. Raw remains
retained. Reproduce:
`python3 experiments/proto/archive/native-abi/nmi-exception-return/run.py --out results/<new-run>`.
