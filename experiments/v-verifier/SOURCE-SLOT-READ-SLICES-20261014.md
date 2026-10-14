# Source pointer-slot read slices

| Group / generic rule | Size | Functions newly admitted | Differential test |
| --- | ---: | --- | --- |
| Greedy-80 scalar accesses: independently lower the closed read-only consumer of a declared ordinary pointer slot through the existing checked reader | 124; 17 changed | Scoped KVM: **1**, `d_flags_for_inode` (16 → 66 processed instructions); containing WK gain pending | **2,048** separate native/eBPF KVM pairs; **0** differences; 2,048 distinct results |

All 124 saved stops/source units were examined; both compiler arms were loaded for all 17 affected roots. Sixteen retain real source closures; `wq_calc_pod_cpumask` remains open. The other 107 source bodies are unchanged. Twelve global control bodies admit (561 processed); three positive, thirteen unchanged and stripped-source host controls pass. No new pointer authority, kernel change or KOperation.

**Still stopping:** sixteen changed roots reject at the [CSV’s exact next failures](SOURCE-SLOT-READ-SLICES-20261014.csv). VMA insert reaches `rb_node +24`; callbacks151/152 remain scalar at instruction12. ACPI’s count-dependent span remains unresolved; its current 4GB map requirement was never allocated or loaded.

LLVM18.1.3/BPFv3; L1 `533673dfcfd0`, separate native `b068d04e3e74`. Compressed raw: `results/v-scalar-access-group-20261014/`, including compiler/source snapshots, commands and initial failed cache-selection, host-control and pointer-OR attempts. The CSV records their separate scopes. No containing WK full-run gain is claimed.
