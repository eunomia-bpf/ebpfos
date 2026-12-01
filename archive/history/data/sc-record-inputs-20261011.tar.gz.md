# sc-record-inputs-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-record-inputs-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/RECORD-INPUTS-20261011.md](../../archive/experiments/sc-static-calls/RECORD-INPUTS-20261011.md):

> Key CSV. Raw:
> `results/sc-record-inputs-20261011.tar.gz` (paired C++ queries, captured sources,
> commands, compiler controls, first failed mutation assertion and final checks).
> Canonical IR/BTF are read in place; no image batch, closure fixture or KVM run.

Recorded command/input/tool observations:

- `sc-record-inputs-20261011/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `sc-record-inputs-20261011/build-artifacts/frozen-static-controls/__SCK__open-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-record-inputs-20261011/bindings-frozen.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-record-inputs-20261011/frozen-static-controls/lowered.bc -disable-output
- `sc-record-inputs-20261011/build-artifacts/frozen-static-controls/__SCK__sample-rejection.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/sc-record-inputs-20261011/bindings-frozen.so -passes=ebpfos-static-call-bind,verify /workspaces/repository/.build/sc-record-inputs-20261011/frozen-static-controls/lowered.bc -disable-output

Observed results (source statements, including failed attempts):

- `sc-record-inputs-20261011/delivery-after/docs/lessons/indirect-callx.md`: The [2026-10-03 I dispatch record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), Steps 1–3, predates the later SC diagnosis: twelve canonical first failures were already `callx`. Dispatch removed them, but Step 1 admitted none of those twelve; later target ABI packing exposed another ordering defect, repaired by dispatching before packing. The 999-root sets included 60,770 candidate edges and a maximum 1,368-member open signature. These were static candidates, not executed or proven reachable targets. Raw: `results/i-indirect-20261003/step{1,2,3}/`; native candidate routes were subsequently retired.
- `sc-record-inputs-20261011/delivery-after/docs/lessons/indirect-callx.md`: On October 4, [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader) retried seventy roots and emitted 64 after symbol-inventory repair. Every emitted retry had zero `callx` and undefined static-call trampoline imports, but only `special_mapping_close` admitted. Its `struct.vm_special_mapping:4` slot had zero candidates, and optimization removed its source indirect call. The 101-site inventory spans 67 owners and 27,219 candidate edges, including failed compilations; it does not count executed targets. The frozen 867-object compa
- `sc-record-inputs-20261011/callback-control-final.json`: Redirected private registration inputs retained; public inputs stay open; reduced actual positions preserved: pass
- `sc-record-inputs-20261011/callback-control-final.json`: Immutable array without BTF VAR: native element contract, both dispatch targets, source loads/comparisons and owners retained; mutable/erased inputs refused: pass
- `sc-record-inputs-20261011/checks.json`: control_counts.code_address_observations=1
- `sc-record-inputs-20261011/build-artifacts/static-controls/registration-registration_unknown_store-selection.log`: #9 0x00007a48baf7aceb llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-record-inputs-20261011/build-artifacts/static-controls/registration-registration_unknown_store.json`: update_site_count=3
- `sc-record-inputs-20261011/build-artifacts/static-controls/subobjects.json`: update_site_count=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,455 regular files and read 375 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-record-inputs-20261011/callback-control-final.json: JSON parsing failed; preserved diagnostic lines only
- sc-record-inputs-20261011/delivery-after/archive/experiments/sc-static-calls/record-inputs-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-record-inputs-20261011.tar.gz.001.csv](sc-record-inputs-20261011.tar.gz.001.csv), [sc-record-inputs-20261011.tar.gz.002.csv](sc-record-inputs-20261011.tar.gz.002.csv), [sc-record-inputs-20261011.tar.gz.003.csv](sc-record-inputs-20261011.tar.gz.003.csv), [sc-record-inputs-20261011.tar.gz.004.csv](sc-record-inputs-20261011.tar.gz.004.csv), [sc-record-inputs-20261011.tar.gz.005.csv](sc-record-inputs-20261011.tar.gz.005.csv), [sc-record-inputs-20261011.tar.gz.006.csv](sc-record-inputs-20261011.tar.gz.006.csv), [sc-record-inputs-20261011.tar.gz.007.csv](sc-record-inputs-20261011.tar.gz.007.csv), [sc-record-inputs-20261011.tar.gz.008.csv](sc-record-inputs-20261011.tar.gz.008.csv), [sc-record-inputs-20261011.tar.gz.009.csv](sc-record-inputs-20261011.tar.gz.009.csv), [sc-record-inputs-20261011.tar.gz.010.csv](sc-record-inputs-20261011.tar.gz.010.csv), [sc-record-inputs-20261011.tar.gz.011.csv](sc-record-inputs-20261011.tar.gz.011.csv), [sc-record-inputs-20261011.tar.gz.012.csv](sc-record-inputs-20261011.tar.gz.012.csv), [sc-record-inputs-20261011.tar.gz.013.csv](sc-record-inputs-20261011.tar.gz.013.csv), [sc-record-inputs-20261011.tar.gz.014.csv](sc-record-inputs-20261011.tar.gz.014.csv), [sc-record-inputs-20261011.tar.gz.015.csv](sc-record-inputs-20261011.tar.gz.015.csv), [sc-record-inputs-20261011.tar.gz.016.csv](sc-record-inputs-20261011.tar.gz.016.csv), [sc-record-inputs-20261011.tar.gz.017.csv](sc-record-inputs-20261011.tar.gz.017.csv), [sc-record-inputs-20261011.tar.gz.018.csv](sc-record-inputs-20261011.tar.gz.018.csv).
