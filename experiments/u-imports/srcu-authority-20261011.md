# Source global field identity, 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Missing native VAR: complete source record plus exact native graph and physical storage | None measured; WK pending. Canonical SRCU counter destinations resolve 0→2. | Blocked before verification by real static-call extern; neither arm executes. |

Canonical Clang L1 **5c4c21634**, LLVM 18.1.3, four-vCPU KVM. Both unchanged
canonical `__do_trace_initcall_level` load attempts stop at object open:
`failed to find BTF for extern '__SCT__tp_func_initcall_level': -2`.
[Actual stage/messages](srcu-authority-20261011-verdicts.csv),
[field rows](srcu-authority-20261011-fields.csv),
[50 passing host controls](srcu-authority-20261011-host.csv),
[identities](srcu-authority-20261011-identities.csv).

Raw **`results/u-srcu-authority-20261011/`** is compressed and retained;
[runner](srcu-authority-20261011.py) selects only the touched canonical body.
The initializer census uses the same recovered storage. Incompatible field
names/pointees, external roots and missing debug descriptions grant nothing;
NULL initializers remain nullable. Initial host assertion counted an unrelated
global too; filtering the intended owner fixes that assertion. Annotations **+0**
(total **1**), read promotions **0**. No kernel change or whole-image run.
