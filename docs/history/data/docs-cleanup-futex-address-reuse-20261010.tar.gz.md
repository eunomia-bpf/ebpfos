# docs-cleanup-futex-address-reuse-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-address-reuse-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/futex-address-reuse/README.md](../../../experiments/proto/futex-address-reuse/README.md):

> Compressed raw: console/build/identity/commands/analysis. Records 15/16 parsing removes four exact printk notices, including TSC notices; raw unchanged. Initial field-count error corrected to explicit schema. Image read in place; temporary executable/initramfs removed; no full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: is passed to Linux as an integer; old C++ code never dereferences retired storage.
- `original-report.md`: **Result:** all 36 cases passed their stated controls; all 72 candidate/reference
- `original-report.md`: duration is excluded. The late wake syscall took 15.39–27.65 us when it found
- `current-report.md`: Observed microseconds: unmap/remap/initialization 8.05–22.73 before drain, 9.83–49.72 after; old-waker release/join 29.91–139.28 (held duration excluded). Late wake finding new waiter 15.39–27.65; empty wakes 0.54–2.33. Release through observed resleep 115.07–324.97. Normal update/wake completion: candidates 23.38–114.72, references 20.90–155.44. Includes clock/syscall/scheduling; no retirement bound or per-call switch cost. Guest selected `kvm-clock`, later marked TSC unstable from inter-CPU skew; outliers retained.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `current-report.md`: [Compressed raw](../../../results/px1-futex-address-reuse-20261010a/): console/build/identity/commands/analysis. Records 15/16 parsing removes four exact printk notices, including TSC notices; raw unchanged. Initial field-count error corrected to explicit schema. Image read in place; temporary executable/initramfs removed; no full batch. [Full report/reproduction/next question](../../../docs/history/2026-10-10-proto-futex-address-reuse-rounds.md). [Preservation audit](../../../results/docs-cleanup-futex-address-reuse-20261010.tar.gz).

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-futex-address-reuse-20261010.tar.gz.001.csv](docs-cleanup-futex-address-reuse-20261010.tar.gz.001.csv).
