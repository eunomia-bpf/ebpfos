# u-trusted-source-callers-20261014.tar.gz

Recorded 2026-10-10 from `results/u-trusted-source-callers-20261014.tar.gz`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/trusted-source-callers-20261014/analysis.md](../../archive/experiments/u-imports/trusted-source-callers-20261014/analysis.md):

> Raw evidence is retained compressed in
> `results/u-trusted-source-callers-20261014/`: `scope-*` contains six terminal
> KVM load receipts, `execution-native-*` and `execution-bpf-*` contain the
> separate execution outputs, and `identity.json.gz`, `source-origins.json.gz`
> and `readback.json.gz` record the inputs and extract. report.py
> checks the verdicts, unchanged original operands, authority equality and
> all differential records. source_origins.cpp reads only
> the 29 selected derived units and reports each rejected call operand's SSA
> origin. It changes no IR. The original 58 complete group receipts remain in
> `results/u-native-trust-contracts-20261014/`; they are cited, not re-executed
> or counted as new checks.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-trusted-source-callers-20261014/scope-null-before.load.log.gz`: libbpf: prog 'task_scope': BPF program load failed: -EINVAL
- `u-trusted-source-callers-20261014/scope-null-before.load.log.gz`: libbpf: prog 'task_scope': failed to load: -EINVAL
- `u-trusted-source-callers-20261014/scope-null-before.load.log.gz`: libbpf: failed to load object '/null-before.o'
- `u-trusted-source-callers-20261014/scope-null-after.load.log.gz`: libbpf: prog 'task_scope': failed to load: -EACCES
- `u-trusted-source-callers-20261014/scope-null-after.load.log.gz`: libbpf: failed to load object '/null-after.o'
- `u-trusted-source-callers-20261014/initial-harness/execution-native-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 1559280 (timeout)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 78 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-trusted-source-callers-20261014.tar.gz.001.csv](u-trusted-source-callers-20261014.tar.gz.001.csv), [u-trusted-source-callers-20261014.tar.gz.002.csv](u-trusted-source-callers-20261014.tar.gz.002.csv).
