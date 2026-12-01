# px1-work-requests-20261010a

Recorded 2026-10-10 from `results/px1-work-requests-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/runtime/work-request-coalescing/README.md](../../../experiments/proto/archive/runtime/work-request-coalescing/README.md):

> Raw console/build logs, identities, commands and analysis.
> Image read in place; temporary module/initramfs removed.
> Full record, command and follow-up question.
> Request-accounting lesson.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-work-requests-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-work-requests-20261010a/summary.txt`: [    1.136005] PX1_REQUEST index=0 retain=0 requests_per_phase=4096 pending_true=0 pending_false=4096 disabled_true=0 disabled_false=4096 pending_stored=0 disabled_stored=0 cancelled_seed=1 old_calls=0 new_calls=1 delivered=0 missing=8192 duplicates=0 bad_values=0 pending_phase_ns=819620 disabled_phase_ns=572010 disable_ns=1500 resume_ns=36600 error=0
- `px1-work-requests-20261010a/summary.txt`: [    1.145947] PX1_REQUEST index=1 retain=1 requests_per_phase=4096 pending_true=0 pending_false=4096 disabled_true=0 disabled_false=4096 pending_stored=4096 disabled_stored=4096 cancelled_seed=1 old_calls=0 new_calls=1 delivered=8192 missing=0 duplicates=0 bad_values=0 pending_phase_ns=748300 disabled_phase_ns=483230 disable_ns=550 resume_ns=137360 error=0
- `px1-work-requests-20261010a/summary.txt`: [    1.155756] PX1_REQUEST index=2 retain=1 requests_per_phase=4096 pending_true=0 pending_false=4096 disabled_true=0 disabled_false=4096 pending_stored=4096 disabled_stored=4096 cancelled_seed=1 old_calls=0 new_calls=1 delivered=8192 missing=0 duplicates=0 bad_values=0 pending_phase_ns=423820 disabled_phase_ns=505430 disable_ns=450 resume_ns=159160 error=0
- `px1-work-requests-20261010a/analysis.json`: rows[4].error=0
- `px1-work-requests-20261010a:artifact-counts`: regular_files=6
- `px1-work-requests-20261010a:artifact-counts`: member_bytes=15513

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-work-requests-20261010a.001.csv](px1-work-requests-20261010a.001.csv).
