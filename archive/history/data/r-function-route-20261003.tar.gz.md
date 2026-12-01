# r-function-route-20261003.tar.gz

Recorded 2026-10-10 from `results/r-function-route-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 143,360 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/function-route-result.md](../../../docs/history/runtime-before-end-state/function-route-result.md):

> The stock verifier admitted the real-argument object on the original matching
> image (`results/r-function-route-20261003/admit-only/console.log`). The route
> kernel image has SHA-256 `34c44e9de461cf4cb29349d861717c363bce8a1c0b60a949943b501e4c8a9f4a`.
> In its real 4-vCPU, 3-GiB KVM guest, the ioctl redirected the existing native
> function through ftrace to the typed stub. Before publication, 42 calls fell
> back to native. After the source-derived program was sealed and published,
> 43 calls reached the compiled provider at epoch 1, provider 2; the fallback
> counter stayed 42. Disabling the route drained it. BusyBox printed `EBPFOS`
> and `hello from the initramfs`. Raw console:
> `results/r-function-route-20261003/live/console.log`.

Recorded command/input/tool observations:

- `r-function-route-20261003/live/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct  3 07:36:31 UTC 2026
- `r-function-route-20261003/admit-only/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `r-function-route-20261003/live/console.log`: tsc: Fast TSC calibration failed
- `r-function-route-20261003/live/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-function-route-20261003/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#2)
- `r-function-route-20261003/live/qemu-exit-code.txt`: host stopped halted guest after result marker
- `r-function-route-20261003.tar.gz:artifact-counts`: regular_files=11
- `r-function-route-20261003.tar.gz:artifact-counts`: member_bytes=378567
- `r-function-route-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 50 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-function-route-20261003.tar.gz.001.csv](r-function-route-20261003.tar.gz.001.csv).
