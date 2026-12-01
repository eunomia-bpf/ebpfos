# r-canonical-route-20261003.tar.gz

Recorded 2026-10-10 from `results/r-canonical-route-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 200,704 bytes.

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

- `r-canonical-route-20261003/const-table-one/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 21:40:37 UTC 2026
- `r-canonical-route-20261003/nineteen-inout-nullable/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 22:32:45 UTC 2026
- `r-canonical-route-20261003/twentyfour-x86-scan/console.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 21:40:37 UTC 2026

Observed results (source statements, including failed attempts):

- `r-canonical-route-20261003/build-failures/irq_fpu_usable.log`: error: couldn't allocate output register for constraint 'q' at line 2159540675
- `r-canonical-route-20261003/build-failures/irq_fpu_usable.log`: <inline asm>:1:2: error: invalid register/token name
- `r-canonical-route-20261003/build-failures/irq_fpu_usable.log`: subprocess.CalledProcessError: Command '('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=asm', '.build/r-canonical-route/objects-candidates/function-trimmed.bc', '-o', '.build/r-canonical-route/objects-candidates/function-entry.s')' returned non-zero exit status 1.
- `r-canonical-route-20261003/twelve-integrated/guest-result.txt`: done_second=8
- `r-canonical-route-20261003.tar.gz:artifact-counts`: regular_files=43
- `r-canonical-route-20261003.tar.gz:artifact-counts`: member_bytes=5293581

The extract contains 595 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 43 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-canonical-route-20261003.tar.gz.001.csv](r-canonical-route-20261003.tar.gz.001.csv), [r-canonical-route-20261003.tar.gz.exceptions.csv](r-canonical-route-20261003.tar.gz.exceptions.csv).
