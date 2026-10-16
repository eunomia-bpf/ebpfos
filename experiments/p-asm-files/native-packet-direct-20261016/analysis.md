| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Put the actual native body in each scalar-tail entry | Pending WK;165 registered entries lose their forwarding call | KVM8,192 complete return/store pairs,5,461 aliased;0 differences |

One bulk refresh covers all165 registered scalar-tail entries. LLVM comparisons preserve all165 original bodies; matching-register native entries and BPF callers stay untouched. The exporter and refresh tool use the same LLVM inlining mechanism, retaining typed parameters, shared globals and source effects. [Every entry](entries.csv), [all old entry instructions and their origins](old-entry-instructions.csv), [counts](counts.csv), [checks](checks.csv).

The first native disassembly exposed SIMD introduced by missing kernel target attributes. The final entries retain the original target/float attributes and account for scalar-tail reads; all selected native machine code has zero SIMD operands. Static instruction deltas compare the old entry plus original body against the new entry; they are not dynamic costs. No timing study, original-function admission or real-entry activation is claimed.

Raw: `results/p-native-packet-direct-20261016/` contains compressed builds, complete selected native disassembly, LLVM comparisons, the initial SIMD diagnostic and final KVM receipts. This family executes compiler-generated userspace native callers in KVM, not scheduler eBPF. [Input identities](identities.csv). Native image integration and WK admission refresh follow; no separate whole-image batch.
