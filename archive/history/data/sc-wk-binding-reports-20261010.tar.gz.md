# sc-wk-binding-reports-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-wk-binding-reports-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 24,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/STATUS.md](../../archive/experiments/sc-static-calls/STATUS.md):

> WK's next normal run retains `static-bindings.json.gz` and
> `field-bindings.json.gz` from its existing C++ passes, including cache hits.
> These expose unassociated updates, field producers and unresolved call sites
> for the leading hubs. Existing IR-only cache records are recomputed once;
> no compiler pass or admission rule changes. Raw host controls and tested
> sources: `results/sc-wk-binding-reports-20261010.tar.gz`;
> CSV. No SC image batch was run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-wk-binding-reports-20261010/checks.json`: passed=8
- `sc-wk-binding-reports-20261010/controls.log`: test_changed_pass_reuses_upstream_and_unchanged_downstream (test_cache.Caching.test_changed_pass_reuses_upstream_and_unchanged_downstream) ... ok
- `sc-wk-binding-reports-20261010/observed-wk-bindings.log`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261010T001808Z/bindings.so", "-passes=ebpfos-static-call-lower,ebpfos-indirect-lower,verify", "/workspaces/repository/.build/wk-whole-kernel/20261010T001808Z/assembly.bc", "-o", "/workspaces/repository/.build/wk-whole-kernel/20261010T001808Z/bindings.bc"], "rc": 0}
- `sc-wk-binding-reports-20261010.tar.gz:artifact-counts`: regular_files=5
- `sc-wk-binding-reports-20261010.tar.gz:artifact-counts`: member_bytes=86777

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-wk-binding-reports-20261010.tar.gz.001.csv](sc-wk-binding-reports-20261010.tar.gz.001.csv).
