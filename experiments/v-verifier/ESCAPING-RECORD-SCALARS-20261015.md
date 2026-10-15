# Escaping record scalar views

| Rule / group | Functions | Advanced / admitted / lost | Differential |
|---|---:|---|---|
| Fixed scalar reads outside a loaded record; retain other pointer uses |18 WK scheduler trace-output members|13 /0 /0|4,096 real-task/native fork-PID matches; NULL error and three refusals pass|

The generic rule lowers39 scalar-read sites through the existing independently
verified untrusted reader ABI. Original typed pointer loads, stores, calls,
branches and escapes remain. No pointer capability, new contract, KOperation
or verifier change. [Every member](ESCAPING-RECORD-SCALARS-20261015.csv).

The18-member comparison has36 exact paired receipts on borrowed WK image
2ce9c4a2248f; six-case PoCs and retained intermediate checks total60 scoped
loads. Final source reproduces every measured ELF. Two baselines already stop
later; four candidate pointer-field bounds stops and14 native-contract
refusals remain. WK supplies subsequent module/full-run deltas.

The separate borrowed ORC imageaf0d0727a7a3 executes a prepared real-task
interface with a helper113 pointer escape. All4,096 scalar reads match native
fork PIDs; NULL returns-EFAULT before later writes. Baseline bounds, private-map
and live-reference controls reject. Eighteen source controls pass. These are
class-interface results, with no original scheduler execution.

[Per-function checks/costs](ESCAPING-RECORD-SCALARS-20261015-costs.csv): net16
added checks/401 static BPF slots over separately emitted objects; linked
readers may merge. Static NULL proofs remain; runtime cost is unmeasured.
[Counts](ESCAPING-RECORD-SCALARS-20261015-counts.csv). Known rwlock storage
regressions remain U's repair; U's iterator cleanup is pushed.

Raw `results/v-trace-record-views-20261015/` retains compressed failed/final
preparations, KVM logs, authority, exact objects and build archive. Canonical
IR, BTF and images remain in place.
