# Original unchecked MSR boundary

Raw: `results/p-native-msr-apic-20261012/` (compressed, retained).
[Pairs CSV](native-msr-apic-20261012.csv), [summary CSV](native-msr-apic-20261012-summary.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Refuse unsupported native inline shapes without aborting existing compilation | 0 claimed; both canonical MSR inputs remain byte-identical | 54 host groups, including argument/multi-block refusal |
| Register original `__rdmsr`, retaining type-9 warning/zero recovery | WK pending | One combined MSR family: 4,096/4,096 pairs; one warning and stack per guest |

Two separate four-CPU/1-GiB KVM guests compare 1,024 successful and 1,024
faulting reads per reader. Safe faults return zero/`-EIO`; unchecked faults
return zero without a source error output. Both preserve Linux's distinct
exception handlers. Actual BTF for `__rdmsr` is `u64 (u32)`; its original
exception entry remains type 9. Both owned 240-second guests are reclaimed.

Image `.build/p-native-msr-apic-20261012/image` (`644eb65fd3ff`) uses a frozen
seventeen-entry list, excluding concurrent clock work. Original objects are
reused in place; all sixteen prior contracts are unchanged. The original
unchecked SMP callback imports the primitive. Already-inlined arguments still
need SC's reconstruction; they now retain the existing compiler input.
The configured image has no MSR APIC driver, so no APIC dispatch/admission or
whole-image gain is claimed. WK alone runs the full batch.

The earlier safe-MSR handoff missed the fatal unsupported-frame check.
Its reproduced abort and repaired canonical inputs remain in raw; the
[ABI lesson](../../archive/lessons/bpf-call-abi.md) records the correction.
