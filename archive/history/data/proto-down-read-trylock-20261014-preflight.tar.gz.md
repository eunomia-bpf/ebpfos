# proto-down-read-trylock-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-down-read-trylock-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/inode-query-verified-steps/README.md](../../../experiments/proto/archive/loops/inode-query-verified-steps/README.md):

> Compressed raw: `results/proto-down-read-trylock-20261014-preflight/`, `results/proto-inode-query-20261014-preflight/` and `results/proto-inode-query-20261014-01/` through `-03/`; analysis, attempts, measurements, coverage. The first priority preflight retains `down_read_trylock`'s four missing existing preemption/current-task bindings; no low-level operation was built. Two host preparation failures are retained. The first KVM pair passes. LLVM 18.1.3 and the existing diagnostic Linux 7.1.8 image are recorded separately from WK's image. Canonical IR/BTF/images are reused in place.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-down-read-trylock-20261014-preflight/build.log.gz`: In file included from experiments/proto/down-read-trylock-verified-steps/shape.cpp:3:
- `proto-down-read-trylock-20261014-preflight/build.log.gz`: experiments/proto/down-read-trylock-verified-steps/../integer-parser-verified-steps/shape.cpp:188:1: warning: non-void function does not return a value in all control paths [-Wreturn-type]

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-down-read-trylock-20261014-preflight.tar.gz.001.csv](proto-down-read-trylock-20261014-preflight.tar.gz.001.csv).
