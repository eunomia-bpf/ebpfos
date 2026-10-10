# lk-preempt-binding-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-preempt-binding-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/P/M3/V/S preemption binding handoff (2026-10-05):** native binding
> preserves the original storage section in `ebpfos.native.section`; machine
> preemption classification and linker scope inventory now consume that same
> C++ fact as GS lowering. This clears the complete 6dff `cut:_raw_read_lock`
> group's assembly failure without adding asm forms. The next failure is the
> preserved actual export contract refusal **`get_fs_type: unknown interface
> type version`**; no kernel-group object/admission/publication is claimed.
> Planned global/static 2/1, copies 5, duplication 1.67, scope joins 0. Earlier
> P attribution was incorrect: early native binding hid the section convention.
> Runtime snapshots carry the new header and retain old-revision compatibility.
> Real-asm early/late instruction equality and negative controls pass. Unchanged
> four-vCPU #108 stock KVM joins **1 split preemption pair**, loads **1 program /
> 3 fixture functions / global 1, static 2 / copies 3 / duplication 1.0**, passes
> **24 comparisons**, verification **517 us**, load wall **7,129,650 ns**.
> **Costs unmeasured / linked composed 0 / BusyBox gain 0**. R's independent
> original 6dff count remains 16 clean running of 994. General L1 import emission,
> full linked publication and shared-member placement measurement remain open.
> Raw `results/lk-preempt-binding-20261005.tar.gz`; completed own outputs archived
> and temporary builds removed. Deleted Python producers remain absent and unused.

Recorded command/input/tool observations:

- `lk-preempt-binding-20261005/control/commands.log`: COMMAND clang -g -O2 -emit-llvm -c /workspaces/repository/.build/lk-component-linker/scope-binding/control/source.c -o /workspaces/repository/.build/lk-component-linker/scope-binding/control/source.bc
- `lk-preempt-binding-20261005/control/commands.log`: COMMAND clang -g -O2 -c /workspaces/repository/.build/lk-component-linker/scope-binding/control/source.c -o /workspaces/repository/.build/lk-component-linker/scope-binding/control/image.o
- `lk-preempt-binding-20261005/control/commands.log`: COMMAND pahole -J /workspaces/repository/.build/lk-component-linker/scope-binding/control/image.o

Observed results (source statements, including failed attempts):

- `lk-preempt-binding-20261005/control/commands.log`: <inline asm>:1:2: error: invalid register/token name
- `lk-preempt-binding-20261005/control/commands.log`: error: couldn't allocate output register for constraint '{@cce}' at line 338
- `lk-preempt-binding-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `lk-preempt-binding-20261005/config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `lk-preempt-binding-20261005/config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `lk-preempt-binding-20261005.tar.gz:artifact-counts`: regular_files=134
- `lk-preempt-binding-20261005.tar.gz:artifact-counts`: member_bytes=294811
- `lk-preempt-binding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 134 regular files and read 96 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-preempt-binding-20261005/control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-preempt-binding-20261005/current-control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-preempt-binding-20261005/kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-preempt-binding-20261005.tar.gz.001.csv](lk-preempt-binding-20261005.tar.gz.001.csv).
