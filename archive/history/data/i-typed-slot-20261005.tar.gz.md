# i-typed-slot-20261005.tar.gz

Recorded 2026-10-10 from `results/i-typed-slot-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 25,944,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/README.md](../../../docs/history/runtime-before-end-state/README.md):

> The agreed interface calls the compiler-emitted export with its actual native
> C signature. L1's implementation is `kernel/ebpfos/typed_entry.c`; the
> compiler emits the call in `route_binding.cpp`. The focused four-vCPU KVM
> check substitutes one canonical function, PELT: **1 compiled / 1 admitted /
> 1 composed / 1 BusyBox-exercised**, with 60 ordinary BusyBox compiled calls
> and zero workload fallbacks. Its 13,100 differential calls include pre-entry
> fallback, a synthetic fault before effects, fresh-admission rollback and
> drain. Raw output is under `results/i-typed-slot-20261005/native-kvm/`.
> This focused check is separate from the matching full unified count recorded
> in NATIVE-COHORT.md.

Recorded command/input/tool observations:

- `i-typed-slot-20261005/first-guest-console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #55 SMP PREEMPT Mon Oct  5 07:55:41 UTC 2026
- `i-typed-slot-20261005/native-kvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #55 SMP PREEMPT Mon Oct  5 07:55:41 UTC 2026
- `i-typed-slot-20261005/native-kvm/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `i-typed-slot-20261005/first-guest-console.log`: I_TYPED_FAIL usage OBJECT ROLE CONTEXT_BYTES FAULT_OBJECT errno=0
- `i-typed-slot-20261005/native-kvm/kernel-symbols.txt`: ffffffff81db3970 d TRACE_SYSTEM_MR_MEMORY_FAILURE
- `i-typed-slot-20261005/first-guest-console.log`: Unknown kernel command line parameters "nokaslr", will be passed to user space.
- `i-typed-slot-20261005/first-guest-console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-typed-slot-20261005/first-guest-console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `i-typed-slot-20261005.tar.gz:artifact-counts`: regular_files=29735
- `i-typed-slot-20261005.tar.gz:artifact-counts`: member_bytes=32061017
- `i-typed-slot-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2

The extract contains 76,834 observation/field/table rows from 1832 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 29,735 regular files and read 15,789 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-typed-slot-20261005.tar.gz.001.csv](i-typed-slot-20261005.tar.gz.001.csv), [i-typed-slot-20261005.tar.gz.002.csv](i-typed-slot-20261005.tar.gz.002.csv), [i-typed-slot-20261005.tar.gz.003.csv](i-typed-slot-20261005.tar.gz.003.csv), [i-typed-slot-20261005.tar.gz.004.csv](i-typed-slot-20261005.tar.gz.004.csv), [i-typed-slot-20261005.tar.gz.005.csv](i-typed-slot-20261005.tar.gz.005.csv), [i-typed-slot-20261005.tar.gz.006.csv](i-typed-slot-20261005.tar.gz.006.csv), [i-typed-slot-20261005.tar.gz.007.csv](i-typed-slot-20261005.tar.gz.007.csv), [i-typed-slot-20261005.tar.gz.008.csv](i-typed-slot-20261005.tar.gz.008.csv), [i-typed-slot-20261005.tar.gz.009.csv](i-typed-slot-20261005.tar.gz.009.csv), [i-typed-slot-20261005.tar.gz.010.csv](i-typed-slot-20261005.tar.gz.010.csv), [i-typed-slot-20261005.tar.gz.011.csv](i-typed-slot-20261005.tar.gz.011.csv).
