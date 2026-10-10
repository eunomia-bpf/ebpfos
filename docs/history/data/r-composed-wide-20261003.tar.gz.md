# r-composed-wide-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-composed-wide-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 262,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-abi-check.md](../../../docs/history/runtime-before-end-state/composed-abi-check.md):

> This safety guard changes the saved 999-function set by **+0 compiled / +0 stock-verifier admitted**. The latest committed full-set round remains **258/999 compiled and 100/999 admitted** (`experiments/m2-busybox-set/STATUS.md`, `c8bd1c71fb58`). Those are synthetic-entry admissions, not live substitutions. In the separate matching-image composed audit of the earlier 52-admission cohort, **11 providers admitted**, **10 were exercised**, and **699 compiled calls** ran with identical BusyBox output; raw `results/r-composed-wide-20261003/admitted11/console.log`. The new guard does not change that audit because `count` was already excluded for its by-value aggregate. The other 41 verified functions in that older cohort were not shown to run composed. Borrowed native-pointer writes and several pointer-provenance paths remain stock-verifier blockers; forcing private global maps or relaxing verifier checks would not establish equivalent native behavior. Arena compat isolation is not verification.

From [docs/history/runtime-before-end-state/composed-wide.md](../../../docs/history/runtime-before-end-state/composed-wide.md):

> Native and substituted BusyBox output was identical: `EBPFOS` followed by `hello from the initramfs`. The passing 11-provider guest reported `first_divergence=-1`, 699 compiled calls, 43,534 ftrace entries in the substituted window, and zero trace overruns or dropped events. The image SHA-256 was `8026b097d8db17160d6febc119b04ed152310f6ea3f71283601cd33ce65f1179`. Raw strict audit and passing oracle are under `results/r-composed-wide-20261003/{all43-strict,admitted11}/`.

Recorded command/input/tool observations:

- `r-composed-wide-20261003/admitted11/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026
- `r-composed-wide-20261003/llvm-seven-stubs/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Sat Oct  3 18:55:33 UTC 2026
- `r-composed-wide-20261003/debug/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #6 SMP PREEMPT Sat Oct  3 18:44:43 UTC 2026
- `r-composed-wide-20261003/exercised-counter/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026
- `r-composed-wide-20261003/llvm-four/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #8 SMP PREEMPT Sat Oct  3 18:52:23 UTC 2026
- `r-composed-wide-20261003/all43-pointer-result/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026
- `r-composed-wide-20261003/four/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #5 SMP PREEMPT Sat Oct  3 18:42:45 UTC 2026
- `r-composed-wide-20261003/typed-wide-rebound/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #12 SMP PREEMPT Sat Oct  3 19:06:18 UTC 2026

Observed results (source statements, including failed attempts):

- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:291:2: error: invalid register/token name
- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:407:2: error: invalid register/token name
- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:733:2: error: invalid register/token name
- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:761:2: error: invalid register/token name
- `r-composed-wide-20261003/entry-failures/__zone_watermark_ok.log`: error: <unknown>:0:0: in function ebpfos_function_entry i32 (ptr): 0x5914b55d7380: i64 = GlobalAddress<ptr @__zone_watermark_ok> 0 too many arguments
- `r-composed-wide-20261003/entry-failures/__uart_start.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:267:2: error: invalid register/token name
- `r-composed-wide-20261003/typed-rw-fullbtf/console.log`: COMPOSED_RESULT selected=7 substituted=6 compiled_calls=540 trace_calls=41580 native_trace_calls=39934 share=0.012987 first_divergence=-1
- `r-composed-wide-20261003/typed-rw-fullbtf/guest-result.txt`: done_second=9
- `r-composed-wide-20261003/control/console.log`: Command line: console=ttyS0 panic=-1 init=/init
- `r-composed-wide-20261003/control/console.log`: Kernel command line: console=ttyS0 panic=-1 init=/init
- `r-composed-wide-20261003/control/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-composed-wide-20261003/control/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The extract contains 843 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 55 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-composed-wide-20261003/all-build.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-composed-wide-20261003/kop-current.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [r-composed-wide-20261003.tar.gz.key-001.csv](r-composed-wide-20261003.tar.gz.key-001.csv).

Extract review: 4 exception/termination observations were recovered from the previously committed CSV at `1ffe4976`, not from a fresh raw read. They remain failed or diagnostic attempts at their original scope. Supplement: [r-composed-wide-20261003.tar.gz.exceptions.csv](r-composed-wide-20261003.tar.gz.exceptions.csv).
