# Self-IRET native boundary and original callers

Raw: `results/p-native-iret-callers-20261013/` (compressed).
[Counts, caller verdicts and BusyBox ranking](native-iret-callers-20261013.csv), [remaining declarations](native-iret-callers-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing exact inline-frame import of Linux's original `iret_to_self`; bulk-process all 188 declarations | `do_sync_core` in scoped KVM; seven originals newly compile. WK whole-image counts pending | No native-entry differential. Seven paired compiler checks, one registration boot and three original-caller loads; two stop at libbpf extern metadata |

The same frozen WK `084455Z` stages/binaries reproduce seven PUSH failures before the import and compile all seven after it. Exactly seven native frames match, with no refusal or new matcher. Three native-only callers use WK's existing driver/loader with zero field permissions: `do_sync_core` admits its independently checked global body (8 loaded instructions, 7 processed); `text_poke_early` and `__static_call_update_early` stop before verification at `boot_cpu_data`'s unsupported `.data..read_mostly` extern. The other four retain real eBPF dependency obligations. No caller executes, and no canonical IR/BTF/image is copied.

WK handoff: `.build/p-native-iret-callers-20261013/image/{arch/x86/boot/bzImage,vmlinux,native-list/linux/ebpfos_native_set.def}`, SHA `1efb1060a403`, kernel `f355ee2dc`. All 188 declarations are processed together: 131 registered, 57 preparation failures. Original header instructions and verifier objects stay unchanged; only registration/header-retention objects rebuild. Both KVM guests have independent 240-second bounds, parent-death ownership, power-off requests and completed host reclamation.

WK `084455Z`'s recorded source graph places `do_sync_core` and `__static_call_transform` on 838 overlapping BusyBox paths. Those are source-reach counts, not projected admissions. Next: the 22 IRQ-stack callers, led by `do_softirq` and `page_fault_oops` on the same 838 paths; their callback/stack contract requires SC/P coordination. The initial scoped controller also encountered native-entry inventory rows without eBPF units; limiting it to the seven selected original names fixes that host selection error. Failed setup and full load triplets remain retained.
