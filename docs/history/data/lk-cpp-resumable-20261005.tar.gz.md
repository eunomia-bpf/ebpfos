# lk-cpp-resumable-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-resumable-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> Actual C++ route/slot/loop controls, 224 host final-result cases, BPF codegen,
> existing linker tests and P's 3,000 native cases pass. Resumable KVM remains
> unmeasured. Existing scalar L1 fixture rerun: 2 active/6 cumulative programs,
> 3 admitted/executed global fixture members, duplication 4/3, verifier 1,580 us
> initial / 3,992 us all epochs; TSC body-inclusive medians 2.77/18.75/18.48 ns
> native/owned/borrowed. BusyBox composed count/gain zero. Raw
> `results/lk-cpp-resumable-20261005/`. Actual S kernel build is #43 (the previous
> scalar run's raw console also says #43, correcting the earlier #41 label).
> No removed generators were restored/called; full linked cohort and L1 typed
> contract calls/publication remain open. This does not address M2's 843-root
> unavailable-import cluster or establish a unified R running-count increase.

Recorded command/input/tool observations:

- `lk-cpp-resumable-20261005/units/controls.log`: !7 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `lk-cpp-resumable-20261005/units/controls.log`: !8 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `lk-cpp-resumable-20261005/units/controls.log`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !9, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `lk-cpp-resumable-20261005/units/controls.log`: component member address identity mismatch or unavailable: shared
- `lk-cpp-resumable-20261005/units/controls.log`: component unit ABI mismatch: shared
- `lk-cpp-resumable-20261005/before/other-steps.log`: opt -load-pass-plugin=/workspaces/repository/.build/lk-component-linker/loops.so -passes=p-loop-steps,verify /workspaces/repository/.build/lk-component-linker/resumable/other-slot.bc -o /workspaces/repository/.build/lk-component-linker/resumable/other.bc
- `lk-cpp-resumable-20261005/before/other-entry.log`: opt -load-pass-plugin=/workspaces/repository/.build/i-indirect/route_entry.so -passes=ebpfos-route-entry,verify /workspaces/repository/.build/lk-component-linker/resumable/source.bc -o /workspaces/repository/.build/lk-component-linker/resumable/other-entry.bc
- `lk-cpp-resumable-20261005/before/other-entry.log`: {"other":{"arguments":["i32"],"btf_func":12,"btf_proto":10,"entry":"ebpfos_function_entry","entry_calling_convention":0,"result":"i32","source_calling_convention":0}}
- `lk-cpp-resumable-20261005.tar.gz:artifact-counts`: member_bytes=141086
- `lk-cpp-resumable-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `lk-cpp-resumable-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 92 regular files and read 80 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-cpp-resumable-20261005/units/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-cpp-resumable-20261005.tar.gz.001.csv](lk-cpp-resumable-20261005.tar.gz.001.csv).
