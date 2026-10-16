| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Put the actual native body in each scalar-tail entry | Pending WK;165 registered entries lose their forwarding call | KVM8,192 complete return/store pairs,5,461 aliased;0 differences |

One bulk refresh covers all165 registered scalar-tail entries. LLVM comparisons preserve all165 original bodies. The exporter and refresh tool use the same LLVM inlining mechanism, retaining typed parameters, shared globals and source effects. [Every entry](entries.csv), [all old entry instructions and their origins](old-entry-instructions.csv), [counts](counts.csv), [checks](checks.csv).

The first native disassembly exposed SIMD introduced by missing kernel target attributes. The final entries preserve those attributes and account for packet reads. All165 linked native entries have zero forwarding calls/jumps and zero SIMD operands. [Linked code](linked-entries.csv). Static instruction deltas compare the old entry plus original body against the new entry; they are not dynamic costs.

The new image boots in KVM and registers7,321 IDs (registration/replacement both0). All7,321 prototype graphs/tags and241 per-CPU symbol offsets/sizes remain unchanged (159,040-byte layout). The family again matches8,192 pairs. One admitted BPF probe executes a matching-ABI call plus a packed six-argument bitmap call, returning4; its actual JIT has exactly two plain E8 calls to their native targets. [BTF](btf-graphs.csv), [per-CPU](percpu.csv), [JIT calls](jit-calls.csv). No timing, scheduler admission or real-entry activation is claimed.

WK/RT: use `.build/p-native-binding-bulk-20261014/packet-direct/image`, existing `native-cpu-instances-20261016.def`, and fresh compiler capture for the complete early module catalog. All existing BTF IDs/contracts remain; original scheduler admission stays with WK and publication with RT. Generated native IR for subsequent image composition is the active `packet-direct/native.bc`.

Raw: `results/p-native-packet-direct-20261016/` contains compressed builds, complete selected and linked native disassembly, LLVM comparisons, the initial SIMD diagnostic and KVM receipts. [Input identities](identities.csv). No separate whole-image batch. A first scratch-to-build rename hit EXDEV before linking; the generated derivative was moved across filesystems and its hash retained. Canonical inputs/images were borrowed in place.
