# sc-descriptor-write-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-descriptor-write-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

This completed archive contains paired C++ source-effect queries over the requested canonical Linux functions and host controls. Decoded SIDT/SGDT retain their complete destination write spans; only complete data-only storage can exclude callback-field effects. Short, overlapping and unclassified destinations stay unresolved. The selected summaries change while assembly memory attributes remain unchanged. Initial snapshot/control build failures precede corrected passing outputs. The CSV preserves these observations and the explicit kvm_executed=false check. This attribution prerequisite closes neither the leading APIC/clock bindings nor a containing WK admission delta.

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/descriptor-write-effects.md](../../archive/experiments/sc-static-calls/descriptor-write-effects.md):

> Key CSV. Raw:
> `results/sc-descriptor-write-effects-20261010/`, compressed to the same-name
> `.tar.gz`: paired `flow-*.jsonl`, frozen sources, selected WK rows, commands,
> build/control logs, `check.py` and `checks.json`. LLVM 18.1.3 reads canonical
> IR/BTF in place. Initial snapshot/control build errors are retained separately
> from the corrected passing builds; no execution result follows from these checks.

Recorded command/input/tool observations:

- `sc-descriptor-write-effects-20261010/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `sc-descriptor-write-effects-20261010/object-control-build-first.log`: tools/componentizer/static_calls/test_object_types.cpp:24:5: error: 'auto' deduced as 'IntegerType' in declaration of 'word' and deduced as 'PointerType' in declaration of 'pointer'
- `sc-descriptor-write-effects-20261010/object-control-build-first.log`: tools/componentizer/static_calls/test_object_types.cpp:37:41: error: no member named 'getWithElementType' in 'llvm::Attribute'
- `sc-descriptor-write-effects-20261010/command.json`: reason=Memory-write attribution prerequisite for open bindings; original functions retain their own assembly barriers.
- `sc-descriptor-write-effects-20261010/command.json`: initial_build_errors[0]=baseline snapshot incorrectly resolved LLVM header includes as repository-local paths; corrected before comparison
- `sc-descriptor-write-effects-20261010/command.json`: initial_build_errors[1]=new source-span control used inconsistent auto declarators and a nonexistent Attribute::getWithElementType API; corrected to split declarations and Attribute::get(context,ElementType,type) before passing run
- `sc-descriptor-write-effects-20261010/wk-selected-rows.json`: [3].own_body_admitted=false
- `sc-descriptor-write-effects-20261010/wk-selected-rows.json`: [4].own_body_admitted=false
- `sc-descriptor-write-effects-20261010/wk-selected-rows.json`: [5].own_body_admitted=false

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 51 regular files and read 23 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-descriptor-write-effects-20261010.tar.gz.001.csv](sc-descriptor-write-effects-20261010.tar.gz.001.csv).

The published [experiment analysis](../../archive/experiments/sc-static-calls/descriptor-write-effects.md) and [experiment CSV](../../archive/experiments/sc-static-calls/descriptor-write-effects-20261010.csv) preserve the measured scope and earlier failures.
