# C++ provider target handoff (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`cut_authority.cpp --provider-targets` reads a previous stock-verifier
coverage table and the C++ split's binding table. It emits exact-name
`id/callee` targets only when the provider both compiled and verified, and
the root has an import or source fallback to that provider. The C++ splitter
consumes this table through its existing provider-target option. No removed
Python generator participates.

The unified orchestrator performs a provisional native cut, applies C++
native authority, then asks the C++ tool for provider targets from the
authoritative binding table and prior admission coverage. It considers only
roots whose authoritative cut emitted a unit, then recuts with those targets.
This binds an admitted provider's source body into the importer for a fresh
compiler and verifier decision; the prior admission alone does not admit the
combined program.

On the recorded matching-image `u-audit` coverage and a partial diagnostic
binding table, the tool found **222 admitted providers and 111 target edges**.
A focused unified extraction of cohort root `vma_set_page_prot` emitted target
`12015/vma_wants_writenotify` and recorded that edge as `compiled_export` in
the final bindings. The LLVM cut fixture passed with the generated table,
including duplicate-edge removal and exclusion of a source-less unavailable
edge. Raw outputs: `results/u-provider-cpp-20261005/`; compiler work:
`.build/u-provider-cpp/`.

The full 1,031-root provisional cut found **823 provider target edges** from
those same 222 recorded admissions. The final raw-tracepoint authority cut
recorded **337 `compiled_export` bindings**; 25 edges occur in 24 units that
survived extraction. Both the previous cut and provider cut emitted 188 units;
843 roots still stopped at unavailable native imports. A paired build of the
24 affected surviving units yielded **0/24 BPF objects before and after**:
23 still stopped at entry shape and one at lowering. The other units were
unchanged, so the canonical compiled count stays **13/1,031, delta 0**.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-provider-cpp-20261005/`, `results/u-provider-guest-table-20261005/`, [results/u-provider-stock-20261005.tar.gz](../../results/u-provider-stock-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#provider-targets-cpp).
