# m3-first-field-20261005.tar.gz

Recorded 2026-10-10 from `results/m3-first-field-20261005.tar.gz`. Run date 2026-10-05 (name); lane M3; stored allocation 4,538,368 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/m3-components/README.md):

> The canonical rerun in `results/m3-first-field-20261005/` is byte-identical
> for the reusable E2 TSV, decompressed manifest, field table and U's scalar
> declaration inputs. This optimized linked IR has no affected access records.
> All six E2 and four discovery tests pass. Counts remain 1,289 components
> (827 single-source, 453 shared/unresolved, nine table-only), 16,201 typed
> imports, 584/1,031 assigned BusyBox functions, and 9,037 field rows (5,873
> owner candidates, 2,325 ambiguous, 839 without writers). U retains 3,373
> scalar inputs, not installed authority. All BTF layout versions are unchanged.
> The duplicate whole-IR output is deleted after comparison. Measured census,
> compiled, verifier and composed gains are zero. The latest four-vCPU live
> upgrade/rollback remains the diagnostic G trial cited above.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-first-field-20261005/test-before.log`: AssertionError: {('nested', 'outer', '@bit32', 'W', 'exact')}
- `m3-first-field-20261005/manifest.json.gz`: callback_registrations[1].status=btf_type_mismatch
- `m3-first-field-20261005/ir-added.tsv`: rows=0
- `m3-first-field-20261005/declarations-after.tsv`: rows=3374
- `m3-first-field-20261005/field-ownership.tsv`: outcomes[9036].reason=exact_writers_single_source
- `m3-first-field-20261005.tar.gz:artifact-counts`: regular_files=13
- `m3-first-field-20261005.tar.gz:artifact-counts`: member_bytes=8456328

The extract contains 187,846 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 13 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m3-first-field-20261005/declarations-after.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m3-first-field-20261005/declarations-before.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-first-field-20261005.tar.gz.001.csv](m3-first-field-20261005.tar.gz.001.csv), [m3-first-field-20261005.tar.gz.002.csv](m3-first-field-20261005.tar.gz.002.csv), [m3-first-field-20261005.tar.gz.003.csv](m3-first-field-20261005.tar.gz.003.csv), [m3-first-field-20261005.tar.gz.004.csv](m3-first-field-20261005.tar.gz.004.csv), [m3-first-field-20261005.tar.gz.005.csv](m3-first-field-20261005.tar.gz.005.csv), [m3-first-field-20261005.tar.gz.006.csv](m3-first-field-20261005.tar.gz.006.csv), [m3-first-field-20261005.tar.gz.007.csv](m3-first-field-20261005.tar.gz.007.csv), [m3-first-field-20261005.tar.gz.008.csv](m3-first-field-20261005.tar.gz.008.csv), [m3-first-field-20261005.tar.gz.009.csv](m3-first-field-20261005.tar.gz.009.csv), [m3-first-field-20261005.tar.gz.010.csv](m3-first-field-20261005.tar.gz.010.csv), [m3-first-field-20261005.tar.gz.011.csv](m3-first-field-20261005.tar.gz.011.csv), [m3-first-field-20261005.tar.gz.012.csv](m3-first-field-20261005.tar.gz.012.csv), [m3-first-field-20261005.tar.gz.013.csv](m3-first-field-20261005.tar.gz.013.csv), [m3-first-field-20261005.tar.gz.014.csv](m3-first-field-20261005.tar.gz.014.csv), [m3-first-field-20261005.tar.gz.015.csv](m3-first-field-20261005.tar.gz.015.csv), [m3-first-field-20261005.tar.gz.016.csv](m3-first-field-20261005.tar.gz.016.csv), [m3-first-field-20261005.tar.gz.017.csv](m3-first-field-20261005.tar.gz.017.csv), [m3-first-field-20261005.tar.gz.018.csv](m3-first-field-20261005.tar.gz.018.csv), [m3-first-field-20261005.tar.gz.019.csv](m3-first-field-20261005.tar.gz.019.csv), [m3-first-field-20261005.tar.gz.020.csv](m3-first-field-20261005.tar.gz.020.csv), [m3-first-field-20261005.tar.gz.021.csv](m3-first-field-20261005.tar.gz.021.csv), [m3-first-field-20261005.tar.gz.022.csv](m3-first-field-20261005.tar.gz.022.csv), [m3-first-field-20261005.tar.gz.023.csv](m3-first-field-20261005.tar.gz.023.csv), [m3-first-field-20261005.tar.gz.024.csv](m3-first-field-20261005.tar.gz.024.csv).
