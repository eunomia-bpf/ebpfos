# C++ cut authority build (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`cut_authority.cpp` replaces the C registration generator and the removed
Python field and source-fallback projections. It reads the cut splitter's
binding/function tables, M3's ownership TSV, and the matching image's BTF.
It emits a kernel `BTF_ID_FLAGS` include, a status table, a per-root C++
splitter fallback table, and per-program scalar field declaration candidates.
The fallback table is consumed by `split.cpp --denied-native-targets`; the
field table has the loader's existing per-program column format. No source or
IR text is parsed.

The same C++ tool now emits the splitter's BTF FUNC inventory directly from
the matching image (`--btf-functions`). The retained Python census runner
invokes that mode, replacing its separate C BTF-name helper. On the pinned
image it emitted 20,536 FUNC records, byte-identical to the previous helper's
output. Re-running the C++ authority step reproduced all 18 kfunc entries,
3,205 fallback edges and 307 field rows byte for byte. A re-split of cohort
root 1316 again produced a `get_random_u16` definition and marked it
`compiled_denied_kfunc`. Raw output: `results/u-cpp-import-cut-20261005/`.

The generated registration is currently installed only for the sleepable
syscall hook. For `--program-type RAW_TRACEPOINT`, the C++ cut now marks 63
BTF-eligible names `program_type_not_registered` instead of emitting a
misleading syscall include; the raw-hook include has zero entries and the
source fallback table has 3,252 edges. It still emits 307 raw-tracepoint
field candidates, which the L1 field callback can check per loaded program.
The syscall output remains byte-identical to the previous 18-entry set.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-cpp-import-cut-20261005/`, `results/u-cpp-import-cut-20261005/cut-report/`, `results/u-authority-closure-20261005/`, `results/u-field-decls-cpp-20261005/`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#cut-authority-cpp).
