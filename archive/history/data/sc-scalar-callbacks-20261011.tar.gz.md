# sc-scalar-callbacks-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-scalar-callbacks-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/SCALAR-CALLBACKS-20261011.md](../../archive/experiments/sc-static-calls/SCALAR-CALLBACKS-20261011.md):

> Key CSV. Raw `results/sc-scalar-callbacks-20261011/`
> is compressed after publication to `results/sc-scalar-callbacks-20261011.tar.gz`:
> frozen source pair, query, paired JSON, commands, comparison and suite logs.
> Foreign varargs/unit-reader edits were normalized between snapshots before the
> final comparison. Initial query and filtered-clone build failures are retained;
> they ran no guest. No canonical IR/BTF/image copy or whole-image batch.

Recorded command/input/tool observations:

- `sc-scalar-callbacks-20261011/commands.txt`: Completed host checks (paths used before retention move):
- `sc-scalar-callbacks-20261011/commands.txt`: /tmp/sc-scalar-callback-work/baseline-final-query /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf start_kernel time_init retbleed_apply_mitigation
- `sc-scalar-callbacks-20261011/commands.txt`: /tmp/sc-scalar-callback-work/candidate-effects-query /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf start_kernel time_init retbleed_apply_mitigation

Observed results (source statements, including failed attempts):

- `sc-scalar-callbacks-20261011/baseline-build.log`: /tmp/sc-scalar-callback-work/query.cpp:18:57: error: no member named 'closedStorage' in '(anonymous namespace)::Analysis::CallbackTable'
- `sc-scalar-callbacks-20261011/baseline-build.log`: /tmp/sc-scalar-callback-work/query.cpp:24:41: error: no member named 'closedStorage' in '(anonymous namespace)::Analysis::CallbackTable'
- `sc-scalar-callbacks-20261011/baseline-build.log`: /tmp/sc-scalar-callback-work/query.cpp:26:17: error: no member named 'writers' in '(anonymous namespace)::Analysis::CallbackTable'
- `sc-scalar-callbacks-20261011/static-controls.log`: Registration descriptor/object reads retain paired probes and residual writes; all mutable sets stay open: pass
- `sc-scalar-callbacks-20261011/static-controls.log`: Static update uses copied source field effects; unknown writers remain open: pass
- `sc-scalar-callbacks-20261011/static-controls.log`: Nested record/union initializer leaves and nested source stores retained: pass

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,890 regular files and read 189 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-scalar-callbacks-20261011/source-hashes.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-scalar-callbacks-20261011.tar.gz.001.csv](sc-scalar-callbacks-20261011.tar.gz.001.csv), [sc-scalar-callbacks-20261011.tar.gz.002.csv](sc-scalar-callbacks-20261011.tar.gz.002.csv), [sc-scalar-callbacks-20261011.tar.gz.003.csv](sc-scalar-callbacks-20261011.tar.gz.003.csv), [sc-scalar-callbacks-20261011.tar.gz.004.csv](sc-scalar-callbacks-20261011.tar.gz.004.csv), [sc-scalar-callbacks-20261011.tar.gz.005.csv](sc-scalar-callbacks-20261011.tar.gz.005.csv), [sc-scalar-callbacks-20261011.tar.gz.006.csv](sc-scalar-callbacks-20261011.tar.gz.006.csv), [sc-scalar-callbacks-20261011.tar.gz.007.csv](sc-scalar-callbacks-20261011.tar.gz.007.csv), [sc-scalar-callbacks-20261011.tar.gz.008.csv](sc-scalar-callbacks-20261011.tar.gz.008.csv), [sc-scalar-callbacks-20261011.tar.gz.009.csv](sc-scalar-callbacks-20261011.tar.gz.009.csv).
