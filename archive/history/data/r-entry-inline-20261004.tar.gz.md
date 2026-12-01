# r-entry-inline-20261004.tar.gz

Recorded 2026-10-10 from `results/r-entry-inline-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 24,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> The rebuilt `timestamp_truncate` provider, using the changed entry linker,
> passed with the established 25-provider set in a real four-vCPU, 3-GiB KVM
> guest. All **25/25** providers admitted, **23** were exercised, and they made
> **833** compiled calls with zero native fallbacks. BusyBox native and
> compiled output matched byte for byte: `first_divergence=-1`,
> `COMPOSED_GUEST_EXIT 0`; output included EBPFOS, the initramfs hello,
> SHMEM, and the `ls -l /hello` line. All trace reports had zero dropped and
> overrun events. Raw:
> `results/r-entry-inline-20261004/final25/console.log`.

Recorded command/input/tool observations:

- `r-entry-inline-20261004/final25/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sun Oct  4 06:05:47 UTC 2026
- `r-entry-inline-20261004/baseline25/console.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sun Oct  4 06:05:47 UTC 2026
- `r-entry-inline-20261004/rebuild25/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sun Oct  4 06:05:47 UTC 2026

Observed results (source statements, including failed attempts):

- `r-entry-inline-20261004/final25/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=23 compiled_calls=833 trace_calls=101289 native_trace_calls=84746 share=0.008224 first_divergence=-1
- `r-entry-inline-20261004/baseline25/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=23 compiled_calls=1033 trace_calls=97489 native_trace_calls=83594 share=0.010596 first_divergence=-1
- `r-entry-inline-20261004/final25/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-entry-inline-20261004/final25/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-entry-inline-20261004/final25/console.log`: libbpf: BTF loading error: -22
- `r-entry-inline-20261004/rebuild25/console.log`: [27] VAR dummy_ksym type_id=0 linkage=1 Invalid type_id
- `r-entry-inline-20261004/rebuild25/console.log`: COMPOSED_RESULT selected=25 substituted=25 exercised=23 compiled_calls=736 trace_calls=98759 native_trace_calls=83279 share=0.007452 first_divergence=-1
- `r-entry-inline-20261004/rebuild25/guest-result.txt`: done_second=12

The extract contains 87 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [r-entry-inline-20261004.tar.gz.001.csv](r-entry-inline-20261004.tar.gz.001.csv).
