# sc-key-mutations-20261012.tar.gz

Recorded 2026-10-10 from `results/sc-key-mutations-20261012.tar.gz`. Run date 2026-10-12 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

Experiment context and CSV data: [archive/experiments/sc-static-calls/KEY-MUTATIONS-20261012.md](../../archive/experiments/sc-static-calls/KEY-MUTATIONS-20261012.md).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-key-mutations-20261012/controls-first.log.gz`: /workspaces/repository/.build/sc-key-mutations/controls/key-mutation-unknown-clear.c:27:62: error: A call to built-in function 'memset' is not supported.
- `sc-key-mutations-20261012/controls-first.log.gz`: subprocess.CalledProcessError: Command '['clang', '-target', 'bpf', '-O1', '-g', '-c', '/workspaces/repository/.build/sc-key-mutations/controls/key-mutation-unknown-clear.c', '-o', '/workspaces/repository/.build/sc-key-mutations/controls/key-mutation-unknown-clear.o']' returned non-zero exit status 1.
- `sc-key-mutations-20261012/controls-first.log.gz`: 1 error generated.
- `sc-key-mutations-20261012/controls-first.log.gz`: Void static NULL compiles as a no-op state; arguments, source NULL and binding identity survive republishing; non-void/open/non-nullable NULL selections refuse: pass
- `sc-key-mutations-20261012/final/controls.log.gz`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-key-mutations-20261012/final/controls.log.gz`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-key-mutations-20261012/final/controls.log.gz`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 133 regular files and read 124 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-key-mutations-20261012.tar.gz.001.csv](sc-key-mutations-20261012.tar.gz.001.csv).
