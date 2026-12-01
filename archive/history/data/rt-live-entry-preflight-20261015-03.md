# rt-live-entry-preflight-20261015-03

Recorded 2026-10-10 from `results/rt-live-entry-preflight-20261015-03`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is rt live entry preflight 20261015 03. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `rt-live-entry-preflight-20261015-03/prepare/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-live-entry-preflight-20261015-03/results.json.gz`: [0].kernel_storage[7].status=source layout mismatch
- `rt-live-entry-preflight-20261015-03/results.json.gz`: [2].kernel_storage[7].status=source layout mismatch
- `rt-live-entry-preflight-20261015-03/prepare-serial.log.gz`: PROTO_RESULTS_BEGIN
- `rt-live-entry-preflight-20261015-03/prepare-serial.log.gz`: PROTO_RESULTS_END
- `rt-live-entry-preflight-20261015-03/prepare-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2888702 (timeout)
- `rt-live-entry-preflight-20261015-03/prepare/5904/entry1-verifier.log.gz`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `rt-live-entry-preflight-20261015-03/prepare/5904/result.csv.gz`: numeric.calls_v1.count=1
- `rt-live-entry-preflight-20261015-03/prepare/5904/result.csv.gz`: numeric.calls_v2.count=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 515 regular files and read 403 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- rt-live-entry-preflight-20261015-03/prepare/4439/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/4439/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/734/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/734/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/1312/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/1312/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/4547/checks.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- rt-live-entry-preflight-20261015-03/prepare/4547/programs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

110 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [rt-live-entry-preflight-20261015-03.001.csv](rt-live-entry-preflight-20261015-03.001.csv).
