# m2-busybox-composed-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-composed-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 524,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m2-native-field-routes/composed-oracle.md](../../../docs/history/toolchain-before-end-state/m2-native-field-routes/composed-oracle.md):

> The route accepts integer arguments and results of at most 32 bits. Four of the 52 admitted functions qualify: irq_fpu_usable, ksoftirqd_should_run, __accumulate_pelt_segments, and rcu_is_cpu_rrupt_from_idle. The other 48 need pointer, aggregate, void or wider result, or missing-BTF support and were not substituted. The per-function audit is results/m2-busybox-composed-20261003/eligibility.tsv. The four source bodies were compiled from the saved Clang/LLVM 18.1.3 LTO IR, linked to generated real-argument entries, and loaded through the stock verifier. Their ELF hashes and the generated BTF stubs are in results/m2-busybox-composed-20261003/. Large build IR and the guest image remain in the reused /tmp/m3-busybox-lto-20261002/ variant.

Recorded command/input/tool observations:

- `m2-busybox-composed-20261003/oracle/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026
- `m2-busybox-composed-20261003/trial3/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026
- `m2-busybox-composed-20261003/trial1/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026
- `m2-busybox-composed-20261003/trial2/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-composed-20261003/oracle/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-composed-20261003/oracle/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-composed-20261003/oracle/console.log`: COMPOSED_RESULT selected=4 substituted=4 compiled_calls=138 trace_calls=32434 native_trace_calls=32737 share=0.004255 first_divergence=-1
- `m2-busybox-composed-20261003/trial3/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-composed-20261003/oracle/console.log`: Command line: console=ttyS0 panic=-1 init=/init
- `m2-busybox-composed-20261003/oracle/console.log`: Kernel command line: console=ttyS0 panic=-1 init=/init
- `m2-busybox-composed-20261003/oracle/guest-result.txt`: done_second=4
- `m2-busybox-composed-20261003/eligibility.tsv`: counts.reason.BTF type 815 is PTR, not an integer=1
- `m2-busybox-composed-20261003/trial2/console.log`: Command line: console=ttyS0 panic=-1 init=/init
- `m2-busybox-composed-20261003/trial2/console.log`: Kernel command line: console=ttyS0 panic=-1 init=/init
- `m2-busybox-composed-20261003/trial2/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-composed-20261003/trial2/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-composed-20261003/trial2/console.log`: COMPOSED_FAIL native command or trace

The extract contains 384 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-composed-20261003.tar.gz.key-001.csv](m2-busybox-composed-20261003.tar.gz.key-001.csv).
