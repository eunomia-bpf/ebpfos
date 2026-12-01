# r-composed-unused-pointer-20261003.tar.gz

Recorded 2026-10-10 from `results/r-composed-unused-pointer-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-unused-pointer.md](../../../docs/history/runtime-before-end-state/composed-unused-pointer.md):

> The matching-image `sigaction_compat_abi` LTO definition uses neither pointer argument; the native image's symbol is also the weak implementation. Its earlier 11-provider KVM run admitted the BPF object but fell back to native on all 13 calls because the wrapper required nonnull pointers. A source-extracted replacement was rebuilt with the generic rule, then loaded alongside the four saved scalar providers in a real four-vCPU, 3-GiB KVM guest. All five providers passed the stock verifier and were enabled. Native and substituted BusyBox output was identical (`EBPFOS`, `hello from the initramfs`); `first_divergence=-1`, with zero trace overruns or dropped events. Image SHA-256: `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`; rebuilt object SHA-256: `7fd691992fd98f38d06bfa5b5ca3ed3d30ce680eb04a69dbf9efa1d6ec355bab`. Raw: `results/r-composed-unused-pointer-20261003/five-gpl/console.log`.

Recorded command/input/tool observations:

- `r-composed-unused-pointer-20261003/five/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026
- `r-composed-unused-pointer-20261003/five-gpl/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026

Observed results (source statements, including failed attempts):

- `r-composed-unused-pointer-20261003/five/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: Invalid argument
- `r-composed-unused-pointer-20261003/five/console.log`: libbpf: prog 'ebpfos_function_entry': failed to load: -22
- `r-composed-unused-pointer-20261003/five/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-composed-unused-pointer-20261003/five/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-composed-unused-pointer-20261003/five-gpl/guest-result.txt`: done_second=6
- `r-composed-unused-pointer-20261003.tar.gz:artifact-counts`: regular_files=5
- `r-composed-unused-pointer-20261003.tar.gz:artifact-counts`: member_bytes=29250

The extract contains 36 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-composed-unused-pointer-20261003.tar.gz.001.csv](r-composed-unused-pointer-20261003.tar.gz.001.csv).
