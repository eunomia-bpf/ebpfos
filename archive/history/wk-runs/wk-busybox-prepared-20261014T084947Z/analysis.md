# Prepared BusyBox batch

This partial batch loads 256 already prepared root objects from
`results/wk-busybox-open-scope-20261014T065004Z` using its frozen compiler/loader, matching image,
four guest CPUs, 4,096 MiB and unchanged verifier limits. No source unit is
compiled or changed. The parent remains active and can reuse the exact P9
receipts; no total admission or closure result is claimed. Entries never run.
Raw: `results/wk-busybox-prepared-20261014T084947Z/`. [Key counts](counts.csv). **46/256 selected own bodies admitted**; closure remains unmeasured. Every terminal triplet and named success replays from compressed raw. [Named verdicts](functions.csv), [normalized causes/owners](causes.csv). This selection is prepared-object availability, not a representative sample or full cohort result.

Actual compiler `e88632190`, Linux L1 image `e70313e3d79c`; image/BTF and
loader are those recorded in the unchanged parent identity. **128 prior
receipts reused, 128 new guest loads in one batch**, no recompilation.
The preceding selected 128 roots are contained here and all own-body flags
match. This is an expanded availability cohort, not a new 1,012-root total.

The same 256 functions had 44 own-body admissions in the first completed
scope (`results/wk-busybox-open-scope-20261014/`): **4 gained, 2
lost**. [Named changes](cohort-changes.csv). Compiler, image and boundary differ;
there is no isolated per-rule attribution. Missing own-body admission by owner:
V 156; SC 29; U 25. Named verdicts distinguish
actual rejection from bodies not checked after an earlier stop. Causes rank by
normalized cause alone, including explicit dependency-not-compiled, inline
assembly and unimplemented-opcode rows.

[Two admission regressions](regressions.csv) are V scalar pointer provenance:
`pcpu_next_md_free_region` subprogram 1, instruction 76 (`R0`), and
`pcpu_next_fit_region` subprogram 1, instruction 100 (`R6`). Both remain compiled
and both own bodies actually reject. The four gains remain those reported in
the preceding 128-root partial batch. No per-CPU source/ABI rule is isolated by
this image/compiler comparison. All **256 parent ELF/protocol keys** independently
match and their receipts are available for reuse (`parent-reuse-audit.json.gz`).
