# Original APIC hardware bindings

Raw: `results/sc-native-apic-20261013/` (compressed, retained).
[Key CSV](native-apic-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared-list original EOI/native-EOI, ICR read/write and ICR-idle dispatch; actual operations-field BTF prototypes | `ack_lapic_irq`, scoped KVM | Identical object fails old-image BTF resolution and loads on the new image; 13 contract controls pass |
| Rebuild the incremental image's BTF resolver against that same list | Included above | Old retained resolver emits 0/5 assembly prototypes; rebuilt resolver emits 5/5 from `struct apic` |

Each binding reaches **1,584 CORE / 14,967 original / 843 BusyBox roots** in
saved WK `212637`; each blocks **12,862 compiled roots**. Sets overlap and are
not gains. Eight original callers checked: startup and APIC diagnostics retain
open callbacks; the other five load attempts retain ratelimit, IPI-self,
printk, IRQ-move or static-update dependencies. No placeholder callees.

Kernel registration `acfdb3224`; image `80a0f82e511e`, frozen source `f48f3ed6b`,
25 entries, LLVM 18.1.3, four-vCPU/1-GB KVM, unchanged limits/configuration.
The concurrent IRQ-enable addition is excluded. State-changing bindings retain
`KF_DESTRUCTIVE`; absent `CAP_SYS_BOOT` and ordinary imports reject. Original
IRQ/CPU/destination protocols remain owed; test programs are loaded, never executed.
APIC's eBPF writer/key closure and four historical delay losses stay open.
WK alone measures whole-image admission and closure. [Stock-interface choices](../../docs/native-set.md#existing-interface-choices).

Thin relinking reuses retained Linux objects; canonical IR/BTF/images were not
copied. Scoped handoff: `/var/tmp/sc-native-apic-20261013-image`, frozen list
`.build/sc-native-apic-20261013/native-set.def`, matching base libbpf. Failed
header lookup and resolver input/output readback remain in raw.
