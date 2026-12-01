# proto-orphaned-group-inspect-20261013

Recorded 2026-10-10 from `results/proto-orphaned-group-inspect-20261013`. Run date 2026-10-13 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/orphaned-group-verified-steps/analysis.md](../../../experiments/proto/archive/loops/orphaned-group-verified-steps/analysis.md):

> `results/proto-orphaned-group-inspect-20261013/` retains host-only extraction,
> layout discovery and selected original IR. Its first diagnostic lookup expected
> an exact printed signature and raised `ValueError` after successful extraction;
> a corrected lookup read the body. A later host edit script's quoting error
> left the inherited controller unadapted. Attempt `results/proto-orphaned-group-20261013-01/`
> compiled the actual source and finite forms but failed the controller build on
> old fixture fields, before KVM. Attempt `-02/` repeats extraction/layout checks
> and succeeds with the adapted C++ controller. No failed attempt receives an
> execution verdict. Inspection temporaries were removed after compression;
> canonical IR, BTF and images were never copied. Attempts.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-orphaned-group-inspect-20261013/controller-edit-failure.log.gz`: Host edit script SyntaxError: unterminated string literal prevented adaptation of control.cpp; attempt01 froze the old controller and failed its build before any KVM guest. Corrected before attempt02.
- `proto-orphaned-group-inspect-20261013/inspection-format-failure.log.gz`: Extraction rc0; host diagnostic search expected literal define fastcc i32 and raised ValueError: subsection not found. No KVM run.
- `proto-orphaned-group-inspect-20261013/shape-build.log.gz`: {"argv": ["clang++-18", "-O2", "-I/usr/lib/llvm-18/include", "-std=c++17", "-fno-exceptions", "-funwind-tables", "-D_GNU_SOURCE", "-D__STDC_CONSTANT_MACROS", "-D__STDC_FORMAT_MACROS", "-D__STDC_LIMIT_MACROS", "-L/usr/lib/llvm-18/lib", "-lLLVM-18", "-std=c++17", "experiments/proto/archive/loops/orphaned-group-verified-steps/shape.cpp", "-o", ".build/proto-orphaned-group/shape"], "rc": 0}
- `proto-orphaned-group-inspect-20261013/shape-build.log.gz`: In file included from experiments/proto/archive/loops/orphaned-group-verified-steps/shape.cpp:3:
- `proto-orphaned-group-inspect-20261013/shape-build.log.gz`: experiments/proto/archive/loops/orphaned-group-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 7 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-orphaned-group-inspect-20261013.001.csv](proto-orphaned-group-inspect-20261013.001.csv).
