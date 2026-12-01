# proto-perf-period-binding-20261014-preflight.tar.gz

Recorded 2026-10-10 from `results/proto-perf-period-binding-20261014-preflight.tar.gz`. Run date 2026-10-14 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/loops/perf-period-verified-steps/README.md](../../../experiments/proto/archive/loops/perf-period-verified-steps/README.md):

> Raw evidence: `results/proto-perf-period-20261014-preflight/`, `results/proto-perf-period-binding-20261014-preflight/`, and `results/proto-perf-period-20261014-01/` through `-04/`. The first three numbered attempts fail on the host before any guest; `-04` contains the successful separate KVM pair. Canonical IR, BTF and images are read in place; selected bodies, tools, logs, objects and output are compressed. No whole-image batch runs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `proto-perf-period-binding-20261014-preflight/bindings.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", ".build/wk-whole-kernel/20261013T221458Z/kop-bindings.so", "-passes=ebpfos-koperation-bindings", "results/proto-perf-period-binding-20261014-preflight/source.bc", "-o", "results/proto-perf-period-binding-20261014-preflight/bound.bc"], "rc": 0, "btf": "/workspaces/repository/.build/wk-typed-store-20261014T092314Z/image/vmlinux"}
- `proto-perf-period-binding-20261014-preflight/machine.log.gz`: {"argv": ["opt-18", "-load-pass-plugin", ".build/wk-whole-kernel/20261013T221458Z/assembly.so", "-passes=p-x86-lower", "results/proto-perf-period-binding-20261014-preflight/bound.bc", "-o", "results/proto-perf-period-binding-20261014-preflight/machine.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [proto-perf-period-binding-20261014-preflight.tar.gz.001.csv](proto-perf-period-binding-20261014-preflight.tar.gz.001.csv).
