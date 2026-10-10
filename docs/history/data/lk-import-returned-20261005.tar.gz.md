# lk-import-returned-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-import-returned-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S replacement-summary handoff (2026-10-05):** C++ linking clears
> inferred `returned` parameters when an import resolves to another component,
> including transitive member and call-site summaries. An actual identity-to-
> increment provider replacement retained six calls but returned the wrong
> comparison result before the fix; all six results now match. U's native cut
> already clears this fact; native-only summaries stay unchanged. The finalizer
> also reuses producer parameter variables from debug intrinsics/records rather
> than generating duplicate formal parameters that crash DWARF code generation.
> Full BTF prototypes, source caches and executable semantics stay visible.
> 30 before/after host comparisons and existing effect/ABI/linkage/collection
> controls pass. Unchanged four-vCPU #108 stock KVM loads **1 program / 4 fixture
> functions / global 4, static 0 / copies 4 / duplication 1.0 / scope joins 0**,
> passes **24 comparisons**, verification **255 us**, load wall **1,175,910 ns**.
> The fixture provider is linked after optimization as an in-program oracle,
> not an installed L1 binding. **Costs unmeasured / linked composed 0 / BusyBox
> gain 0**. R's separate completed dd9 count stays **16/1,009**; current canonical
> 990 has no composed run. Actual `get_fs_type` layout mismatch still refuses.
> General L1 import emission/full linked publication remain open. Raw
> `results/lk-import-returned-20261005.tar.gz`; own temporary outputs removed,
> results archived. No retired producer was restored or called.

Recorded command/input/tool observations:

- `lk-import-returned-20261005/duplicate-parameter-codegen-failure.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/import-returned/control/after-source-final.bc -o /workspaces/repository/results/lk-import-returned-20261005/control/after-source.o
- `lk-import-returned-20261005/private/commands.log`: COMMAND clang -O1 -g -emit-llvm -c /workspaces/repository/.build/lk-component-linker/import-returned/private/source.c -o /workspaces/repository/.build/lk-component-linker/import-returned/private/source.bc
- `lk-import-returned-20261005/private/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/r-6dff-route/compiler/lifter.so -passes=p-x86-lower,verify /workspaces/repository/.build/lk-component-linker/import-returned/private/source.bc -o /workspaces/repository/.build/lk-component-linker/import-returned/private/before.bc

Observed results (source statements, including failed attempts):

- `lk-import-returned-20261005/duplicate-parameter-codegen-failure.log`: RuntimeError: COMMAND llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/lk-component-linker/import-returned/control/after-source-final.bc -o /workspaces/repository/results/lk-import-returned-20261005/control/after-source.o
- `lk-import-returned-20261005/host-debug-setup-failure.log`: clang: error: unable to execute command: Segmentation fault (core dumped)
- `lk-import-returned-20261005/duplicate-parameter-codegen-failure.log`: LK_IMPORT_RETURNED_HOST_PASS 30 native/cut replacement and native-only comparisons
- `lk-import-returned-20261005/private/commands.log`: COMMAND opt -load-pass-plugin=/workspaces/repository/.build/r-6dff-route/compiler/lifter.so -passes=p-x86-lower,verify /workspaces/repository/.build/lk-component-linker/import-returned/private/source.bc -o /workspaces/repository/.build/lk-component-linker/import-returned/private/before.bc
- `lk-import-returned-20261005.tar.gz:artifact-counts`: member_bytes=276642
- `lk-import-returned-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=15
- `lk-import-returned-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 118 regular files and read 87 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-import-returned-20261005/kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-returned-20261005/current-only/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-returned-20261005/caller/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-returned-20261005/control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-import-returned-20261005.tar.gz.001.csv](lk-import-returned-20261005.tar.gz.001.csv).
