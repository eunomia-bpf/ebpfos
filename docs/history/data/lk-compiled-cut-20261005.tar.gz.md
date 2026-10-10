# lk-compiled-cut-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-compiled-cut-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 14,221,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/P/U/M3/S compiled-cut handoff (2026-10-05):** C++
> `--derive-cut-components --cut-selection compiled` derives unassigned groups
> from emitted-object evidence before independent admission. Default `admitted`
> is unchanged; R's explicit `compiler_emitted` excludes compiler-side failures.
> No M3 boundary/ownership is changed and no admission is inferred. Exact 6dff
> M3/BTF/units/census: 15 admitted singleton groups -> **154 compiled groups /
> 330 members**, largest 121; per-function **751 compiled / 19 admitted of
> 994** unchanged. Real native-cut fixture/stock feedback joins three functions;
> global reader rejects unbounded access (**139 us**), static retry loads **2
> programs / 3 fixture sources / global 2, static 1 / copies 4 / duplication
> 1.33**, **48 CPU 0–3 comparisons / verification 218 us / scope joins 0**.
> Its two syscall entries are a diagnostic subset, not all manifest exports or
> Linux publication. Complete real three-member `cut:_raw_read_lock` build
> fails `llc` on `_raw_read_unlock` x86 `{@cce}` / `{rsp}` constraints; no ELF
> or admission remains. The subsequent section-fact fix above resolves this
> codegen failure; its original reproduction is raw
> `locking/codegen.log` in `results/lk-compiled-cut-20261005.tar.gz`. Planned
> global/static 2/1, copies 5, duplication 1.67, scope joins 0. **Programs loaded
> 2 / admitted fixture functions 3 / costs unmeasured / linked composed 0 /
> BusyBox gain 0**. R's separate 6dff count stays **16 clean running / 19 bound
> of 994**. General L1 import emission/full linked publication/shared-placement
> measurement remain open. Deleted producers a [context excerpt ends]

Recorded command/input/tool observations:

- `lk-compiled-cut-20261005/locking/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/compiled-cut/locking/subprograms.bc -o /workspaces/repository/.build/lk-component-linker/compiled-cut/locking/linked.o
- `lk-compiled-cut-20261005/static-kvm/console.log`: [    0.000000] Linux version 7.1.8-00303-g48cdc9785170 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #108 SMP PREEMPT_DYNAMIC Mon Oct  5 03:50:19 UTC 2026
- `lk-compiled-cut-20261005/static-kvm/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot

Observed results (source statements, including failed attempts):

