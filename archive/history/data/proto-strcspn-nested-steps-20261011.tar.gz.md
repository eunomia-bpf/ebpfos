# proto-strcspn-nested-steps-20261011.tar.gz

Recorded 2026-10-10 from `results/proto-strcspn-nested-steps-20261011.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/strcspn-nested-steps/README.md](../../../experiments/proto/archive/native-abi/strcspn-nested-steps/README.md):

> **What it teaches.** The reject cursor is retained within a scan and reset
> between scans. Input position alone is insufficient. A sentinel's existence
> does not give the verifier a numeric ranking relation. A work quantum may
> return pending, never a completed prefix. This hand-written fixture does
> not establish generic LLVM lowering, kernel string bounds/lifetime, concurrent
> mutation semantics, BPF execution or a WK admission gain.
>
> **Raw path.** `results/proto-strcspn-nested-steps-20261011/`, compressed guest
> archives, serial logs, original IR, emitted objects and compilation output.
> See analysis and adjacent CSVs for the measured scope.
>
> Reproduce with `python3 experiments/proto/archive/native-abi/strcspn-nested-steps/run.py --out
> results/<fresh-name>` and extract with `python3
> experiments/proto/archive/native-abi/strcspn-nested-steps/extract.py --raw results/<fresh-name>`.
> The runner reuses the frozen driver from the bitmap prototype, the loader/BTF
> reader from the memcmp prototype, and the atomic-OR prototype's KVM transport.
> Canonical IR, BTF and images are read in place; no whole-image run is made.

Recorded command/input/tool observations:

- `proto-strcspn-nested-steps-20261011/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `proto-strcspn-nested-steps-20261011/lesson-planned.md.gz`: changes 934 sequences: 485 mismatch and 449 reach a diagnostic watchdog.
- `proto-strcspn-nested-steps-20261011/publication-analysis.md.gz`: slot counts come from translated `bpf_prog_info`; rejected counts describe
- `proto-strcspn-nested-steps-20261011/lesson-planned.md.gz`: separate bounded function agree on every traversal-event array, result and
- `proto-strcspn-nested-steps-20261011/lesson-planned.md.gz`: `advance` distinguishes advancing beyond an already processed slot from
- `proto-strcspn-nested-steps-20261011/publication-README.md.gz`: **Result.** All 6,348 native comparisons match, across 318,835 pending
- `proto-strcspn-nested-steps-20261011/publication-README.md.gz`: Both real-function loads reject with `infinite loop detected at insn 29`.
- `proto-strcspn-nested-steps-20261011/publication-README.md.gz`: The three steps admit: 57/60/60 translated slots and 58/550/23,762 processed

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 103 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-strcspn-nested-steps-20261011/2-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/0-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/3-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/publication-guests.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/1-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/4-btf.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/publication-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-strcspn-nested-steps-20261011/native/0.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-strcspn-nested-steps-20261011.tar.gz.001.csv](proto-strcspn-nested-steps-20261011.tar.gz.001.csv).
