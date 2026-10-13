# BusyBox native selector boundary

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Bulk registration from original C declaration + existing ELF body | `load_gs_index`: 1 scoped KVM; WK pending | No native-entry differential; registration boot and real caller load pass |

Priority **before taking the class**: WK `084455Z` lists `asm_load_gs_index` blocking **839 BusyBox closures / 614 native-set callers**. Five direct callers gain nine checked native sites (39→48); two bodies still emit, three retain their previous assembly stops, no compilation loss. V: caller pointer/CPU/IRQ contracts remain; source GS selector ABI is the original `void(u16)` from `asm/gsseg.h`. No body, KOperation or verifier rule is rewritten.
Bulk: **201 declared / 144 registered / 57 unavailable**, listed in the [key CSV](native-gs-boundary-20261013.csv). Image `.build/p-native-gs-boundary-20261013/image`, SHA `9cd3b57d8af9`; kernel `134d989fef` pushed first. WK consumes it at a run boundary; 839 closure gains are not claimed.
Raw `results/p-native-gs-boundary-20261013/` retains compressed selection, five paired compiler checks, original body readback, and two owned 240-second KVM guests (power-off/reclaimed). This is load admission, with no caller execution or separate whole-image batch.
