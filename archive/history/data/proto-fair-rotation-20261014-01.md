# proto-fair-rotation-20261014-01

Recorded 2026-10-10 from `results/proto-fair-rotation-20261014-01`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/fair-dequeue-outlined-rotation/analysis.md](../../../experiments/proto/archive/loops/fair-dequeue-outlined-rotation/analysis.md):

> - `results/proto-fair-rotation-20261014-preflight/`: fresh extraction of only
>   the three actual definitions, complete source-layout checks, and successful
>   emission of all objects. No KVM requested. Unrelated original compile units
>   remain, making objects unnecessarily large.
> - `results/proto-fair-rotation-20261014-01/`: module-wide debug stripping after
>   layout checks also strips the already-linked fixture reader/writer metadata.
>   All 867 native originals pass. Libbpf refuses `probe_read: missing .BTF.ext
>   function info`, ENOENT, while relocating both attempted objects. Instruction
>   verification is never reached; the callback form is not loaded and no
>   compiled comparison executes.
> - `results/proto-fair-rotation-20261014-02/`: retain the reader compile unit,
>   callable helper descriptions and storage debug record while dropping unrelated
>   source units/attachments. New step/helper types are generated afterward.
>   All results above pass. Each of the three `.text` and syscall instruction
>   sections is byte-identical to 01; native/traced `.text` sections also match.
>   code-control.csv separates metadata repair from changed
>   source operations. The independent report passes.

Recorded command/input/tool observations:

- `proto-fair-rotation-20261014-01/ir-1.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `proto-fair-rotation-20261014-01/compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-fair-rotation-20261014-01/ir-0.log.gz`: !1 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}

Observed results (source statements, including failed attempts):

- `proto-fair-rotation-20261014-01/compiled/control.log.gz`: libbpf: object '0': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-fair-rotation-20261014-01/compiled/control.log.gz`: libbpf: prog 'fair_dequeue_entry': failed to relocate calls: -ENOENT
- `proto-fair-rotation-20261014-01/ir-1.log.gz`: switch i64 %1, label %invalid.phase [
- `proto-fair-rotation-20261014-01/ir-1.log.gz`: invalid.phase:                                    ; preds = %resume.dispatch
- `proto-fair-rotation-20261014-01/ir-1.log.gz`: !14 = !DIFile(filename: "integer-parser-verified-steps", directory: ".")
- `proto-fair-rotation-20261014-01/compiled/control.log.gz`: libbpf: object '1': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `proto-fair-rotation-20261014-01/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `proto-fair-rotation-20261014-01/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 80 regular files and read 46 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-fair-rotation-20261014-01/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-fair-rotation-20261014-01/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-fair-rotation-20261014-01.001.csv](proto-fair-rotation-20261014-01.001.csv).
