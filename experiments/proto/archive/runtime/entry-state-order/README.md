# Reading state before or after an entry permit

**Question.** When closure and reopening intervene between a gate read and
permit acquisition, can new compiled helpers receive state sampled before
publication? Does moving that scalar read after acquisition change the result?

**Setup.** A C++ BPF entry reads scalar configuration either before or after
acquiring a permit. It pauses before the permit compare/exchange. Another
CPU either leaves everything unchanged or closes the gate, changes that
configuration and attaches two new helpers, then reopens it. Sixteen trials
cover each sampling order and schedule in four-CPU KVM. A separate native
Linux boot runs the same body with static-call helper selection. All storage
and code remain resident; the state change is a scalar store, not migration.

**Result.** In all 16 early-read publication trials per guest, the caller
acquires a permit and both new helpers receive the old configuration. Their
results differ from using the current value. In all 16 after-permit trials,
both new helpers receive the new value. The 32 unchanged controls and all
64 following fresh calls use current state. Each guest completes 128 calls /
256 helper calls; all native and compiled cases match. All 129 stock loads
pass unchanged budgets, with zero execution, local, count or timeout errors.
The 16 stale-state observations are expected results of the tested protocol.

**What it teaches.** Rebinding code does not refresh a caller's earlier state
read. A permit acquired after reopening cannot make that earlier input belong
to the new publication. Reading this scalar after acquisition avoids the
stale input in this schedule; pointer lifetime and general switching safety
need separate measurements.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[stages](stages.csv), [bindings](bindings.csv), [admission](admission.csv),
[attempts](attempts.csv) and [lesson](../../../../../archive/lessons/state-read-before-permit.md).
Raw: `results/proto-entry-state-order-20261011-01/`, compressed. The first
build and both KVM boots succeeded. No product, kernel or image change.

```sh
python3 experiments/proto/archive/runtime/entry-state-order/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/entry-state-order/extract.py --run results/NEW-RUN
```

The runner reuses the existing image and retained header archive named in
`run.py`; `--headers` accepts another complete archive. Canonical IR, BTF and
images are read in place. This gate has per-entry atomic accounting and test
pause machinery; it is not the zero-cost replacement runtime in the design.
Next question: whether a separately acquired object reference before the
permit keeps that object alive while publication replaces its owning slot.
