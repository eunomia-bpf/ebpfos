# lk-indirect-import-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-indirect-import-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S callback-contract handoff (2026-10-05):** C++ linking accepts
> resolved component candidates in a mixed callback inventory. The new call
> metadata `ebpfos.component.import.targets` contains `(symbol, contract)` nodes;
> it survives `globaldce` removal of unused declarations. I dispatch restores
> the pending typed declaration, marks the direct call `ebpfos.component.import`
> and leaves its section empty. Legacy bound/export maps cannot change the
> checked provider contract; runtime native-address selection, local members
> and counted native alternatives remain. Old linker refuses; old I redirects
> `b` to local `a` through its legacy map and produces six wrong results.
> 24 host comparisons, six counted native calls and real pending-ELF open
> refusal pass, along with ABI/address/BTF negatives and existing callback,
> collection/SCC/provider controls. Cache bytes and emitted prototypes unchanged.
> Canonical four-vCPU #24 admits **1 program / 4 fixture functions / global 4,
> static 0 / copies 4 / duplication 1.0 / scope joins 0 / verification 218 us**;
> syscall test-run fails **-524**, the `CONFIG_NET=n` stock stub. Identical ELF
> on unchanged #108 `CONFIG_NET=y` passes **24 CPU 0–3 comparisons / 253 us**.
> This late-provider object is an in-program oracle, not L1 binding. **Costs
> unmeasured / linked composed 0 / BusyBox gain 0**; R's separate array result
> stays **18/1,062**, while U's separate exact dd9 provider-static-copy round
> is **17/1,009**. General non-sleepable L1 import emission and full linked
> publication remain open. Raw `results/lk-indirect-import-20261005.tar.gz`,
> includ [context excerpt ends]

Recorded command/input/tool observations:

- `lk-indirect-import-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-cbs1l6_r/image.c -o /tmp/lk-collection-cbs1l6_r/image.o
- `lk-indirect-import-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-cbs1l6_r/image.o
- `lk-indirect-import-20261005/collection-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-cbs1l6_r/image.o --out /tmp/lk-collection-cbs1l6_r/types.json

Observed results (source statements, including failed attempts):

- `lk-indirect-import-20261005/host-test.log`: libbpf: failed to find BTF for extern 'b' [9] section: -2
- `lk-indirect-import-20261005/provider-controls/plan.json`: refused_bindings[0].reason=missing, ambiguous or mismatched BTF function type
- `lk-indirect-import-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-indirect-import-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-indirect-import-20261005.tar.gz:artifact-counts`: member_bytes=277491
- `lk-indirect-import-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=12
- `lk-indirect-import-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 112 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-indirect-import-20261005/execution-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-indirect-import-20261005/kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-indirect-import-20261005/first-kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-indirect-import-20261005/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-indirect-import-20261005.tar.gz.001.csv](lk-indirect-import-20261005.tar.gz.001.csv).
