# Describe the live integer result after record pruning

| Compiler rule / check | Functions newly admitted | Differential test |
|---|---|---|
| Describe LLVM's live integer result when its optimized `DW_CC_nocall` source prototype still returns an integer-only record; preserve the logical linking type, then recover complete argument fragments | Scoped canonical stock KVM: `arg_join_imprecise` independently admits. Next containing WK delta pending; expected gain is this one body. | Actual unchanged Linux body: 4,096 separate native/eBPF KVM pairs, zero differences, 45 distinct results |
| Baseline versus corrected BTF | Baseline rejects the record return, rc −22; corrected load rc 0, two global functions, 39 processed instructions | Executable `.text` and `syscall` sections are identical; native and WK source-body instructions match exactly |
| Host diagnostics | No image admission claim: 260 matching pairs; repeat stable; pointer/float payloads, ordinary/unoptimized descriptions and native target excluded | Reusable scalar-input mask controls: 1,050 matching pairs; unknown, duplicate and pointer argument masks refused |

The source record is 80 bits; its already optimized LLVM result is `i64`.
The corrected BTF describes that result and four integer arguments of
64/16/64/16 bits. No call, return, arithmetic or memory operation changes.
Verifier semantics and limits remain unchanged. Pointer-provenance and
per-CPU work stay outside this change.

The diagnostic caller masks frame arguments to 0–15 in both arms, keeping
native shifts defined. These input masks are confined to the test driver;
the independently verified Linux global accepts unrestricted scalar inputs.
Native canonical Linux 7.1.8 #10 runs separately; execution uses the existing
test-run-enabled #108 guest. Canonical stock #10 loads both objects without
executing them. LLVM 18.1.3 targets BPF v3.

[Key data and archive audit](PRUNED-INTEGER-RESULT-20261010.csv),
[all paired scalar cases](PRUNED-INTEGER-RESULT-20261010-cases.csv).
Raw: `results/v-pruned-integer-result-20261010/`, compressed as
`results/v-pruned-integer-result-20261010.tar.gz`. Raw retains the incomplete
initial host probe and the observed-pointer control's earlier refusal;
`host-final/` and `driver-complete/` contain the final host checks.
Canonical IR/BTF/images are referenced in place; no separate image batch ran.
