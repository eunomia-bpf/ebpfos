# BusyBox root compilation checkpoint

**760/1012 roots compiled.** Against 823 preceding compilations: 11 gains/74 losses. Own-body admission and closure remain **pending**. This is joined host compilation feedback, with no new compiler or KVM calls for the extract. Default unchecked admission flags in this checkpoint are not admission losses.

[Every root](functions.csv), [compile losses](losses.csv), [counts](counts.csv), [cause-ranked groups](root-causes.csv) and [owner totals](root-owners.csv) read `results/wk-busybox-open-scope-20261015T161059Z/root-compile-checkpoint.json.gz` and the actual compiler diagnostics under `compile/`. The snapshot is captured only after the entire compressed root table can be read and all 1012 canonical names have joined. Additional real callee compilation and verification continue; no placeholder bodies satisfy dependencies. Uncompiled owners: V 119; SC 119; P 13; U 1.

Compiler `f7ca39fc6ff2a9c43afedd4bf68a58022129d06f`, matching image `9e5b95be82c80dc6bbd92436404b936df0c78ce7fd054931af6f018d678516ad`. The preceding cohort is `wk-busybox-open-scope-20261015T142842Z`. Recorded identities determine which compiler, image and boundary inputs changed; this pair alone does not isolate one compiler rule. Normalized cause alone determines rank; owners are a breakdown. Full verifier and closure results will supersede this partial phase.
