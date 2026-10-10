# px3-percpu-migration-20261010-02

Recorded 2026-10-10 from `results/px3-percpu-migration-20261010-02`. Run date 2026-10-10 (name); lane PX3; stored allocation 32,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/percpu-migration/README.md](../../../experiments/proto/percpu-migration/README.md):

> Raw: `results/px3-percpu-migration-20261010-02/` (`linux-console.log.gz`,
> `build.log.gz`, `summary.json`). Image read in place:
> `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
> `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
> Build-only `-01/` failed GCC's misleading-indentation warning; that formatting
> was corrected before the KVM run. No canonical inputs or images copied.

Recorded command/input/tool observations:

- `px3-percpu-migration-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-percpu-migration-20261010-02/linux-summary.txt`: [    1.304385] PX3_MIGRATION_DONE transitions=64 cpus=4 mismatches=0 elapsed_ns=23328590
- `px3-percpu-migration-20261010-02/summary.json`: mismatches=0
- `px3-percpu-migration-20261010-02/linux-console.log.gz`: [    1.307166] busybox (73) used greatest stack depth: 13752 bytes left
- `px3-percpu-migration-20261010-02/linux-console.log.gz`: [    1.318981] busybox (76) used greatest stack depth: 13688 bytes left
- `px3-percpu-migration-20261010-02/linux-summary.txt`: [    1.281248] PX3_CPU_POINTER round=0 from=0 to=1 retained_before=100 live=101 retained_after=1000
- `px3-percpu-migration-20261010-02/linux-summary.txt`: PX3_EXIT=0
- `px3-percpu-migration-20261010-02/summary.json`: elapsed_ns=23328590

The extract contains 97 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-percpu-migration-20261010-02.001.csv](px3-percpu-migration-20261010-02.001.csv).
