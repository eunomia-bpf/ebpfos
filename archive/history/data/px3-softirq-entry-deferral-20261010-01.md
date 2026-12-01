# px3-softirq-entry-deferral-20261010-01

Recorded 2026-10-10 from `results/px3-softirq-entry-deferral-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 15,335,424 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/native-abi/softirq-entry-deferral/README.md](../../../experiments/proto/archive/native-abi/softirq-entry-deferral/README.md):

> Raw: `results/px3-softirq-entry-deferral-20261010-01/`, including compressed
> console, guest kernel log archive, build/disassembly, module, header source,
> configuration and commands. Adjacent measurements.csv
> contains all 128 cases, 544 context snapshots, result, watchdog notice and
> guest exit: **675 rows / 61,914 bytes**. Context stages are 0=start,
> 1=inside snapshot, 2=after inner enable (mode 2 only), 3=timer and 4=tasklet.
> All raw is retained. Lesson.

Recorded command/input/tool observations:

- `px3-softirq-entry-deferral-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-softirq-entry-deferral-20261010-01/host-run.log.gz`: {"run": "px3-softirq-entry-deferral-20261010-01", "rows": 675, "error": ""}
- `px3-softirq-entry-deferral-20261010-01/linux-summary.txt.gz`: PX3_EXIT=0
- `px3-softirq-entry-deferral-20261010-01/linux-summary.txt`: PX3_EXIT=0
- `px3-softirq-entry-deferral-20261010-01:artifact-counts`: regular_files=14
- `px3-softirq-entry-deferral-20261010-01:artifact-counts`: member_bytes=15289578

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 14 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px3-softirq-entry-deferral-20261010-01.001.csv](px3-softirq-entry-deferral-20261010-01.001.csv).
