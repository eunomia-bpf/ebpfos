# APIC register bulk handoff, 2026-10-13

Raw: `results/p-native-apic-registers-20261013/`; [key CSV](native-apic-registers-20261013.csv), [57 failed declarations](native-apic-registers-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Bulk original APIC register boundaries, BTF prototypes and configured scalar bounds | 0 measured; three native entries added | None for unchanged native bodies; one owned KVM registration boot returns 0 |
| Scoped caller readback with the existing compiler | 0; 33 graph-reference roots retain byte-identical output, 97 native sites and zero additional direct imports | LLVM verifies both arms; code-value/dispatch obligations remain SC; zero-effect inline candidate withdrawn |

Added `native_apic_mem_eoi`, `native_apic_mem_read`, `native_io_apic_read`. All 200 declarations processed: 143 register, 57 fail unchanged. Actual image contracts bound MMIO offsets to 4092/alignment 16, I/O APIC indices to configured `MAX_IO_APICS-1` (127), register numbers to 255. These bounds do not establish active-device, locking or IRQ context. V: hardware memory stays native; caller contracts remain checked.

WK handoff: `.build/p-native-apic-registers-20261013/image`, bzImage SHA `75764d09c4ff`, kernel `0c5966e52`. Only registration/header objects rebuild; 1044 original archive members and configuration remain. The 240-second, parent-owned guest powers off and is reclaimed; native/MSR/access-window initcalls return 0. No caller execution, new KOperation or separate whole-image batch.

Saved WK `084455Z` source reach is 838 overlapping BusyBox paths for each boundary. Its 24/24/9 graph references include code values, not direct calls. SC: the three unresolved EOI examples are `__irq_msi_compose_msg`, `restore_override_callbacks`, `x86_vector_msi_compose_msg`; registration does not close their callback/value route. Caller admission and closure await WK.
