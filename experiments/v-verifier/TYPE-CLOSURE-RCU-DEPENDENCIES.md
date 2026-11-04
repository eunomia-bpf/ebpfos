# RCU closure dependency diagnostics

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The linker-storage retry's first missing definition, `init_top_pgt`, was not
the only outstanding dependency. The selector can now report every known
dependency failure without stopping its scan at the first declaration.
**No Linux RCU read-side closure is admitted or executed by this result.**
The adjusted-view fix remains complete; the user-memory pilot remains after
the unfinished read-side pilot. Confirmed Linux coverage is unchanged.

`closure_tool.cpp --diagnostics REPORT.json` inventories known source
references and named machine transfers after a missing definition or
unresolved call. The graph includes references through storage initializers,
so a callback or boot-data dependency is visible as well as ordinary calls.
The scan follows only existing source operands and decoded named transfers;
it creates no body, initializer, execution context or replacement call.

The default keeps its existing first-failure behavior. Diagnostic mode returns
failure if it finds any unresolved dependency and writes neither bitcode nor
a source selection. A successful diagnostic uses the existing extraction
path. Partial assembly decoding and file assembly remain explicit limits:
the report does not establish machine-code completeness. It is a compiler
failure report, not an admission result or a minimum-closure computation.

All cases use the same original-source module from the
[linker-storage retry](TYPE-CLOSURE-RCU-STORAGE.md). It retains the decoded
scheduler thunk and original storage reservation; no call path is specialized
away. Storage initializer references make these inventories conservative.
Unresolved indirect targets can add further dependencies.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-closure-diagnostics-20261007/final/unit`, `results/v-rcu-linker-storage-verified-20261007/owned-source.bc`, `results/v-closure-diagnostics-20261007/final/rcu.json`, `results/v-closure-diagnostics-20261007/final/rcu.tsv`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-dependencies).
