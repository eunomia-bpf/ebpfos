# px1-futex-requeue-bitset-20261010a

Recorded 2026-10-10 from `results/px1-futex-requeue-bitset-20261010a`. Run date 2026-10-10 (name); workstream PX1; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-requeue-bitset/README.md](../../../experiments/proto/archive/process-versions/futex-requeue-bitset/README.md):

> Compressed raw logs, commands and checked analysis.
> Two input-device notices split record 4; watchdog splits record 27.
> `analysis.json` records exact removal only from parsing view and checks all
> 32 complete records; raw/runner's partial summary unchanged. Results untracked;
> image read in place; temporary executable/initramfs removed; no batch.
> Full report/reproduction.
> Preservation audit.

Recorded command/input/tool observations:

- `px1-futex-requeue-bitset-20261010a/console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-futex-requeue-bitset-20261010a/summary.txt`: PX1_BITSET index=0 policy=0 forward=0 reverse=0 abandoned_wake=0 unmatched_mask=4 unmatched_wake=0 reference_unmatched=0 selective_preserved=1 initial_eintr=0 values_retained=1 final_value=7 sleeping_masks_checked=1 forward_ns=0 reverse_ns=0 rebuild_ns=0 quiet_ns=5202800 candidate_select_ns=5676010 reference_select_ns=6513390 threads_joined=4 live_waiters=0 error=0
- `px1-futex-requeue-bitset-20261010a/summary.txt`: PX1_BITSET index=1 policy=0 forward=0 reverse=0 abandoned_wake=0 unmatched_mask=4 unmatched_wake=0 reference_unmatched=0 selective_preserved=1 initial_eintr=0 values_retained=1 final_value=7 sleeping_masks_checked=1 forward_ns=0 reverse_ns=0 rebuild_ns=0 quiet_ns=5326930 candidate_select_ns=5635530 reference_select_ns=5489390 threads_joined=4 live_waiters=0 error=0
- `px1-futex-requeue-bitset-20261010a/summary.txt`: PX1_BITSET index=2 policy=0 forward=0 reverse=0 abandoned_wake=0 unmatched_mask=4 unmatched_wake=0 reference_unmatched=0 selective_preserved=1 initial_eintr=0 values_retained=1 final_value=7 sleeping_masks_checked=1 forward_ns=0 reverse_ns=0 rebuild_ns=0 quiet_ns=5254130 candidate_select_ns=6773290 reference_select_ns=5533080 threads_joined=4 live_waiters=0 error=0
- `px1-futex-requeue-bitset-20261010a/analysis.json`: rows[31].error=0
- `px1-futex-requeue-bitset-20261010a:artifact-counts`: regular_files=6
- `px1-futex-requeue-bitset-20261010a:artifact-counts`: member_bytes=45311

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px1-futex-requeue-bitset-20261010a.001.csv](px1-futex-requeue-bitset-20261010a.001.csv).
