# v-read-copy-20261009.tar.gz

Recorded 2026-10-10 from `results/v-read-copy-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 28,012,544 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Read-copy raw: `results/v-read-copy-20261009.tar.gz` (host tests, separate KVM
> boots/verifier log, source/compiler snapshots, baseline failures, selected WK
> rows, core compiler comparison and whole-image LLVM checks). The generic control
> uses standard C semantics on both sides; Linux NULL-pointer-semantics diagnostics
> stop at the existing non-null member proof. Eight additional address descriptions
> and nine expanded copies are preparation counts, not admissions.

Recorded command/input/tool observations:

- `v-read-copy-20261009/differential/bpf-export-linkage.log`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin /workspaces/repository/.build/v-read-copy-20261009/compiler/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/v-read-copy-20261009/execution/packets.bc -o /workspaces/repository/.build/v-read-copy-20261009/execution/fixed.bc
- `v-read-copy-20261009/differential-guarded/bpf-export-linkage.log`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin /workspaces/repository/.build/v-read-copy-20261009/compiler/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/v-read-copy-20261009/execution-guarded/packets.bc -o /workspaces/repository/.build/v-read-copy-20261009/execution-guarded/fixed.bc
- `v-read-copy-20261009/differential-local/bpf-export-linkage.log`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin /workspaces/repository/.build/v-read-copy-20261009/compiler/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/v-read-copy-20261009/execution-local/packets.bc -o /workspaces/repository/.build/v-read-copy-20261009/execution-local/fixed.bc

Observed results (source statements, including failed attempts):

- `v-read-copy-20261009/host-final/read-bad-link.log`: component unit source type mismatch: root
- `v-read-copy-20261009/host-final/unused-bad-link.log`: component unit source type mismatch: root
- `v-read-copy-20261009/host-final/bad-table.tsv`: rows=2
- `v-read-copy-20261009/host-final/unused-bad-units/functions-0.tsv`: rows=2
- `v-read-copy-20261009/host-final/unused-bad-table.tsv`: rows=2
- `v-read-copy-20261009/differential-local/bpf-register-abi.log`: pointer_result_abi error_node
- `v-read-copy-20261009/differential-local/bpf-export-linkage.log`: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object
- `v-read-copy-20261009/differential-local/bpf-export-linkage.log`: 0.	Program arguments: opt-18 -mtriple=bpf -load-pass-plugin /workspaces/repository/.build/v-read-copy-20261009/compiler/subprograms.so -passes=ebpfos-component-subprograms,verify /workspaces/repository/.build/v-read-copy-20261009/execution-local/packets.bc -o /workspaces/repository/.build/v-read-copy-20261009/execution-local/fixed.bc

The extract contains 21,723 observation/field/table rows from 116 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,959 regular files and read 1,260 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-read-copy-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-copy-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-copy-20261009/compiler-source/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-read-copy-20261009/compiler-source/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-read-copy-20261009.tar.gz.001.csv](v-read-copy-20261009.tar.gz.001.csv), [v-read-copy-20261009.tar.gz.002.csv](v-read-copy-20261009.tar.gz.002.csv), [v-read-copy-20261009.tar.gz.003.csv](v-read-copy-20261009.tar.gz.003.csv).
