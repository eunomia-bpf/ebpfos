# u-provider-cpp-20261005.tar.gz

Recorded 2026-10-10 from `results/u-provider-cpp-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 139,264 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> On the recorded matching-image `u-audit` coverage and a partial diagnostic
> binding table, the tool found **222 admitted providers and 111 target edges**.
> A focused unified extraction of cohort root `vma_set_page_prot` emitted target
> `12015/vma_wants_writenotify` and recorded that edge as `compiled_export` in
> the final bindings. The LLVM cut fixture passed with the generated table,
> including duplicate-edge removal and exclusion of a source-less unavailable
> edge. Raw outputs: `results/u-provider-cpp-20261005/`; compiler work:
> `.build/u-provider-cpp/`.

Recorded command/input/tool observations:

- `u-provider-cpp-20261005/affected-build/12312-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-provider-cpp/full-work/functions/12312/entry.bc -o /workspaces/repository/.build/u-provider-cpp/full-work/functions/12312/entry-0.bc
- `u-provider-cpp-20261005/affected-build/10983-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-provider-cpp/full-work/functions/10983/entry.bc -o /workspaces/repository/.build/u-provider-cpp/full-work/functions/10983/entry-0.bc
- `u-provider-cpp-20261005/affected-build/11640-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-provider-cpp/full-work/functions/11640/entry.bc -o /workspaces/repository/.build/u-provider-cpp/full-work/functions/11640/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-provider-cpp-20261005/affected-build/12312-entry-0.log`: LLVM ERROR: scalar slot lowering: can_vma_merge_left: slot_argument_not_scalar
- `u-provider-cpp-20261005/affected-build/10983-entry-0.log`: LLVM ERROR: scalar slot lowering: copy_from_kernel_nofault: slot_result_not_u32_or_void
- `u-provider-cpp-20261005/affected-build/18340-entry.json`: crng_fast_key_erasure.error=native_btf_function_count_0
- `u-provider-cpp-20261005/affected-build/12312-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-provider-cpp/full-work/functions/12312/entry.bc -o /workspaces/repository/.build/u-provider-cpp/full-work/functions/12312/entry-0.bc
- `u-provider-cpp-20261005/full-extract/whole-0.log`: indirect_candidates	tty_ldisc_failto	2898	2	struct.tty_ldisc_ops:2
- `u-provider-cpp-20261005/full-extract/whole-0.log`: indirect_candidates	input_pass_values	3577	74	type
- `u-provider-cpp-20261005/full-extract/whole-0.log`: indirect_candidates	input_pass_values	3578	74	type

The extract contains 1,295 observation/field/table rows from 30 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 158 regular files and read 94 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-provider-cpp-20261005.tar.gz.001.csv](u-provider-cpp-20261005.tar.gz.001.csv).
