# Actual emitted source origins

Question: can all-copy attribution distinguish actual compiler-emitted bodies from an input row or a catalog membership guess?

The existing SourceBindings inline-scope walk now also records exact source identities for surviving function bodies and inline scopes. The existing census unit emits these observations in nonallocated `.BPF.source_origins` records after source-provider composition and dead-code elimination. The existing ELF section reader filters observations against functions actually emitted by the BPF backend; the census carries them in `entries.json`. Records retain missing instruction locations and missing source scopes explicitly. They introduce no BPF instructions, map, or ordinary-call work.

The existing packager control verifies the emitted root and an actual optimized inline body with file/line/source identity. Both existing binding-point host controls pass after the shared walk refactor. Existing `test_section_metadata_jit_link_and_execution` passes with real verifier/JIT export and native/JIT output parity using scoped Native7 and its existing exporter; the guests use 2 GiB sequentially. Raw evidence is `results/live-source-origins/`.

This is observed-origin evidence, not a complete-copy assertion. Baseline native holders, compiler-private standalone candidates, final entry bindings, and unresolved origin gaps must still join before a whole-definition live number is established. Source7's frozen compiler and the in-flight Native2 guest were not changed; these records apply to newly packaged inputs. No full-image replacement count is claimed.

Origin observations use one home: `entries[].scope_records[target].source_origins`. The existing functions.tsv scope column carries the same per-copy record into loader receipts; no separate origin transport or duplicate entry field is needed. The existing packager control verifies the actual serialized scope record equals the emitted observations (1 passed, 5.44 s). This transport does not assert that one target names every private or inline copy.
