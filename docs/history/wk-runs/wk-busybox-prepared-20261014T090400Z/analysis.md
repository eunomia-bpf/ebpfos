# Prepared BusyBox batch

This partial batch loads 467 already prepared root objects from
`results/wk-busybox-open-scope-20261014T065004Z` using its frozen compiler/loader, matching image,
four guest CPUs, 4,096 MiB and unchanged verifier limits. No source unit is
compiled or changed. The parent remains active and can reuse the exact P9
receipts; no total admission or closure result is claimed. Entries never run.
Raw: `results/wk-busybox-prepared-20261014T090400Z/`. [Key counts](counts.csv). **78/467 selected own bodies admitted**; closure remains unmeasured. Every terminal triplet and named success replays from compressed raw. [Named verdicts](functions.csv), [normalized causes/owners](causes.csv). This selection is prepared-object availability, not a representative sample or full cohort result.

Actual compiler `e88632190`, Linux L1 image `e70313e3d79c`, matching parent
image/BTF/loader. **256 prior receipts reused, 211 new guest loads in one
batch**, no recompilation. All 256 preceding roots are contained here and
all named own-body flags match. This is an expanded prepared-object cohort,
not a new 1,012-root admission/closure total.

The same selected roots had 77 own-body admissions in the first completed
scope (`results/wk-busybox-open-scope-20261014/`): **4 gained, 3
lost**. [Named changes](cohort-changes.csv). Different compiler/image/boundary
prevent isolated per-rule attribution. Missing own-body admission by owner:
V 300; SC 52; U 37. Named rows distinguish
actual rejection from an earlier stop. The cause table ranks normalized cause
alone and retains dependency-not-compiled, inline-assembly and opcode rows.

[Three named regressions](regressions.csv) remain compiled and actually reject
for V scalar pointer provenance: `pcpu_next_md_free_region` instruction76,
`pcpu_next_fit_region` instruction100, and `name_to_int` instruction43, all in
subprogram1. The first two were already reported in the smaller cohort;
`name_to_int` is newly measured here. The four gains remain those first
reported in the 128-root partial check. All **467 parent ELF/protocol keys**
independently match and receipts are available for reuse
(`parent-reuse-audit.json.gz`). No compiler, prototype or return-ABI cause is
isolated by the changed image/compiler comparison.

Own-body outcomes: **78 admitted**, **79 not_checked**, **310 rejected**.
Missing admission includes checks stopped earlier; its cause table is a
worklist of blockers, not an assertion that every missing body rejected.
