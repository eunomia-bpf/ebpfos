# Next bounds for paired loops under Linux overflow flags

**Question:** At bounds 34/35/36, which first reaches the stock processed-work
limit for wide-ordinal and explicit-pointer paired loops? The
[preceding prototype](../bpf-loop-paired-kernel-command-pointer/README.md) admitted
both forms at 31/32/33.

**Setup:** Six entries keep that source and change only the count guard:
`o34/o35/o36` use a signed long unmasked command ordinal; `p34/p35/p36` use a
volatile byte pointer. They retain odd-first paired countdown visits, a captured
64-bit count masked by 255, zero/above-bound returns and shared recurrence bodies.
Read positions 0–35/final progress at most 36 stay inside the command array.
BPF and separate native entries keep `-fno-strict-overflow`. This is a bounded
fixture, not full Kbuild or a proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables`, unrolling disabled;
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place with unchanged stock verifier/JIT/budgets. Valid counts run four command
patterns, recurrence counts 0/112 and dominant targets 0/7. An independent
single-step oracle covers 0–255. Rejected BPF entries and above-bound returns
are not executed. Admitted cases restore the map, attach raw `sys_enter`, call
`getpid`, detach and check sum, final observed value and unchanged inputs/count/commands.
Snapshots do not prove intermediate writes, faults, concurrency or Linux behavior.
No timing or re-entry cost measured.

**Result:** Guest: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC
2026 x86_64`. [Four loads admit; both bound-36 loads reject](admission.csv):

| Representation | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| ordinal | 34 | admit | 948,679 | 27,567 | 774 | 51 |
| ordinal | 35 | admit | 948,679 | 27,567 | 774 | 51 |
| ordinal | 36 | reject | 1,000,001 | 29,205 | 738 | 48 |
| pointer | 34 | admit | 948,671 | 27,567 | 774 | 51 |
| pointer | 35 | admit | 948,671 | 27,567 | 774 | 51 |
| pointer | 36 | reject | 1,000,001 | 29,205 | 738 | 48 |

Both failures report `BPF program is too large. Processed 1000001 insn`,
`rc=-7`, errno 7; the limit stays 1,000,000 and `mark_read=0`. This is processed
verification work, despite the small unchanged entry text. [Pointer minus ordinal](proof-delta.csv)
saves eight processed instructions at admitted bounds, with identical states;
both failures have identical final counters. Successful logs contain 178-byte
statistics only. Failed logs are 80,931/81,216 bytes and retain first guard
states with captured count 1–36, plus the first logged continuation with group
count 1–17 after a decrement. These are particular logged states, not a full
proof or one pruning explanation. [Saved traces and compiler code](loop-code.csv).

All [2,272 admitted BPF checks](checks.csv) and [3,456 separate native checks](native-checks.csv)
match the [4,096-case oracle](oracle.csv). BPF zero/one counts each have 64
checks; native each has 96. Bound-36 native checks have no BPF counterpart.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv)
and [commands](walks.csv) retain coverage.

| Generated code | ordinal | pointer |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions, all bounds | 1,240 / 155 / 148 | 1,224 / 153 / 146 |
| Loaded slots / JIT bytes, admitted bounds only | 747 / 4,276 | 745 / 4,271 |
| Entry JIT bytes, admitted bounds only | 732 | 727 |
| Compiler frame bytes / static stack loads / stores, all bounds | 16 / 2 / 2 | 16 / 2 / 2 |
| Native entry bytes, all bounds | 657 | 657 |

[ELF](elf.csv), [functions](functions.csv), [JIT](jit-entries.csv), [stack](stack.csv)
and [native text](native-functions.csv): shared bodies keep zero-byte frames.
Both forms retain 29 BPF/JIT branches and 24 direct call sites, native 27/24;
JIT measurements cover admitted entries only. No JIT sizes are claimed for rejections.

Within each form, versus bound 35 or the preceding bound 33, only guard byte
offsets 76/84 differ and relocations agree. [Between forms text/relocation positions differ](code.csv).
These are read-only comparisons of ordinary compiler output. Both emitted loops
advance pointers by two; ordinal loads use -1/0 and explicit-pointer loads 0/1.
[IR](ir.csv)/[frontend](frontend.csv) retain dispatch structure;
[annotation counts](annotation-scope.csv) separate plain variable GEP instructions
from surviving fixed-address and debug constants.

**What it teaches:** Both forms first exhaust the processed-work budget at 36
in this contiguous 31–36 sequence. The pointer's smaller text does not move that
boundary. Bounds 34/35 have equal statistics within each form; 36 adds a possible
18th two-visit group. Finite scalar ranges and small frames do not guarantee
admission within the work budget. No generic Linux rewrite or WK gain. Next
question: can three-visit grouping admit the same work at 36 without changing budgets?

**Data/raw:** `results/proto-bpf-loop-paired-kernel-next-bounds-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover the one KVM run.
Historical guard-byte comparison cites
`results/proto-bpf-loop-paired-kernel-command-pointer-20261010/`, analyzed in
the preceding report. Compressed sources, compiler/KVM output, full stock logs,
public dumps and work remain. Byte-exact archived uncompressed work retires
after analysis/extracts are pushed. No canonical IR/BTF/image copy, kernel/product
edit, budget change, bytecode rewrite or whole-image batch; WK's helper transports only this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds/run.py --out results/proto-bpf-loop-paired-kernel-next-bounds-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds/extract.py --out results/proto-bpf-loop-paired-kernel-next-bounds-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds/inspect-loops.py --out results/proto-bpf-loop-paired-kernel-next-bounds-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-kernel-next-bounds
```
The last command also needs the retained preceding raw.
