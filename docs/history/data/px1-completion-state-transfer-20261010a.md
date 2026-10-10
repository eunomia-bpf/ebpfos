# px1-completion-state-transfer-20261010a

Recorded 2026-10-10 from `results/px1-completion-state-transfer-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/completion-state-transfer/README.md](../../../experiments/proto/completion-state-transfer/README.md):

> **What it teaches.** An empty queue and a matching readiness predicate do
> not preserve counted or persistent notifications. Native completion state
> has behavior beyond one Boolean. This isolates stored state before future
> waits; saved old producers, concurrent users, waiter transfer, BTF migration,
> code retirement and compiled eBPF are untested. See analysis,
> CSV and
> lesson.
>
> **Raw path.** `results/px1-completion-state-transfer-20261010a/` is retained
> untracked and compressed. Analysis and the adjacent 102,372-byte CSV are
> published together; the first build and KVM run succeeded.
>
> Reproduce from the repository root:

Recorded command/input/tool observations:

- `px1-completion-state-transfer-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-completion-state-transfer-20261010a/console.log.gz`: [    2.426802] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `px1-completion-state-transfer-20261010a/console.log.gz`: [    2.448628] busybox (68) used greatest stack depth: 13848 bytes left
- `px1-completion-state-transfer-20261010a/console.log.gz`: [    2.600617] PX1_ROW index=0 method=0 mode=0 consume=0 timeout_ms=3 repeat=0 attempt=0 timeout_jiffies=3 initial_done=0 pre_result=0 before_done=0 selected_done=0 ready_old=0 ready_selected=0 wait_before=0 wait_after=0 ready_before=0 ready_after=0 remaining=0 success=0 queue_empty=1 successes=0 old_final=0 new_final=0 final_active=0 empty_old=1 empty_new=1 reset_old=0 reset_new=0 errors=0 transfer_begin_ns=2205945050 transfer_end_ns=2205945100 transfer_ns=50 wait_begin_ns=2205945180 wait_end_ns=2209077910 wait_ns=3132730
- `px1-completion-state-transfer-20261010a/summary.txt.gz`: [   12.399875] PX1_ROW index=127 method=3 mode=3 consume=1 timeout_ms=12 repeat=1 attempt=3 timeout_jiffies=12 initial_done=4294967295 pre_result=1 before_done=4294967295 selected_done=0 ready_old=1 ready_selected=0 wait_before=0 wait_after=0 ready_before=0 ready_after=0 remaining=0 success=0 queue_empty=1 successes=0 old_final=4294967295 new_final=0 final_active=0 empty_old=1 empty_new=1 reset_old=0 reset_new=0 errors=0 transfer_begin_ns=11922128379 transfer_end_ns=11922128489 transfer_ns=110 wait_begin_ns=11961069519 wait_end_ns=11974128299 wait_ns=13058780
- `px1-completion-state-transfer-20261010a/summary.txt.gz`: [   12.413325] PX1_RESULT cases=128 waits=512 status=pass
- `px1-completion-state-transfer-20261010a/summary.txt.gz`: PX1_EXIT=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [px1-completion-state-transfer-20261010a.001.csv](px1-completion-state-transfer-20261010a.001.csv), [px1-completion-state-transfer-20261010a.002.csv](px1-completion-state-transfer-20261010a.002.csv), [px1-completion-state-transfer-20261010a.003.csv](px1-completion-state-transfer-20261010a.003.csv), [px1-completion-state-transfer-20261010a.004.csv](px1-completion-state-transfer-20261010a.004.csv).
