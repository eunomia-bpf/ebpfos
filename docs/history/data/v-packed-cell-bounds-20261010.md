# Packed-cell bounds trial reaches a later verifier complexity rejection

Recorded from `results/v-packed-cell-bounds-20261010/`. [Scope](v-packed-cell-bounds-20261010.scope.csv) identifies canonical acpi_ps_get_arg unit 16930, the WK 181917 frozen compiler context and the selected before/candidate objects. [Compiler stages](v-packed-cell-bounds-20261010.compiler-stages.csv) preserve preparation and code-generation diagnostics. DA reads only this V-owned scoped capture; it inspects no active WK payload or canonical IR/BTF/image bytes. The candidate is a trial, not a verified current product result.

[Load verdicts](v-packed-cell-bounds-20261010.load-verdicts.csv) come from compressed KVM guest result JSON and verifier logs. The before object fails a byte read beyond its constant-table map: the loaded byte's broad range produces a scaled record address outside the allocation. The candidate advances to a loop/control-flow complexity refusal: the jump sequence is too complex, despite an unchanged instruction limit. Both objects reject; no independent body admission or execution follows. Candidate verifier output retains its suffix while the prefix is truncated, so no missing initial body verdict is reconstructed.

Current assessment: this trial changes where verification stops but supplies no gain. Scoped preparation slots differ from loader instruction counts. The [bounds lesson](../../lessons/array-member-bounds-versus-allocation.md) explains why an array/layout candidate must retain its full effective-address argument. The compiler's exact transformation exclusions and semantic comparison await the producer's final assessment; raw has a documented review hold. No verifier budget is raised and no native/BPF differential or whole-image result is claimed.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.

The completed [archive review](v-packed-cell-bounds-20261010.tar.gz.md) now records the final producer assessment and named outcome extracts. Its analysis and extracts are pushed. The earlier assessment-pending hold is resolved; this original capture remains subject to the ordinary age and active-use limits. No final outcome is attributed to the earlier preparation snapshot.
