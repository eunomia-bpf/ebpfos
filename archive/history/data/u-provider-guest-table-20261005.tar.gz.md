# u-provider-guest-table-20261005.tar.gz

Recorded 2026-10-10 from `results/u-provider-guest-table-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Against the recorded guest table, the generator reads **224 admitted
> providers** and emits **111 edges** on the partial feedback bindings, versus
> 222 providers and the same 111 edges from the older combined coverage. The
> two additional admissions are `arch_align_stack` and
> `randomize_stack_top`; neither has an edge in that partial table. On the
> full authoritative cut binding table, it sees 4,986 candidate edges,
> including source fallbacks unavailable to the provisional frontier. Restricting
> to its emitted units gives **32 edges**, seven more than the earlier
> provider-first cut found in surviving units. A focused recut of
> `atime_needs_update` binds newly exposed `timestamp_truncate` as
> `compiled_export`; its BPF build still fails at the unchanged scalar slot
> entry. The six roots containing the seven new edges all had that entry-shape
> failure in the recorded baseline. These are host decisions only: the current
> canonical compiler count remains 13/1,031, and unified admission/composed
> execution remain unmeasured. Raw tables and focused run:
> `results/u-provider-guest-table-20261005/`.

Recorded command/input/tool observations:

- `u-provider-guest-table-20261005/new-edge-build/13377-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/u-provider-cpp/new-edge-work/functions/13377/entry.bc -o /workspaces/repository/.build/u-provider-cpp/new-edge-work/functions/13377/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-provider-guest-table-20261005/new-edge/whole-0.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	388	type
- `u-provider-guest-table-20261005/new-edge/whole-0.log`: indirect_candidates	__do_trace_x86_fpu_xstate_check_failed	277	740	static:__SCK__tp_func_x86_fpu_xstate_check_failed:type
- `u-provider-guest-table-20261005/new-edge/whole-0.log`: indirect_candidates	hw_failure_emergency_action_func	726	161	type
- `u-provider-guest-table-20261005/new-edge-build/build.tsv`: counts.reason.LLVM ERROR: scalar slot lowering: atime_needs_update: slot_argument_not_scalar=1
- `u-provider-guest-table-20261005/new-edge-build/build.tsv`: outcomes[0].reason=LLVM ERROR: scalar slot lowering: atime_needs_update: slot_argument_not_scalar
- `u-provider-guest-table-20261005/provider-targets.tsv`: rows=111

The extract contains 589 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-provider-guest-table-20261005.tar.gz.001.csv](u-provider-guest-table-20261005.tar.gz.001.csv).
