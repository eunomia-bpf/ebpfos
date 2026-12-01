# proto-frequency-retry-20261014-01.tar.gz

Recorded 2026-10-10 from `results/proto-frequency-retry-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/frequency-retry-source-bound/analysis.md](../../../experiments/proto/archive/loops/frequency-retry-source-bound/analysis.md):

> - `results/proto-frequency-retry-20261014-preflight/`: the implication query
>   finds no proven Boolean candidate; preparation stops before KVM.
> - `results/proto-frequency-retry-20261014-preflight-02/`: diagnostic IR confirms
>   the source PHI, false latch value and OR-of-negation guard; same preparation
>   stop, no KVM. The unknown query was a compiler-analysis limitation.
> - `results/proto-frequency-retry-20261014-preflight-03/`: explicit Boolean
>   pattern plus peel/fold emits all forms successfully, no KVM requested.
>   This ordering peels before installing diagnostic readers. The paired recipe
>   instead installs readers first, preserving even a source validation read
>   whose unused value could otherwise disappear. This changes the new record
>   from 185 to 186 words; the preflight is no execution measurement.
> - `results/proto-frequency-retry-20261014-01/`: readers precede peeling;
>   3,270 native originals pass. Reused `tc` section selects a networking
>   program type unavailable in this NET-disabled image. Uncut and generic loads
>   return EINVAL with BTF output only, no processed-instruction verdict; the
>   peeled load is never attempted and no compiled comparison executes.
> - `results/proto-frequency-retry-20261014-02/`: use the image's configured
>   syscall program type and its size-only test-run interface. All comparisons
>   above pass. Across 01/02 all three `.text` sections and all entry instruction
>   sections are byte-identical; native objects are identical. Section type and
>   controller invocation options change. code-control.csv
>   records that distincti [context excerpt ends]

Recorded command/input/tool observations:

- `proto-frequency-retry-20261014-01/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-frequency-retry-20261014-01/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-frequency-retry-20261014-01/ir-1.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-frequency-retry-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-frequency-retry-20261014-01/compiled/control.log.gz`: libbpf: prog 'resolution_entry': BPF program load failed: -EINVAL
- `proto-frequency-retry-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-frequency-retry-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-frequency-retry-20261014-01/ir-1.log.gz`: !51 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-frequency-retry-20261014-01/ir-2.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-frequency-retry-20261014-01/ir-2.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-frequency-retry-20261014-01/ir-2.log.gz`: !51 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 79 regular files and read 50 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-frequency-retry-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-frequency-retry-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-frequency-retry-20261014-01.tar.gz.001.csv](proto-frequency-retry-20261014-01.tar.gz.001.csv).
