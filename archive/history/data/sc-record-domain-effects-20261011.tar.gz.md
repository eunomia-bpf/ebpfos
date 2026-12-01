# sc-record-domain-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-record-domain-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/RECORD-DOMAIN-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/RECORD-DOMAIN-EFFECTS-20261011.md):

> Key data. Raw
> `results/sc-record-domain-effects-20261011/`, compressed after publication to
> `results/sc-record-domain-effects-20261011.tar.gz`, retains the frozen compiler,
> paired six-body queries, logs, controls and hashes. Canonical IR/BTF are
> referenced in place; only these six bodies were materialized. No full batch
> or closure fixture was run. An ELF-BTF query is retained but discarded because
> that shared ELF differs from saved native BTF; the final pair uses `vmlinux.btf`.
> The new callback control initially lacked its added BTF FUNC lookup entry;
> its corrected setup retains the same source prototype and safety refusals.

Recorded command/input/tool observations:

- `sc-record-domain-effects-20261011/commands.txt`: Source snapshot: git archive 0bfd63b39ee962936a7a1cc2ce38a15a2b94cc58 tools/componentizer; pinned kernel/tools/lib/bpf headers kept in their relative layout.
- `sc-record-domain-effects-20261011/commands.txt`: Build query: clang++ -O1 query.cpp -Isource/kernel/tools/lib -o candidate-query $(llvm-config --cxxflags --ldflags --libs core analysis passes transformutils irreader mc mcparser x86) -l:libbpf.so.1 -lelf -lz
- `sc-record-domain-effects-20261011/commands.txt`: Build plugin: bash source/tools/componentizer/static_calls/build.sh bindings.so

Observed results (source statements, including failed attempts):

- `sc-record-domain-effects-20261011/commands.txt`: Earlier object-controls-final.log and object-controls-carriers.log fail the new control setup: the added BTF FUNC was not entered in its lookup index. Fixed setup updates that index; no prototype or compiler rule is relaxed.
- `sc-record-domain-effects-20261011/indirect-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-record-domain-effects-20261011/RECORD-DOMAIN-EFFECTS-20261011.md`: | Rule | Functions newly admitted | Differential test |
- `sc-record-domain-effects-20261011/RECORD-DOMAIN-EFFECTS-20261011.md`: | Exclude writes through a wrapping record index only when the complete native record and every retained enclosing domain contain data; preserve code-value transport | Pending WK; 14 false unresolved write effects removed in six CORE bodies (19 → 5): eight assembly accesses, six stores | Six source bodies LLVM-verified with identical IR; existing static/indirect suites and native-record boundary controls pass; no KVM |
- `sc-record-domain-effects-20261011/checks.json`: static-controls-published.log.pass_lines=11
- `sc-record-domain-effects-20261011/static-published/registration-registration_unknown_store-selection.log`: #9 0x00007c5b4cfffc5b llvm::detail::PassModel<llvm::Module, (anonymous namespace)::Bind, llvm::PreservedAnalyses, llvm::AnalysisManager<llvm::Module>>::run(llvm::Module&, llvm::AnalysisManager<llvm::Module>&) pass.cpp:0:0
- `sc-record-domain-effects-20261011/static-published/registration-registration_unknown_store.json`: update_site_count=3
- `sc-record-domain-effects-20261011/static-published/subobjects.json`: update_site_count=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2,075 regular files and read 523 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-record-domain-effects-20261011.tar.gz.001.csv](sc-record-domain-effects-20261011.tar.gz.001.csv), [sc-record-domain-effects-20261011.tar.gz.002.csv](sc-record-domain-effects-20261011.tar.gz.002.csv), [sc-record-domain-effects-20261011.tar.gz.003.csv](sc-record-domain-effects-20261011.tar.gz.003.csv), [sc-record-domain-effects-20261011.tar.gz.004.csv](sc-record-domain-effects-20261011.tar.gz.004.csv), [sc-record-domain-effects-20261011.tar.gz.005.csv](sc-record-domain-effects-20261011.tar.gz.005.csv), [sc-record-domain-effects-20261011.tar.gz.006.csv](sc-record-domain-effects-20261011.tar.gz.006.csv), [sc-record-domain-effects-20261011.tar.gz.007.csv](sc-record-domain-effects-20261011.tar.gz.007.csv), [sc-record-domain-effects-20261011.tar.gz.008.csv](sc-record-domain-effects-20261011.tar.gz.008.csv), [sc-record-domain-effects-20261011.tar.gz.009.csv](sc-record-domain-effects-20261011.tar.gz.009.csv), [sc-record-domain-effects-20261011.tar.gz.010.csv](sc-record-domain-effects-20261011.tar.gz.010.csv), [sc-record-domain-effects-20261011.tar.gz.011.csv](sc-record-domain-effects-20261011.tar.gz.011.csv), [sc-record-domain-effects-20261011.tar.gz.012.csv](sc-record-domain-effects-20261011.tar.gz.012.csv), [sc-record-domain-effects-20261011.tar.gz.013.csv](sc-record-domain-effects-20261011.tar.gz.013.csv), [sc-record-domain-effects-20261011.tar.gz.014.csv](sc-record-domain-effects-20261011.tar.gz.014.csv), [sc-record-domain-effects-20261011.tar.gz.015.csv](sc-record-domain-effects-20261011.tar.gz.015.csv), [sc-record-domain-effects-20261011.tar.gz.016.csv](sc-record-domain-effects-20261011.tar.gz.016.csv), [sc-record-domain-effects-20261011.tar.gz.017.csv](sc-record-domain-effects-20261011.tar.gz.017.csv), [sc-record-domain-effects-20261011.tar.gz.018.csv](sc-record-domain-effects-20261011.tar.gz.018.csv), [sc-record-domain-effects-20261011.tar.gz.019.csv](sc-record-domain-effects-20261011.tar.gz.019.csv), [sc-record-domain-effects-20261011.tar.gz.020.csv](sc-record-domain-effects-20261011.tar.gz.020.csv), [sc-record-domain-effects-20261011.tar.gz.021.csv](sc-record-domain-effects-20261011.tar.gz.021.csv), [sc-record-domain-effects-20261011.tar.gz.022.csv](sc-record-domain-effects-20261011.tar.gz.022.csv), [sc-record-domain-effects-20261011.tar.gz.023.csv](sc-record-domain-effects-20261011.tar.gz.023.csv), [sc-record-domain-effects-20261011.tar.gz.024.csv](sc-record-domain-effects-20261011.tar.gz.024.csv), [sc-record-domain-effects-20261011.tar.gz.025.csv](sc-record-domain-effects-20261011.tar.gz.025.csv), [sc-record-domain-effects-20261011.tar.gz.026.csv](sc-record-domain-effects-20261011.tar.gz.026.csv), [sc-record-domain-effects-20261011.tar.gz.027.csv](sc-record-domain-effects-20261011.tar.gz.027.csv).
