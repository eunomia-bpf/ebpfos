# u-cpu-call-attributes-20261015

Recorded 2026-10-10 from `results/u-cpu-call-attributes-20261015`. Run date 2026-10-15 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cpu-call-attributes-20261015/analysis.md](../../archive/experiments/u-imports/cpu-call-attributes-20261015/analysis.md):

> Compressed raw output is **`results/u-cpu-call-attributes-20261015/`**:
> `counterexample.gz`, `controls-after.gz`, both compiler builds and source
> snapshots, per-function bitcode and objects, three final `scope-*` guest
> serial/command archives, all 38 load receipts and complete verifier logs.
> An initial diagnostic selector looked for the encoded BTF name in an LLVM
> function definition, stopped before producing the sharing objects, and a
> partially launched scope completed 18 original loads before encountering
> those missing objects. That attempt is archived separately in
> `initial-partial-scope.tar.gz` and is excluded from final counts. Correcting
> the host selector yields the complete final 38-load run; no product source
> or verifier semantics changed for that setup repair.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cpu-call-attributes-20261015/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-cpu-call-attributes-20261015/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-cpu-call-attributes-20261015/scope-18278-before.load.log.gz`: libbpf: failed to load object '/18278-before.o'
- `u-cpu-call-attributes-20261015/scope-13505-after.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-cpu-call-attributes-20261015/scope-13505-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-cpu-call-attributes-20261015/scope-13505-after.load.log.gz`: libbpf: failed to load object '/13505-after.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 337 regular files and read 89 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cpu-call-attributes-20261015.001.csv](u-cpu-call-attributes-20261015.001.csv).
