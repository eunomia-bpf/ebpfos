# BusyBox debug and preemption boundaries

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Bulk original BTF registration + existing source boundary preservation | 0 measured; `__show_regs` newly compiles | No native-entry differential; 16 compiler controls and registration KVM boot pass |

Before selection, WK `140427Z` ranks `__show_regs`, `do_arch_prctl_64` and both preemption thunks at **841 overlapping BusyBox closures each**; P-owned admission losses: 0. Six original boundaries are added together: the debug getter, CPU-local add/sub/decrement-test and both `.S` thunks. **207 declared / 150 registered / 57 unavailable**, listed with actual prototypes in the [key CSV](native-core-boundaries-20261013.csv).
Two scoped callers gain ten checked native sites (16→26), with one compilation gain and no loss. `do_arch_prctl_64` still needs the inline call's register ABI; `__show_regs` retains ordinary `_printk`, `show_iret_regs` and `do_trace_read_msr` dependencies. V/SC: registration does not turn the assembly RSP output into the original thunk's `void()` C return. No new lifting, KOperation, verifier rule, native-entry execution or caller admission is claimed.
WK next-boundary image `.build/p-native-core-boundaries-20261013/image`, SHA `278cb70f36ce`; kernel `555968c86f`. Compressed raw `results/p-native-core-boundaries-20261013/` retains bulk selection/failure list, configured source replay, both caller arms, exact BTF readback and the owned 240-second KVM registration boot (power-off/reclaimed). WK alone measures the containing full-run effect.
