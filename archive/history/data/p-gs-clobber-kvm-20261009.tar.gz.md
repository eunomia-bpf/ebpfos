# p-gs-clobber-kvm-20261009.tar.gz

Original raw: `results/p-gs-clobber-kvm-20261009.tar.gz` (2026-10-09, workstream P).

Historical bounded indexed-GS differential control: the saved summary reports 1,024 native/eBPF pairs with no differences, stock and canonical stock loads successful, and MOV32/64 reads and writes. Complete array words and unchanged neighbors are the named observables. CPU-storage identity must be closed independently; late-memory and following-alignment cases were disabled. The verifier logs retain the instruction/state diagnostics.

The CSV preserves compilation/lifting/code-generation, native, admission and guest commands, their original outcomes, canonical image/BTF paths, summary fields and source-line observations. These are saved results of the original control, not newly executed tests or newly admitted Linux functions.

CSV: [p-gs-clobber-kvm-20261009.tar.gz.001.csv](p-gs-clobber-kvm-20261009.tar.gz.001.csv).

The published extraction streams selected logs in full, retains source coordinates and repetition counts, and stores structured fields alongside artifact diagnostics. Identical repetitions are aggregated; their order is not retained. Images, IR, BTF and objects were not copied. Missing observations remain missing. No whole-kernel boot, universal interleaving or equivalence proof is established.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `fdbe35d4`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
