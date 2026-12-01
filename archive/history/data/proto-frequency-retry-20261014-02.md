# proto-frequency-retry-20261014-02

Recorded 2026-10-10 from `results/proto-frequency-retry-20261014-02`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/frequency-retry-source-bound/analysis.md](../../../experiments/proto/archive/loops/frequency-retry-source-bound/analysis.md):

> The completed separate KVM pair is
> `results/proto-frequency-retry-20261014-02/`. It retains all construction sources,
> the selected IR, emitted objects, native oracle, guest logs and verifier logs,
> compressed. Actual image hash is `2ffcf02c2e54`, Linux 7.1.8 #6,
> Clang/LLD 18.1.3, four vCPUs and 1 GiB per guest. The image includes approved
> generic typed-store/global-call contracts; all verifier checks and limits stay.
> Canonical inputs and the image are read in place. Temporary work is removed;
> no workstream `.build` tree exists to retain after publication.

Recorded command/input/tool observations:

- `proto-frequency-retry-20261014-02/native-ir.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-frequency-retry-20261014-02/ir-1.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !10, splitDebugInlining: false, nameTableKind: None)
- `proto-frequency-retry-20261014-02/ir-1.log.gz`: !38 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-frequency-retry-20261014-02/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-frequency-retry-20261014-02/compiled/control.log.gz`: libbpf: prog 'resolution_entry': BPF program load failed: -E2BIG
- `proto-frequency-retry-20261014-02/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-frequency-retry-20261014-02/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-frequency-retry-20261014-02/ir-1.log.gz`: !51 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-frequency-retry-20261014-02/compiled/2-verifier.log.gz`: processed 2402 insns (limit 1000000) max_states_per_insn 2 total_states 132 peak_states 132 mark_read 0
- `proto-frequency-retry-20261014-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-frequency-retry-20261014-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-frequency-retry-20261014-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-frequency-retry-20261014-02/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-frequency-retry-20261014-02/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-frequency-retry-20261014-02.001.csv](proto-frequency-retry-20261014-02.001.csv).
