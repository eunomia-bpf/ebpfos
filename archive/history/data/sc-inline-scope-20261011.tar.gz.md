# sc-inline-scope-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-inline-scope-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/PRIVATE-INLINE-SCOPE-20261011.md](../../archive/experiments/sc-static-calls/PRIVATE-INLINE-SCOPE-20261011.md):

> Raw: `results/sc-inline-scope-20261011.tar.gz`; key data.
> C++ queries read canonical IR/BTF in place and materialize only the 29 WK
> compile-loss callers and their 17 named former dependencies. Both final
> queries verify their resulting modules. Their shared availability refusal
> leaves other unmaterialized callees separate; this is a bounded compiler
> comparison, not a whole-image compilation or proof of target-set closure.
> Thirty existing-suite compiler controls pass (8 record, 12 helper, 2 selector,
> 8 switch); the static-call and indirect-call suites pass. The unavailable-body
> control and final plugin build pass. First crashes, metadata-only retries and
> the actual InlineFunction backtrace remain in the archive.

Recorded command/input/tool observations:

- `sc-inline-scope-20261011/commands.md`: # Scoped compiler regression check, 2026-10-11
- `sc-inline-scope-20261011/commands.md`: Canonical inputs read in place:
- `sc-inline-scope-20261011/commands.md`: /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc

Observed results (source statements, including failed attempts):

- `sc-inline-scope-20261011/delivery-after/docs/lessons/eager-image-reading-for-selected-functions.md`: The host comparison linked actual one-, two- and five-body groups (`vdso_fault`, `initramfs_async_setup`, `vdso_setup`). Eager and lazy bitcode and call graphs matched byte for byte. Summed link times were 78.079460 and 50.545921 seconds; the final default binary also reproduced the five-body output. Six focused controls and seven existing data-alias controls passed, including imports, initialized function-pointer storage, debug prototypes, missing members and alias refusal. The initial detached build produced no usable binary, and a retry encountered its own preflight directory; both failures precede measured results and remain com
- `sc-inline-scope-20261011/delivery-after/docs/lessons/eager-image-reading-for-selected-functions.md`: The same repeated-read cost also affected WK's bounded unit extractor. The October 10 [two-shard comparison and 26,012-byte CSV](../history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md) extracts 64 actual functions from the active 141,487,868-byte prepared image in place: summed eager/lazy clocks are 93.759/44.156 seconds, with byte-identical units/manifests and approximately half the peak process RSS in each shard. Eight host fixtures cover roots, shard IDs, preparation/inventory, both alias routes, text and prepared callee contracts; separate readback matches 198 compressed/workspace payloads, including 192 unit files. This
- `sc-inline-scope-20261011/build-final.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-inline-scope-20261011/build.log`: In file included from /workspaces/repository/tools/componentizer/static_calls/pass.cpp:6:
- `sc-inline-scope-20261011/commands.md`: Product dependencies: clang++ -MM tools/componentizer/static_calls/pass.cpp -I/workspaces/repository/kernel/tools/lib $(llvm-config --cxxflags); normalized dependency audit finds only the owned specialize.h dirty and no foreign uncommitted compiler dependency.
- `sc-inline-scope-20261011/build-artifacts/static-controls/registration-registration_unknown_store-selection.log`: #9 0x00007af2716f948b llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-inline-scope-20261011/build-artifacts/static-controls/registration-registration_unknown_store.json`: update_site_count=3
- `sc-inline-scope-20261011/build-artifacts/static-controls/subobjects.json`: update_site_count=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,051 regular files and read 216 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-inline-scope-20261011/control-body.json: JSON parsing failed; preserved diagnostic lines only
- sc-inline-scope-20261011/control-final.json: JSON parsing failed; preserved diagnostic lines only
- sc-inline-scope-20261011/csv-before-normalization.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-inline-scope-20261011/csv-final.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-inline-scope-20261011/delivery-after/archive/experiments/sc-static-calls/private-inline-scope-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-inline-scope-20261011.tar.gz.001.csv](sc-inline-scope-20261011.tar.gz.001.csv), [sc-inline-scope-20261011.tar.gz.002.csv](sc-inline-scope-20261011.tar.gz.002.csv), [sc-inline-scope-20261011.tar.gz.003.csv](sc-inline-scope-20261011.tar.gz.003.csv), [sc-inline-scope-20261011.tar.gz.004.csv](sc-inline-scope-20261011.tar.gz.004.csv), [sc-inline-scope-20261011.tar.gz.005.csv](sc-inline-scope-20261011.tar.gz.005.csv), [sc-inline-scope-20261011.tar.gz.006.csv](sc-inline-scope-20261011.tar.gz.006.csv), [sc-inline-scope-20261011.tar.gz.007.csv](sc-inline-scope-20261011.tar.gz.007.csv), [sc-inline-scope-20261011.tar.gz.008.csv](sc-inline-scope-20261011.tar.gz.008.csv), [sc-inline-scope-20261011.tar.gz.009.csv](sc-inline-scope-20261011.tar.gz.009.csv).
