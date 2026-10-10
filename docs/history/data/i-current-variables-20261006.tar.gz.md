# i-current-variables-20261006.tar.gz

Recorded 2026-10-10 from `results/i-current-variables-20261006.tar.gz`. Run date 2026-10-06 (name); lane I; stored allocation 2,490,368 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw diagnostic C source/binary, pinned BTF inputs, compiler source snapshots
> and configuration, commands, both full name-coverage reports, exact object
> hashes and native-address log are archived in
> `results/i-current-variables-20261006.tar.gz` (**24 hash-verified files /
> 2,486,386 compressed bytes**). Completed owned diagnostic files are removed;
> one reused active build variant remains. No large IR or image was copied into
> results. Product-path Python/regex added or restored: **zero**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-current-variables-20261006/build-snapshot.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `i-current-variables-20261006/build-snapshot.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=25
- `i-current-variables-20261006/audit.tsv`: rows=672
- `i-current-variables-20261006/build-snapshot.tsv`: rows=623
- `i-current-variables-20261006/build-snapshot.tsv`: counts.stage.built=463
- `i-current-variables-20261006/summary.json`: verifier_admitted=null
- `i-current-variables-20261006.tar.gz:artifact-counts`: regular_files=25
- `i-current-variables-20261006.tar.gz:artifact-counts`: member_bytes=7307576

The extract contains 17,248 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-current-variables-20261006/audit.tsv: 671 rows disagree with the table header
- i-current-variables-20261006/audit.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-current-variables-20261006/input-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-current-variables-20261006/object-sha256.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-current-variables-20261006/old-image-control.tsv: 671 rows disagree with the table header
- i-current-variables-20261006/old-image-control.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-current-variables-20261006.tar.gz.001.csv](i-current-variables-20261006.tar.gz.001.csv), [i-current-variables-20261006.tar.gz.002.csv](i-current-variables-20261006.tar.gz.002.csv).
