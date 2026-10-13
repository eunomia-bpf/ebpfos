# Original APIC mask dispatch

Raw: `results/sc-native-mask-20261013/` (compressed, retained).
[Key CSV](native-mask-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared-list original mask/mask-all-but-self dispatch and actual BTF contracts | 0 originals; two missing imports removed | Identical buffer-call objects fail old-image BTF resolution and load on the new image; all 20 final contract controls pass |
| Use configured BTF C types for stock kfunc controls | Included above | Six incomplete-return-type imports repaired; all 20 objects retain identical executable bytes |

Each binding blocks **12,862 compiled roots** and reaches **1,584 CORE /
14,967 original / 843 BusyBox functions** in saved WK `212637`. Sets overlap.
Both affected original bodies compile before/after. `apic_send_IPI_allbutself`
reaches an unbounded vector refusal (14 processed instructions);
`native_send_call_func_ipi` reaches a CPU-derived negative bitmap offset (23).
These are remaining obligations, not admissions. WK alone measures closure.

Kernel registration `e4367336e`; image `9699fa694871`, 31 entries; old image
`c29b05b108ae`, 29 entries. Both reuse the same merged-container kernel build
(`6cb6b4ac3`) in place, with unchanged configuration/verifier/budgets.
LLVM 18.1.3, four-vCPU/1-GB KVM, load only. Actual mask size is eight bytes;
complete writable buffers and acquired stock masks pass. Short/NULL/scalar/
expired/unreleased masks, invalid vectors and unauthorized calls reject.
Initial libbpf failures and two expired-mask diagnostic mismatches remain raw.
Final controls use the committed loader; earlier source diagnostics also retain
their actual loader identity. No new KOperation or verifier change. APIC's
eBPF writer/key closure and four historical delay losses remain open.

Scoped handoff: `/var/tmp/sc-native-mask-20261013-image`, frozen list
`.build/sc-native-mask-20261013/native-set.def`, base libbpf
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf`.
Canonical IR/BTF/images were not copied. [Stock-interface choices](../../docs/native-set.md#existing-interface-choices).
