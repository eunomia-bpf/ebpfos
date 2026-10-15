# BusyBox root compilation checkpoint

**823/1012 roots compiled.** Against 823 preceding compilations: 0 gains/0 losses. Own-body admission and closure remain **pending**. This is joined host compilation feedback, with no new compiler or KVM calls for the extract. Default unchecked admission flags in this checkpoint are not admission losses.

[Every root](functions.csv), [compile losses](losses.csv), [counts](counts.csv), [cause-ranked groups](root-causes.csv) and [owner totals](root-owners.csv) read `results/wk-busybox-open-scope-20261015T124019Z/root-compile-checkpoint.json.gz` and the actual compiler diagnostics under `compile/`. The snapshot is captured only after the entire compressed root table can be read and all 1012 canonical names have joined. Additional real callee compilation and verification continue; no placeholder bodies satisfy dependencies. Uncompiled owners: SC 158; P 21; V 9; U 1.

Compiler `3e3055f5f2e478092b790b5619bc2ed57e764fa8`, matching image `5b663475275d4dbaa8e9b7322486dd06f4734ff7f71f5c8eda86317363a662c5`. The preceding cohort is `wk-busybox-open-scope-20261015T105555Z`. Recorded identities determine which compiler, image and boundary inputs changed; this pair alone does not isolate one compiler rule. Normalized cause alone determines rank; owners are a breakdown. Full verifier and closure results will supersede this partial phase.
