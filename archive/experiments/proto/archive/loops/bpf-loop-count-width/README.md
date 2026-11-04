# Captured count width and stock loop verification

**Question:** Does widening only the captured count from 32 to 64 bits
keep an upper-bound guard attached to the loop operand and change admission?
The [preceding prototype](../bpf-loop-contiguous-count-bound/README.md)
showed a guard narrowing a temporary while the loop retained range 0–255.

**Setup:** Six ordinary C entries use guarded bounds 31/32/33, each with
`unsigned records` or `unsigned long records`. Both capture
`data.records & 255` once, return zero for zero or above-bound counts, then
visit exactly that count. The mask makes their source values identical
for every raw field value; the separate `unsigned step` counter cannot
wrap in this range. It advances one per visit, independently of the
unsigned circular cursor, changed by each command byte choosing forward
or backward. Shared eight-target dispatch and recurrence bodies with
volatile writes compile once. Count type is the only paired source change.
This is a fixture contract, not a guard or work cap proposed for Linux.
Ordinary optimization determines widths and register allocation.

Clang 18.1.3/LLVM 18, BPF v3 `-O2 -g`, entries `-fno-jump-tables`,
unrolling disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM
guest boots the unchanged canonical image in place. Each entry loads
once with stock verifier/JIT/budgets unchanged. Native C variants run
separately from BPF, untimed, in the same guest. Every valid requested
count per variant runs with four command patterns (forward/backward/
alternating/random), recurrence counts 0/112 and dominant targets 0/7.
Actual inputs, permutations and command bytes are retained. An independent
single-step recurrence oracle sums signed command steps and masks only
at record reads; it emits all 0–255 counts once. Execution comparisons
cover valid guarded domains; out-of-range behavior is not executed.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches, and checks sum, final observed and unchanged inputs,
count and commands. Extraction checks empty sentinels and oracle periodicity.
Final snapshots do not prove every volatile store, fault, concurrent
mutation or Linux behavior. No cycle measurement or WK gain.

**Result:** One KVM run on Linux 7.1.8 #10 produced these
[stock verdicts/counters](admission.csv). Rejected rows are stopped at the
unchanged 1,000,000 processed-instruction limit, not completed costs.

| Capture bits | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 32 | 31 | E2BIG | 1,000,001 | 32,349 | 566 | 56 |
| 32 | 32 | E2BIG | 1,000,001 | 32,348 | 565 | 56 |
| 32 | 33 | E2BIG | 1,000,001 | 32,348 | 565 | 56 |
| 64 | 31 | Admit | 976,420 | 30,512 | 493 | 50 |
| 64 | 32 | Admit | 924,191 | 29,518 | 451 | 53 |
| 64 | 33 | E2BIG | 1,000,001 | 31,881 | 425 | 61 |

All rejections have load `rc=-7`, `errno=7` and first report
`BPF program is too large. Processed 1000001 insn`. No rejected entry
executes as BPF. All [1,040 admitted BPF checks](checks.csv) and
[3,168 native checks](native-checks.csv) match the [oracle](oracle.csv),
including 32 BPF and 96 native empty cases.

The narrow entries mask a 32-bit guard temporary separately from the
64-bit loop count; logs retain maximum 255 on `r7`. Wide entries mask
`r7` first, copy it to `r1`, then test a 64-bit subtract/unsigned-compare
range. The wide-33 rejection trace tracks the copy as scalar `id=1`,
the subtraction as `id=1-34`, and propagates the guard to `r7=1..33`.
Its first loop branch retains maximum 33. Wide-31/32 success logs contain
only final statistics (178 bytes each); detailed range evidence comes
from wide-33 ([count-ranges.csv](count-ranges.csv)). Missing trace fields
are unavailable observations, not proof that a state was never explored.

Narrow entries have 544 bytes/68 slots/64 instructions; wide entries have
536 bytes/67 slots/63 instructions. Every entry has eight calls in the
same order. Narrow-31 has 12 conditionals; all others have 11.
Despite the wider capture, the wide loop backedge compares `w8 < w7`;
the narrow backedge compares `r8 < r7`. Count width also changes control
flow/register selection, so this is not an isolated single-instruction
comparison. All 14 LLVM-reported BPF frames are zero.

Each admitted closure has 659 translated slots and 3,872 JIT bytes,
including a 328-byte entry. Native entries are each 289 bytes, with eight
calls and ten conditionals. Wide-31/32/33 unlinked entries differ only in
two immediate bytes at offsets 68/76, with identical 12 relocation
records ([wide-bytes.csv](wide-bytes.csv)). Larger bound 32 completes
with **52,229 fewer processed instructions** than 31, while maximum states
per instruction rises from 50 to 53. No timing is measured.

**What it teaches:** Widening this captured count preserves useful scalar
correspondence through the guard and changes admission at bounds 31/32.
Retaining the range still does not make bound 33 affordable. Verification
cost need not increase with the allowed count: the two completed wide
proofs show a decrease. These are fixture results, not a general threshold,
compiler rule or WK gain. A next control can compare explicit upper/zero
tests with the combined range test while keeping the captured count wide.

**Data/raw:**
[results/proto-bpf-loop-count-width-20261010/](../../../../../results/proto-bpf-loop-count-width-20261010)
retains 98 gzip files (4,337,385 bytes): compiler output, seven executed
source snapshots, KVM output, complete stock logs, admitted public code,
generated work and separate post-run inspection/script. Narrow rejection
logs are 664,816/664,867/664,867 bytes; wide-33 is 27,423 bytes.
The archive preserves 42 generated files (4,356,028 uncompressed bytes).
The adjacent 19 CSVs total 421,149 bytes, each below 1 MB. Alongside linked
extracts, [execution.csv](execution.csv), [proof-delta.csv](proof-delta.csv),
[code.csv](code.csv), [elf.csv](elf.csv), [ir.csv](ir.csv),
[frontend.csv](frontend.csv), [stack.csv](stack.csv),
[functions.csv](functions.csv), [jit-entries.csv](jit-entries.csv),
[native-functions.csv](native-functions.csv), [inputs.csv](inputs.csv),
[permutations.csv](permutations.csv) and [walks.csv](walks.csv) retain scope,
code and input details. Raw remains; byte-exact archived work retires only
after this analysis and
CSVs are pushed. No canonical IR/BTF/image copy, product/kernel change,
bytecode rewriting or whole-image batch. WK's guest helper transports
only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-count-width/run.py --out results/proto-bpf-loop-count-width-NEW
python3 experiments/proto/archive/loops/bpf-loop-count-width/extract.py --out results/proto-bpf-loop-count-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-count-width
python3 experiments/proto/archive/loops/bpf-loop-count-width/inspect-counts.py --out results/proto-bpf-loop-count-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-count-width
```
