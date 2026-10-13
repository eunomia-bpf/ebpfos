# Scalar arguments in complete native frames

Raw: `results/p-native-scalar-frames-20261013/` (compressed).
[Key CSV](scalar-native-frames-20261013.csv), [caller cohort](scalar-native-frames-20261013-callers.csv),
[MSR observations](scalar-native-frames-20261013-pairs.csv), [initial context differences](scalar-native-frames-20261013-context.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover scalar arguments from complete retained volatile-assembly frames | WK pending; 702 frames restored across 262/344 affected callers and 15 registered boundaries | 4,096 separate-native MSR observations match, including 1,024 fault-zero recoveries; 64 host control groups pass |

Every occurrence of a formal must bind the same actual value. The original
source checksum/signature, instruction graph, attributes, metadata and image
BTF prototype still match. Chained frames track replaced values; missing inputs,
partial/multi-block frames and escaping intermediates refuse. Intrinsics match
by LLVM identity and type. Computational frames retain their existing lowering
and scalar bounds. No new KOperation, kernel change or native registration.

The shared user-window fixture imports the original inline `__rdmsr` body.
CPU-zero-pinned native/BPF guests compare full EFER, input truncation, LSTAR's
upper word and fault-zero results; image-specific entry addresses are not
compared in full. Initial PAT/SYSENTER comparisons differ in 2,048 observations:
the oracle programs PAT and enables IA32 emulation; L1 does neither. Those
complete failed-context outputs remain. All four owned guests complete and
exit, with independent 240-second timeouts and power-off/group cleanup.

One scoped source slice covers the whole affected cohort; 348 partial frames
remain. WK retired its frozen backend artifacts during checking; real caller
codegen/admission deltas are unmeasured and remain for WK's next batch. The
current committed compiler produces identical cohort IR and the KVM-executed
fixture object. Initial host dependency/API/profiling and control-readback
failures remain recorded. Existing image `1cebc9028178` and its 125 registrations
are unchanged; no separate whole-image batch or canonical copy was made.
