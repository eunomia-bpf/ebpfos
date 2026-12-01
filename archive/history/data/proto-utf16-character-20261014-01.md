# proto-utf16-character-20261014-01

Recorded 2026-10-10 from `results/proto-utf16-character-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/utf16-character-source-bounds/README.md](../../../experiments/proto/archive/loops/utf16-character-source-bounds/README.md):

> ```sh
> python3 experiments/proto/archive/loops/utf16-character-source-bounds/run.py --out results/<fresh>
> python3 experiments/proto/archive/loops/utf16-character-source-bounds/extract.py --raw results/<fresh>
> # Include the publication's SSA-name-only comparison:
> python3 experiments/proto/archive/loops/utf16-character-source-bounds/extract.py --raw results/proto-utf16-character-20261014-02 --before results/proto-utf16-character-20261014-01
> ```

Recorded command/input/tool observations:

- `proto-utf16-character-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-utf16-character-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-utf16-character-20261014-01/ir-1.log.gz`: !35 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-utf16-character-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-utf16-character-20261014-01/compiled/control.log.gz`: libbpf: prog 'reference_entry': BPF program load failed: -E2BIG
- `proto-utf16-character-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-utf16-character-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-utf16-character-20261014-01/ir-1.log.gz`: !48 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-utf16-character-20261014-01/compiled/2-verifier.log.gz`: processed 888 insns (limit 1000000) max_states_per_insn 3 total_states 46 peak_states 46 mark_read 0
- `proto-utf16-character-20261014-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-utf16-character-20261014-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 100 regular files and read 61 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-utf16-character-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-utf16-character-20261014-01.001.csv](proto-utf16-character-20261014-01.001.csv).
