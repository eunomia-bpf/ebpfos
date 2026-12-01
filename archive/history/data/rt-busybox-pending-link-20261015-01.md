# rt-busybox-pending-link-20261015-01

Recorded 2026-10-10 from `results/rt-busybox-pending-link-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/pending-effects-README.md](../../archive/experiments/rt-component-runtime/native-entry/pending-effects-README.md):

> ```sh
> python3 archive/experiments/rt-component-runtime/native-entry/run.py \
>   --busybox-pending-effects --context-tool /tmp/rt-random-context-fixed \
>   --kernel-build .build/RESTORED-L1/image \
>   --source-group results/rt-busybox-vma-20261014-04/source.bc.gz \
>   --out results/NEW-RUN
> python3 archive/experiments/rt-component-runtime/native-entry/extract_pending_effects.py \
>   --run results/NEW-RUN \
>   --regression results/rt-busybox-pending-link-20261015-01 \
>   --out /tmp/NEW-TABLES
> ```

Recorded command/input/tool observations:

- `rt-busybox-pending-link-20261015-01/component8-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !704, globals: !1533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-pending-link-20261015-01/component8-ir.log.gz`: !1583 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1584, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1585, retainedTypes: !2584, globals: !929, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-pending-link-20261015-01/component8-ir.log.gz`: !10878 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-pending-link-20261015-01/rt-pending-link-extract-image.log.gz`: NameError: name 'target_id' is not defined
- `rt-busybox-pending-link-20261015-01/rt-pending-link-extract-image.log.gz`: subprocess.CalledProcessError: Command '['/usr/bin/python3', '/workspaces/repository/archive/experiments/rt-component-runtime/native-entry/extract_allocator.py', '--run', 'results/rt-busybox-pending-link-20261015-01', '--out', '/tmp/rt-wait-prior-ntdnkk9m', '--authority-baseline', 'results/rt-pending-link-regression-20261015-01']' returned non-zero exit status 1.
- `rt-busybox-pending-link-20261015-01/timestamp2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/timestamp2-idioms.bc", "-o", "/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/timestamp2-assembly.bc"], "rc": 0}
- `rt-busybox-pending-link-20261015-01/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-pending-link-20261015-01/pending1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-link-20261015-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-b
- `rt-busybox-pending-link-20261015-01/native/timestamp-native-verifier.log.gz`: processed 166 insns (limit 1000000) max_states_per_insn 2 total_states 10 peak_states 10 mark_read 0
- `rt-busybox-pending-link-20261015-01/native/rt_anon_native_exit-verifier.log.gz`: processed 59 insns (limit 1000000) max_states_per_insn 1 total_states 4 peak_states 4 mark_read 0
- `rt-busybox-pending-link-20261015-01/native/sigabi-native-verifier.log.gz`: processed 23 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,123 regular files and read 781 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-pending-link-20261015-01/compiled/wait-publication-1.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/pending-delivery-1.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/wait-times-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/wait-gate-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/timestamp-clock-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/timestamp-clock-4.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/pending-delivery-7.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-link-20261015-01/compiled/wait-cases-6.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

288 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-pending-link-20261015-01.001.csv](rt-busybox-pending-link-20261015-01.001.csv), [rt-busybox-pending-link-20261015-01.002.csv](rt-busybox-pending-link-20261015-01.002.csv), [rt-busybox-pending-link-20261015-01.003.csv](rt-busybox-pending-link-20261015-01.003.csv), [rt-busybox-pending-link-20261015-01.004.csv](rt-busybox-pending-link-20261015-01.004.csv), [rt-busybox-pending-link-20261015-01.005.csv](rt-busybox-pending-link-20261015-01.005.csv).
