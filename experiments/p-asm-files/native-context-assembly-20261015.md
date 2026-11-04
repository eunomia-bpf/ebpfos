# Original context-switch assembly boundary

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain original header declarations in a type-only object; register original assembly | advanced1 caller/call; admitted0; LLVM losses0 | Unchanged native original: no per-entry differential; KVM5,808 IDs/14 groups all0;5,807 previous prototype graphs unchanged |

The entire missing, non-init assembly-prototype class in WK’s [scheduler native-source worklist](../../archive/history/wk-runs/wk-scheduler-cut-20261015T052501Z/unavailable-native-source-reach.csv) is `__switch_to_asm`. The configured compiler retains `typeof(&__switch_to_asm)` from the original `asm/switch_to.h`; the resolver still requires the existing executable symbol. The capture object emits no callable body, wrapper or new assembly. Its record supplies the exact two-task-pointer/result FUNC_PROTO. The return remains conservatively nullable; argument checks and component-only registration remain.

The real `__schedule` source unit gains one checked native call (10→11); both arms pass LLVM verification. The36 scheduler roots reaching this primitive are source reach, not new admissions. No source BPF load, context switch from BPF, in-place execution or new per-call timing is claimed; WK owns the module check. No new KOperation, verifier change, limit or NULL fact.

WK: [compiler definition](native-context-assembly-20261015.def), [image capture](native-context-assembly-20261015-capture.def); `.build/p-native-binding-bulk-20261014/context-assembly/final`, image SHA`c431e6a202d51a7b07d3e9f15d14a8f82cc680bed707da4f62ba968dd2c23fbe`. This extends the current5,807-ID image to5,808; it does not add the separately measured checked-dispatch providers. Four-vCPU/1GiB KVM, historical Linux7.1.8#6, configured LLVM18. Complete tools snapshot3d46ad1ff includes SC’s BTF finalization before ID resolution; caller checks use WK’s frozen142aebf1e tools.

[Counts](native-context-assembly-20261015-counts.csv), [caller](native-context-assembly-20261015-callers.csv), [prototype](native-context-assembly-20261015-prototype.csv), [registry](native-context-assembly-20261015-registry.csv), [controls](native-context-assembly-20261015-controls.csv). Raw: `results/p-native-switch-class-20261015/`, including missing-inline-header, mixed-source-path and missing-native-inline-input diagnostics. Canonical IR/BTF/images stay borrowed in place; only the affected caller is extracted. No full-image/module batch ran.
