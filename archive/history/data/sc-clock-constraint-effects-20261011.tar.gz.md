# sc-clock-constraint-effects-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-clock-constraint-effects-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/CLOCK-CONSTRAINT-EFFECTS-20261011.md](../../archive/experiments/sc-static-calls/CLOCK-CONSTRAINT-EFFECTS-20261011.md):

> Counts and checks. Raw
> `results/sc-clock-constraint-effects-20261011/`, compressed after publication
> as `results/sc-clock-constraint-effects-20261011.tar.gz`, retains the frozen
> compiler, seven-body extract from WK's `111520` prepared input, paired queries,
> commands, hashes and compiler controls. Canonical BTF and the descriptor image
> are referenced in place. No whole-image batch or closure fixture was run.

Recorded command/input/tool observations:

- `sc-clock-constraint-effects-20261011/commands.txt`: Frozen source: git archive HEAD tools/componentizer (parent recorded); kernel/tools/lib/bpf/*.h only.
- `sc-clock-constraint-effects-20261011/commands.txt`: llvm-extract --func=set_normalized_timespec64 --func=ktime_get_ts64 --func=ktime_get_real_ts64 --func=ktime_get_raw_ts64 --func=ktime_get_real_ts64_mg --func=update_vsyscall --func=iter_div_u64_rem .build/wk-whole-kernel/20261011T111520Z/prepared/linked.bc -o clock.bc
- `sc-clock-constraint-effects-20261011/commands.txt`: Baseline/candidate query build: clang++ -O1 -I<snapshot> -I<snapshot>/kernel/tools/lib query.cpp -o <query> $(llvm-config --cxxflags --ldflags --libs core analysis passes transformutils mc mcparser x86) -l:libbpf.so.1 -lelf -lz

Observed results (source statements, including failed attempts):

- `sc-clock-constraint-effects-20261011/indirect-controls/argument_taken_fixture-bindings.json`: callback_refusals[0].reason=callback_prototype_mismatch
- `sc-clock-constraint-effects-20261011/indirect-controls.log`: {"bounded_private_writer_variants":15,"dispatch_lowered":false,"fields":2,"indexed_private_storage_variants":13,"mode":"mismatch","nominal_authority_unchanged":true,"overrun_refused":true,"prototype_refused":true,"raw_observer_refused":false,"targets":1,"unknown_input_refused":true}
- `sc-clock-constraint-effects-20261011/analysis.md`: | Rule | Functions newly admitted | Differential test |
- `sc-clock-constraint-effects-20261011/analysis.md`: | Decode operand-independent assembly through MC and retain every indirect operand's complete backend load/output-spill footprint | Pending WK; eight false writers removed in seven actual timekeeping bodies, including four sites in three CORE bodies | Seven bodies LLVM-verified with identical printed IR; 11 static/53 indirect compiler groups pass; no KVM |
- `sc-clock-constraint-effects-20261011/indirect-controls/argument_escape_fixture-bindings.json`: write_effects.unattributed_by_reason.opaque_indirect_memory_effect=5
- `sc-clock-constraint-effects-20261011/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/intrinsic-opcodes.tsv`: outcomes[4612].lowering_status=not_lowered
- `sc-clock-constraint-effects-20261011/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/intrinsic-opcodes.tsv`: outcomes[4613].lowering_status=not_lowered
- `sc-clock-constraint-effects-20261011/tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/intrinsic-opcodes.tsv`: outcomes[4614].lowering_status=not_lowered

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,210 regular files and read 200 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-clock-constraint-effects-20261011/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- sc-clock-constraint-effects-20261011/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-clock-constraint-effects-20261011.tar.gz.001.csv](sc-clock-constraint-effects-20261011.tar.gz.001.csv), [sc-clock-constraint-effects-20261011.tar.gz.002.csv](sc-clock-constraint-effects-20261011.tar.gz.002.csv), [sc-clock-constraint-effects-20261011.tar.gz.003.csv](sc-clock-constraint-effects-20261011.tar.gz.003.csv), [sc-clock-constraint-effects-20261011.tar.gz.004.csv](sc-clock-constraint-effects-20261011.tar.gz.004.csv), [sc-clock-constraint-effects-20261011.tar.gz.005.csv](sc-clock-constraint-effects-20261011.tar.gz.005.csv), [sc-clock-constraint-effects-20261011.tar.gz.006.csv](sc-clock-constraint-effects-20261011.tar.gz.006.csv), [sc-clock-constraint-effects-20261011.tar.gz.007.csv](sc-clock-constraint-effects-20261011.tar.gz.007.csv), [sc-clock-constraint-effects-20261011.tar.gz.008.csv](sc-clock-constraint-effects-20261011.tar.gz.008.csv), [sc-clock-constraint-effects-20261011.tar.gz.009.csv](sc-clock-constraint-effects-20261011.tar.gz.009.csv), [sc-clock-constraint-effects-20261011.tar.gz.010.csv](sc-clock-constraint-effects-20261011.tar.gz.010.csv), [sc-clock-constraint-effects-20261011.tar.gz.011.csv](sc-clock-constraint-effects-20261011.tar.gz.011.csv).
