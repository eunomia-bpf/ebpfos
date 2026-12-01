# v-constant-fields-20261010.tar.gz

Recorded 2026-10-10 from `results/v-constant-fields-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 19,410,944 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: public,
> immutable fields (`summary.json`, `wk-affected.json`, `differential-{baseline,original,control}/`, `host/`, `regression-*/`, `native-before.log`),
> record fields,
> mutable reads,
> byte export (baseline admitted; dense-view withheld/1,112 host-only pairs),
> chained,
> nested,
> scalar ABI,
> packed,
> private returns,
> packed diagnostic,
> frozen.
> Full report/rounds.
> Preservation audit.

Recorded command/input/tool observations:

- `v-constant-fields-20261010/source-lifted.log`: 0.	Program arguments: opt-18 -load-pass-plugin results/v-constant-fields-20261010/assembly.so -load-pass-plugin results/v-constant-fields-20261010/kop-bindings.so -load-pass-plugin results/v-constant-fields-20261010/cttz.so -passes=ebpfos-koperation-bindings,p-x86-lower,ebpfos-lower-cttz,verify .build/v-constant-fields-20261010/source.bc -o .build/v-constant-fields-20261010/source-lifted.bc

Observed results (source statements, including failed attempts):

- `v-constant-fields-20261010/baseline-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-constant-fields-20261010/differential-baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -EACCES
- `v-constant-fields-20261010/control-run.log`: {"entry": "v_constant_field_read", "paired_cases": 4096, "differences": 0, "distinct_results": 2}
- `v-constant-fields-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=23
- `v-constant-fields-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3
- `v-constant-fields-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=16

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 323 regular files and read 192 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [v-constant-fields-20261010.tar.gz.001.csv](v-constant-fields-20261010.tar.gz.001.csv).
