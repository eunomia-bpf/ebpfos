# rt-busybox-owner-20261015-01

Recorded 2026-10-10 from `results/rt-busybox-owner-20261015-01`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/native-entry/owner-analysis.md](../../archive/experiments/rt-component-runtime/native-entry/owner-analysis.md):

> - `results/rt-busybox-owner-20261015-01/` and `-02/` stop before KVM on an
>   unnecessary ambiguous `dentry` header request. Requesting only the adapter's
>   actual `inode` type preserves prototype-selected layout checks.
> - `results/rt-busybox-owner-20261015-03/` passes the native ownership cases but
>   aborts the compiled controller on the real containing-type rejection,
>   after 151 processed instructions with the deliberate hold diagnostic.
>   Removing that unused hold for refused preparation yields the final97;
>   neither code shape is admitted. No writer switch occurs.
> - `results/rt-busybox-owner-20261015-04/` tries fresh tracefs instances. Native
>   Linux returns UID 1000 where the diagnostic expected 1008 after changing an
>   instance directory. That expectation did not describe this file's actual
>   inheritance root. The raw mismatch is retained; no compiled guest runs and
>   no instance inheritance claim is made. The final workload uses the directly
>   measured mount-root path.
> - `results/rt-busybox-owner-20261015-05/` completes both guests with explicit
>   refusal recovery and the eight-component workload. Its initial manager
>   header omitted the existing program-journal include in the new mode. The
>   header was corrected and re-frozen **before** manager compilation; both
>   header versions and the repair record remain in raw evidence.
> - `results/rt-owner-timestamp-regression-20261015-01/` is the fresh preceding
>   eight-component native/compiled pair; its timestamp, lifetime and earlier
>   reports pass independently.

Recorded command/input/tool observations:

- `rt-busybox-owner-20261015-01/component8-ir.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !4, retainedTypes: !704, globals: !1533, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-owner-20261015-01/component8-ir.log.gz`: !1583 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1584, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, enums: !1585, retainedTypes: !2584, globals: !929, splitDebugInlining: false, nameTableKind: None)
- `rt-busybox-owner-20261015-01/component8-ir.log.gz`: !10878 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `rt-busybox-owner-20261015-01/component8-ir.log.gz`: !7384 = !DIDerivedType(tag: DW_TAG_member, name: "opt_failed", scope: !7374, file: !2091, line: 1334, baseType: !2780, size: 8, offset: 392)
- `rt-busybox-owner-20261015-01/component8-ir.log.gz`: !9592 = !DIDerivedType(tag: DW_TAG_member, name: "memory_failure", scope: !3109, file: !1604, line: 100, baseType: !9593, size: 64, offset: 128)
- `rt-busybox-owner-20261015-01/timestamp2-assembly.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/timestamp2-idioms.bc", "-o", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/timestamp2-assembly.bc"], "rc": 0}
- `rt-busybox-owner-20261015-01/allocator1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/allocator1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/allocator1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-owner-20261015-01/allocator2-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compi
- `rt-busybox-owner-20261015-01/secondary2-types.log.gz`: {"call_parameters":7,"container_argument_contracts":0,"container_relations":0,"field_accesses":4,"fixed_memory_equalities":0,"forward_enums":0,"global_storage_roots":0,"import_prototypes":0,"indexed_object_arguments":0,"instruction_reader_contracts":0,"integer_pointer_values":2,"koperation_pointer_results":0,"loop_pointer_values":0,"native_global_object_arguments":0,"native_global_scalar_reads":0,"pointer_exchanges":0,"pointer_values":5,"prototypes":0,"read_chain_loads":3,"same_object_pointer_differences":0,"typed_object_parameters":0,"unused_pointer_operands":0,"user_address_copies":0}
- `rt-busybox-owner-20261015-01/sigabi1-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/sigabi1-optimize.bc", "-o", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/sigabi1-memory-lowering.bc"], "rc": 0}
- `rt-busybox-owner-20261015-01/component1-prepare.log.gz`: {"argv": ["opt-18", "-mtriple=bpf", "-load-pass-plugin=/workspaces/repository/results/rt-busybox-owner-20261015-01/work/prepare.so", "-passes=ebpfos-component-elf,verify", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/context1.bc", "-o", "/workspaces/repository/results/rt-busybox-owner-20261015-01/work/component1-prepared.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 435 regular files and read 328 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-busybox-owner-20261015-01.001.csv](rt-busybox-owner-20261015-01.001.csv).
