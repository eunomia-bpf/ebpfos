# r-source-abi-20261003.tar.gz

Recorded 2026-10-10 from `results/r-source-abi-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-abi-check.md](../../../docs/history/runtime-before-end-state/composed-abi-check.md):

> Three focused entry-linker tests passed. The unchanged four-provider route control passed in a real four-vCPU, 3-GiB KVM guest using image SHA-256 `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`. Native and substituted BusyBox output was identical (`EBPFOS`, `hello from the initramfs`), with `first_divergence=-1`, 4/4 providers admitted, 3 exercised, 142 compiled calls, and zero trace overruns or drops. The guard affects generated entries; the control reused its previously built entries. Raw guest output: `results/r-source-abi-20261003/kvm-control/console.log`.

Recorded command/input/tool observations:

- `r-source-abi-20261003/kvm-control/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026

Observed results (source statements, including failed attempts):

- `r-source-abi-20261003/kvm-control/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-source-abi-20261003/kvm-control/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-source-abi-20261003/kvm-control/console.log`: COMPOSED_RESULT selected=4 substituted=4 exercised=3 compiled_calls=142 trace_calls=40484 native_trace_calls=39809 share=0.003508 first_divergence=-1
- `r-source-abi-20261003/kvm-control/guest-result.txt`: done_second=9

The extract contains 14 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-source-abi-20261003.tar.gz.001.csv](r-source-abi-20261003.tar.gz.001.csv).
