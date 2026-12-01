# u-callback-cut-20261005.tar.gz

Recorded 2026-10-10 from `results/u-callback-cut-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 397,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> On the pinned image, `arch_bpf_timed_may_goto` was used only as a 32-bit BPF
> call offset, and `blake2s_update` was retained only by discard/compiler
> metadata. The largest open-call signature inventory fell from 1,367 to 807
> functions. A full two-cut extraction and BPF codegen rerun of all 1,031
> BusyBox roots removed the spurious `arch_bpf_timed_may_goto` bindings but
> still built **13/1,031** objects, the same as the current authority-cut
> baseline. The first unavailable import shifted to the genuine assembly call
> `write_ibpb` in 839 roots; two first stop at `asm_load_gs_index` and two at
> `blake2s_compress_avx512`. The stock verifier and composed workload were not
> run, so their changes are unmeasured. Raw cut, fixture and build:
> `results/u-callback-cut-20261005/`; baseline:
> `results/m2-unified-validated-slot-20261005/current-slot/`.

Recorded command/input/tool observations:

- `u-callback-cut-20261005/final-build/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-callback-cut/final-work/functions/3570/entry.bc -o /workspaces/repository/.build/u-callback-cut/final-work/functions/3570/entry-0.bc
- `u-callback-cut-20261005/final-build/11626-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-callback-cut/final-work/functions/11626/entry.bc -o /workspaces/repository/.build/u-callback-cut/final-work/functions/11626/entry-0.bc
- `u-callback-cut-20261005/final-build/14958-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-callback-cut/final-work/functions/14958/entry.bc -o /workspaces/repository/.build/u-callback-cut/final-work/functions/14958/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-callback-cut-20261005/final-build/3570-entry-0.log`: LLVM ERROR: scalar slot lowering: find_task_by_pid_ns: slot_result_not_u32_or_void
- `u-callback-cut-20261005/final-build/11626-entry-0.log`: LLVM ERROR: scalar slot lowering: pcpu_block_update: slot_argument_not_scalar
- `u-callback-cut-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `u-callback-cut-20261005/config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `u-callback-cut-20261005/config.json`: steps[1].passes=ebpfos-indirect-dispatch,verify
- `u-callback-cut-20261005/extract/whole-0.log`: indirect_candidates	input_pass_values	3578	121	type
- `u-callback-cut-20261005.tar.gz:artifact-counts`: regular_files=1295
- `u-callback-cut-20261005.tar.gz:artifact-counts`: member_bytes=2531333

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,295 regular files and read 751 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-callback-cut-20261005/entropy-uses.log: oversized single log line bytes of text not read

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-callback-cut-20261005.tar.gz.001.csv](u-callback-cut-20261005.tar.gz.001.csv).
