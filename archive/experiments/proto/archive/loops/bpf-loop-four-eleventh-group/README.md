# Outlined dispatch when an eleventh four-visit group becomes possible

**Question:** Does the next full group exhaust static dispatch's remaining
stock verification budget, while global dispatch still admits? The
[preceding prototype](../bpf-loop-four-static-dispatch/README.md) admitted both at
bound 40: static work 919,704 versus global 7,018. This run tests adjacent bounds
43 (at most ten groups) and 44 (eleven), without repeating bound 40 in KVM.

**Setup:** Four entries: `o43/s43/o44/s44`, global/static outlined dispatch at
each bound. Only guard bounds and private symbol names change. Dispatcher
source operations remain: mask the 32-bit index by 255, read count/seed/selector,
call one of eight global recurrence bodies and return a 64-bit scalar. Entries
retain masked 64-bit visit count, command pointer, four visits per countdown
group, remainder afterward, zero/above-bound returns and source-order volatile
effects. Each static entry has its own private dispatcher; global entries share
one dispatcher in the object. This bounded fixture is not a Linux function,
automatic lowering or WK failure repair.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
unrolling disabled; separate native entry/dispatch builds retain those flags.
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026 x86_64`.
Stock verifier/JIT/budgets unchanged. WK's helper transports only this fixture;
no whole-image batch.

**Result:** [Stock verdicts](admission.csv):

| Linkage | Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---|---:|---:|---:|---:|
| global | 43 | admit | 7,018 | 177 | 142 | 7 |
| static | 43 | admit | 919,704 | 41,760 | 1,732 | 68 |
| global | 44 | admit | 7,660 | 199 | 150 | 7 |
| static | 44 | work limit | 1,000,001 | 45,431 | 1,661 | 67 |

Limit 1,000,000 and `mark_read=0` throughout. Static 44 reports `rc=-7`, errno 7,
`BPF program is too large. Processed 1000001 insn`; successful loads return
zero despite incidental saved errno 22. [The six-row series](bound-series.csv)
includes preceding bound 40. Work/state counters reproduce 40 at 43 within each
linkage, but guards 41/42 are not compiled here. [Bound deltas](bound-delta.csv):
global 44 minus 43 adds 642 work, 22 total states and eight peak states; static
adds 80,297 work, 3,671 total states, with peak -71 and maximum -1 before stopping.
This brackets an observed adjacent 43/44 admission boundary for this static
fixture/compiler/verifier pair, not a general Linux limit.
[Static minus global](proof-delta.csv) compares completed work at 43 and a
stopped prefix with completed work at 44; the latter is not exact full-proof cost.

All [2,128 admitted BPF checks](checks.csv) and [2,848 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Each admitted
entry executes valid counts 0 through its bound, four command patterns,
recurrence counts 0/112 and target distributions dominated by 0/7. Zero/one
counts each have 48 BPF and 64 native checks. BPF counts 43/44 have 48/16 checks;
native has 64/32. All remainder classes execute. Rejected static 44 BPF never
executes; above-bound returns are not executed. Final sum/observed snapshots
and unchanged inputs/count/commands do not prove every intermediate write,
faults, concurrency or Linux behavior. [Execution](execution.csv), [inputs](inputs.csv),
[permutations](permutations.csv), [commands](walks.csv). No cycles or re-entry cost.

| Generated code, all bounds and both linkages | entry | dispatcher |
|---|---:|---:|
| ELF bytes / BPF slots / instructions | 984 / 123 / 119 | 256 / 32 / 31 |
| BPF conditional branches / direct call sites | 13 / 7 | 7 / 8 |
| Compiler frame bytes / static stack loads / stores | 48 / 9 / 6 | 0 / 0 / 0 |
| Native bytes / conditional branches / direct call sites | 366 / 7 / 7 | 106 / 7 / 0 |

[Dispatch code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native text](native-functions.csv), [IR](ir.csv)/[frontend](frontend.csv).
Native dispatch uses eight direct tail transfers; BPF uses calls and a return.
Both forms derive two BPF-to-BPF calls per visit from emitted structure, not
instrumented call counts. The three admitted entries each load 747 slots and
JIT 4,296 total bytes, including 596 entry/156 dispatch and eight 443-byte
recurrence bodies; [functions](functions.csv), [entry JIT](jit-entries.csv).
No loaded/JIT sizes are available for static 44.

[Compiler comparisons](control.csv) against preceding bound 40 change only
entry guard bytes 76/84; relocations agree within each linkage. [Linkage comparison](linkage-code.csv)
finds byte-identical entries within each bound and byte-identical dispatchers.
Entry relocations differ only in record target names (`.text` versus
`inline_record`), normalized for comparison only; dispatcher relocations match.
No executable bytes change. [Fixture BTF](btf-functions.csv), read through host
libbpf, confirms linkage 0 for both private dispatchers and 1 for the shared
dispatcher; each has one 4-byte integer argument and an 8-byte integer return.
Eight recurrence bodies remain global. Equality concerns unlinked compiler text,
not relocated addresses or runtime cycles.

[Stock traces](traces.csv): the failed 168,200-byte static-44 log retains count
1–44 after guard slot 10, group quotient 1–11 after shift 23, decrement 0–10 at
36 and continuation 1–10 at 39. It stops during sum accumulation at a stack load,
then reports work exhaustion. These are selected states, not every path or a
particular pruning cause. Finite group bounds and the unchanged 48-byte frame
do not prevent work exhaustion; peak states are lower than in admitted static
43. Successful 173/179-byte logs contain statistics and the final recurrence's
safe message, not detailed state traces or per-function work counts.

**What it teaches:** Factored static dispatch crosses its work boundary at the
next possible full group even though emitted sizes remain fixed. Global dispatch
admits both adjacent bounds with a much smaller completed-work increase. Sharing
text and sharing verification remain distinct. No generic lowering or WK gain
follows. Next question: can this dispatcher accept a record pointer instead of
an integer index, and which caller facts do stock pointer-argument rules retain?

**Data/raw:** `results/proto-bpf-loop-four-eleventh-group-20261010/`; this analysis
and adjacent CSVs (together below 1 MB) cover one KVM run and host code/BTF
inspection. Historical comparisons cite
`results/proto-bpf-loop-four-static-dispatch-20261010/`, analyzed by its report.
Compressed sources, compiler/KVM output, complete stock logs, public dumps,
BTF extracts and archived work remain. Byte-exact archived scratch retires only
after analysis and extracts are pushed. No canonical IR/BTF/image copy,
kernel/product edit, bytecode rewriting or budget change.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-eleventh-group/run.py --out results/proto-bpf-loop-four-eleventh-group-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-eleventh-group/extract.py --out results/proto-bpf-loop-four-eleventh-group-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-eleventh-group
python3 experiments/proto/archive/loops/bpf-loop-four-eleventh-group/inspect-linkage.py --out results/proto-bpf-loop-four-eleventh-group-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-eleventh-group
```
The last command also needs retained preceding raw and current run scratch.
