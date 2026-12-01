# proto-percpu-region-source-bound-20261012-03.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-region-source-bound-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/px2-verifier-log-capacity.md](../../../docs/lessons/px2-verifier-log-capacity.md):

> The allocator region source-bound prototype/CSVs
> retains the same named-log limitation in
> `results/proto-percpu-region-source-bound-20261012-03/`: level five (basic
> logging plus statistics) admits all four objects, but retains only the last
> observer's success. The `-04/` guest loads those exact objects on the same
> image at level six with a 64-MiB buffer. Complete logs retain the independently
> verified scan and observers, with identical work/states and loaded code sizes;
> the largest log is 26,646,447 bytes. Neither retry executes a source entry.
> The 1,488 separate native/JIT comparisons remain in `-02/`. Statistics-only
> negative logs there retain complete jump-budget failures; no limit is changed.

Recorded command/input/tool observations:

- `proto-percpu-region-source-bound-20261012-03/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-percpu-region-source-bound-20261012-03/compiled/128-verifier.log.gz`: stack depth 0+32+0+0+0
- `proto-percpu-region-source-bound-20261012-03/compiled/128-verifier.log.gz`: processed 27096 insns (limit 1000000) max_states_per_insn 14 total_states 985 peak_states 129 mark_read 0
- `proto-percpu-region-source-bound-20261012-03/compiled/kernel.log.gz`: [    1.357528] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-percpu-region-source-bound-20261012-03/compiled/512-verifier.log.gz`: processed 109272 insns (limit 1000000) max_states_per_insn 14 total_states 3865 peak_states 321 mark_read 0
- `proto-percpu-region-source-bound-20261012-03/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-percpu-region-source-bound-20261012-03/compiled-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 23 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-percpu-region-source-bound-20261012-03.tar.gz.001.csv](proto-percpu-region-source-bound-20261012-03.tar.gz.001.csv).
