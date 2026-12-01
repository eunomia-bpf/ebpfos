# sc-assembly-callers-20261012T020615Z

Recorded 2026-10-10 from `results/sc-assembly-callers-20261012T020615Z`. Run date 2026-10-12T02:06:15Z (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc assembly callers 20261012T020615Z. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `sc-assembly-callers-20261012T020615Z/indirect-command.json`: [
- `sc-assembly-callers-20261012T020615Z/indirect-command.json`: "python3",
- `sc-assembly-callers-20261012T020615Z/indirect-command.json`: "tools/componentizer/indirect_calls/test.py",

Observed results (source statements, including failed attempts):

- `sc-assembly-callers-20261012T020615Z/object-types-line.log`: SOURCE_CHECK_FAILED line=2150
- `sc-assembly-callers-20261012T020615Z/indirect.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/results/sc-assembly-callers-20261012T020615Z/indirect-controls/object-types', '/workspaces/repository/results/sc-assembly-callers-20261012T020615Z/indirect-controls/fixture.bc', '/workspaces/repository/results/sc-assembly-callers-20261012T020615Z/indirect-controls/fixture.o']' returned non-zero exit status 1.
- `sc-assembly-callers-20261012T020615Z/indirect-verdict.json`: {"returncode": 1}\n
- `sc-assembly-callers-20261012T020615Z/object-types-line.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-assembly-callers-20261012T020615Z/candidate-controls/inline-bindings.json`: write_effects.unattributed_write_sites[3].reason=opaque_indirect_memory_effect
- `sc-assembly-callers-20261012T020615Z/candidate-controls/inline-bindings.json`: write_effects.unattributed_write_sites[4].reason=opaque_indirect_memory_effect
- `sc-assembly-callers-20261012T020615Z/candidate-controls/inline-bindings.json`: write_effects.unattributed_write_sites[5].reason=opaque_indirect_memory_effect

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 777 regular files and read 200 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-assembly-callers-20261012T020615Z/indirect-verdict.json: JSON parsing failed; preserved diagnostic lines only
- sc-assembly-callers-20261012T020615Z/static-verdict.json: JSON parsing failed; preserved diagnostic lines only
- sc-assembly-callers-20261012T020615Z/indirect-command.json: JSON parsing failed; preserved diagnostic lines only
- sc-assembly-callers-20261012T020615Z/static-command.json: JSON parsing failed; preserved diagnostic lines only

CSV extracts: [sc-assembly-callers-20261012T020615Z.001.csv](sc-assembly-callers-20261012T020615Z.001.csv), [sc-assembly-callers-20261012T020615Z.002.csv](sc-assembly-callers-20261012T020615Z.002.csv), [sc-assembly-callers-20261012T020615Z.003.csv](sc-assembly-callers-20261012T020615Z.003.csv), [sc-assembly-callers-20261012T020615Z.004.csv](sc-assembly-callers-20261012T020615Z.004.csv), [sc-assembly-callers-20261012T020615Z.005.csv](sc-assembly-callers-20261012T020615Z.005.csv), [sc-assembly-callers-20261012T020615Z.006.csv](sc-assembly-callers-20261012T020615Z.006.csv), [sc-assembly-callers-20261012T020615Z.007.csv](sc-assembly-callers-20261012T020615Z.007.csv), [sc-assembly-callers-20261012T020615Z.008.csv](sc-assembly-callers-20261012T020615Z.008.csv), [sc-assembly-callers-20261012T020615Z.009.csv](sc-assembly-callers-20261012T020615Z.009.csv), [sc-assembly-callers-20261012T020615Z.010.csv](sc-assembly-callers-20261012T020615Z.010.csv), [sc-assembly-callers-20261012T020615Z.011.csv](sc-assembly-callers-20261012T020615Z.011.csv), [sc-assembly-callers-20261012T020615Z.012.csv](sc-assembly-callers-20261012T020615Z.012.csv).
