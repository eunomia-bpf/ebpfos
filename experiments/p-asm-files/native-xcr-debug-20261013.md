# BusyBox debug-register and XCR bulk

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Bulk original `native_set_debugreg`, `xgetbv`, `xsetbv`; BTF prototypes and existing source-call imports | 0; two source callers and canonical `fpu__init_cpu_xstate` newly compile | No native-entry tests; one registration boot and scoped actual-caller KVM loads |

Before selection, completed WK `184705Z` ranks `hw_breakpoint_restore`, `copy_fpstate_to_sigframe` and `fpu__init_cpu_xstate` at **841 overlapping BusyBox closures each**; P-owned admission losses **0**. All **213 declarations** are processed: **156 registered / 57 unavailable**, individually listed in the [key CSV](native-xcr-debug-20261013.csv). Original Linux header bodies/ABIs are unchanged; source caller imports 8→16, canonical 5→7, no compilation losses. Signal-copy retains its other stops; canonical debug-register reconstruction remains unbound.
Registration succeeds in image `c7a04cb694ad`. Actual emitted-caller loads still stop: debug restore requires registered existing `bpf_ebpfos_kop_percpu_area_read64` (U); xstate init requires the original `cr4_update_irqsoff` dependency, whose image BTF exists but is not in the native set (P/V next bulk). Neither Linux caller executes; no new lifting, KOperation or verifier change.
Compressed raw `results/p-native-xcr-debug-20261013/` retains selection/failures, original-source and canonical checks, BTF readback, native-link commands and two owned 240-second KVM guests (power-off/reclaimed). WK handoff: `.build/p-native-xcr-debug-20261013/image` and same-config original source units under `.build/p-native-xcr-debug-20261013/source-units/` before source linking. One new native image; no separate whole-image eBPF batch.
