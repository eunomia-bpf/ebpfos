# sc-caller-guards-20261011

Recorded 2026-10-10 from `results/sc-caller-guards-20261011`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is sc caller guards 20261011. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-caller-guards-20261011/controls-build-failed.log`: tools/componentizer/static_calls/test_object_types.cpp:4203:52: error: no member named 'eraseFromParent' in 'llvm::Value'
- `sc-caller-guards-20261011/controls-before.log`: Private caller path control failed: bounded small input direct=0 joined=0
- `sc-caller-guards-20261011/controls-build-failed.log`: 1 error generated.
- `sc-caller-guards-20261011/controls-before.log`: Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass
- `sc-caller-guards-20261011/indirect-tests.log`: Wrapped erased stores and assembly outputs retain native callback formals, literal code values and instruction displacements: pass
- `sc-caller-guards-20261011/indirect-tests.log`: Finite native pointer fields retain only common pointees; possibly poison frozen selectors, mixed/unaligned/scalar/unknown/overrun fields and seedless cycles refuse: pass
- `sc-caller-guards-20261011/indirect-tests.log`: subprocess.CalledProcessError: Command '['/tmp/sc-caller-guards-work/indirect-tests/object-types', '/tmp/sc-caller-guards-work/indirect-tests/fixture.bc', '/tmp/sc-caller-guards-work/indirect-tests/fixture.o']' returned non-zero exit status 1.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 70 regular files and read 21 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-caller-guards-20261011.001.csv](sc-caller-guards-20261011.001.csv).
