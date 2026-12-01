# rt-busybox-pending-20261015-07

Recorded 2026-10-10 from `results/rt-busybox-pending-20261015-07`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/pending-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/pending-analysis.md):

> - `results/rt-busybox-pending-20261015-01/`: preparation stops before guests;
>   early lowering omitted the existing binding pass, leaving one source atomic.
> - `results/rt-busybox-pending-20261015-02/`: the binding pass recognizes that atomic; the closed-source ABI
>   tool still refuses its emitted instruction as unlifted assembly.
> - `results/rt-busybox-pending-20261015-03/`: the first compiler repair also visits an extractvalue because
>   result classification follows it to its producer. Only an actual call
>   records a memory effect; the original unsupported-pointer refusal remains.
> - `results/rt-busybox-pending-20261015-04/`: source contract and field table succeed, but import binding
>   refuses the BPF provider/x86 adapter target mismatch. Existing adapter
>   lowering restores compatible targets before binding; the check stays.
> - `results/rt-busybox-pending-20261015-05/`: native completes; actual compiled-entry load retains the operation
>   context refusal at zero instructions. No candidate is published. The same
>   raw directory records the missing native link inputs.
> - `results/rt-busybox-pending-20261015-06/`: native completes; the copied controller asks for a nonexistent
>   target name. Its real BTF lookup refuses before candidate submission. The
>   target is corrected to the original function, not replaced by an alias.
> - `results/rt-busybox-pending-20261015-07/`: both guests complete preparation reversal and the existing held
>   switches. The report refuses to claim both source outcomes: the initial
>   blocked/consumed queue cases execute only false predicates. That report
>   f [context excerpt ends]

Recorded command/input/tool observations:

- `rt-busybox-pending-20261015-07/component8-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !704, globals: !1533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-pending-20261015-07/component8-ir.log.gz`: !1583 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1584, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1585, retainedTypes: !2584, globals: !929, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-pending-20261015-07/component8-ir.log.gz`: !10878 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-pending-20261015-07/component8-ir.log.gz`: !7384 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !7374, file: !2091, line: 1334, baseType: !2780, size: 8, offset: 392)
- `rt-busybox-pending-20261015-07/component8-ir.log.gz`: !9592 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3109, file: !1604, line: 100, baseType: !9593, size: 64, offset: 128)
- `rt-busybox-pending-20261015-07/timestamp2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-busybox-pending-20261015-07/work/timestamp2-idioms.bc", "-o", "/workspaces/repository/results/rt-busybox-pending-20261015-07/work/timestamp2-assembly.bc"], "rc": 0}
- `rt-busybox-pending-20261015-07/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-pending-20261015-07/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-pending-20261015-07/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-pending-20261015-07/pending1-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-07/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-pending-20261015-0
- `rt-busybox-pending-20261015-07/native/timestamp-native-verifier.log.gz`: processed 166 insns (limit 1000000) max_states_per_insn 2 total_states 10 peak_states 10 mark_read 0
- `rt-busybox-pending-20261015-07/native/rt_anon_native_exit-verifier.log.gz`: processed 59 insns (limit 1000000) max_states_per_insn 1 total_states 4 peak_states 4 mark_read 0
- `rt-busybox-pending-20261015-07/native/sigabi-native-verifier.log.gz`: processed 23 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,060 regular files and read 743 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-busybox-pending-20261015-07/compiled/wait-publication-1.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/wait-times-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/wait-gate-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/timestamp-clock-5.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/timestamp-clock-4.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/wait-cases-6.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/fault-gate-3.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-busybox-pending-20261015-07/compiled/anon-fork-3.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

260 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-busybox-pending-20261015-07.001.csv](rt-busybox-pending-20261015-07.001.csv), [rt-busybox-pending-20261015-07.002.csv](rt-busybox-pending-20261015-07.002.csv), [rt-busybox-pending-20261015-07.003.csv](rt-busybox-pending-20261015-07.003.csv), [rt-busybox-pending-20261015-07.004.csv](rt-busybox-pending-20261015-07.004.csv).
