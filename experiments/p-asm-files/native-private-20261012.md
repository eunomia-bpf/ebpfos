# Remaining native source boundaries

Raw: `results/p-native-private-20261012/` (gzip throughout).
[Key CSV](native-private-20261012.csv): 60 rows, 6,900 bytes.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Emit original fence macros as three `noinstr` native functions | 0 claimed; three bodies/prototypes emitted | Host bytes are ENDBR, original fence, RET; KVM pending |
| Retain private `native_flush_tlb_global` in its original translation unit | 0 claimed; one body/prototype emitted | Host alternatives/IRQ-window checks pass; KVM pending |
| Retain private `sha256_finup_2x_arch` in its original translation unit | 0 claimed; one body/prototype emitted | Host FPU-envelope and six-argument checks pass; KVM pending |

One configured build covers all five remaining source-emission selections;
with the previous 86, the original 91-name gap cohort now has emitted bodies.
Clang 18.1.3, configured SC headers and upstream pahole produce matching
FUNC/VAR/LLVM types; all 46 scoped checks pass. The initial SHA check wrongly
required equal FUNC/VAR prototype IDs (803/688); its distinct parameter names
do not change the matching source types. Both observations are retained.

Private-source diagnostic objects include their original translation units:
do not link duplicate units or duplicate SHA static state. Retention belongs
in the actual original unit. Fence symbols are `ebpfos_native___mb/rmb/wmb`;
their source macros are not callable FUNC names. SC must import callers before
inlining and resolve context/registration; SHA still needs its six-argument
physical ABI and 32-byte output spans. Original length/FPU checks remain.
The 43 TLB and 42 SHA context-attribute warnings remain recorded; metadata
does not establish context authority. No image, guest, registration or WK
whole-image result was produced. Private artifacts: `.build/p-native-private-20261012/`.
