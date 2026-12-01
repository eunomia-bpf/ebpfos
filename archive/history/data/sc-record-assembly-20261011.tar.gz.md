# sc-record-assembly-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-record-assembly-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/RECORD-ASSEMBLY-20261011.md](../../archive/experiments/sc-static-calls/RECORD-ASSEMBLY-20261011.md):

> The final plugin builds; static-call and indirect-call suites pass, including
> 31 compiler controls (9 record, 12 helper, 2 selector, 8 switch). The new record
> control checks the retained direct call and absence of imported assembly.
> Raw: `results/sc-record-assembly-20261011.tar.gz`; key data,
> including saved WK first failures and scope/rank rows. Latest completed WK
> remains 2,958 admitted / 2,737 closure-complete of 20,965. APIC and clock target
> sets retain their unknown source effects. WK alone supplies the next full run.

Recorded command/input/tool observations:

- `sc-record-assembly-20261011/commands.md`: # Scoped record/assembly comparison
- `sc-record-assembly-20261011/commands.md`: Canonical IR/BTF read in place: /workspaces/canonical/20261006-2d3e88d9f/{linked-ir.bc,vmlinux.btf}.
- `sc-record-assembly-20261011/commands.md`: Completed WK reports read in place: results/wk-20261010T222602Z/{summary.json.gz,functions.tsv.gz,compile.zip}.

Observed results (source statements, including failed attempts):

- `sc-record-assembly-20261011/commands.md`: Report readback corrections: assembly-requirements is a command JSON event followed by text diagnostics, not one JSON object; JSON whole-file read failed. Three selected callers are absent from the compiled-caller ranking, so an initial assertion of nine ranking entries failed. Final rows preserve those absences explicitly, rather than inventing ranks. No product or guest run followed those report parser errors.
- `sc-record-assembly-20261011/delivery-after/docs/lessons/indirect-callx.md`: The [2026-10-03 I dispatch record](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md), Steps 1–3, predates the later SC diagnosis: twelve canonical first failures were already `callx`. Dispatch removed them, but Step 1 admitted none of those twelve; later target ABI packing exposed another ordering defect, repaired by dispatching before packing. The 999-root sets included 60,770 candidate edges and a maximum 1,368-member open signature. These were static candidates, not executed or proven reachable targets. Raw: `results/i-indirect-20261003/step{1,2,3}/`; native candidate routes were subsequently retired.
- `sc-record-assembly-20261011/commands.md`: Completed WK reports read in place: results/wk-20261010T222602Z/{summary.json.gz,functions.tsv.gz,compile.zip}.
- `sc-record-assembly-20261011/build-artifacts/static-controls/registration-registration_unknown_store-selection.log`: #9 0x00007c37bdadc4fb llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-record-assembly-20261011/build-artifacts/static-controls/registration-registration_unknown_store.json`: update_site_count=3
- `sc-record-assembly-20261011/build-artifacts/static-controls/subobjects.json`: update_site_count=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,053 regular files and read 189 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-record-assembly-20261011/delivery-after/archive/experiments/sc-static-calls/record-assembly-20261011.csv: no unambiguous named header; cells retained by position, column meanings need review
- sc-record-assembly-20261011/wk-selected-functions.json: scalar [0].callees too large for a key-data record
- sc-record-assembly-20261011/wk-selected-functions.json: scalar [1].callees too large for a key-data record
- sc-record-assembly-20261011/wk-selected-functions.json: scalar [2].callees too large for a key-data record
- sc-record-assembly-20261011/wk-selected-functions.json: scalar [3].callees too large for a key-data record
- sc-record-assembly-20261011/wk-selected-functions.json: scalar [4].callees too large for a key-data record
- sc-record-assembly-20261011/wk-selected-functions.json: scalar [5].callees too large for a key-data record

CSV extracts: [sc-record-assembly-20261011.tar.gz.001.csv](sc-record-assembly-20261011.tar.gz.001.csv), [sc-record-assembly-20261011.tar.gz.002.csv](sc-record-assembly-20261011.tar.gz.002.csv), [sc-record-assembly-20261011.tar.gz.003.csv](sc-record-assembly-20261011.tar.gz.003.csv), [sc-record-assembly-20261011.tar.gz.004.csv](sc-record-assembly-20261011.tar.gz.004.csv), [sc-record-assembly-20261011.tar.gz.005.csv](sc-record-assembly-20261011.tar.gz.005.csv), [sc-record-assembly-20261011.tar.gz.006.csv](sc-record-assembly-20261011.tar.gz.006.csv), [sc-record-assembly-20261011.tar.gz.007.csv](sc-record-assembly-20261011.tar.gz.007.csv), [sc-record-assembly-20261011.tar.gz.008.csv](sc-record-assembly-20261011.tar.gz.008.csv), [sc-record-assembly-20261011.tar.gz.009.csv](sc-record-assembly-20261011.tar.gz.009.csv).
