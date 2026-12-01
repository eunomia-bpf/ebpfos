# m2-busybox-composed-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-composed-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 524,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m2-native-field-routes/composed-oracle.md](../../../docs/history/toolchain-before-end-state/m2-native-field-routes/composed-oracle.md):

> The route accepts integer arguments and results of at most 32 bits. Four of the 52 admitted functions qualify: irq_fpu_usable, ksoftirqd_should_run, __accumulate_pelt_segments, and rcu_is_cpu_rrupt_from_idle. The other 48 need pointer, aggregate, void or wider result, or missing-BTF support and were not substituted. The per-function audit is results/m2-busybox-composed-20261003/eligibility.tsv. The four source bodies were compiled from the saved Clang/LLVM 18.1.3 LTO IR, linked to generated real-argument entries, and loaded through the stock verifier. Their ELF hashes and the generated BTF stubs are in results/m2-busybox-composed-20261003/. Large build IR and the guest image remain in the reused /tmp/m3-busybox-lto-20261002/ variant.

Recorded command/input/tool observations:

- `m2-busybox-composed-20261003/oracle/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026
- `m2-busybox-composed-20261003/trial3/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026
- `m2-busybox-composed-20261003/trial1/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 07:59:41 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-composed-20261003/oracle/console.log`: COMPOSED_RESULT selected=4 substituted=4 compiled_calls=138 trace_calls=32434 native_trace_calls=32737 share=0.004255 first_divergence=-1
- `m2-busybox-composed-20261003/trial3/console.log`: COMPOSED_RESULT selected=4 substituted=4 compiled_calls=140 trace_calls=33117 native_trace_calls=32549 share=0.004227 first_divergence=-1
- `m2-busybox-composed-20261003/oracle/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-composed-20261003/oracle/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-composed-20261003.tar.gz:artifact-counts`: regular_files=19
- `m2-busybox-composed-20261003.tar.gz:artifact-counts`: member_bytes=1360369
- `m2-busybox-composed-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 500 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-busybox-composed-20261003.tar.gz.001.csv](m2-busybox-composed-20261003.tar.gz.001.csv).
