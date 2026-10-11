# Qualified per-CPU global contracts, 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve qualified global state; use ordinary native pointee/offset checks after exact address-space matching | WK pending; focused global read/update and global-to-global read recover | Three GS read paths: 3,072/3,072 separate-native records, four CPUs |

Kernel **5c4c21634** is pushed before this gitlink. Every actual/formal space
must still match; underlying-class comparison keeps the actual register and
independent entry qualifiers. The same checker retains pointee, offset,
nullability and modeled lifetime restrictions; helper checks are unchanged.
No budget, layout or annotation change (+0, total 1).

Raw **`results/u-percpu-global-contracts-20261011/`**, compressed and retained;
[every verdict/message](percpu-global-contracts-20261011-verdicts.csv),
[identities](percpu-global-contracts-20261011-identities.csv),
[differential CSV](percpu-global-contracts-20261011-differential.csv).
GCC final: **62 required cases, 17 admit / 45 reject**; 15 additional primitive
loads are diagnostics with absent native field tags, **not** qualified safety
controls. Canonical configuration Clang replay is pending. Actual program BTF
loads; globals are independently checked. Scalar 7, NULL and wrong pointees at
current-task stores reject, as do missing/other-global authority, wrong-space
arguments, direct template reads, and modeled reference/RCU erasure. Writers
and negative controls load only; no real CPU-number/current-task state changes.

The differential executes actual compiler-emitted read bodies as static, global
and global-to-global calls. The separate original-Linux guest executes the same
source GS read on private records. Equality covers instruction results and
call contracts, not canonical SRCU admission, concurrent kernel state or general
lifetime/phase proofs. SRCU authority, zone dynamic indices and the two remote
scalar-delta regressions remain open; no inserted source checks or promotions.

Initial GCC run completed both guests but the strict primitive assertion failed
on absent native tags. All 71 initial verdicts remain in the CSV and compressed
raw; the final replay labels those 15 cases diagnostic and adds six typed-store
controls. No unsafe qualified admission was observed. Checkpatch reports zero
errors/warnings. Canonical IR/BTF/images stayed in place.
