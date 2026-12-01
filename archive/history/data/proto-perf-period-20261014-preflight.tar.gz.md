# proto-perf-period-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-perf-period-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/kobject-get-verified-steps/README.md](../../../experiments/proto/archive/loops/kobject-get-verified-steps/README.md):

> Compressed raw: `results/proto-perf-period-20261014-preflight/`, `results/proto-kobject-get-20261014-preflight/` and `results/proto-kobject-get-20261014-01/`; analysis, attempts, measurements, coverage. The period preflight stops at an absent existing local-exchange binding; no low-level replacement was built. The first KVM pair passes. The report initially failed because default LLVM 18 disassembly printed `<unknown>` for the v3 32-bit atomic; `--mcpu=v3` names the same unchanged bytes correctly. Both dumps and the initial report are retained; no execution rerun was needed. Canonical IR/BTF/images are reused in place; no whole-image batch.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-perf-period-20261014-preflight/build.log.gz`: In file included from experiments/proto/archive/loops/perf-period-verified-steps/shape.cpp:3:
- `proto-perf-period-20261014-preflight/build.log.gz`: experiments/proto/archive/loops/perf-period-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 13 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-perf-period-20261014-preflight.tar.gz.001.csv](proto-perf-period-20261014-preflight.tar.gz.001.csv).
