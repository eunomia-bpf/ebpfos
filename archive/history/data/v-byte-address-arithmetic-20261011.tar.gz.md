# v-byte-address-arithmetic-20261011.tar.gz

Recorded 2026-10-10 from `results/v-byte-address-arithmetic-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/BYTE-ADDRESS-ARITHMETIC-20261011.md](../../../experiments/v-verifier/BYTE-ADDRESS-ARITHMETIC-20261011.md):

> Raw `results/v-byte-address-arithmetic-20261011/` is compressed in
> `results/v-byte-address-arithmetic-20261011.tar.gz`: selected WK rows, compiler
> sources/commands, host diagnostics and guest logs. The retained initial name
> lookup loaded but executed zero eBPF cases; corrected emitted-name execution
> is separate. A failed LLVM AtomicStore negative uses atomic XOR in the test only.
> No whole-image round/load was launched. Acceptance awaits WK's containing run;
> the historical V repairs remain admitted and `is_x86_event`'s nullable use
> phase remains open, per the preceding WK readback.

Recorded command/input/tool observations:

- `v-byte-address-arithmetic-20261011/host/ir.log`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, retainedTypes: !4, globals: !20, splitDebugInlining: false, nameTableKind: None)
- `v-byte-address-arithmetic-20261011/host/ir.log`: !26 = !{!"Ubuntu clang version 18.1.3 (1ubuntu1)"}
- `v-byte-address-arithmetic-20261011/host/null-check.log`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/wk-whole-kernel/20261011T111520Z/subprograms.so -passes=ebpfos-component-subprograms,verify results/v-byte-address-arithmetic-20261011/host/null-typed.bc -disable-output

Observed results (source statements, including failed attempts):

- `v-byte-address-arithmetic-20261011/differential-run.log`: RuntimeError: bpf KVM did not complete; see raw serial
- `v-byte-address-arithmetic-20261011/wk-selected.json`: [0].failed_subprogram=null
- `v-byte-address-arithmetic-20261011/differential/bpf-kvm.log`: ADMITTED btf=13 functions=2 globals=12 instructions=63
- `v-byte-address-arithmetic-20261011/differential/stock-verifier.log`: processed 82 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
- `v-byte-address-arithmetic-20261011/host-atomic-store-attempt/image.log`: 3.	Running pass 'Function Pass Manager' on module 'results/v-byte-address-arithmetic-20261011/host/source.c'.
- `v-byte-address-arithmetic-20261011/host-atomic-store-attempt/image.log`: 4.	Running pass 'BPF DAG->DAG Pattern Instruction Selection' on function '@address_atomic'
- `v-byte-address-arithmetic-20261011/host-atomic-store-attempt/image.log`: clang-18: error: clang frontend command failed with exit code 70 (use -v to see invocation)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,689 regular files and read 151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-byte-address-arithmetic-20261011/source-candidate/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-byte-address-arithmetic-20261011/source-candidate/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-byte-address-arithmetic-20261011/source-baseline/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-byte-address-arithmetic-20261011/source-baseline/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-byte-address-arithmetic-20261011.tar.gz.001.csv](v-byte-address-arithmetic-20261011.tar.gz.001.csv), [v-byte-address-arithmetic-20261011.tar.gz.002.csv](v-byte-address-arithmetic-20261011.tar.gz.002.csv), [v-byte-address-arithmetic-20261011.tar.gz.003.csv](v-byte-address-arithmetic-20261011.tar.gz.003.csv), [v-byte-address-arithmetic-20261011.tar.gz.004.csv](v-byte-address-arithmetic-20261011.tar.gz.004.csv), [v-byte-address-arithmetic-20261011.tar.gz.005.csv](v-byte-address-arithmetic-20261011.tar.gz.005.csv).
