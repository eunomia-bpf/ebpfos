# px1-queued-layout-20261010a

Recorded 2026-10-10 from `results/px1-queued-layout-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/queued-work-layout/README.md](../../../experiments/proto/archive/runtime/queued-work-layout/README.md):

> Raw console/build logs, identities, commands and analysis.
> The existing kernel image was read in place; temporary module/initramfs files
> were removed. Full record, mismatched values and command.
> Queued-state lesson.
> Preservation evidence.

Recorded command/input/tool observations:

- `px1-queued-layout-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-queued-layout-20261010a/summary.txt`: [    4.599548] PX1_QUEUE mode=0 jobs=2000 migrated=0 callbacks_at_grace=0 old_refs_at_grace=2000 new_refs_at_grace=0 old_calls_after_grace=0 new_calls_after_grace=2000 bad_values=2000 layout_mismatches=2000 pointer_refs_after_drain=0 publish_ns=30 migrate_ns=0 grace_ns=4959260 drain_ns=3426330
- `px1-queued-layout-20261010a/summary.txt`: [    4.657076] PX1_QUEUE mode=1 jobs=2000 migrated=0 callbacks_at_grace=0 old_refs_at_grace=2000 new_refs_at_grace=0 old_calls_after_grace=2000 new_calls_after_grace=0 bad_values=0 layout_mismatches=0 pointer_refs_after_drain=0 publish_ns=50 migrate_ns=0 grace_ns=15917170 drain_ns=6996720
- `px1-queued-layout-20261010a/summary.txt`: [    4.620180] PX1_SAMPLE mode=0 expected_id=900000 observed_id=100 expected_count=101 observed_count=21931 expected_flags=21930 observed_flags=900000
- `px1-queued-layout-20261010a/analysis.json`: [2].layout_mismatches=0
- `px1-queued-layout-20261010a:artifact-counts`: regular_files=6
- `px1-queued-layout-20261010a:artifact-counts`: member_bytes=13107

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-queued-layout-20261010a.001.csv](px1-queued-layout-20261010a.001.csv).
