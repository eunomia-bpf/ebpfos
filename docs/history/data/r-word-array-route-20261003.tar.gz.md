# r-word-array-route-20261003.tar.gz

Recorded 2026-10-10 from `results/r-word-array-route-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> The real BusyBox guest produced `EBPFOS\nhello from the initramfs\n` on
> both native and substituted paths, with `first_divergence=-1`. All 20
> selected providers admitted; 18 received compiled calls in this command
> window. There were **450 compiled calls**, zero native fallbacks and zero
> trace drops or overruns. `fast_mix` executed two compiled calls. Raw:
> `results/r-word-array-route-20261003/twenty-exercised/console.log`.

Recorded command/input/tool observations:

- `r-word-array-route-20261003/twenty-full/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Sat Oct  3 22:56:05 UTC 2026
- `r-word-array-route-20261003/twenty-exercised/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Sat Oct  3 22:56:05 UTC 2026
- `r-word-array-route-20261003/twenty/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sat Oct  3 22:53:57 UTC 2026

Observed results (source statements, including failed attempts):

- `r-word-array-route-20261003/twenty-full/console.log`: calibrate_delay_direct() failed to get a good estimate for loops_per_jiffy.
- `r-word-array-route-20261003/twenty-full/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-word-array-route-20261003/twenty-full/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-word-array-route-20261003/twenty/console.log`: [27] VAR dummy_ksym type_id=0 linkage=1 Invalid type_id
- `r-word-array-route-20261003/twenty/console.log`: COMPOSED_RESULT selected=20 substituted=19 exercised=18 compiled_calls=1495 trace_calls=49521 native_trace_calls=117328 share=0.030189 first_divergence=-1
- `r-word-array-route-20261003/twenty/console.log`: COMPOSED_FAIL divergence, incomplete admission, or no compiled calls

The extract contains 90 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-word-array-route-20261003.tar.gz.001.csv](r-word-array-route-20261003.tar.gz.001.csv).
