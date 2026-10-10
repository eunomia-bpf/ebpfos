# px1-rollback-published-reference-20261010a

Recorded 2026-10-10 from `results/px1-rollback-published-reference-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/rollback-published-reference/README.md](../../../experiments/proto/rollback-published-reference/README.md):

> Analysis, 50-record CSV, and
> lesson.
> Raw: `results/px1-rollback-published-reference-20261010a/`, compressed,
> retained and untracked. The first build and KVM run succeeded. No whole-image
> batch ran. Reproduce from the repository root:

Recorded command/input/tool observations:

- `px1-rollback-published-reference-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rollback-published-reference-20261010a/console.log.gz`: [    2.306868] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-rollback-published-reference-20261010a/console.log.gz`: [    2.318210] kwatchdog (69) used greatest stack depth: 15568 bytes left
- `px1-rollback-published-reference-20261010a/console.log.gz`: [    2.326558] busybox (70) used greatest stack depth: 13848 bytes left
- `px1-rollback-published-reference-20261010a/summary.txt.gz`: [    5.301849] PX1_ROW index=47 method=1 phase=2 hold_ms=20 repeat=3 acquired_gen=1 owner_gen=1 owner_value=100 old_refs=2 new_refs=1 new_freed_after_drop=1 new_refs_after_drop=0 used_gen=1 before=100 after=101 old_final=101 old_refs_final=1 old_free_value=101 new_free_value=100 old_freed=1 new_freed=1 errors=0 acquired_ns=4551477430 publish_ns=4540844850 rollback_ns=4540844910 grace_begin_ns=4540844940 grace_end_ns=4551429220 grace_ns=10584280 drop_begin_ns=4551526260 drop_end_ns=4551527250 use_begin_ns=4551576310 use_end_ns=4551576340 release_ns=4571769950 done_ns=4571770510 old_free_ns=4575425330 new_free_ns=4551526520 candidate_
- `px1-rollback-published-reference-20261010a/summary.txt.gz`: [    5.337000] PX1_RESULT cases=48 status=pass
- `px1-rollback-published-reference-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-rollback-published-reference-20261010a.001.csv](px1-rollback-published-reference-20261010a.001.csv).
