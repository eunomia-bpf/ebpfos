# m2-closure-census-20261006.tar.gz

Recorded 2026-10-10 from `results/m2-closure-census-20261006.tar.gz`. Run date 2026-10-06 (name); workstream M2; stored allocation 21,839,872 bytes.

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
- `m2-closure-census-20261006/per-function.tsv`: counts.historical_stage.workload=3
- `m2-closure-census-20261006.tar.gz:artifact-counts`: regular_files=26
- `m2-closure-census-20261006.tar.gz:artifact-counts`: member_bytes=220144572

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 26 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m2-closure-census-20261006/census.json: 135814219 bytes of text not read

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-closure-census-20261006.tar.gz.001.csv](m2-closure-census-20261006.tar.gz.001.csv), [m2-closure-census-20261006.tar.gz.002.csv](m2-closure-census-20261006.tar.gz.002.csv), [m2-closure-census-20261006.tar.gz.003.csv](m2-closure-census-20261006.tar.gz.003.csv), [m2-closure-census-20261006.tar.gz.004.csv](m2-closure-census-20261006.tar.gz.004.csv), [m2-closure-census-20261006.tar.gz.005.csv](m2-closure-census-20261006.tar.gz.005.csv), [m2-closure-census-20261006.tar.gz.006.csv](m2-closure-census-20261006.tar.gz.006.csv), [m2-closure-census-20261006.tar.gz.007.csv](m2-closure-census-20261006.tar.gz.007.csv), [m2-closure-census-20261006.tar.gz.008.csv](m2-closure-census-20261006.tar.gz.008.csv), [m2-closure-census-20261006.tar.gz.009.csv](m2-closure-census-20261006.tar.gz.009.csv), [m2-closure-census-20261006.tar.gz.010.csv](m2-closure-census-20261006.tar.gz.010.csv), [m2-closure-census-20261006.tar.gz.011.csv](m2-closure-census-20261006.tar.gz.011.csv), [m2-closure-census-20261006.tar.gz.012.csv](m2-closure-census-20261006.tar.gz.012.csv), [m2-closure-census-20261006.tar.gz.013.csv](m2-closure-census-20261006.tar.gz.013.csv), [m2-closure-census-20261006.tar.gz.014.csv](m2-closure-census-20261006.tar.gz.014.csv), [m2-closure-census-20261006.tar.gz.015.csv](m2-closure-census-20261006.tar.gz.015.csv), [m2-closure-census-20261006.tar.gz.016.csv](m2-closure-census-20261006.tar.gz.016.csv), [m2-closure-census-20261006.tar.gz.017.csv](m2-closure-census-20261006.tar.gz.017.csv), [m2-closure-census-20261006.tar.gz.018.csv](m2-closure-census-20261006.tar.gz.018.csv), [m2-closure-census-20261006.tar.gz.019.csv](m2-closure-census-20261006.tar.gz.019.csv), [m2-closure-census-20261006.tar.gz.020.csv](m2-closure-census-20261006.tar.gz.020.csv), [m2-closure-census-20261006.tar.gz.021.csv](m2-closure-census-20261006.tar.gz.021.csv), [m2-closure-census-20261006.tar.gz.022.csv](m2-closure-census-20261006.tar.gz.022.csv), [m2-closure-census-20261006.tar.gz.023.csv](m2-closure-census-20261006.tar.gz.023.csv), [m2-closure-census-20261006.tar.gz.024.csv](m2-closure-census-20261006.tar.gz.024.csv), [m2-closure-census-20261006.tar.gz.025.csv](m2-closure-census-20261006.tar.gz.025.csv), [m2-closure-census-20261006.tar.gz.026.csv](m2-closure-census-20261006.tar.gz.026.csv), [m2-closure-census-20261006.tar.gz.027.csv](m2-closure-census-20261006.tar.gz.027.csv), [m2-closure-census-20261006.tar.gz.028.csv](m2-closure-census-20261006.tar.gz.028.csv), [m2-closure-census-20261006.tar.gz.029.csv](m2-closure-census-20261006.tar.gz.029.csv), [m2-closure-census-20261006.tar.gz.030.csv](m2-closure-census-20261006.tar.gz.030.csv), [m2-closure-census-20261006.tar.gz.031.csv](m2-closure-census-20261006.tar.gz.031.csv), [m2-closure-census-20261006.tar.gz.032.csv](m2-closure-census-20261006.tar.gz.032.csv), [m2-closure-census-20261006.tar.gz.033.csv](m2-closure-census-20261006.tar.gz.033.csv), [m2-closure-census-20261006.tar.gz.034.csv](m2-closure-census-20261006.tar.gz.034.csv), [m2-closure-census-20261006.tar.gz.035.csv](m2-closure-census-20261006.tar.gz.035.csv), [m2-closure-census-20261006.tar.gz.036.csv](m2-closure-census-20261006.tar.gz.036.csv), [m2-closure-census-20261006.tar.gz.037.csv](m2-closure-census-20261006.tar.gz.037.csv), [m2-closure-census-20261006.tar.gz.038.csv](m2-closure-census-20261006.tar.gz.038.csv), [m2-closure-census-20261006.tar.gz.039.csv](m2-closure-census-20261006.tar.gz.039.csv), [m2-closure-census-20261006.tar.gz.040.csv](m2-closure-census-20261006.tar.gz.040.csv), [m2-closure-census-20261006.tar.gz.041.csv](m2-closure-census-20261006.tar.gz.041.csv), [m2-closure-census-20261006.tar.gz.042.csv](m2-closure-census-20261006.tar.gz.042.csv), [m2-closure-census-20261006.tar.gz.043.csv](m2-closure-census-20261006.tar.gz.043.csv), [m2-closure-census-20261006.tar.gz.044.csv](m2-closure-census-20261006.tar.gz.044.csv), [m2-closure-census-20261006.tar.gz.045.csv](m2-closure-census-20261006.tar.gz.045.csv), [m2-closure-census-20261006.tar.gz.046.csv](m2-closure-census-20261006.tar.gz.046.csv), [m2-closure-census-20261006.tar.gz.047.csv](m2-closure-census-20261006.tar.gz.047.csv), [m2-closure-census-20261006.tar.gz.048.csv](m2-closure-census-20261006.tar.gz.048.csv).
