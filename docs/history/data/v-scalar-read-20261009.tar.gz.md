# v-scalar-read-20261009.tar.gz

Recorded 2026-10-10 from `results/v-scalar-read-20261009.tar.gz`. Run date 2026-10-09 (name); lane V; stored allocation 16,162,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Scalar-read raw: `results/v-scalar-read-20261009.tar.gz` (`whole-type-counts.json`,
> `core-observations.json`, `records-complete/`, `chains/`, `writers/`,
> `differential-final/`, `observations.json`, baseline logs and compiler snapshots).
> The baseline load fails native record matching before the root is checked;
> its eBPF execution has zero cases. The first after-run passed verification but
> failed the harness's source-name match. Core execution and WK delta are unmeasured.

Recorded command/input/tool observations:

- `v-scalar-read-20261009/chains/chains-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !33, splitDebugInlining: false, nameTableKind: None)
- `v-scalar-read-20261009/chains/chains-ir.log`: !67 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-scalar-read-20261009/chains/linked-ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !33, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `v-scalar-read-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': BPF program load failed: -ENOENT
- `v-scalar-read-20261009/baseline/bpf-kvm.log`: libbpf: prog '__v_scalar_driver': failed to load: -ENOENT
- `v-scalar-read-20261009/baseline/bpf-kvm.log`: libbpf: failed to load object '/program.o'
- `v-scalar-read-20261009/build-evidence/tools/ownership/README.md`: in `summary.tsv` are excluded from crossing counts. A candidate lock/RCU
- `v-scalar-read-20261009/build-evidence/tools/ownership/README.md`: `sync_static.py` reads the pass's `mustlock`, `callmust`, and `function`
- `v-scalar-read-20261009/build-evidence/tools/ownership/README.md`: With `E2_WHOLE_IR=1`, the pass also emits `bulk_access` records for LLVM

The extract contains 11,786 observation/field/table rows from 40 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,168 regular files and read 168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- v-scalar-read-20261009/build-evidence/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-read-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-read-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-scalar-read-20261009/build-evidence/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-scalar-read-20261009.tar.gz.001.csv](v-scalar-read-20261009.tar.gz.001.csv), [v-scalar-read-20261009.tar.gz.002.csv](v-scalar-read-20261009.tar.gz.002.csv), [v-scalar-read-20261009.tar.gz.003.csv](v-scalar-read-20261009.tar.gz.003.csv).
