# px1-rearming-rollback-20261010a

Recorded 2026-10-10 from `results/px1-rearming-rollback-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 40,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/rearming-work-rollback/README.md](../../../experiments/proto/archive/runtime/rearming-work-rollback/README.md):

> Raw console/build logs, identities, commands and analysis.
> Existing kernel image read in place; temporary module/initramfs removed.
> Full original and command.
> Pending-work lesson.
> Preservation evidence.

Recorded command/input/tool observations:

- `px1-rearming-rollback-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-rearming-rollback-20261010a/summary.txt`: [    1.115024] PX1_ABORT index=0 policy=0 fields=2 migration_error=-5 drain_ns=5123930 abort_ns=1080 resume_ns=63370 drained_count=1 current_preserved=0 binding_preserved=1 resumed=1 callbacks=65 rejected_tail=1 effect_total=65 duplicates=1 missing=0 final_count=64 final_next=64 busy=0 error=0
- `px1-rearming-rollback-20261010a/summary.txt`: [    1.127953] PX1_ABORT index=1 policy=1 fields=2 migration_error=-5 drain_ns=5143220 abort_ns=480 resume_ns=820 drained_count=1 current_preserved=1 binding_preserved=1 resumed=0 callbacks=1 rejected_tail=1 effect_total=1 duplicates=0 missing=63 final_count=1 final_next=1 busy=0 error=0
- `px1-rearming-rollback-20261010a/summary.txt`: [    1.140573] PX1_ABORT index=2 policy=2 fields=1 migration_error=-5 drain_ns=5097950 abort_ns=480 resume_ns=63330 drained_count=1 current_preserved=1 binding_preserved=1 resumed=1 callbacks=64 rejected_tail=1 effect_total=64 duplicates=0 missing=0 final_count=64 final_next=64 busy=0 error=0
- `px1-rearming-rollback-20261010a/analysis.json`: rows[10].error=0
- `px1-rearming-rollback-20261010a:artifact-counts`: regular_files=6
- `px1-rearming-rollback-20261010a:artifact-counts`: member_bytes=19490

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-rearming-rollback-20261010a.001.csv](px1-rearming-rollback-20261010a.001.csv).
