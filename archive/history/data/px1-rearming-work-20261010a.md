# px1-rearming-work-20261010a

Recorded 2026-10-10 from `results/px1-rearming-work-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/rearming-work-migration/README.md](../../../experiments/proto/archive/runtime/rearming-work-migration/README.md):

> Raw console/build logs, identities, commands and analysis.
> The existing kernel image was read in place; temporary module/initramfs files
> were removed. Full original and command.
> Workqueue-generation lesson.
> Preservation evidence.

Recorded command/input/tool observations:

- `px1-rearming-work-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rearming-work-20261010a/summary.txt`: [    4.745238] PX1_REARM index=0 disable=0 wait_ns=13477700 busy_at_return=2 old_at_return=2 old_requeue=1 external_accepted=0 old_calls=2 new_calls=0 requeues=1 rejected=0 final_count=2 migrate_ns=0 resume_ns=0 entry_ref_before_cleanup=1 error=0
- `px1-rearming-work-20261010a/summary.txt`: [    4.807153] PX1_REARM index=1 disable=1 wait_ns=18277270 busy_at_return=0 old_at_return=1 old_requeue=0 external_accepted=0 old_calls=1 new_calls=64 requeues=63 rejected=1 final_count=65 migrate_ns=40 resume_ns=438210 entry_ref_before_cleanup=1 error=0
- `px1-rearming-work-20261010a/summary.txt`: [    4.856599] PX1_REARM index=2 disable=1 wait_ns=24239450 busy_at_return=0 old_at_return=1 old_requeue=0 external_accepted=0 old_calls=1 new_calls=64 requeues=63 rejected=1 final_count=65 migrate_ns=40 resume_ns=91990 entry_ref_before_cleanup=1 error=0
- `px1-rearming-work-20261010a/analysis.json`: rows[8].error=0
- `px1-rearming-work-20261010a:artifact-counts`: regular_files=6
- `px1-rearming-work-20261010a:artifact-counts`: member_bytes=16940

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-rearming-work-20261010a.001.csv](px1-rearming-work-20261010a.001.csv).
