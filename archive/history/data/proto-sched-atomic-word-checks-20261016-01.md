# proto-sched-atomic-word-checks-20261016-01

Recorded 2026-10-10 from `results/proto-sched-atomic-word-checks-20261016-01`. Run date 2026-10-16 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/typed-memory/sched-atomic-word-checks/README.md](../../../experiments/proto/archive/typed-memory/sched-atomic-word-checks/README.md):

> Short analysis and U/V/P/WK handoff. No scheduler source execution,
> BusyBox non-failure, replacement, verifier/JIT/limit change or whole-image run.
> The retained image's historical2048 subprogram cap differs from upstream256;
> new objects do not require it. Raw:
> `results/proto-sched-atomic-word-checks-20261016-01/`.

Recorded command/input/tool observations:

- `proto-sched-atomic-word-checks-20261016-01/attempts/constant-return-caller/cost/cost/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `proto-sched-atomic-word-checks-20261016-01/attempts/terminal-only/cost/cost/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `proto-sched-atomic-word-checks-20261016-01/cost/cost/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-sched-atomic-word-checks-20261016-01/named-evidence.json.gz`: [0].verdict=rejected
- `proto-sched-atomic-word-checks-20261016-01/named-evidence.json.gz`: [1].verdict=rejected
- `proto-sched-atomic-word-checks-20261016-01/cache-metrics.json.gz`: elapsed_seconds=0.13889567740261555
- `proto-sched-atomic-word-checks-20261016-01/identity.json.gz`: frozen.compiler.loop-counts.so=8595a398276cc8189c875e28e3f52443542d4a7f439c17a6f8547694eccef2f8
- `proto-sched-atomic-word-checks-20261016-01/cost/cost/control.log.gz`: processed 2 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `proto-sched-atomic-word-checks-20261016-01/cost/cost/control.log.gz`: libbpf: prog 'invalid_entry': failed to load: -EACCES
- `proto-sched-atomic-word-checks-20261016-01/cost/cost/control.log.gz`: libbpf: failed to load object '/cost.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6,182 regular files and read 2,446 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-sched-atomic-word-checks-20261016-01/attempts/constant-return-caller/cost/cost/loads.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-atomic-word-checks-20261016-01/attempts/constant-return-caller/cost/cost/samples.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-atomic-word-checks-20261016-01/attempts/terminal-only/cost/cost/loads.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-atomic-word-checks-20261016-01/attempts/terminal-only/cost/cost/samples.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-atomic-word-checks-20261016-01/cost/cost/loads.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sched-atomic-word-checks-20261016-01/cost/cost/samples.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-sched-atomic-word-checks-20261016-01.001.csv](proto-sched-atomic-word-checks-20261016-01.001.csv), [proto-sched-atomic-word-checks-20261016-01.002.csv](proto-sched-atomic-word-checks-20261016-01.002.csv), [proto-sched-atomic-word-checks-20261016-01.003.csv](proto-sched-atomic-word-checks-20261016-01.003.csv).
