# IRQ regions through typed KOperations

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| CLI save / conditional STI restore with the stock IRQ token | WK pending; `perf_swevent_event` emits with two introduced ordinary helper calls removed | 1,024 pairs match: 512 IF-enabled and 512 nested IF-clear regions; seven token controls pass |

Raw: `results/p-irq-koperations-20261012/` (root-level `.tar.gz` after publication); [key CSV](irq-koperations-20261012.csv). LLVM 18.1.3; separate four-vCPU KVM native/eBPF guests, Linux L1 #8. Private `3fde97bea` source plus published P changes and disabled native oracles; exact compiler/kernel overlays retained. Family: 92 processed instructions / 340 JIT bytes, unchanged limits. Two token controls admit; five refuse. The older-image affected object is byte-identical to baseline and retains real unresolved helper obligations. WK needs a fixture-free image containing the descriptor.

The final 12-byte void recipe ends at STI; no POPF or return bookkeeping follows. Four binding controls pass. Raw retains the shared-read refusal and initial 17-byte recipe; two inspected bodies had no local sites and are excluded from gain counts. No pending-timer interleaving proof or full-image run. `_copy_from_user`'s protected CALL/user-address contract remains open.
