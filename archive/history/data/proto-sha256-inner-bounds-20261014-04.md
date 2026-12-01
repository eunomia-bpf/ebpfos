# proto-sha256-inner-bounds-20261014-04

Recorded 2026-10-10 from `results/proto-sha256-inner-bounds-20261014-04`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/sha256-inner-source-bounds/README.md](../../../experiments/proto/archive/loops/sha256-inner-source-bounds/README.md):

> ```sh
> python3 experiments/proto/archive/loops/sha256-inner-source-bounds/run.py --out results/<fresh>
> python3 experiments/proto/archive/loops/sha256-inner-source-bounds/extract.py --raw results/<fresh>
> # Include the historical negative-control audit for this publication:
> python3 experiments/proto/archive/loops/sha256-inner-source-bounds/extract.py --raw results/proto-sha256-inner-bounds-20261014-04 --negative-raw results/proto-sha256-inner-bounds-20261014-02
> ```

Recorded command/input/tool observations:

- `proto-sha256-inner-bounds-20261014-04/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-sha256-inner-bounds-20261014-04/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-sha256-inner-bounds-20261014-04/ir-1.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-sha256-inner-bounds-20261014-04/codegen-2.log.gz`: error: integer-parser-verified-steps:1:1: in function sha256_blocks_step i64 (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `proto-sha256-inner-bounds-20261014-04/selection.json.gz`: per_function.failure_cause=verifier_limit: BPF program is too large. Processed # insn
- `proto-sha256-inner-bounds-20261014-04/native-expanded-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-sha256-inner-bounds-20261014-04/native-expanded-serial.log.gz`: PROTO_RESULTS_END
- `proto-sha256-inner-bounds-20261014-04/native-expanded-serial.log.gz`: qemu-system-x86_64: terminating on signal 15 from pid 2277903 (timeout)
- `proto-sha256-inner-bounds-20261014-04/compiled/3-verifier.log.gz`: processed 4122 insns (limit 1000000) max_states_per_insn 1 total_states 156 peak_states 156 mark_read 0
- `proto-sha256-inner-bounds-20261014-04/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-sha256-inner-bounds-20261014-04/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 109 regular files and read 67 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-sha256-inner-bounds-20261014-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sha256-inner-bounds-20261014-04/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-sha256-inner-bounds-20261014-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-sha256-inner-bounds-20261014-04.001.csv](proto-sha256-inner-bounds-20261014-04.001.csv).
