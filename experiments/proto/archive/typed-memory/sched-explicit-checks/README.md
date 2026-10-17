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
at most64 elements, and an integer return of32–64 bits. Width does not prove
that an error value is reserved or propagated. Callback, boolean,
void and pointer-return interfaces need an error policy and remain unresolved.
It neither supplies a pointer type nor establishes a lifetime. The existing
NULL/loop failure paths retain their actual image contracts, including terminal
failure where no BPF exception unwinder exists.

## Result

**215/827 named original bodies admit with checks, versus118/827 without
compiler-inserted NULL/backedge checks:97 gains,0 losses.** Both forms compile562
originals;265 compiler refusals remain. The checked form has184 independently
rejected bodies and163 blocked before their own check. These are measured
verdicts, not a classification of the blocked bodies as unsafe.

| Function class | Originals | Proof control | Checked | Gains |
|---|---:|---:|---:|---:|
| Scheduler logic and initialization |604|71|128|57|
| Tracing forwarders |42|2|41|39|
| Tracepoint/perf instrumentation |173|44|44|0|
| Init wrappers |8|1|2|1|

WK’s published209 already includes NULL and loop checks. All209 survive here;
the new array rule adds six load-average bodies. [Counts](counts.csv),
[all827 originals](functions.csv), [guard counts](guard-counts.csv). There are
562 loader attempts per form;415 reach instruction checking. Complete loads
are113/203, separately from named own-body admission. No original scheduler
function is executed or switched by this census.

The completed cost diagnostic uses the same C++ rule on two small array readers,
with an explicit source bound in the reference. Both forms execute in the same
KVM guest, alternate order, and use three loaded copies. Each timed window
contains 128 calls. All **3,150 windows /403,200 timed calls** match, as do
15 separate value/error controls. Six array controls take the added out-of-range
exit and three take the NULL exit. All21 program loads retain two BTF function
records; three invalid NULL-interface loads refuse.

| Check fixture, valid tested indices | Paired median extra ns/call | Worker JIT bytes: reference → checked |
|---|---:|---:|
| NULL guard |0.31|26 →38|
| Four-element array: 0, 1, 3 |0.63–0.86|57 →115|
| 32-element array: 0, 1, 3, 31 |0.63–1.88|57 →972|

[Every timing and tail](cost-summary.csv), [small raw timing extract](cost-samples.csv),
[loads](cost-admission.csv), [error controls](cost-errors.csv).
Four-element per-copy median additions span0–0.94ns;32-element additions
span0.63–2.19ns. The NULL worker retains one conditional branch in loaded BPF.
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

[Short analysis](analysis.md), [exact compiler handoff](handoff.md). The image
retains its historical2,048 subprogram cap, versus upstream256; all tested
source objects have at most48 functions and do not reach either cap. No budget
is changed; these results do not establish pristine-upstream coverage. Raw:
`results/proto-sched-explicit-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/run.py --out results/<fresh> --stage compile
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/run.py --out results/<fresh> --stage prepare
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/run.py --out results/<fresh> --stage audit
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/run.py --out results/<fresh> --stage load
python3 experiments/proto/archive/typed-memory/sched-explicit-checks/cost.py --out results/<fresh>
```

Raw retirement (October16): this completed run's raw tree has been removed
after its analysis and CSV were pushed. Source and extracts remain; see the
[retirement record](../sched-percpu-operand-checks/retirement.md). Earlier raw-retention statements describe
the state at result publication. Rerunning the incremental commands requires
regenerating their earlier-run inputs first.
