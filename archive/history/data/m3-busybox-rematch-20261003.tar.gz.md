# m3-busybox-rematch-20261003.tar.gz

Recorded 2026-10-10 from `results/m3-busybox-rematch-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M3; stored allocation 8,822,784 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/STATUS.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/STATUS.md):

> - Native-import `.maps` repair removes an unnecessary `llvm.used` marker. Paired four-vCPU diagnostic-cut slice: **10/16 BPF, 3/16 admitted (+0/+0)**; six objects now reach the verifier instead of failing libbpf map parsing. Committed-closure baseline is **4/16, 3/16**. Raw `results/m3-slice-cut-{control-full,mapfix-full}-20261004/`; details `MAP-SECTION.md`. The diagnostic cut is uncommitted; next is a committed-cut rerun. No composed path claim.
> - Pipe-write slice: removed the `runtime_const_shift_right_32` import after a matching-image four-vCPU KVM probe showed libbpf cannot resolve its static `d_hash_shift` symbol (no BTF VAR). Complete pinned-image four-vCPU rerun: **4/16 BPF, 3/16 stock-verifier admitted, +0/+0** versus the prior candidate; `fdget` correctly returns to `___d_drop` as its first stop. Raw `results/m3-runtime-shift-ksym-20261003/guest.log` and `results/m3-slice-runtime-shift-corrected-20261003/`. The earlier 200,000-input native differential established arithmetic equivalence only. Next: `switch_mm_irqs_off` needs U alternatives and Q CR3 effects. Synthetic-entry admission is not composed execution.
> - Pipe-write slice: the existing generic per-CPU store path now handles 32-bit `movl` on a typed, aligned native per-CPU global. `__queue_work` IR verifies; `ksys_write` preflight moves from `__queue_work` to `switch_mm_irqs_off`. Same matching-image four-vCPU KVM slice remains **4/16 BPF, 3/16 stock-verifier admitted**, change **+0/+0**. Raw `results/m3-slice-write32-20261003/slice/`. Next: `switch_mm_irqs_off` after the P instruction lifter and U section p [context excerpt ends]

Recorded command/input/tool observations:

- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 08:32:03 UTC 2026
- `m3-busybox-rematch-20261003/identity-focus/work/4456/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-rematch-20261003/identity-focus/work/4456/abi.bc -o /workspaces/repository/results/m3-busybox-rematch-20261003/identity-focus/objects/4456.o
- `m3-busybox-rematch-20261003/callorder-align-focus/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 08:32:03 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: libbpf: object '4456__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m3-busybox-rematch-20261003/identity-focus/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m3-busybox-rematch-20261003/identity-focus/whole-forms.tsv`: rows=52429
- `m3-busybox-rematch-20261003/identity-focus/whole-forms.tsv`: counts.kind.module_asm=15375
- `m3-busybox-rematch-20261003/identity-focus/whole-forms.tsv`: counts.kind.asm=32451
- `m3-busybox-rematch-20261003.tar.gz:artifact-counts`: regular_files=331
- `m3-busybox-rematch-20261003.tar.gz:artifact-counts`: member_bytes=85829100
- `m3-busybox-rematch-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=5

The extract contains 97,134 observation/field/table rows from 44 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 331 regular files and read 261 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-busybox-rematch-20261003.tar.gz.001.csv](m3-busybox-rematch-20261003.tar.gz.001.csv), [m3-busybox-rematch-20261003.tar.gz.002.csv](m3-busybox-rematch-20261003.tar.gz.002.csv), [m3-busybox-rematch-20261003.tar.gz.003.csv](m3-busybox-rematch-20261003.tar.gz.003.csv), [m3-busybox-rematch-20261003.tar.gz.004.csv](m3-busybox-rematch-20261003.tar.gz.004.csv), [m3-busybox-rematch-20261003.tar.gz.005.csv](m3-busybox-rematch-20261003.tar.gz.005.csv), [m3-busybox-rematch-20261003.tar.gz.006.csv](m3-busybox-rematch-20261003.tar.gz.006.csv), [m3-busybox-rematch-20261003.tar.gz.007.csv](m3-busybox-rematch-20261003.tar.gz.007.csv), [m3-busybox-rematch-20261003.tar.gz.008.csv](m3-busybox-rematch-20261003.tar.gz.008.csv), [m3-busybox-rematch-20261003.tar.gz.009.csv](m3-busybox-rematch-20261003.tar.gz.009.csv), [m3-busybox-rematch-20261003.tar.gz.010.csv](m3-busybox-rematch-20261003.tar.gz.010.csv), [m3-busybox-rematch-20261003.tar.gz.011.csv](m3-busybox-rematch-20261003.tar.gz.011.csv).
