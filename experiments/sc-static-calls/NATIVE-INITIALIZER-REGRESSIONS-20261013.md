# Native callback import ordering

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Defer native import while a source callback value remains in an initializer | Unmeasured; containing WK run pending | Five SC compilation losses clear their recorded type stop; four emit, one reaches assembly. 83 host controls pass; three original callback bodies match with `llvm-diff`. No new KVM |

`_install_special_mapping` and `is_optimized` each block 838 BusyBox,
1,579 CORE and 14,935 original-image roots in WK `084455` (overlapping).
Source bodies, prototypes and values stay in the compiled dependency graph;
unavailable native declarations still refuse. No target set is declared closed.
The syscall's scoped assembly preparation still lacks its user-read interface
and captured runtime constant. Full WK recovery/admission remains unmeasured.
Raw: `results/sc-native-initializer-regressions-20261013/` (compressed); [CSV](native-initializer-regressions-20261013.csv).
Initial setup failures, module-diff crash and corrected original/auxiliary rank remain.
