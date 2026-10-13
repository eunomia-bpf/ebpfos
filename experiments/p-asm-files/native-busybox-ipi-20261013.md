# BusyBox APIC native boundaries, 2026-10-13

Raw: `results/p-native-busybox-ipi-20261013/`; [key CSV](native-busybox-ipi-20261013.csv), [57 failed declarations](native-busybox-ipi-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Bulk hardware boundaries; prefer existing image BTF/ELF before header retention | 0 original admissions measured; five native entries added | None for unchanged native bodies; four selector controls and seven record-regression controls pass |
| Prototype-checked IPI imports | Six direct callers gain six native call sites and six forwarded scalar bounds | LLVM verifies both scoped arms; WK admission/closure pending |

Added `__default_send_IPI_dest_field`, `__default_send_IPI_shortcut`, `apic_mem_wait_icr_idle`, `apic_mem_wait_icr_idle_timeout`, `native_apic_mem_write`. All 197 declarations processed; 140 registered, 57 failures unchanged. WK `084455Z` records 840 overlapping BusyBox paths for the destination-field blocker and 838 for the related primitives; the coordinator's later board says 845. Counts retain their input context and do not predict admissions.

WK handoff: `.build/p-native-busybox-ipi-20261013/image`, bzImage SHA256 prefix `36307174e694`, kernel list commit `412d5c22e`. Original APIC bodies and configuration stay unchanged; 1,041 archive members are retained. The final image also carries U's committed registration repair `86afdf506` for existing MSR/access-window services. Both bounded registration boots return 0 and reclaim their guest; final native/MSR/window initcalls all return 0. No BPF entry execution, caller load or separate whole-image batch.

V: treat the destination-field/APIC hardware bodies as satisfied native dependencies; keep source caller vector, destination, mask-lifetime and IRQ contracts checked. Existing destructive permission and scalar field/span contracts apply. The first header-retention link omitted the write FUNC despite two ELF copies; image-BTF preference restores its unique original prototype. That failed link and a failed `.cmd` replay remain compressed with corrected evidence.
