# BusyBox binding-target bulk, 2026-10-14

Each selected binding blocks **841 overlapping BusyBox paths** in WK `184705Z` greedy_80. P owns import/extern/direct-binding availability across the 248-name set; SC keeps indirect target sets. The six remaining extern-merge candidates retain argument/ownership barriers, so no PHI rule or per-root assembly fix was added. [Names, unavailable entries and input recovery](binding-target-bulk-20261014.csv).

| Generic step / group | Size | Newly admitted bodies | Check |
|---|---:|---:|---|
| Borrow original C FUNC BTF for declared assembly trampolines | 4 bindings | 0; **4 newly provided** | One registration KVM boot; 23 host metadata controls |
| Actual BusyBox caller prototypes | 7 | Unmeasured, WK pending | Both import arms pass; marked native calls 0→6 |

The selector and image resolver check the exact original ELF static-key/target relationship before borrowing its FUNC_PROTO. No signature/body is generated, initial targets are not frozen, and existing extent exclusions stay. Three PMU and one fgraph trampoline are provided; every eventual call remains checked against its prototype. Two actual update calls carry NULL second arguments: V owns any required native argument contract. Native entries require no differential; no entry executes, hardware lifting or KOperation is added, and no separate whole-image batch runs.

**245 declared / 186 registered / 59 unavailable**. WK handoff: `.build/p-binding-target-bulk-20261014/image`, bzImage SHA256 `b7928a4c3dfb088c08ea8a8c65cd9ee108feb51c6c9b922111396efc03709e3d`; kernel `e6c841aa0e8e2b0014bda500d5703645cdb7701f` pushed first. Source ABI checks reuse frozen WK `221458Z` prepared input and the checked type plugin from the preceding extern step. Admission/closure counts need WK's next image boundary.

The first build fails before KVM: cleanup removed 1,039 referenced thin-archive objects. Recovery reuses retained original base objects in place and rebuilds 17 consumers of the sole changed verifier header; current verifier/BTF objects remain unchanged. Rebuilt members are durable under `.build/p-binding-target-bulk-20261014/recovered-objects/`; no canonical IR/BTF/image is copied. Compressed failed/final commands, metadata, prototype readback and bounded KVM output: `results/p-binding-target-bulk-20261014/`. The owned 240-second guest attempts power-off, halts and is reclaimed by the host. An initial backend-control build omitted its enclosing C typedefs; corrected generic controls preserve that failure.
