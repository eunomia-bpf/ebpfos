# docs-cleanup-futex-address-reuse-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-address-reuse-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-address-reuse/README.md](../../../experiments/proto/archive/process-versions/futex-address-reuse/README.md):

> Compressed raw: console/build/identity/commands/analysis. Records 15/16 parsing removes four exact printk notices, including TSC notices; raw unchanged. Initial field-count error corrected to explicit schema. Image read in place; temporary executable/initramfs removed; no full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: is passed to Linux as an integer; old C++ code never dereferences retired storage.
- `original-report.md`: **Result:** all 36 cases passed their stated controls; all 72 candidate/reference
- `original-report.md`: duration is excluded. The late wake syscall took 15.39–27.65 us when it found
- `current-report.md`: [Compressed raw](../../../results/px1-futex-address-reuse-20261010a/): console/build/identity/commands/analysis. Records 15/16 parsing removes four exact printk notices, including TSC notices; raw unchanged. Initial field-count error corrected to explicit schema. Image read in place; temporary executable/initramfs removed; no full batch. [Full report/reproduction/next question](../../../docs/history/2026-10-10-proto-futex-address-reuse-rounds.md). [Preservation audit](../../../results/docs-cleanup-futex-address-reuse-20261010.tar.gz).
- `docs-cleanup-futex-address-reuse-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-futex-address-reuse-20261010.tar.gz:artifact-counts`: member_bytes=8219

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-futex-address-reuse-20261010.tar.gz.001.csv](docs-cleanup-futex-address-reuse-20261010.tar.gz.001.csv).
