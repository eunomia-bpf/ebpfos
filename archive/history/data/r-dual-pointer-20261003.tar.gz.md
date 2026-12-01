# r-dual-pointer-20261003.tar.gz

Recorded 2026-10-10 from `results/r-dual-pointer-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 983,040 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dual-pointer-current.md](../../../docs/history/runtime-before-end-state/dual-pointer-current.md):

> Raw coverage, selection, compiler logs, compressed guest consoles, and the
> one-function integration run are in `results/r-dual-pointer-20261003/`.
> These are load admissions of copied bodies, not attached or composed
> BusyBox execution. Arena compat isolation is not verification.

Recorded command/input/tool observations:

- `r-dual-pointer-20261003/integration/guest.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `r-dual-pointer-20261003/guests/0/guest.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `r-dual-pointer-20261003/guests/1/guest.log.gz`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `r-dual-pointer-20261003/integration/guest.log.gz`: libbpf: object '12220__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `r-dual-pointer-20261003/integration/guest.log.gz`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `r-dual-pointer-20261003/integration/guest.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-dual-pointer-20261003/integration/guest.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-dual-pointer-20261003/candidate-coverage.tsv`: numeric.indirect_calls.count=77
- `r-dual-pointer-20261003.tar.gz:artifact-counts`: regular_files=1113
- `r-dual-pointer-20261003.tar.gz:artifact-counts`: member_bytes=1742929

The extract contains 43,510 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,113 regular files and read 1,110 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-dual-pointer-20261003.tar.gz.001.csv](r-dual-pointer-20261003.tar.gz.001.csv), [r-dual-pointer-20261003.tar.gz.002.csv](r-dual-pointer-20261003.tar.gz.002.csv), [r-dual-pointer-20261003.tar.gz.003.csv](r-dual-pointer-20261003.tar.gz.003.csv), [r-dual-pointer-20261003.tar.gz.004.csv](r-dual-pointer-20261003.tar.gz.004.csv).
