# u-cpu-template-addresses-20261011.tar.gz

Recorded 2026-10-10 from `results/u-cpu-template-addresses-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-template-addresses-20261011.md](../../archive/experiments/u-imports/cpu-template-addresses-20261011.md):

> Raw **`results/u-cpu-template-addresses-20261011/`** is compressed and retained.
> The adjacent CSV includes four exact
> verifier messages, identities, 17 passing host controls, initial host failures
> and all 2,048 native/compiled execution records. The differential reuses the
> existing private GS carrier (`3e165cbc282b…`); original Linux runs separately
> on canonical `b068d04e3e74…`. It checks the preserved GS path, not execution
> of the rejected remote consumers or the new template-address path.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-template-addresses-20261011/loads/rule-init_cea_offsets.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-cpu-template-addresses-20261011/loads/rule-init_cea_offsets.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-cpu-template-addresses-20261011/host/checks.json.gz`: [0].passed=true
- `u-cpu-template-addresses-20261011/host/checks.json.gz`: [1].passed=true
- `u-cpu-template-addresses-20261011/host/checks.json.gz`: [2].passed=true
- `u-cpu-template-addresses-20261011/loads/baseline-nr_processes.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-cpu-template-addresses-20261011/loads/baseline-nr_processes.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-cpu-template-addresses-20261011/loads/baseline-nr_processes.log.gz`: libbpf: failed to load object '/baseline-nr_processes.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 175 regular files and read 53 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-template-addresses-20261011.tar.gz.001.csv](u-cpu-template-addresses-20261011.tar.gz.001.csv).
