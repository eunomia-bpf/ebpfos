# sc-effect-cache-20261013

Recorded 2026-10-10 from `results/sc-effect-cache-20261013`. Run date 2026-10-13 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/EFFECT-CACHE-20261013.md](../../archive/experiments/sc-static-calls/EFFECT-CACHE-20261013.md):

> Raw: `results/sc-effect-cache-20261013/` (compressed); key data.
> Frozen matched sources, commands and the initial test-setup failure remain.
> The next containing WK run must establish full-image preparation and admission.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-effect-cache-20261013/after-first-controls.log.gz`: after-controls: /workspaces/repository/.build/sc-effect-cache-20261013/after/tools/componentizer/indirect_calls/test_callback_values.cpp:655: void checkEffectCacheControls(const char *, const char *): Assertion `effects.assemblyEffects.count(call)==!bypassed' failed.
- `sc-effect-cache-20261013/before-first-controls.log.gz`: before-controls: /workspaces/repository/.build/sc-effect-cache-20261013/before/tools/componentizer/indirect_calls/test_callback_values.cpp:655: void checkEffectCacheControls(const char *, const char *): Assertion `effects.assemblyEffects.count(call)==!bypassed' failed.
- `sc-effect-cache-20261013/after-first-controls.log.gz`: {"kind":"lowered_memory_control","mode":"data-write","pass":true,"scoped_callback_write":false,"unknown_writes":false}
- `sc-effect-cache-20261013/after-first-controls.log.gz`: {"kind":"lowered_memory_control","mode":"data-read","pass":true,"scoped_callback_write":false,"unknown_writes":false}
- `sc-effect-cache-20261013/after-first-controls.log.gz`: {"kind":"lowered_memory_control","mode":"callback-write","pass":true,"scoped_callback_write":true,"unknown_writes":false}
- `sc-effect-cache-20261013/before-controls.log.gz`: {"kind":"readonly_koperation_control","mode":"source-neighbor","newly_closed_fields":0,"pass":true,"unknown_writes":true}
- `sc-effect-cache-20261013/before-controls.log.gz`: {"kind":"readonly_koperation_control","mode":"source-durable","newly_closed_fields":0,"pass":true,"unknown_writes":false}
- `sc-effect-cache-20261013/before-controls.log.gz`: {"kind":"readonly_koperation_control","mode":"source-bad-attribute","newly_closed_fields":0,"pass":true,"unknown_writes":true}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 18 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-effect-cache-20261013.001.csv](sc-effect-cache-20261013.001.csv).
