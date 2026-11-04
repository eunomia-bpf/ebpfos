# Wide captured count: separate tests versus decrement range test

**Question:** Do two equivalent guard forms change generated code,
stock admission or verification work with the captured count kept wide?
The [preceding prototype](../bpf-loop-count-width/README.md) admitted
wide bounds 31/32 but exhausted the work budget at 33.

**Setup:** Six ordinary C entries capture `unsigned long records =
data.records & 255` once. At each bound 31/32/33, they either separately
return zero for `records > bound` and `records == 0`, or return zero for
`records - 1 >= bound`. Unsigned subtraction wraps at zero, so both
predicates admit exactly 1–bound and reject every other captured count.
This is a fixture input contract, not a guard or cap proposed for Linux.
The same unsigned visit counter advances one per record while per-visit
command bytes choose forward/backward unsigned circular cursor steps.
Eight shared recurrence bodies perform volatile writes; body IR compiles
once. Guard predicate is the only paired source change. Ordinary
optimization chooses the final guards, widths and register layout.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g`, entries `-fno-jump-tables`,
unrolling disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM guest
boots the unchanged canonical image in place. Each entry loads once with
stock verifier/JIT/budgets unchanged. Native C variants run separately
from BPF in the same guest. Every count 0–bound per variant runs with
forward/backward/alternating/pseudorandom commands, recurrence counts 0/112
and dominant targets 0/7. Actual input order and command bytes are retained.
An independent single-step recurrence oracle sums signed command steps,
masking only at record reads, and emits all 0–255 counts once. Execution
comparisons cover valid guarded domains; above-bound return behavior is
not executed. No timings are measured.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches, then checks sum, final observed and unchanged inputs,
count and commands. Extraction checks empty sentinels and oracle
periodicity. Snapshots do not prove every volatile store, fault,
concurrent mutation or Linux behavior. No product change or WK gain.

**Result:** One KVM run on Linux 7.1.8 #10 gives identical results for
both forms at every tested bound ([admission.csv](admission.csv)):

| Bound | Both verdicts | Processed instructions | Total states | Peak states | Max states/instruction |
| ---: | --- | ---: | ---: | ---: | ---: |
| 31 | Admit | 976,420 | 30,512 | 493 | 50 |
| 32 | Admit | 924,191 | 29,518 | 451 | 53 |
| 33 | E2BIG | 1,000,001 | 31,881 | 425 | 61 |

Both bound-33 loads return `rc=-7`, `errno=7` and first report
`BPF program is too large. Processed 1000001 insn` against the unchanged
1,000,000 limit. These stopped counters are not completed costs. Neither
rejected entry executes as BPF or supplies public loaded/JIT measurements.

All three paired unlinked entries are **byte-for-byte identical**, including
their 12 relocation records ([code.csv](code.csv)). All six contain 536
bytes, 67 slots, 63 instructions, 11 conditionals and eight direct calls
in the same order. Both source forms become a 64-bit subtract by
`bound + 1`, then an unsigned comparison against `-bound`; the loop
backedge uses `w8 < w7` ([guard-code.csv](guard-code.csv)). All 14
LLVM-reported BPF frames are zero. The paired measured counter deltas
are all zero ([proof-delta.csv](proof-delta.csv)).

Each of the four admitted closures has 659 translated slots and 3,872
JIT bytes, including a 328-byte entry. Equal lengths do not assert equal
loaded/JIT bytes: map addresses and function bindings vary. Native entries
are each 289 bytes with eight calls and ten conditionals. Each successful
verifier log retains only final statistics (178 bytes); both bound-33
traces show the guard propagating `r7` range 1–33 and the loop retaining
maximum 33. Detailed success traces are unavailable, explicitly marked
in [guard-code.csv](guard-code.csv).

All [2,080 admitted BPF checks](checks.csv) and
[3,168 native checks](native-checks.csv) match the [oracle](oracle.csv),
including 64 BPF and 96 native empty cases. Every valid count per executed
variant covers all 16 input/command combinations. No timings are measured.

**What it teaches:** Ordinary optimization merges these two guard
notations into the same bytecode. Changing their source spelling supplies
no different verifier problem or admission gain in this fixture.
Instruction/relocation comparison makes that result concrete. The wide
count fact is retained at bound 33, but proof work still exhausts the
budget. A next small question is whether countdown progress changes
verification work while preserving every visit and command index.

**Data/raw:**
[results/proto-bpf-loop-wide-guard-form-20261010/](../../../../../results/proto-bpf-loop-wide-guard-form-20261010)
retains 115 gzip files (4,157,402 bytes): compiler output, seven executed
source snapshots, KVM output, complete stock logs, admitted public code,
generated work and separate post-run inspection/script. Bound-33 rejection
logs are 27,423/27,428 bytes. The archive preserves 60 generated files
(4,364,676 uncompressed bytes).
The adjacent 18 CSVs total 463,144 bytes, each below 1 MB. Alongside linked
extracts, [execution.csv](execution.csv), [elf.csv](elf.csv), [ir.csv](ir.csv),
[frontend.csv](frontend.csv), [stack.csv](stack.csv),
[functions.csv](functions.csv), [jit-entries.csv](jit-entries.csv),
[native-functions.csv](native-functions.csv), [inputs.csv](inputs.csv),
[permutations.csv](permutations.csv) and [walks.csv](walks.csv) retain scope,
code and input details. Raw remains; byte-exact archived work retires only
after this analysis and
CSVs are pushed. No canonical IR/BTF/image copy, kernel edit, bytecode
rewrite or whole-image batch. WK's guest helper transports this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-wide-guard-form/run.py --out results/proto-bpf-loop-wide-guard-form-NEW
python3 experiments/proto/archive/loops/bpf-loop-wide-guard-form/extract.py --out results/proto-bpf-loop-wide-guard-form-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-wide-guard-form
python3 experiments/proto/archive/loops/bpf-loop-wide-guard-form/inspect-guards.py --out results/proto-bpf-loop-wide-guard-form-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-wide-guard-form
```
