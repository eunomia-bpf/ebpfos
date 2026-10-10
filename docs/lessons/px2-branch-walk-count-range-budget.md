# A single count-mask byte changed stock verification work by orders of magnitude

The [PX2 branch count-range prototype](../../experiments/proto/bpf-loop-branch-count-range/README.md)
uses a circular record walk starting at zero. Each visit dispatches to one
of eight shared recurrence functions, then reads a command choosing a
forward or backward step. A separate counter bounds visits. Six ordinary
C entries mask the captured requested count with 7, 15, 31, 63, 127 or 255.
These are separate source ranges; narrowing a mask changes allowed work
and is not a source-preserving solution for a Linux loop.

Clang 18.1.3/LLVM 18 BPF v3 emits 520-byte unlinked entries with 65 slots,
61 instructions, 11 conditionals and eight direct calls. Comparing saved
bytes finds identical 12 relocation records and exactly one changed byte
between every adjacent mask: offset 52, the low immediate byte of slot 6,
`r7 &= MAX_VISITS`. Call order, instruction layout and every other entry
byte match. The body is compiled once and shared. All 14 LLVM-reported
BPF frames are zero. This is inspection of ordinary compiler output,
not bytecode rewriting; equal unlinked structure does not imply equal
loaded addresses or JIT bytes.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. The stock
verifier admits masks 7, 15 and 31, processing respectively 8,666, 58,806
and 976,418 instructions. Total states are 274, 1,571 and 30,512; peak
states are 188, 319 and 493. Each admitted closure has 657 translated slots
and 3,861 JIT bytes, including a 317-byte entry. Static code and stack size
therefore do not predict affordable verification for a wider count range.

Masks 63, 127 and 255 all fail with load `rc=-7`, `errno=7` (E2BIG):

```text
BPF program is too large. Processed 1000001 insn
```

Their total/peak/maximum states per instruction are respectively
31,839/437/61, 31,500/446/53 and 32,349/565/56. Processed verification work
is the first reported limit; all budgets and verifier semantics remain
unchanged. Rejected counters are budget-stopped observations, not completed
costs. There is no public loaded/JIT measurement or BPF execution for them.
Different stopped state counts do not establish cheaper completed proofs.

The largest admitted tested mask is 31, consuming 97.6418% of the unchanged
1,000,000-instruction budget. The smallest rejected tested mask is 63;
intermediate bounds 32–62 are unmeasured. These samples do not prove an
exact threshold, monotonic cost, exponential growth or a particular state
pruning cause. The one-byte comparison isolates the compiler output change
within this fixture, not a general verifier performance rule.

All 896 admitted BPF checks and 8,064 separate native checks match an
independent single-step recurrence oracle. Each variant checks its full
allowed range against four command patterns, two recurrence counts and
two dominant targets. Actual inputs, permutations and command bytes are
retained. The 48 BPF and 96 native empty cases preserve zero sum and the
all-ones observed sentinel. Final snapshots also check unchanged inputs,
count and commands; they do not prove every volatile store, fault,
concurrent mutation or Linux behavior. No timing, WK gain or product
lowering is claimed. Intermediate bounds and source-preserving bounded-step
re-entry remain separate questions.

The README is the analysis for raw
`results/proto-bpf-loop-branch-count-range-20261010/`: 106 compressed files
(4,323,688 bytes), including the complete three rejection logs, executed
source snapshots, KVM output and byte-exact generated work archive. Its
18 adjacent CSVs total 561,795 bytes. In particular,
[admission.csv](../../experiments/proto/bpf-loop-branch-count-range/admission.csv)
preserves verdicts/counters and rejection tails,
[mask-bytes.csv](../../experiments/proto/bpf-loop-branch-count-range/mask-bytes.csv)
records the byte comparison, and
[execution.csv](../../experiments/proto/bpf-loop-branch-count-range/execution.csv)
records the executed scope. Seven executed sources and the separate
post-run inspection script have matching raw snapshots.
