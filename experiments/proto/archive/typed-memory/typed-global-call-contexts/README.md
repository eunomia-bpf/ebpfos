# Typed global objects at three real Linux callers

Question: after a byte-map caller loses kernel object identity, does retaining
the real global allocation and its embedded member preserve the checked native
calls when the **actual compiled Linux definition executes**?

WK's `20261014T200028Z` [functions table](../../../../../archive/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/functions.csv)
places these three functions in the 118 map-value mismatches. Their original
bodies were **not checked** in that measurement: its generated caller failed
first. U has already measured storage admission and read-only field controls;
this prototype adds execution of three retained Linux bodies in valid contexts.
It is not another storage-selection sweep.

Setup: restore only the three measured, already-lowered units; retain their
definitions and native declarations. Replace only `__wk_load_test`. Compare a
byte-array global with a `.ksyms` declaration describing the actual image's
complete BTF allocation. The image and its verifier are reused unchanged.
Native Linux runs separately, calling its original functions through their
existing symbol addresses. The oracle module exports no operation to BPF.

| Function | Exact caller transformation | Execution context |
|---|---|---|
| `ptrace_may_access` | Keep `init_task` as its real typed global object; pass its address directly to the unchanged compiled function. | Alternate Linux mode values 17 and 19; compare the returned permission result. |
| `cputime_adjust` | Keep `init_task` typed; project its embedded `prev_cputime` using the matching image's member offset. Scalar input and two scalar outputs remain ordinary private memory. | Vary input user/system counts, with `sum_exec_runtime=0`. The original source's monotonicity filter leaves the existing snapshot unchanged. Compare both outputs relative to the original snapshot and both stored-value changes. |
| `swake_up_one` | Keep file-local `rcu_state` typed; project its initialized `expedited_wq` member, then pass that address. | The test caller requires an empty list before invocation. Compare both list self-links afterward; refuse execution if occupied. No source guard is inserted into `swake_up_one`. |

There is no loop cut, saved continuation or resume point. Each original
function returns normally. [shape.cpp](shape.cpp) contains the complete caller
construction; the checked Linux bytecode is identical between both arms.

Result: **3 typed admissions, 3 byte-map rejections, 768 matching native/BPF
records**, 256 per function. Each record compares all nine result words; the
BPF caller also checks private progress and two guard words. All three source
definitions are independently checked. [Analysis](analysis.md),
[verdicts](verdicts.csv), [records](differential.csv).

Rule for U: retain a **real allocation**, not a byte container with a source
type attached. Emit its matching, complete BTF VAR and `.ksyms` relocation;
project an embedded object with its exact verified member offset. Require the
actual allocation's identity, layout, permanence and mutability. A valid
caller must separately establish construction and the source's locking and
ownership conditions. Scalar-only input/output buffers keep their ordinary
memory contracts. This grants no fact about a pointer loaded from a member;
it supplies neither a non-null claim nor a lifetime for that pointee. Do not
borrow a same-shaped object to stand in for the original caller's object.

The rejected first fixture is material: a matching permanent SRCU completion
member had not been initialized. Its caller refused execution despite load
admission. Storage identity is insufficient to choose a valid execution context.

Reproduce: `python3 experiments/proto/archive/typed-memory/typed-global-call-contexts/run.py --out results/<unique-run>`
then adapt the raw path in `report.py`. No product changes, new KOperations,
verifier changes or larger limits. Containing BusyBox admission is unmeasured.
