# u-modeled-store-20261010.tar.gz

Recorded 2026-10-10 from `results/u-modeled-store-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [tests/typed-pointer-stores/README.md](../../../tests/typed-pointer-stores/README.md):

> ```sh
> python3 -P tests/typed-pointer-stores/run.py \
>   --canonical /workspaces/canonical/20261006-2d3e88d9f \
>   --image .build/u-modeled-store-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-modeled-store-kernel/vmlinux \
>   --types-plugin .build/u-modeled-store-control/types.so \
>   --build .build/u-modeled-store-control \
>   --out results/u-modeled-store-20261010
> ```

Recorded command/input/tool observations:

- `u-modeled-store-20261010/compiler-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `u-modeled-store-20261010/field-source-prepare.log`: !429 = distinct !DICompileUnit(language: DW_LANG_C11, file: !105, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-modeled-store-20261010/candidate.serial.log`: libbpf: prog 'control': BPF program load failed: -EACCES
- `u-modeled-store-20261010/candidate.serial.log`: libbpf: prog 'control': failed to load: -EACCES
- `u-modeled-store-20261010/candidate.serial.log`: BPF input=0 result=0 rc=0
- `u-modeled-store-20261010/candidate.serial.log`: BPF input=1 result=0 rc=0
- `u-modeled-store-20261010/candidate.serial.log`: BPF input=2 result=0 rc=0
- `u-modeled-store-20261010/views.serial.log`: MATRIX case=node-list-subobject admitted=1 errno=0 btf_fd=3 executed=0
- `u-modeled-store-20261010/views.serial.log`: MATRIX case=invalid-task-subobject admitted=0 errno=13 btf_fd=3 executed=0
- `u-modeled-store-20261010/views.serial.log`: MATRIX case=invalid-scalar-subobject admitted=0 errno=13 btf_fd=3 executed=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

The [CSV](u-modeled-store-20261010.tar.gz.001.csv) records typed-pointer-store load verdicts, separate native/BPF insertion controls, source-subobject view controls and the actual compiler/image observations. It preserves the rejected LRU path and wrong-type or invalid-subobject negatives alongside admitted controls. An admitted load with executed=0 remains a load-only observation. The linked U analysis keeps modeled-lifetime checks and the temporary experimental kernel change distinct from a landed generic rule; no whole-kernel gain follows from these fixtures. Oversized selected log lines remain explicit extraction limits, so the archive is retained for review.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 115 regular files and read 88 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-modeled-store-20261010/initial-run.log: text exceeded the reader limit; its size is recorded in the CSV
- u-modeled-store-20261010/run.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [u-modeled-store-20261010.tar.gz.001.csv](u-modeled-store-20261010.tar.gz.001.csv).
