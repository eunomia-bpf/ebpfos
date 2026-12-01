# proto-strcspn-literal-20261014-01

Recorded 2026-10-10 from `results/proto-strcspn-literal-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/strcspn-literal-inner-bound/analysis.md](../../../experiments/proto/archive/native-abi/strcspn-literal-inner-bound/analysis.md):

> - `results/proto-strcspn-literal-20261014-discovery/`: C++ scans only actual
>   calls to the selected function, records literal global/offset/caller data,
>   and extracts only that original body and the two global initializers.
>   Canonical IR is read in place; the selected compressed IR is 2,779 bytes.
>   No verifier or guest runs in this phase.
> - `results/proto-strcspn-literal-20261014-preflight/`: all four BPF forms and
>   original/observed native bodies emit successfully. Both constant inner
>   scans fold, leaving one loop and a 14-word record. No KVM requested.
> - `results/proto-strcspn-literal-20261014-01/`: the first full pair succeeds.
>   It preserves construction sources, IR, objects, kernel/compiler identity,
>   admission logs, native inputs/oracle, compiled events and pending records.
>   Large binaries are compressed inside each guest and compressed again by
>   the retained transport. The final independent report passes.

Recorded command/input/tool observations:

- `proto-strcspn-literal-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-strcspn-literal-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)
- `proto-strcspn-literal-20261014-01/ir-1.log.gz`: !37 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-strcspn-literal-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-strcspn-literal-20261014-01/compiled/control.log.gz`: libbpf: prog 'strcspn_entry': BPF program load failed: -E2BIG
- `proto-strcspn-literal-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-strcspn-literal-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-strcspn-literal-20261014-01/ir-1.log.gz`: !50 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-strcspn-literal-20261014-01/compiled/2-verifier.log.gz`: processed 157 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 11 mark_read 0
- `proto-strcspn-literal-20261014-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-strcspn-literal-20261014-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 98 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-strcspn-literal-20261014-01/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-strcspn-literal-20261014-01.001.csv](proto-strcspn-literal-20261014-01.001.csv).
