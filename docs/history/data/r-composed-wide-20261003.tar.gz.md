# r-composed-wide-20261003.tar.gz

Recorded 2026-10-10 from `results/r-composed-wide-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 262,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-abi-check.md](../../../docs/history/runtime-before-end-state/composed-abi-check.md):

> This safety guard changes the saved 999-function set by **+0 compiled / +0 stock-verifier admitted**. The latest committed full-set round remains **258/999 compiled and 100/999 admitted** (`experiments/m2-busybox-set/STATUS.md`, `c8bd1c71fb58`). Those are synthetic-entry admissions, not live substitutions. In the separate matching-image composed audit of the earlier 52-admission cohort, **11 providers admitted**, **10 were exercised**, and **699 compiled calls** ran with identical BusyBox output; raw `results/r-composed-wide-20261003/admitted11/console.log`. The new guard does not change that audit because `count` was already excluded for its by-value aggregate. The other 41 verified functions in that older cohort were not shown to run composed. Borrowed native-pointer writes and several pointer-provenance paths remain stock-verifier blockers; forcing private global maps or relaxing verifier checks would not establish equivalent native behavior. Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `r-composed-wide-20261003/admitted11/console.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #15 SMP PREEMPT Sat Oct  3 19:25:43 UTC 2026
- `r-composed-wide-20261003/llvm-seven-stubs/console.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Sat Oct  3 18:55:33 UTC 2026
- `r-composed-wide-20261003/debug/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #6 SMP PREEMPT Sat Oct  3 18:44:43 UTC 2026

Observed results (source statements, including failed attempts):

- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:291:2: error: invalid register/token name
- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:407:2: error: invalid register/token name
- `r-composed-wide-20261003/entry-failures/do_output_char.log`: /workspaces/repository/.build/r-composed-wide/all-objects/function-entry.s:733:2: error: invalid register/token name
- `r-composed-wide-20261003/control/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-composed-wide-20261003.tar.gz:artifact-counts`: regular_files=55
- `r-composed-wide-20261003.tar.gz:artifact-counts`: member_bytes=2102927

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 55 regular files and read 38 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- r-composed-wide-20261003/kop-current.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-composed-wide-20261003.tar.gz.001.csv](r-composed-wide-20261003.tar.gz.001.csv), [r-composed-wide-20261003.tar.gz.exceptions.csv](r-composed-wide-20261003.tar.gz.exceptions.csv).
