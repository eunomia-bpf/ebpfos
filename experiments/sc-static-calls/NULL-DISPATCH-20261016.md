| Rule / complete group | Functions newly admitted | Differential test |
|---|---|---|
| Literal-NULL projection;13 wide-call sites/11 functions | **advanced3 source sites/3 functions,admitted0 proven,lost0 source results**;10 sites still refuse | 53 new/381 existing controls;6 old native functions unchanged;8,192 host return/store pairs,0 differences |

[All sites](NULL-DISPATCH-20261016-sites.csv), [functions](NULL-DISPATCH-20261016-functions.csv), [counts](NULL-DISPATCH-20261016-counts.csv), [CORE/image priority](NULL-DISPATCH-20261016-priority.csv), [checks](NULL-DISPATCH-20261016-checks.csv), [inputs](NULL-DISPATCH-20261016-inputs.csv), [regressions](NULL-DISPATCH-20261016-regressions.csv).

Only literal NULLs are reconstructed in L1;live pointers stay typed and the complete original C prototype guards the target. Actual emitted BTF retains5 native arguments and6/7 witness arguments. The host transport family uses a guard stand-in;no real L1 membership or admission is established. BusyBox’s __vfs_getxattr still needs five live pointers.

P:register [three entries](NULL-DISPATCH-20261016-entries.csv) using [delta](null-dispatch-20261016.requests.json)/[complete1,351 requests](null-dispatch-20261016.combined.requests.json);all3 are currently absent,and declaration-only entries refuse. WK remeasurement and [source/native alignment](REMOVED-ROUTE-TYPES-20261016.md) remain pending.

Raw `results/sc-null-dispatch-20261016/`:compressed scoped receipts,host diagnostics and initial control-build failure. Scratch `.build/sc-null-dispatch-20261016/`;only11 selected bodies materialized. No original-function codegen/admission,module/full batch,KVM or canonical copy. Raw/build retire after analysis/CSV push.
