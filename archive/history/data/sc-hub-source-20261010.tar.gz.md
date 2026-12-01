# sc-hub-source-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-hub-source-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 548,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/PRIORITY.md](../../archive/experiments/sc-static-calls/PRIORITY.md):

> Two RCU callback stores in the tracepoint registration writer now resolve to
> `struct callback_head.func`, with compatible target prototypes; eight other
> stores are unchanged. The type walk follows the first flexible-tail record
> without inferring capacity. Raw: `results/sc-hub-source-20261010.tar.gz`
> (`delta.json`, `summary.json`, controls). Both leading bindings remain open;
> no predicted immediate gain, WK acceptance and KVM differential pending.
> Earlier local-address repair: `results/sc-key-escape-20261010.tar.gz` (two of
> 67 hub rows changed; 804 core rows unchanged). APIC's external key's visible
> users do not prove exclusivity.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-hub-source-20261010/wk-status.md`: | types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
- `sc-hub-source-20261010/wk-status.md`: | offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
- `sc-hub-source-20261010/files.json`: baseline/tools/componentizer/static_calls/pass.cpp.bytes=115515
- `sc-hub-source-20261010/files.json`: baseline/tools/componentizer/static_calls/pass.cpp.sha256=fee4885b93f6feaa0b6609dd4b0fc058b075d03996287937117ec70b69c1ae78
- `sc-hub-source-20261010/files.json`: candidate/tools/componentizer/static_calls/pass.cpp.bytes=116561
- `sc-hub-source-20261010.tar.gz:artifact-counts`: regular_files=186
- `sc-hub-source-20261010.tar.gz:artifact-counts`: member_bytes=2421771
- `sc-hub-source-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 186 regular files and read 35 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [sc-hub-source-20261010.tar.gz.001.csv](sc-hub-source-20261010.tar.gz.001.csv).
