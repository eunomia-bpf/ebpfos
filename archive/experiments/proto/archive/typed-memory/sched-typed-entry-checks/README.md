# Checked typed entries for previously unexamined scheduler bodies

## Question

Can checked kernel-object arguments expose the20 scheduler bodies blocked by
argument setup, without changing their source instructions? Does the gain
survive a matched comparison with NULL/backedge insertion omitted?

## Setup

Keep frozen WK062409Z/compiler `fab7fa73a`, LLVM18.1.3/BPFv4 and image
`4523b5a21be1`. Select all20 previously unexamined originals whose entry
fails for fixed-memory write authority or a private-map pointer. Rebuild
only their66 real compiled units. Retain every real callee and source write
permission. No whole-image batch or source execution.

The C++ [pass](shape.cpp) gives an untagged, complete, matching record-pointer
formal `arg:trusted` plus `arg:nullable`. This is a precondition checked at
every call, not a trust claim about arbitrary pointer bits. Existing argument
contracts stay intact. Actual task, per-CPU and permanent-object producers
supply the concrete inputs. NULL is still allowed; existing inserted checks
protect required uses and retain their failure behavior.

Cross old/current diagnostic drivers with unchanged/new formal contracts.
The current driver's `--published-contracts` mode respects the final formal
instead of predicting a later typed interface. A fifth form omits the frozen
NULL/backedge passes and all prototype bounds rules, using the same generic
interface rule. All programs receive ordinary BPF checking, limits unchanged.

## Result

**288/827 known admitted bodies versus151 in the proof control.** The
previous counts were286/150. The new checked interface exposes12 more body
verdicts: two admitted, ten rejected;143 originals remain unexamined and49
uncompiled. Compilation stays778. This is independent body evidence, not
one admitted linked set or a complete827-body verdict.

| Form, selected20 originals | Admitted bodies | Rejected bodies | Unexamined | Complete programs |
|---|---:|---:|---:|---:|
| Old driver, old formal | 0 | 0 | 20 | 0 |
| Current published driver, old formal | 0 | 12 | 8 | 0 |
| Old driver, checked typed formal | 2 | 10 | 8 | 1 |
| Current published driver, checked typed formal | 2 | 10 | 8 | 1 |
| Proof control, checked typed formal/current driver | 1 | 11 | 8 | 1 |

`sched_idle_set_state` admits in proof and checked forms. `task_woken_rt`
admits only with the retained checks; its linked program later refuses
`push_rt_task`. Do not attach that callee's failure to the admitted body.
[All827 statuses](functions.csv), [selected verdicts](selected.csv),
[100 fresh loads](loads.csv), [short analysis and handoff](analysis.md).

All20 root instruction sequences are byte-identical across the four checked
forms. The interface change adds **zero BPF instructions**; this is not a
measured zero-nanosecond latency. New body timing remains unmeasured.
[Existing isolated check prices](cost-scope.csv) stay separate.

## What it teaches

More guards cannot make a private byte allocation into a live kernel object.
The old driver already supplied real objects for the12 changed formals;
the callee interface needed to retain the checked type requirement.
Both same-layout private-map negative callers refuse before body checking.
The pass creates no new object producer, write permission or pointer cast.

Binary BTF is read back for all100 callers/205 argument records. One proof
formal differs through downstream inference (`switched_to_fair`'s task
argument); neither form admits, and the one new check-dependent admission
has matching interfaces. [Actual contracts](binary-contracts.csv),
[actual callers](caller-inputs.csv), [differences](contract-differences.csv).

No product/kernel/checker/JIT change, live replacement or BusyBox claim.
Raw: `results/proto-sched-typed-entry-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/run.py --out results/<fresh> --stage proof
# For each arm: old, producer, contract, both, proof
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/run.py --out results/<fresh> --stage prepare --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/run.py --out results/<fresh> --stage load --arm <arm>
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/controls.py --raw results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/audit.py --raw results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-typed-entry-checks/report.py --raw results/<fresh>
```


After analysis and CSV push `0412273e9`, the completed raw tree was retired
(3,984 files; 545,914,880 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
