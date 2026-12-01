# r-send-call-ipi-20261004.tar.gz

Recorded 2026-10-10 from `results/r-send-call-ipi-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> New candidate failures were recorded without workarounds:
> `fault_in_kernel_space` retained one unmapped alternative-assembly site
> before BPF codegen; `exact_lock` reached the verifier with an untyped
> `void *` scalar; `native_send_call_func_single_ipi` had no BTF for its
> static-call target. Raw guest logs:
> `results/r-exact-lock-20261004/twentysix/console.log` and
> `results/r-send-call-ipi-20261004/twentysix/console.log`.

Recorded command/input/tool observations:

- `r-send-call-ipi-20261004/twentysix/console.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sun Oct  4 06:05:47 UTC 2026

Observed results (source statements, including failed attempts):

- `r-send-call-ipi-20261004/twentysix/console.log`: libbpf: failed to find BTF for extern '__SCT__apic_call_send_IPI': -2
- `r-send-call-ipi-20261004/twentysix/console.log`: COMPOSED_RESULT selected=26 substituted=25 exercised=23 compiled_calls=731 trace_calls=101464 native_trace_calls=84409 share=0.007205 first_divergence=-1
- `r-send-call-ipi-20261004/twentysix/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-send-call-ipi-20261004/twentysix/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-send-call-ipi-20261004/twentysix/console.log`: libbpf: BTF loading error: -22
- `r-send-call-ipi-20261004/twentysix/console.log`: [27] VAR dummy_ksym type_id=0 linkage=1 Invalid type_id
- `r-send-call-ipi-20261004/twentysix/console.log`: COMPOSED_FAIL divergence, incomplete admission, or no compiled calls

The extract contains 29 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [r-send-call-ipi-20261004.tar.gz.001.csv](r-send-call-ipi-20261004.tar.gz.001.csv).
