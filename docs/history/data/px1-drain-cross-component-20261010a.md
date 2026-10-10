# px1-drain-cross-component-20261010a

Recorded 2026-10-10 from `results/px1-drain-cross-component-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 drain cross component 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-drain-cross-component-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-drain-cross-component-20261010a/console.log.gz`: [    1.866518] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-drain-cross-component-20261010a/console.log.gz`: [    1.883828] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-drain-cross-component-20261010a/console.log.gz`: [    4.252781] PX1_RESULT cases=48 status=pass
- `px1-drain-cross-component-20261010a/summary.txt.gz`: [    4.236745] PX1_ROW index=47 component=1 destination=0 policy=2 close_first=1 call_first=1 hold_ms=20 repeat=1 blocked=0 rescued=0 middle_active=0 middle_published=0 observed_active=0 observed_cross_wait=0 observed_late_wait=1 observed_published=1 observed_closed=1 observed_root_done=1 wait_entries=1 root_gen=1 local_gen=1 cross_gen=1 late_gen=2 old_after_publish=0 publish_active=0 final_active=0 peak=2 published=1 errors=0 close_ns=3867677260 cross_begin_ns=3868836860 cross_end_ns=3868837400 cross_wait_ns=540 middle_ns=3868887310 observe_begin_ns=3869070190 observe_end_ns=3889215060 observe_ns=20144870 rescue_ns=0 publish_ns=386
- `px1-drain-cross-component-20261010a/summary.txt.gz`: [    4.252781] PX1_RESULT cases=48 status=pass
- `px1-drain-cross-component-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-drain-cross-component-20261010a.001.csv](px1-drain-cross-component-20261010a.001.csv).
