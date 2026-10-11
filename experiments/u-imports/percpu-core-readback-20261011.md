# U: current GS core barriers

Raw: `results/u-percpu-core-readback-20261011/` (compressed, retained). [Five compilation/KVM verdicts and messages](percpu-core-readback-20261011.csv), [346 saved first INC64m failures](percpu-core-readback-20261011-cluster.csv), [tool/image identities](percpu-core-readback-20261011-identities.csv), [preparation failures/repair](percpu-core-readback-20261011-preparation.csv). WK alone measures the whole image; no new rule or full run here.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing typed GS arithmetic, largest saved GS group first | 0. Current compiler emits the five touched bodies; three core bodies lose all five GS increments but stop before verification on missing symbols | Existing arithmetic/GS controls; no new source execution in this load-only readback |
| Two remaining U scalar-delta regressions | 0. `init_cea_offsets` / `nr_processes` still reject unbounded pointer arithmetic (98 / 99 processed instructions) | Not executed |

On pushed L1 3fde97bea, `__do_trace_irq_work_entry` and `__irq_work_queue_local` stop on their missing static-call exports; `console_srcu_read_lock` stops on `delayed_work_timer_fn` retained by its data initializer. These are unmeasured bodies, not verifier rejections. Their complete source/data and callee obligations remain. Remote selection is nullable and read-only; a source CPU bound alone cannot authorize unchecked remote writes. No NULL guard, range fact, instance array, initializer deletion or native fallback was introduced. Annotations added **0** (total **1**). No containing WK admission delta is available yet.

The previous private tool symlink had been retired (shell exit 127). A fresh consistent compiler snapshot rebuilt its tools, initially missing the linker's relative `tools/ownership/btf_model.h` dependency; adding the existing ownership directory and rebuilding only the linker fixed preparation. Failed logs and the repaired snapshot remain. Canonical IR/BTF/images were referenced in place; only these five source units were extracted. The four-CPU KVM guest loaded actual globals with matching libbpf/authority tables, never executing them.
