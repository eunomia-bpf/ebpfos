# r-wide-arithmetic-route-20261004.tar.gz

Recorded 2026-10-10 from `results/r-wide-arithmetic-route-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 512,000 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-wide-arithmetic.md](../../../docs/history/runtime-before-end-state/composed-wide-arithmetic.md):

> The reused route build retains the pinned source bodies and adds generated
> L1 glue; its image differs from the native census image. Route image SHA-256:
> `4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
> Raw diagnostic, paired compiler logs, 25 passing entry tests, image build and
> final guest: `results/r-wide-arithmetic-route-20261004/`.

Recorded command/input/tool observations:

- `r-wide-arithmetic-route-20261004/diagnostic/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026
- `r-wide-arithmetic-route-20261004/final/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Sun Oct  4 22:34:48 UTC 2026

Observed results (source statements, including failed attempts):

- `r-wide-arithmetic-route-20261004/diagnostic/console.log`: tsc: Fast TSC calibration failed
- `r-wide-arithmetic-route-20261004/diagnostic/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: -EACCES
- `r-wide-arithmetic-route-20261004/kernel-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#14)
- `r-wide-arithmetic-route-20261004/diagnostic/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-wide-arithmetic-route-20261004/final/console.log`: [27] VAR dummy_ksym type_id=0 linkage=1 Invalid type_id
- `r-wide-arithmetic-route-20261004/final/console.log`: COMPOSED_RESULT selected=26 substituted=26 exercised=23 compiled_calls=484 fallbacks=0 native_imports=0 trace_calls=45860 native_trace_calls=39001 share=0.010554 first_divergence=-1
- `r-wide-arithmetic-route-20261004/final/guest-result.txt`: done_second=7

The extract contains 1,091 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [r-wide-arithmetic-route-20261004.tar.gz.001.csv](r-wide-arithmetic-route-20261004.tar.gz.001.csv).
