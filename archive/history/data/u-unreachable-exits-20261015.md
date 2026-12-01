# u-unreachable-exits-20261015

Recorded 2026-10-10 from `results/u-unreachable-exits-20261015`. Run date 2026-10-15 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/unreachable-exits-20261015/analysis.md](../../archive/experiments/u-imports/unreachable-exits-20261015/analysis.md):

> Raw evidence is retained under `results/u-unreachable-exits-20261015/`:
> `scope-*` triplets, commands and serial output, both `fixture-*` guest archives,
> full before/after IR and disassembly, final compiler/test logs, actual native
> ID/flag table bytes, frozen compiler source and tools. The earlier source-only
> ownership inspection remains in `results/u-mandatory-native-inputs-20261015/`;
> it adds no KVM or admission claim. Both U build trees were removed after evidence commit `4ad86cd96` was
> pushed, freeing 57,548,856 file bytes; the final derived tools and source
> remain archived (retirement receipt). Raw outputs remain.
> Each committed CSV is below 1 MB.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-unreachable-exits-20261015/scope-2929-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-unreachable-exits-20261015/scope-2929-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-unreachable-exits-20261015/scope-2929-before.load.log.gz`: libbpf: failed to load object '/2929-before.o'
- `u-unreachable-exits-20261015/final-verdicts.json.gz`: [3].failed_subprogram=null
- `u-unreachable-exits-20261015/final-verdicts.json.gz`: [3].own_body_verdict=admitted
- `u-unreachable-exits-20261015/final-verdicts.json.gz`: [3].admitted=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 94 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-unreachable-exits-20261015/native-terminal-flags.json.gz: scalar [0].pairs_hex too large for a key-data record

CSV extracts: [u-unreachable-exits-20261015.001.csv](u-unreachable-exits-20261015.001.csv).
