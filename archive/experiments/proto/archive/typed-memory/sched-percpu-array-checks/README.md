# Checked indices at per-CPU instructions

## Question

Can an explicit array bound admit a scheduler counter update whose per-CPU
address has an unrestricted signed index? Is a range branch enough, or does
the compiler also need to change where it places the selected field offset?

## Setup

Inspect all778 compiled units in WK062409Z's827-function scheduler cut,
frozen compiler `fab7fa73a`, LLVM18.1.3/BPFv4, existing image `4523b5a21be1`.
The one match is `account_system_index_time`, Linux `cputime.c:113/174`.
Its original instruction updates an eight-byte element of the real per-CPU
`kernel_cpustat.kcpustat[10]`, after updating the task's system time.
The bound10 comes from the matching image's BTF array, not a private map.

Compare the original, a range branch, constant template addresses, and
constant instruction offsets. Keep the original operation, amount, flag
mode, register constraints, task write and storage. Finally run the existing
frozen source-write analysis on the selected instruction form, before load.
Five ordinary BPF loads run in three KVM guests, with unchanged verifier
semantics and budgets. These guests load programs; they execute no scheduler
entry or new timing window.

## Result

**283/827 bodies admit in the combined checked mode: one gain over282,
12 over the matching WK271 control, with0 losses.** The new body is
`account_system_index_time`. Compilation remains778;337 bodies reject,
158 are not reached and49 are uncompiled. Scheduler logic/init admits194/604.
[All827](functions.csv), [counts](counts.csv), [classes](kinds.csv).

| Form | Ordinary verifier result |
|---|---|
| Original signed index | Unbounded per-CPU pointer arithmetic |
| Check unsigned index <10 | Variable per-CPU template offset forbidden |
| Select constant template +8×index | Modified per-CPU template forbidden |
| Select constant instruction offset | Missing source-write permission |
| Same object, compiler-derived write rows | **Admitted**,141 processed instructions |

The successful form passes the unchanged template and uses instruction
offsets149408 through149480. The existing source-write compiler derives
exactly ten eight-byte rows for `__percpu_layout`, retaining the task's
original eight-byte write. The same object rejects without those rows;
no permission is disabled or supplied after verification.
[Five loads and exact failures](loads.csv), [write rows](authority.csv).

The body grows15→76 ELF BPF slots before verifier expansion; that is code
size, not a time estimate. The successful complete program reports85
post-verifier slots. Ten host controls cover operation/operand preservation,
all ten offsets, final-source byte equality, repeat stability and three
nonmatches. [Code](code.csv), [controls](host-controls.csv).

Earlier measured check fixtures remain NULL+0.3125ns, ordinary word+0.625ns,
fixed-array selection+0.625–1.875ns, atomic-word bound+0–0.078ns paired median.
They are separate same-image batch fixtures. The older iteration-budget
result is13.4–24.5ns for16–128 iterations on another image. **The new per-CPU
body is not timed.** [Cost scopes and source tables](cost-scope.csv).

The earlier pure proof/check comparison remains118→217 on compiler
`1b25d387c`, with562 compiled units. The newer271 control already contains
NULL/backedge checks:271→283 is not a current pure proof/check comparison.
[Separate comparisons](route-comparison.csv).

## What it teaches

A predicate supplies a numeric range; it cannot change the pointer form
accepted by a helper or create a function's permission to write a field.
For this instruction, bound the index, keep the original template, select
the field in the existing instruction descriptor, and derive source writes
from that form before loading. No loop state, saved pointer or resumption
record is introduced. The exact compiler shape for U/V/P is in the
[short analysis](analysis.md) and [C++ pass](check.cpp).

The diagnostic's out-of-range path uses the existing terminal operation
because the source interface returns void. It establishes neither Linux
cleanup/error propagation nor absence of failure under BusyBox. No native
comparison, activation or closure gain is claimed. Nothing enters the product
path. The retained image has the historical2048-subprogram cap; these objects
have only2 functions and need neither that cap nor upstream's256 cap.

Raw: `results/proto-sched-percpu-array-checks-20261016-01/`.
Canonical IR, BTF and image are read in place. C++ transforms/analyzes IR;
Python orchestrates and extracts the small tables.

```sh
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/run.py --out results/<fresh> --stage build
# For each of select, range, payload: shape, then prepare. Prepare control too.
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/run.py --out results/<fresh> --stage load
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/run.py --out results/<fresh> --stage load --mode payload
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/run.py --out results/<fresh> --stage authority --mode authority
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/run.py --out results/<fresh> --stage load --mode authority
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/controls.py --raw results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-percpu-array-checks/report.py --raw results/<fresh>
```


After the analysis and tables were pushed in `8feaac27f`, this completed raw
tree was retired under the disk policy. Source and all small extracts remain.
[Removed paths, sizes and reader check](retirement.md).
