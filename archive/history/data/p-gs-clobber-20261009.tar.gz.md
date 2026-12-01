# p-gs-clobber-20261009.tar.gz

Original raw: `results/p-gs-clobber-20261009.tar.gz` (2026-10-09, workstream P).

Historical GS memory-clobber host/control work with Ubuntu Clang 18.1.3. The baseline `test_gs_load_preserves_requested_memory_clobbers` failed (`0 != 2`, one failure). Candidate host data explicitly left execution unmeasured. Saved MC deltas have no entering or leaving opcode entries; removed PHI/assumption and lock-RMW trials record zero image opcode/function gains. The initially invalid negative fixture was corrected, as retained in the original trial summary.

The CSV preserves baseline/candidate MC observations, deltas, removed-trial outcomes, tool/image identities and selected original diagnostics. Host/control evidence supplies no fresh stock admission or KVM execution. The separate [indexed-GS KVM record](p-gs-clobber-kvm-20261009.tar.gz.md) retains that control's own scope.

CSV: [p-gs-clobber-20261009.tar.gz.001.csv](p-gs-clobber-20261009.tar.gz.001.csv), [p-gs-clobber-20261009.tar.gz.002.csv](p-gs-clobber-20261009.tar.gz.002.csv), [p-gs-clobber-20261009.tar.gz.003.csv](p-gs-clobber-20261009.tar.gz.003.csv).

The published extraction streams selected logs in full, retains source coordinates and repetition counts, and stores structured fields alongside artifact diagnostics. Identical repetitions are aggregated; their order is not retained. Images, IR, BTF and objects were not copied. Missing observations remain missing. No whole-kernel boot, universal interleaving or equivalence proof is established.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `ce6ae58c`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
