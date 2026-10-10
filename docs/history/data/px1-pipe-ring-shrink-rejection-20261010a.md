# px1-pipe-ring-shrink-rejection-20261010a

Recorded 2026-10-10 from `results/px1-pipe-ring-shrink-rejection-20261010a`. Run date 2026-10-10 (name); lane PX1. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is px1 pipe ring shrink rejection 20261010a. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `px1-pipe-ring-shrink-rejection-20261010a/console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px1-pipe-ring-shrink-rejection-20261010a/summary.txt`: PX1_CLIENT cases=48 rejected=24 successful=24 tiny_rejected=8 cache_reuses=48 received_bytes=426672 status=pass
- `px1-pipe-ring-shrink-rejection-20261010a/console.log.gz`: PX1_CLIENT cases=48 rejected=24 successful=24 tiny_rejected=8 cache_reuses=48 received_bytes=426672 status=pass
- `px1-pipe-ring-shrink-rejection-20261010a/summary.txt`: PX1_ROW index=0 warm_pages=1 wrapped=0 seed_bytes=1 path=0 repeat=0 position_cycles=3 seed_ring_size=4 seed_max_usage=4 seed_nr_accounted=4 seed_user_accounted=4 seed_head=1 seed_tail=0 seed_slots=1 seed_bytes=4096 seed_ring_changed=0 seed_ops_in_ring=1 seed_offset0=0 seed_len0=4096 seed_flags0=16 seed_refs0=1 seed_id0=1 seed_ops0_retained=0 seed_offset1=0 seed_len1=0 seed_flags1=0 seed_refs1=0 seed_id1=0 seed_ops1_retained=0 seed_cached=0 seed_cache0_id=0 seed_cache0_refs=0 seed_cache1_id=0 seed_cache1_refs=0 ready_ring_size=4 ready_max_usage=4 ready_nr_accounted=4 ready_user_accounted=4 ready_head=4 ready_tail=4 ready_slots=0 read
- `px1-pipe-ring-shrink-rejection-20261010a/summary.txt`: PX1_ROW index=1 warm_pages=1 wrapped=0 seed_bytes=1 path=0 repeat=1 position_cycles=3 seed_ring_size=4 seed_max_usage=4 seed_nr_accounted=4 seed_user_accounted=4 seed_head=1 seed_tail=0 seed_slots=1 seed_bytes=4096 seed_ring_changed=0 seed_ops_in_ring=1 seed_offset0=0 seed_len0=4096 seed_flags0=16 seed_refs0=1 seed_id0=1 seed_ops0_retained=0 seed_offset1=0 seed_len1=0 seed_flags1=0 seed_refs1=0 seed_id1=0 seed_ops1_retained=0 seed_cached=0 seed_cache0_id=0 seed_cache0_refs=0 seed_cache1_id=0 seed_cache1_refs=0 ready_ring_size=4 ready_max_usage=4 ready_nr_accounted=4 ready_user_accounted=4 ready_head=4 ready_tail=4 ready_slots=0 read
- `px1-pipe-ring-shrink-rejection-20261010a/summary.txt`: PX1_ROW index=2 warm_pages=1 wrapped=0 seed_bytes=1 path=1 repeat=0 position_cycles=3 seed_ring_size=4 seed_max_usage=4 seed_nr_accounted=4 seed_user_accounted=4 seed_head=1 seed_tail=0 seed_slots=1 seed_bytes=4096 seed_ring_changed=0 seed_ops_in_ring=1 seed_offset0=0 seed_len0=4096 seed_flags0=16 seed_refs0=1 seed_id0=1 seed_ops0_retained=0 seed_offset1=0 seed_len1=0 seed_flags1=0 seed_refs1=0 seed_id1=0 seed_ops1_retained=0 seed_cached=0 seed_cache0_id=0 seed_cache0_refs=0 seed_cache1_id=0 seed_cache1_refs=0 ready_ring_size=4 ready_max_usage=4 ready_nr_accounted=4 ready_user_accounted=4 ready_head=4 ready_tail=4 ready_slots=0 read
- `px1-pipe-ring-shrink-rejection-20261010a/console.log.gz`: PX1_ROW index=47 warm_pages=2 wrapped=1 seed_bytes=4096 path=1 repeat=1 position_cycles=1 seed_ring_size=4 seed_max_usage=4 seed_nr_accounted=4 seed_user_accounted=4 seed_head=2 seed_tail=0 seed_slots=2 seed_bytes=8192 seed_ring_changed=0 seed_ops_in_ring=2 seed_offset0=0 seed_len0=4096 seed_flags0=16 seed_refs0=1 seed_id0=1 seed_ops0_retained=0 seed_offset1=0 seed_len1=4096 seed_flags1=16 seed_refs1=1 seed_id1=2 seed_ops1_retained=0 seed_cached=0 seed_cache0_id=0 seed_cache0_refs=0 seed_cache1_id=0 seed_cache1_refs=0 ready_ring_size=4 ready_max_usage=4 ready_nr_accounted=4 ready_user_accounted=4 ready_head=3 ready_tail=3 ready_slot
- `px1-pipe-ring-shrink-rejection-20261010a/console.log.gz`: [    7.188757] PX1_RESULT cases=48 calls=384 graces=48 ring_changes=24 status=pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [px1-pipe-ring-shrink-rejection-20261010a.001.csv](px1-pipe-ring-shrink-rejection-20261010a.001.csv), [px1-pipe-ring-shrink-rejection-20261010a.002.csv](px1-pipe-ring-shrink-rejection-20261010a.002.csv), [px1-pipe-ring-shrink-rejection-20261010a.003.csv](px1-pipe-ring-shrink-rejection-20261010a.003.csv).
