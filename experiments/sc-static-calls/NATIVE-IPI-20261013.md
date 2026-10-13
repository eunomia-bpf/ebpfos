# Original APIC IPI dispatch

Raw: `results/sc-native-ipi-20261013/` (compressed, retained).
[Key CSV](native-ipi-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared-list original self/all/all-but-self IPI dispatch, actual `void(int)` BTF, eight-bit vector and destructive-call checks | `arch_irq_work_raise`, scoped KVM load | Identical object fails old-image self-IPI BTF resolution and loads on the new image; all 15 contract controls pass |

Each binding reaches **1,584 CORE / 14,967 original / 843 BusyBox functions**
and blocks **12,862 compiled roots** in saved WK `212637`. Sets overlap;
these are priorities, not admission gains. The CSV also ranks the remaining
APIC bindings and leading clock/fwnode barriers from the existing graph.
Six affected originals compile before/after. Five other load attempts stop
at missing mask/mask-all-but-self bindings or `__default_send_IPI_shortcut`
BTF during object opening; their raw failures remain. No replacement callees.

Kernel registration `36d932f32`; image `c29b05b108ae`, 29 entries, reuses
the queued merged-container build (`6cb6b4ac3`) in place. Old image
`80a0f82e511e` has 25 entries and the earlier `f48f3ed6b` verifier base;
its failure occurs in libbpf before verification (empty verifier log).
The new original caller admits at 12 processed instructions / 1,000,000 limit.
LLVM 18.1.3, four-vCPU/1-GB KVM, unchanged configuration and budgets.
Programs are loaded, never executed. Original IRQ/CPU/vector protocols remain
owed; APIC eBPF writer/key closure and four historical delay losses stay open.
No new KOperation or verifier change. WK alone measures whole-image closure.

Scoped handoff: `/var/tmp/sc-native-ipi-20261013-image`, frozen list
`.build/sc-native-ipi-20261013/native-set.def`, matching base libbpf at
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf`.
Canonical IR/BTF/images were not copied. [Stock-interface choices](../../docs/native-set.md#existing-interface-choices).
