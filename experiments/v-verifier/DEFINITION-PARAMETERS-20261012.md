# Native inputs after return lowering

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain existing native input descriptions after unused-return elimination and WK debug naming | Pending a containing WK full run; `rb_erase_cached` and `mas_state_walk` recover three input tags | 8,192 separate native/eBPF KVM pairs, six words each, zero differences; observer independently admitted |
| Preserve native `.ksyms` pointer-return prototypes during ABI normalization | Pending WK; repairs the representative's incompatible native-import prototype | Same differential; host checks retain native pointer and compiled scalar return descriptions |

The 339-row WK `175901` memory-null cohort supplies the signature screen. Only two prepared definitions match unchanged native inputs with a changed return. Scoped original bodies retain identical executable bytes (21/40 instructions). Two positive and four mismatched-description controls pass; the native/compiled import control also passes. No original-body load or whole-image run was launched.

The representative uses a generic list-pointer observer and its original source object as reference BTF; it does not execute either Linux body. Actual scoped bodies use the frozen L1 vmlinux. LLVM 18.1.3, four CPUs/1 GiB, separate native `b068d04e3e74` and L1 `2cb639d4f871` images reused in place. The observer and checked reader independently verify; 158 instructions are processed under the unchanged 1,000,000 limit.

Initial missing-sysfs, incompatible-import, missing-GPL and pointer-selection attempts execute zero BPF cases and remain raw. The helper now mounts sysfs; the final control observes its pointer choice through a volatile local, leaving general pointer selection unresolved. The old renaming test's all-tags assertion fails identically on the frozen baseline because it counts the generated reader.

WK `210138` retains all four historical V repairs; `is_x86_event` still needs its PMU construction-phase obligation. Nofault's 12,631-root hub still stops at U-owned CPU/context storage. Current WK totals are 17,643 compiled, 3,002 own-body admitted and 2,776 closed; this candidate is not yet measured.

Raw: `results/v-definition-parameters-20261012/raw.tar.gz`; [key CSV](DEFINITION-PARAMETERS-20261012.csv). The archive includes failed/final guests, scoped inputs/objects, compiler source and frozen tools restored from WK after its temporary tree retired.
