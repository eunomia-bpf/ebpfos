# i-native-globals-20261004.tar.gz

Recorded 2026-10-10 from `results/i-native-globals-20261004.tar.gz`. Run date 2026-10-04 (name); lane I; stored allocation 1,519,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw build logs, full arguments (including the resumed three-worker runs),
> objects, guest output, decision tables and the candidate inventory
> are under `results/i-native-globals-20261004/`. Earlier Step 16 and cut raw
> outputs were compressed to `results/i-loader-20261004.tar.gz` and
> `results/i-cut-20261004.tar.gz`; cited paths remain inside those archives.
> No composed BusyBox run or new workload D_L result is claimed. Arena
> compatibility provides isolation, not verification.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-native-globals-20261004/frozen-inputs/provider-coverage.tsv`: counts.first_failure.unresolved_external_btf=38
- `i-native-globals-20261004/frozen-inputs/provider-coverage.tsv`: counts.first_failure.unmapped_x86_operation=94
- `i-native-globals-20261004/native-decision-table.tsv`: rows=821
- `i-native-globals-20261004/native-decision-table.tsv`: counts.diagnostic_kind.libbpf_open=25
- `i-native-globals-20261004/native-decision-table.tsv`: counts.diagnostic_kind.verifier=576
- `i-native-globals-20261004/native/coverage.tsv`: numeric.native_calls.count=1031
- `i-native-globals-20261004.tar.gz:artifact-counts`: regular_files=13
- `i-native-globals-20261004.tar.gz:artifact-counts`: member_bytes=6094751

The extract contains 34,407 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 13 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-native-globals-20261004/runtime-addresses-exact/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-native-globals-20261004/features-exact/feature-bits.tsv: 768 rows disagree with the table header
- i-native-globals-20261004/features-exact/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-native-globals-20261004/frozen-inputs/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-native-globals-20261004.tar.gz.001.csv](i-native-globals-20261004.tar.gz.001.csv), [i-native-globals-20261004.tar.gz.002.csv](i-native-globals-20261004.tar.gz.002.csv), [i-native-globals-20261004.tar.gz.003.csv](i-native-globals-20261004.tar.gz.003.csv), [i-native-globals-20261004.tar.gz.004.csv](i-native-globals-20261004.tar.gz.004.csv).
