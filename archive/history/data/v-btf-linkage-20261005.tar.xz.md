# v-btf-linkage-20261005.tar.xz

Recorded 2026-10-10 from `results/v-btf-linkage-20261005.tar.xz`. Run date 2026-10-05 (name); workstream V; stored allocation 3,145,728 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: `results/v-btf-linkage-20261005.tar.xz`, containing both rebuilt object
> arms, candidate C++/test snapshots, frozen recipe/plugins, hash comparisons,
> 73 load outcomes and the two new guest wire logs. Old decoded logs under
> `recorded/` are control evidence from the preceding run, not new guests.
> Unchanged source units are hash-matched to the captured input manifest and
> reuse `results/v-btf-parameter-20261005.tar.xz`; redundant expanded inputs
> and build intermediates are deleted. Archive integrity and artifact hashes
> are checked before deleting the expanded evidence directory.

Recorded command/input/tool observations:

- `results/v-btf-linkage-20261005/recorded/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-linkage-20261005/recorded/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-linkage-20261005/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `results/v-btf-linkage-20261005/full/build.tsv`: counts.reason.<inline asm>:1:5: error: invalid register/token name=1
- `results/v-btf-linkage-20261005/full/build.tsv`: counts.reason.<inline asm>:1:2: error: invalid register/token name=40
- `results/v-btf-linkage-20261005/full-cohort.tsv`: rows=1031
- `results/v-btf-linkage-20261005/evidence-check.json`: retained_source_matches_3c6aaa1a.tools/componentizer/btf_type_pass.cpp=true
- `results/v-btf-linkage-20261005/full/build.tsv`: rows=1031
- `results/v-btf-linkage-20261005/candidate-config.json`: steps[4].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,verify
- `results/v-btf-linkage-20261005/candidate-config.json`: entry_steps[0].passes=ebpfos-route-publish-entry,verify
- `results/v-btf-linkage-20261005/recorded-artifact-sha256.json`: candidate-source/btf_type_pass.cpp=36d7a523b4a58cbc0b3f722926f973f25416b71ddbb2c79017b3319d02de6121

The extract contains 23,672 observation/field/table rows from 325 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,642 regular files and read 2,399 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-linkage-20261005.tar.xz.001.csv](v-btf-linkage-20261005.tar.xz.001.csv), [v-btf-linkage-20261005.tar.xz.002.csv](v-btf-linkage-20261005.tar.xz.002.csv), [v-btf-linkage-20261005.tar.xz.003.csv](v-btf-linkage-20261005.tar.xz.003.csv).
