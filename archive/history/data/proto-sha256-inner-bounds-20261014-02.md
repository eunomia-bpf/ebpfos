# proto-sha256-inner-bounds-20261014-02

Recorded 2026-10-10 from `results/proto-sha256-inner-bounds-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/sha256-inner-source-bounds/README.md](../../../experiments/proto/archive/loops/sha256-inner-source-bounds/README.md):

> ```sh
> python3 experiments/proto/archive/loops/sha256-inner-source-bounds/run.py --out results/<fresh>
> python3 experiments/proto/archive/loops/sha256-inner-source-bounds/extract.py --raw results/<fresh>
> # Include the historical negative-control audit for this publication:
> python3 experiments/proto/archive/loops/sha256-inner-source-bounds/extract.py --raw results/proto-sha256-inner-bounds-20261014-04 --negative-raw results/proto-sha256-inner-bounds-20261014-02
> ```

Recorded command/input/tool observations:

- `proto-sha256-inner-bounds-20261014-02/expanded-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-sha256-inner-bounds-20261014-02/native-expanded/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `proto-sha256-inner-bounds-20261014-02/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-sha256-inner-bounds-20261014-02/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-sha256-inner-bounds-20261014-02/compiled/control.log.gz`: libbpf: prog 'sha256_blocks_entry': BPF program load failed: -E2BIG
- `proto-sha256-inner-bounds-20261014-02/native-expanded-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-sha256-inner-bounds-20261014-02/native-expanded-serial.log.gz`: PROTO_RESULTS_END
- `proto-sha256-inner-bounds-20261014-02/shape-build.log.gz`: /workspaces/repository/results/proto-sha256-inner-bounds-20261014-02/work/sources/sha256-inner-source-bounds/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]
- `proto-sha256-inner-bounds-20261014-02/compiled/3-verifier.log.gz`: processed 4122 insns (limit 1000000) max_states_per_insn 1 total_states 156 peak_states 156 mark_read 0
- `proto-sha256-inner-bounds-20261014-02/compiled/2-verifier.log.gz`: stack depth 0+208+0+0+0+16+0+8+0+0
- `proto-sha256-inner-bounds-20261014-02/compiled/2-verifier.log.gz`: processed 4326 insns (limit 1000000) max_states_per_insn 1 total_states 211 peak_states 211 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 31 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-sha256-inner-bounds-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sha256-inner-bounds-20261014-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sha256-inner-bounds-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-sha256-inner-bounds-20261014-02.001.csv](proto-sha256-inner-bounds-20261014-02.001.csv).
