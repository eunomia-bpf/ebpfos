# Scheduler compilation with explicit checks

## Question

How many of the 827 scheduler originals can the ordinary verifier admit when
the compiler inserts checks for missing facts, compared with a proof-only
form, and what do those checks cost?

## Setup

`run.py` replays WK's completed `032528Z` compiler checkpoint (`1b25d387c`)
over every scheduler original. It reads the actual native-marked source unit
from the offline compiler cache. Both forms share the exact source-lowering
prefix and typed Linux globals. The proof form omits the checked-NULL and
checked-backedge passes; the checked form retains them and adds the C++
[fixed-array transformation](shape.cpp). Real compiled callees stay real;
outside module bodies and unresolved native contracts remain refusals.
Canonical IR, BTF and images are read in place. No product code changes.

The new rule selects a fixed array's constant element addresses with an
ordinary switch. The default returns `-ERANGE`; loads/stores keep their source
width, volatility and write metadata. It handles one dynamic array index,
at most 64 elements, and an integer return of 32–64 bits. Callback, boolean,
void and pointer-return interfaces need an error policy and remain unresolved.
It neither supplies a pointer type nor establishes a lifetime. The existing
NULL/loop failure paths retain their actual image contracts, including terminal
failure where no BPF exception unwinder exists.

## Result

The paired 827-function compilation and KVM admission census is in progress;
**no new scheduler admission count is claimed yet**.

The completed cost diagnostic uses the same C++ rule on two small array readers,
with an explicit source bound in the reference. Both forms execute in the same
KVM guest, alternate order, and use three loaded copies. Each timed window
contains 128 calls. All **2,100 windows /268,800 timed calls** match, as do
12 separate value/error controls; six controls take the compiler-inserted
out-of-range exit. All 15 program loads retain two BTF function records.

| Valid tested indices | Paired median extra ns/call | Program JIT bytes: reference → checked |
|---|---:|---:|
| Four-element array: 0, 1, 3 | 0.31–0.55 | 211 → 269 |
| 32-element array: 0, 1, 3, 31 | 0.86–2.34 | 211 → 1,126 |

[Every timing and tail](cost-summary.csv), [small raw timing extract](cost-samples.csv),
[loads](cost-admission.csv), [error controls](cost-errors.csv).
These are fixture instruction costs, not native-versus-compiled scheduler body
timings. The larger dispatch costs both comparisons and code size; it is not
just one bounds branch. Earlier fixtures with rejected optional BTF or full
diagnostic logs are retained separately and excluded from these numbers.

## What it teaches

A checked constant-address selection can retain a verifier-visible failure path
without pointer promotion, and its isolated call cost is small on these inputs.
Its code-size cost grows with the array. A numeric check alone cannot repair
missing native ABI definitions, typed ownership, lifetime or write authority.
Error returns also require a caller policy; they do not establish equivalence
to every valid Linux execution, particularly after partial effects or a timed
loop escape.

[Analysis and evidence](analysis.md). Raw:
`results/proto-sched-explicit-checks-20261016-01/`.

```sh
python3 experiments/proto/sched-explicit-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/sched-explicit-checks/controls.py --out results/<fresh>
python3 experiments/proto/sched-explicit-checks/run.py --out results/<fresh> --stage compile
python3 experiments/proto/sched-explicit-checks/run.py --out results/<fresh> --stage prepare
python3 experiments/proto/sched-explicit-checks/run.py --out results/<fresh> --stage load
python3 experiments/proto/sched-explicit-checks/cost.py --out results/<fresh>
```
