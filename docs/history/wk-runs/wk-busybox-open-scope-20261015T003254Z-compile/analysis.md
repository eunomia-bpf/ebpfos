# BusyBox root compilation checkpoint

**807/1012 roots compiled.** Against 704 preceding compilations: 103 gains/0 losses. Own-body admission and closure remain **pending**. This is joined host compilation feedback, with no new compiler or KVM calls for the extract. Default unchecked admission flags in this checkpoint are not admission losses.

[Every root](functions.csv), [compile losses](losses.csv), [counts](counts.csv), [cause-ranked groups](root-causes.csv) and [owner totals](root-owners.csv) read `results/wk-busybox-open-scope-20261015T003254Z/root-compile-checkpoint.json.gz` and the actual compiler diagnostics under `compile/`. The snapshot is captured only after the entire compressed root table can be read and all 1012 canonical names have joined. Additional real callee compilation and verification continue; no placeholder bodies satisfy dependencies. Uncompiled owners: SC 153; P 41; V 8; U 3.

Compiler `25490598d10fd972d9a9837232ebbd0da1e76bca`, matching image `c74a822dde6512173ccf0908a5109b1998287871f5b1df73550a9c0f347c8778`. The preceding cohort is `wk-busybox-open-scope-20261014T221552Z`. Changed compiler/image/boundary prevent isolated causal attribution. Normalized cause alone determines rank; owners are a breakdown. Full verifier and closure results will supersede this partial phase.

The [gains by their previous first cause](gains-prior-causes.csv) are76 native function-address materializations,22 native ABI mismatches and5 argument ABI failures. Independent named-row readback in `results/wk-busybox-open-scope-20261015T003254Z/next-callsite-storage/root-compile-readback.json.gz` matches all103 gains/zero losses and the complete205-failure cause/owner partitions. This attributes prior stops, not causal credit for the combined changes.
