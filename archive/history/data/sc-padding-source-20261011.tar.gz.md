# sc-padding-source-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-padding-source-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/PADDING-INPUTS-20261011.md](../../archive/experiments/sc-static-calls/PADDING-INPUTS-20261011.md):

> The committed compiler checks four canonical bodies in place. All three
> `widen_string` writes and the `string_nocheck` byte write remain unresolved;
> the buffer/end comparison supplies no complete native storage domain. The
> 11-row query retains callers `dentry_name` and `fwnode_string`, verifies their
> LLVM bodies, and does not close any image target set. The operator interrupted
> the subsequent `number` diagnostic; its partial output is not a result.
>
> Key CSV. Raw query, frozen committed headers,
> outputs and interrupted log: `results/sc-padding-source-20261011.tar.gz`.
> Next priority is APIC read/write driver registration, per the maintainer.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-padding-source-20261011/build-context.json`: workspace_dependencies.tools/componentizer/static_calls/pass.cpp=d97db74bb452c2d93d7ae58d5b48e141956be21e703402346eea915b645a3fae
- `sc-padding-source-20261011/effects.csv`: numeric.field_count.count=11
- `sc-padding-source-20261011/effects.csv`: numeric.field_count.min=0.0
- `sc-padding-source-20261011/effects.csv`: numeric.field_count.max=0.0
- `sc-padding-source-20261011/effects.csv`: numeric.field_count.sum=0.0
- `sc-padding-source-20261011/manifest.json`: snapshot/tools/componentizer/static_calls/pass.cpp=d97db74bb452c2d93d7ae58d5b48e141956be21e703402346eea915b645a3fae

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 53 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-padding-source-20261011.tar.gz.001.csv](sc-padding-source-20261011.tar.gz.001.csv).
