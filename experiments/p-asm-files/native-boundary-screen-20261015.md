# Current native-boundary applicability

| Group | Size | Newly admitted | Check |
|---|---:|---:|---|
| Previously reported ABI stops | 63 roots;39 pass current native-boundary stage,24 refuse | 0 measured | Scoped host pass only |
| Variadic calls | 21 roots /39 calls;9 existing declared mappings | 0 measured | 24 recoverable;12 pointer and3 width refusals |
| Pointer-field projection candidate | 1 root /243 overlapping BusyBox paths | 0 | Withdrawn before KVM;14 host controls |

[ABI ranking](native-boundary-screen-20261015-abi.csv), [variadic calls](native-boundary-screen-20261015-variadic.csv), [counts](native-boundary-screen-20261015-counts.csv).

`path_mount`→`do_change_type` reaches the known incompatible `file` graph: prepared168 bytes includes `f_ebpfos_route` at160; matching image160 bytes lacks it. Complete graph checks refuse the candidate. [Layouts](native-boundary-screen-20261015-layout.csv), [candidate controls](native-boundary-screen-20261015-candidate-controls.csv). V retains layout/caller contracts; SC retains callable values and indirect sets. No production edit, registration, image change or differential execution.

Compressed raw: `results/p-native-boundary-screen-20261015/screen.tar.gz`. Initial raw-assembly selection lacks prepared variadic records; the first ABI probe loses15 retired WK unit files. Both are excluded. Final checks borrow the completed prepared module, extract only selected bodies and use one frozen plugin/image; identities are in counts.39 stage passes are neither whole-body compilations nor causal admission gains. WK remains the only full/scoped1,012 measurement.
