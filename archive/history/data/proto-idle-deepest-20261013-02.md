# proto-idle-deepest-20261013-02

Recorded 2026-10-10 from `results/proto-idle-deepest-20261013-02`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/idle-deepest-verified-steps/analysis.md](../../../experiments/proto/archive/loops/idle-deepest-verified-steps/analysis.md):

> `results/proto-idle-deepest-20261013-02/` loads byte-identical accepted objects
> on the same image with complete named 64-MiB verifier logs. Both
> `idle_deepest_step` forms and `parser_group_16` verify independently. This guest
> does not execute the source.

Recorded command/input/tool observations:

- `proto-idle-deepest-20261013-02/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-idle-deepest-20261013-02/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-idle-deepest-20261013-02/compiled-serial.log.gz`: PROTO_RESULTS_END
- `proto-idle-deepest-20261013-02/compiled/1-verifier.log.gz`: stack depth 0+0+0+0
- `proto-idle-deepest-20261013-02/compiled/kernel.log.gz`: [    3.513293] control (74) used greatest stack depth: 13032 bytes left
- `proto-idle-deepest-20261013-02/compiled/16-verifier.log.gz`: stack depth 0+0+0+0+0
- `proto-idle-deepest-20261013-02/compiled/16-verifier.log.gz`: processed 389 insns (limit 1000000) max_states_per_insn 1 total_states 28 peak_states 28 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 21 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-idle-deepest-20261013-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-idle-deepest-20261013-02.001.csv](proto-idle-deepest-20261013-02.001.csv).
