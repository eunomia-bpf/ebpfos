# Ignored integer return ABI

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Restore ignored C integer result,5 interfaces/6 callers | WK pending;1 newly compiled (0→1),0 losses | Generic ABI:8,192 KVM pairs;16 host controls |

[Callers](discarded-native-result-20261014-callers.csv),
[controls](discarded-native-result-20261014-controls.csv),
[counts/inputs](discarded-native-result-20261014-summary.csv).
Leading dependencies block243 overlapping BusyBox paths in WK200028Z.
All six ABI stops clear; `perf_event_exec` newly compiles (301 instructions).
Other callers reach existing native-address/indirect-call stops. Preserve the
actual C scalar return prototype through extraction; emit its integer result
and leave it unused. Pointer returns, changed arguments, address-taken uses,
missing source proof and special call ABIs refuse. Existing prototype,
parameter contracts, permissions and verifier checks remain.

Six original source bodies compare unchanged. Both compiler arms use frozen
140dbc3c1 plus the previously landed split-record rule, the same5,622-ID image
and `native-record-abi-20261014.def`. Only extraction/result binding differs.
KVM compares generic native C with rewritten calls and their state effects;
no native-entry test, BPF execution or original caller admission is claimed.
No image, KOperation, verifier rule/budget or canonical-data copy is added.
Compressed commands, compiler products, source checks,16 controls and KVM raw:
`results/p-discarded-native-result-20261014/`. The initial Python launch shadows
`types` with `types.so`; `python3 -P` launches the same family successfully.
A standalone extractor also required the shared header to include Dwarf.h.
