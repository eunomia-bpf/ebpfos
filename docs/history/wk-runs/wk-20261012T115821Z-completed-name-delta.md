# Whole-image named context delta

Raw: `results/wk-20261012T115821Z-name-delta/`; measured wave: `results/wk-20261012T115821Z/`. [Named CSV](wk-20261012T115821Z-completed-name-delta.csv). [Full analysis/CSV](wk-20261012T115821Z.md).

This independent host readback compares all 20,965 original names against `wk-20261012T082200Z` in the retained compressed history. Current compiled / own-body admitted / closure-complete flags are **18,287 / 3,179 / 2,873**; compiled: 356 gained / 1 lost; admitted: 29 gained / 26 lost; closure_complete: 7 gained / 0 lost. Every count and named gain/loss agrees with the generated report. **The full audit is pending at publication preparation**; this readback does not replace it or establish a completed run.

Canonical linked IR and source BTF match. The verifier image changes from `2038aa1b6991` to `5685a9928bbe` alongside compiler changes, so this is a compiler/image-context delta, with no isolated-rule attribution. Guests retain four CPUs/4096 MiB and unchanged limits; entries are never executed. This readback starts no compiler or KVM guest. The CSV names all changes and current normalized stops; `named-delta.json.gz` retains the changed rows and admission-loss cause ranking. The net admission gain does not erase the 26 named losses.

All-eBPF boot/BusyBox remains untested. Compressed readback data remains until this analysis and CSV are pushed.
