# px1-completion-result-owner-20261010a

Recorded 2026-10-10 from `results/px1-completion-result-owner-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/completion-result-owner/README.md](../../../experiments/proto/completion-result-owner/README.md):

> **What it teaches.** Delivering the completion does not transfer the associated
> result writes. Native synchronization can order the writes while the consumer
> still reads a different object. Explicit whole-request reload worked in this
> controlled setup; arbitrary old frames, concurrent publication, side-effect
> retry, BTF migration, reclamation and compiled eBPF remain untested. See
> analysis, CSV and
> lesson.
>
> **Raw path.** `results/px1-completion-result-owner-20261010a/` remains untracked
> and compressed. The first build and KVM run succeeded; analysis and the adjacent
> 15,582-byte CSV are published together before any raw deletion.
>
> Reproduce from the repository root:

Recorded command/input/tool observations:

- `px1-completion-result-owner-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-completion-result-owner-20261010a/console.log.gz`: [    2.086367] PX1_ROW index=0 method=0 seed=0 failed=0 all=0 repeat=0 timeout_jiffies=100 initial_value=11 expected_value=18 expected_sequence=24 expected_status=0 captured_old=1 write_old=1 signal_old=1 same_owner=1 target_waiters=1 queued=1 parked_state=2 parked_on_cpu=0 remaining=100 delivered=1 stale=0 observed_value=18 observed_sequence=24 observed_status=0 observed_old_value=18 observed_old_sequence=24 observed_old_status=0 post_try1=0 post_try2=0 consumer_state=0 old_done=0 new_done=0 empty_old=1 empty_new=1 errors=0 transfer_begin_ns=1707988020 transfer_end_ns=1707988050 transfer_ns=30 release_ns=1708493180 write_begin_ns=1
- `px1-completion-result-owner-20261010a/console.log.gz`: [    2.107101] PX1_ROW index=1 method=0 seed=0 failed=0 all=0 repeat=1 timeout_jiffies=100 initial_value=11 expected_value=18 expected_sequence=24 expected_status=0 captured_old=1 write_old=1 signal_old=1 same_owner=1 target_waiters=1 queued=1 parked_state=2 parked_on_cpu=0 remaining=100 delivered=1 stale=0 observed_value=18 observed_sequence=24 observed_status=0 observed_old_value=18 observed_old_sequence=24 observed_old_status=0 post_try1=0 post_try2=0 consumer_state=0 old_done=0 new_done=0 empty_old=1 empty_new=1 errors=0 transfer_begin_ns=1728694710 transfer_end_ns=1728694930 transfer_ns=220 release_ns=1729348430 write_begin_ns=
- `px1-completion-result-owner-20261010a/console.log.gz`: [    1.936526] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-completion-result-owner-20261010a/console.log.gz`: [    1.956456] busybox (67) used greatest stack depth: 13848 bytes left
- `px1-completion-result-owner-20261010a/console.log.gz`: [    1.965852] busybox (69) used greatest stack depth: 13808 bytes left
- `px1-completion-result-owner-20261010a/summary.txt.gz`: [    3.072412] PX1_ROW index=47 method=2 seed=1 failed=1 all=1 repeat=1 timeout_jiffies=100 initial_value=4294967301 expected_value=4294967308 expected_sequence=24 expected_status=-5 captured_old=1 write_old=0 signal_old=0 same_owner=1 target_waiters=1 queued=1 parked_state=2 parked_on_cpu=0 remaining=100 delivered=1 stale=0 observed_value=4294967308 observed_sequence=24 observed_status=-5 observed_old_value=4294967301 observed_old_sequence=23 observed_old_status=-115 post_try1=1 post_try2=1 consumer_state=0 old_done=0 new_done=4294967295 empty_old=1 empty_new=1 errors=0 transfer_begin_ns=2694479809 transfer_end_ns=2694480039 transf
- `px1-completion-result-owner-20261010a/summary.txt.gz`: [    3.093372] PX1_RESULT cases=48 status=pass
- `px1-completion-result-owner-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-completion-result-owner-20261010a.001.csv](px1-completion-result-owner-20261010a.001.csv).
