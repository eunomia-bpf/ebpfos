# m2-closure-census-20261006.tar.gz

Recorded 2026-10-10 from `results/m2-closure-census-20261006.tar.gz`. Run date 2026-10-06 (name); lane M2; stored allocation 21,839,872 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tools/componentizer/idioms/README.md](../../../tools/componentizer/idioms/README.md):

> ```sh
> python3 experiments/m2-busybox-set/idiom-census.py \
>   --outcomes-archive results/m2-unified-e8e-5bc8-20261006.tar.gz \
>   --out results/m2-closure-census-20261006 --publish
> python3 tools/componentizer/idioms/test_census.py \
>   --plugin .build/m2-idiom-census/census.so
> python3 experiments/m2-busybox-set/test_idiom_census.py
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-closure-census-20261006/IDIOMS.md`: o_static_bound, per_cpu, pointer_traversal_candidate, rcu, rcu_pointer_load_candidate, reference_count, tagged_pointer_candidate, user_copy_candidate | try_to_wake_up: codegen/error: couldn't allocate output register for constraint '{rsp}' at line 2149605593 | __SCT__apic_call_send_IPI_self, __SCT__apic_call_wait_icr_idle, __SCT__tp_func_cap_capable … (51 total; full list in raw) → __do_trace_cap_capable, __do_trace_console, __do_trace_contention_begin.5500 … (30 total; full list in raw); cyclic/dependent residual 43; external/missing: __SCT__apic_call_send_IPI_self, __SCT__apic_call_wait_icr_idle, __SCT__tp_func_cap_capable … (14 t
- `m2-closure-census-20261006/IDIOMS.md`: | `wq_worker_sleeping` (210) | load/scalar_dereference | kernel_field_write, lock_acquire, lock_interrupt_state, lock_release | container_of_candidate, free, indirect_call, interrupt_state, kernel_field_write, kernel_global_write, list_or_tree, lock_acquire, lock_interrupt_state, lock_release, loop_no_static_bound, per_cpu, pointer_traversal_candidate, rcu, rcu_pointer_load_candidate, reference_count, tagged_pointer_candidate, user_copy_candidate | _raw_spin_lock_irq: codegen/<inline asm>:1:2: error: invalid register/token name; _raw_spin_unlock_irq: codegen/<inline asm>:1:2: error: invalid register/token name; kick_pool: load/nativ
- `m2-closure-census-20261006/IDIOMS.md`: A root counts only after its full reachable closure is compiled, linked and admitted in its execution form, with no external native implementation. A native kfunc/helper that implements a Linux callee is an external dependency, regardless of whether the old loader admitted it. Only KOperations are the machine-code exception. Indirect targets must be resolved exhaustively; absence of a direct edge is not closure completeness. The original graph is conservative: no edge is dropped on the assumption that future optimization removes it.
- `m2-closure-census-20261006/IDIOMS.md`: Independent native-caller admission, paired in-place pilots and name-projected results do not establish component closure admission or verified compiled-to-compiled links. Their designs are not credited as generally handled idioms. Only explicitly supplied end-state component closure results qualify; this round supplies none. Native Linux remains a separately executed differential oracle.
- `m2-closure-census-20261006/IDIOMS.md`: The read-only C++ LLVM pass measures every linked-IR definition and returns PreservedAnalyses::all(). Calls are resolved structurally through pointer casts and aliases. Direct callees, unresolved indirect sites, inline assembly sites and LLVM intrinsics are separate. Inline assembly and intrinsics still need semantically correct compilation; they are not certified KOperations by this census. File assembly/ELF-only functions need lifting and remain unmeasured.
- `m2-closure-census-20261006/per-function.tsv`: counts.historical_stage.lower=2
- `m2-closure-census-20261006/per-function.tsv`: counts.historical_stage.unmeasured=4
- `m2-closure-census-20261006/per-function.tsv`: counts.historical_stage.workload=3

The extract contains 6,193 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 26 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- m2-closure-census-20261006/census.json: 135814219 bytes of text not read
- m2-closure-census-20261006/closures.json: 67900048 bytes of text not read

CSV extracts: [m2-closure-census-20261006.tar.gz.001.csv](m2-closure-census-20261006.tar.gz.001.csv).
