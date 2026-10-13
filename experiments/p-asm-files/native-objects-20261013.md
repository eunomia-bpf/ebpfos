# Bulk opaque-record registration and callers

Raw: `results/p-native-objects-20261013/` (compressed).
[Key data and scoped callers](native-objects-20261013.csv), [remaining failures](native-objects-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Use the existing trusted kernel-BTF object contract for flexible records; process all 187 declarations together | 0; WK pending. Five additional registrations (130 total), 57 preparation failures; 12 new native call sites in 11 retained caller bodies | No native-entry differential; seven generic host controls pass and one owned KVM boot returns registration rc=0 |

WK handoff: `.build/p-native-objects-20261013/image/{arch/x86/boot/bzImage,vmlinux,native-list/linux/ebpfos_native_set.def}`, image SHA `85e24419e96b`, kernel `51870e324`. The configuration and 1,044 retained body objects match the previous image. Only registration/header-retention objects are rebuilt; Linux originals and verifier checks are unchanged. The guest requests power-off and is reclaimed after 8.62 seconds, with a 240-second independent timeout and parent-death ownership.

The scoped source cohort contains 12 direct callers; one is already native, leaving 11 bodies. Same-image preparation increases marked native calls from 27 to 39. This removes the declared FPU-state preparation barrier, previously reaching 176 waiting callers and 845 BusyBox paths in separately labelled WK contexts; it does not establish their admission. Other indirect-target and caller-contract failures remain for WK's next boundary. Untyped buffers, strings, variable scalar arrays and missing prototypes keep their refusals; opaque records gain no byte-span or direct tail-access permission.

Retired cached header/encoder paths caused initial host setup failures. The pinned upstream pahole v1.31 (`1f2805b6`) and its adjacent libraries were rebuilt; Both scoped arms reuse the same frozen NativeSet compiler from the [scalar-effects step](native-scalar-effects-20261013.md) (source base `a6a36fd30` plus its owned changes); its binary hash, LLVM 18 preparation and failed setup logs are retained. No separate whole-image eBPF batch or per-entry test ran, and no canonical IR/BTF/image was copied.