- `lk-compiled-cut-20261005/admitted-plan/cut-manifest.json`: callback_registrations[1].status=btf_type_mismatch
- `lk-compiled-cut-20261005/admitted-plan/cut-manifest.json`: callback_registrations[2].status=btf_type_mismatch
- `lk-compiled-cut-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-compiled-cut-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-compiled-cut-20261005/admitted-plan/cut-manifest.json`: callback_registrations[0].status=typed
- `lk-compiled-cut-20261005.tar.gz:artifact-counts`: member_bytes=112816794
- `lk-compiled-cut-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8
- `lk-compiled-cut-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 166 regular files and read 125 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-compiled-cut-20261005/static-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/context-controls/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/compiled-control/source-controls/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/compiled-control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-compiled-cut-20261005/global-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-compiled-cut-20261005.tar.gz.001.csv](lk-compiled-cut-20261005.tar.gz.001.csv), [lk-compiled-cut-20261005.tar.gz.002.csv](lk-compiled-cut-20261005.tar.gz.002.csv), [lk-compiled-cut-20261005.tar.gz.003.csv](lk-compiled-cut-20261005.tar.gz.003.csv), [lk-compiled-cut-20261005.tar.gz.004.csv](lk-compiled-cut-20261005.tar.gz.004.csv), [lk-compiled-cut-20261005.tar.gz.005.csv](lk-compiled-cut-20261005.tar.gz.005.csv), [lk-compiled-cut-20261005.tar.gz.006.csv](lk-compiled-cut-20261005.tar.gz.006.csv), [lk-compiled-cut-20261005.tar.gz.007.csv](lk-compiled-cut-20261005.tar.gz.007.csv), [lk-compiled-cut-20261005.tar.gz.008.csv](lk-compiled-cut-20261005.tar.gz.008.csv), [lk-compiled-cut-20261005.tar.gz.009.csv](lk-compiled-cut-20261005.tar.gz.009.csv), [lk-compiled-cut-20261005.tar.gz.010.csv](lk-compiled-cut-20261005.tar.gz.010.csv), [lk-compiled-cut-20261005.tar.gz.011.csv](lk-compiled-cut-20261005.tar.gz.011.csv), [lk-compiled-cut-20261005.tar.gz.012.csv](lk-compiled-cut-20261005.tar.gz.012.csv), [lk-compiled-cut-20261005.tar.gz.013.csv](lk-compiled-cut-20261005.tar.gz.013.csv), [lk-compiled-cut-20261005.tar.gz.014.csv](lk-compiled-cut-20261005.tar.gz.014.csv), [lk-compiled-cut-20261005.tar.gz.015.csv](lk-compiled-cut-20261005.tar.gz.015.csv), [lk-compiled-cut-20261005.tar.gz.016.csv](lk-compiled-cut-20261005.tar.gz.016.csv), [lk-compiled-cut-20261005.tar.gz.017.csv](lk-compiled-cut-20261005.tar.gz.017.csv), [lk-compiled-cut-20261005.tar.gz.018.csv](lk-compiled-cut-20261005.tar.gz.018.csv), [lk-compiled-cut-20261005.tar.gz.019.csv](lk-compiled-cut-20261005.tar.gz.019.csv), [lk-compiled-cut-20261005.tar.gz.020.csv](lk-compiled-cut-20261005.tar.gz.020.csv), [lk-compiled-cut-20261005.tar.gz.021.csv](lk-compiled-cut-20261005.tar.gz.021.csv), [lk-compiled-cut-20261005.tar.gz.022.csv](lk-compiled-cut-20261005.tar.gz.022.csv), [lk-compiled-cut-20261005.tar.gz.023.csv](lk-compiled-cut-20261005.tar.gz.023.csv), [lk-compiled-cut-20261005.tar.gz.024.csv](lk-compiled-cut-20261005.tar.gz.024.csv), [lk-compiled-cut-20261005.tar.gz.025.csv](lk-compiled-cut-20261005.tar.gz.025.csv), [lk-compiled-cut-20261005.tar.gz.026.csv](lk-compiled-cut-20261005.tar.gz.026.csv), [lk-compiled-cut-20261005.tar.gz.027.csv](lk-compiled-cut-20261005.tar.gz.027.csv), [lk-compiled-cut-20261005.tar.gz.028.csv](lk-compiled-cut-20261005.tar.gz.028.csv), [lk-compiled-cut-20261005.tar.gz.029.csv](lk-compiled-cut-20261005.tar.gz.029.csv), [lk-compiled-cut-20261005.tar.gz.030.csv](lk-compiled-cut-20261005.tar.gz.030.csv), [lk-compiled-cut-20261005.tar.gz.031.csv](lk-compiled-cut-20261005.tar.gz.031.csv), [lk-compiled-cut-20261005.tar.gz.032.csv](lk-compiled-cut-20261005.tar.gz.032.csv), [lk-compiled-cut-20261005.tar.gz.033.csv](lk-compiled-cut-20261005.tar.gz.033.csv), [lk-compiled-cut-20261005.tar.gz.034.csv](lk-compiled-cut-20261005.tar.gz.034.csv), [lk-compiled-cut-20261005.tar.gz.035.csv](lk-compiled-cut-20261005.tar.gz.035.csv), [lk-compiled-cut-20261005.tar.gz.036.csv](lk-compiled-cut-20261005.tar.gz.036.csv), [lk-compiled-cut-20261005.tar.gz.037.csv](lk-compiled-cut-20261005.tar.gz.037.csv), [lk-compiled-cut-20261005.tar.gz.038.csv](lk-compiled-cut-20261005.tar.gz.038.csv), [lk-compiled-cut-20261005.tar.gz.039.csv](lk-compiled-cut-20261005.tar.gz.039.csv), [lk-compiled-cut-20261005.tar.gz.040.csv](lk-compiled-cut-20261005.tar.gz.040.csv), [lk-compiled-cut-20261005.tar.gz.041.csv](lk-compiled-cut-20261005.tar.gz.041.csv), [lk-compiled-cut-20261005.tar.gz.042.csv](lk-compiled-cut-20261005.tar.gz.042.csv), [lk-compiled-cut-20261005.tar.gz.043.csv](lk-compiled-cut-20261005.tar.gz.043.csv), [lk-compiled-cut-20261005.tar.gz.044.csv](lk-compiled-cut-20261005.tar.gz.044.csv), [lk-compiled-cut-20261005.tar.gz.045.csv](lk-compiled-cut-20261005.tar.gz.045.csv), [lk-compiled-cut-20261005.tar.gz.046.csv](lk-compiled-cut-20261005.tar.gz.046.csv), [lk-compiled-cut-20261005.tar.gz.047.csv](lk-compiled-cut-20261005.tar.gz.047.csv), [lk-compiled-cut-20261005.tar.gz.048.csv](lk-compiled-cut-20261005.tar.gz.048.csv), [lk-compiled-cut-20261005.tar.gz.049.csv](lk-compiled-cut-20261005.tar.gz.049.csv), [lk-compiled-cut-20261005.tar.gz.050.csv](lk-compiled-cut-20261005.tar.gz.050.csv), [lk-compiled-cut-20261005.tar.gz.051.csv](lk-compiled-cut-20261005.tar.gz.051.csv), [lk-compiled-cut-20261005.tar.gz.052.csv](lk-compiled-cut-20261005.tar.gz.052.csv), [lk-compiled-cut-20261005.tar.gz.053.csv](lk-compiled-cut-20261005.tar.gz.053.csv), [lk-compiled-cut-20261005.tar.gz.054.csv](lk-compiled-cut-20261005.tar.gz.054.csv), [lk-compiled-cut-20261005.tar.gz.055.csv](lk-compiled-cut-20261005.tar.gz.055.csv), [lk-compiled-cut-20261005.tar.gz.056.csv](lk-compiled-cut-20261005.tar.gz.056.csv), [lk-compiled-cut-20261005.tar.gz.057.csv](lk-compiled-cut-20261005.tar.gz.057.csv), [lk-compiled-cut-20261005.tar.gz.058.csv](lk-compiled-cut-20261005.tar.gz.058.csv), [lk-compiled-cut-20261005.tar.gz.059.csv](lk-compiled-cut-20261005.tar.gz.059.csv), [lk-compiled-cut-20261005.tar.gz.060.csv](lk-compiled-cut-20261005.tar.gz.060.csv), [lk-compiled-cut-20261005.tar.gz.061.csv](lk-compiled-cut-20261005.tar.gz.061.csv), [lk-compiled-cut-20261005.tar.gz.062.csv](lk-compiled-cut-20261005.tar.gz.062.csv), [lk-compiled-cut-20261005.tar.gz.063.csv](lk-compiled-cut-20261005.tar.gz.063.csv), [lk-compiled-cut-20261005.tar.gz.064.csv](lk-compiled-cut-20261005.tar.gz.064.csv), [lk-compiled-cut-20261005.tar.gz.065.csv](lk-compiled-cut-20261005.tar.gz.065.csv), [lk-compiled-cut-20261005.tar.gz.066.csv](lk-compiled-cut-20261005.tar.gz.066.csv), [lk-compiled-cut-20261005.tar.gz.067.csv](lk-compiled-cut-20261005.tar.gz.067.csv), [lk-compiled-cut-20261005.tar.gz.068.csv](lk-compiled-cut-20261005.tar.gz.068.csv), [lk-compiled-cut-20261005.tar.gz.069.csv](lk-compiled-cut-20261005.tar.gz.069.csv), [lk-compiled-cut-20261005.tar.gz.070.csv](lk-compiled-cut-20261005.tar.gz.070.csv), [lk-compiled-cut-20261005.tar.gz.071.csv](lk-compiled-cut-20261005.tar.gz.071.csv), [lk-compiled-cut-20261005.tar.gz.072.csv](lk-compiled-cut-20261005.tar.gz.072.csv), [lk-compiled-cut-20261005.tar.gz.073.csv](lk-compiled-cut-20261005.tar.gz.073.csv), [lk-compiled-cut-20261005.tar.gz.074.csv](lk-compiled-cut-20261005.tar.gz.074.csv), [lk-compiled-cut-20261005.tar.gz.075.csv](lk-compiled-cut-20261005.tar.gz.075.csv), [lk-compiled-cut-20261005.tar.gz.076.csv](lk-compiled-cut-20261005.tar.gz.076.csv), [lk-compiled-cut-20261005.tar.gz.077.csv](lk-compiled-cut-20261005.tar.gz.077.csv), [lk-compiled-cut-20261005.tar.gz.078.csv](lk-compiled-cut-20261005.tar.gz.078.csv), [lk-compiled-cut-20261005.tar.gz.079.csv](lk-compiled-cut-20261005.tar.gz.079.csv), [lk-compiled-cut-20261005.tar.gz.080.csv](lk-compiled-cut-20261005.tar.gz.080.csv), [lk-compiled-cut-20261005.tar.gz.081.csv](lk-compiled-cut-20261005.tar.gz.081.csv), [lk-compiled-cut-20261005.tar.gz.082.csv](lk-compiled-cut-20261005.tar.gz.082.csv), [lk-compiled-cut-20261005.tar.gz.083.csv](lk-compiled-cut-20261005.tar.gz.083.csv), [lk-compiled-cut-20261005.tar.gz.084.csv](lk-compiled-cut-20261005.tar.gz.084.csv), [lk-compiled-cut-20261005.tar.gz.085.csv](lk-compiled-cut-20261005.tar.gz.085.csv).
