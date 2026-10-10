# r-canonical-route-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-canonical-route-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 200,704 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> The canonical BusyBox set contains 999 functions, with 260 BPF objects and
> 101 stock-verifier admissions in the latest matching-image census. This route
> trial starts from its kernel revision `515e6c58c` and adds the L1 function
> route implementation at kernel commit `058d3fb9f`; the source function bodies
> are unchanged. Its own linked LTO IR and BTF were saved with the route image
> under `/tmp/r-canonical-route-20261003/`. The image SHA-256 is
> `33e1beddc37949ce4b92333953e6c33fec992fe38b9ac9b67e4df8b3c5d12542`.

Recorded command/input/tool observations:

- `r-canonical-route-20261003/const-table-one/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 21:40:37 UTC 2026
- `r-canonical-route-20261003/nineteen-inout-nullable/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 22:32:45 UTC 2026
- `r-canonical-route-20261003/twentyfour-x86-scan/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 21:40:37 UTC 2026
- `r-canonical-route-20261003/nineteen-inout-llvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 22:32:45 UTC 2026
- `r-canonical-route-20261003/one-closure/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 21:40:37 UTC 2026
- `r-canonical-route-20261003/nineteen-inout-scan/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #2 SMP PREEMPT Sat Oct  3 22:26:31 UTC 2026
- `r-canonical-route-20261003/twelve-machine/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 21:40:37 UTC 2026
- `r-canonical-route-20261003/nineteen-inout-guard/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sat Oct  3 22:37:02 UTC 2026

Observed results (source statements, including failed attempts):

- `r-canonical-route-20261003/build-failures/irq_fpu_usable.log`: error: couldn't allocate output register for constraint 'q' at line 2159540675
- `r-canonical-route-20261003/build-failures/irq_fpu_usable.log`: <inline asm>:1:2: error: invalid register/token name
- `r-canonical-route-20261003/build-failures/rcu_is_cpu_rrupt_from_idle.log`: <inline asm>:1:2: error: invalid register/token name
- `r-canonical-route-20261003/const-table-one/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-canonical-route-20261003/const-table-one/console.log`: Command line: console=ttyS0 panic=-1 init=/init
- `r-canonical-route-20261003/const-table-one/console.log`: Kernel command line: console=ttyS0 panic=-1 init=/init
- `r-canonical-route-20261003/twelve-integrated/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-canonical-route-20261003/twelve-integrated/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-canonical-route-20261003/twelve-integrated/console.log`: libbpf: BTF loading error: -22
- `r-canonical-route-20261003/twelve-integrated/console.log`: libbpf: Error loading .BTF into kernel: -22. BTF is optional, ignoring.
- `r-canonical-route-20261003/twelve-integrated/console.log`: COMPOSED_RESULT selected=12 substituted=12 exercised=12 compiled_calls=334 trace_calls=64418 native_trace_calls=60955 share=0.005185 first_divergence=-1
- `r-canonical-route-20261003/twelve-integrated/guest-result.txt`: done_second=8

The extract contains 354 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 43 regular files and read 29 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-canonical-route-20261003/fiftytwo-scan/console.log: 4743991 bytes of text not read

CSV extracts: [r-canonical-route-20261003.tar.gz.key-001.csv](r-canonical-route-20261003.tar.gz.key-001.csv).

Extract review: 2 exception/termination observations were recovered from the previously committed CSV at `1ffe4976`, not from a fresh raw read. They remain failed or diagnostic attempts at their original scope. Supplement: [r-canonical-route-20261003.tar.gz.exceptions.csv](r-canonical-route-20261003.tar.gz.exceptions.csv).
