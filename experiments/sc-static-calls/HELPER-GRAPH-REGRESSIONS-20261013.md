# Matched helper regression checks

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Existing `a7efad596` recognizes the matched CPU helper as a primitive | Recovery of three lost callers pending WK | Four paired reads of two actual source units; same IR, callees and assembly; prior 256 native/compiled CPU-read matches retained; no new KVM |

The `084455` reader counts one false indirect call in each of `irq_affinity_setup` and `default_send_IPI_mask_allbutself_phys`. Repairing only those counts closes the saved source graphs of all three SC-owned binding losses. The current `140427` checkpoint already has the repair: IRQ affinity's graph closes; `__irq_msi_compose_msg` and `x86_vector_select` instead reach open `__const_udelay`. All three emit, with verifier outcomes pending. Their named failed callees also rejected before these caller losses. `native_write_cr0` deliberately receives native rather than eBPF credit.

Raw: `results/sc-helper-graph-regressions-20261013/`; [key CSV](helper-graph-regressions-20261013.csv). The actual LLVM 18.1.3 readers are WK's frozen `084455`/`140427` binaries. Only two selected source units are extracted and checked; no new compiler lowering, guest, canonical copy or per-closure fixture. [Existing repair](HELPER-GRAPH-20261013.md), [CPU-read differential](STOCK-CPU-PUBLISHED-20261013.md), [updated priority ranking](TARGET-BARRIERS-20261013.md).
