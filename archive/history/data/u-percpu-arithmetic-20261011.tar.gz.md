# u-percpu-arithmetic-20261011.tar.gz

Recorded 2026-10-10 from `results/u-percpu-arithmetic-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/dispatch/boot-selected-dispatch/analysis.md](../../../experiments/proto/archive/dispatch/boot-selected-dispatch/analysis.md):

> The third requested question is already measured in U's
> original-layout GS arithmetic.
> `review-percpu.py` rechecks its retained four-CPU, 1,024-record native/compiled
> tables byte for byte and independently recomputes both counter outputs and
> untouched neighboring bytes. It creates no guest or compiler run. The small
> CSV records 337 32-bit and 276 64-bit wrapping arithmetic cases, zero value
> differences and zero changed-neighbor errors. Readback evidence is
> `results/proto-boot-selected-dispatch-20261011-02/percpu-readback.json.gz`;
> executions remain under
> `results/u-percpu-arithmetic-20261011/vector-footprint-fixed/{native,candidate}/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-arithmetic-20261011/vector-footprint-fixed/artifacts/kernel-llvm-build.log.gz`: 585   | 294# | dsetfaitniec  D_E_FaIlNwEa_yLsO_CiKn_lGiUnAeR Dc_l1ass_##_name##_t class_##_name##ext##_constructor(_init_args) \
- `u-percpu-arithmetic-20261011/vector-footprint-fixed/artifacts/kernel-llvm-build.log.gz`: 294 | st   a14t | i#c  d_e_failnwea y_s__citnxl_ibntef _calcaqsusi_r#e#s_(n.ame##_t class_##_name##ext##_constructor(_init_args) \
- `u-percpu-arithmetic-20261011/vector-footprint-fixed/diagnostics/4686-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-percpu-arithmetic-20261011/vector-footprint-fixed/diagnostics/4687-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-percpu-arithmetic-20261011/vector-footprint-fixed/diagnostics/source-prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-percpu-arithmetic-20261011/final/artifacts/kernel-llvm-build.log.gz`: 594 | DECLARE_LOCK_GUARD_1_ATTRS(spinlock_tryIn file included from ,/workspaces/repository/kernel/arch/x86/boot/compressed/error.c :_7_:
- `u-percpu-arithmetic-20261011/final/artifacts/kernel-llvm-build.log.gz`: oIn file included from r<scratch space>:/workspaces/repository/kernel/arch/x86/boot/compressed/error.c(89:1: note: expanded from here
- `u-percpu-arithmetic-20261011/final/artifacts/kernel-llvm-build.log.gz`: Kernel: arch/x86/boot/bzImage is ready  (#10)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 623 regular files and read 144 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-arithmetic-20261011.tar.gz.001.csv](u-percpu-arithmetic-20261011.tar.gz.001.csv).
