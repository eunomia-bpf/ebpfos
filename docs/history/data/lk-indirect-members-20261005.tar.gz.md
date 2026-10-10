# lk-indirect-members-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-indirect-members-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 65,536 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **U/I/R/M3/S typed member-dispatch handoff (2026-10-05):** LK no longer
> refuses genuine callback inventories solely because they name local members.
> Member ABIs/address records are checked; runtime pointer and full candidate set
> stay intact for I's existing typed dispatch. Static/explicit member bodies stay
> alive via cut retention until actual direct edges replace metadata-only edges.
> Native branches remain counted; cross-component indirect imports still require
> L1 lowering and refuse. Graph `compiled_indirect_candidate` and layout
> `reachability=candidate_upper_bound` distinguish pending placement from emitted
> bodies; the build summary carries `planned_reachability`. No ownership inferred.
> Real C++ producer controls pass 72 host comparisons, including six exactly
> counted native callbacks, stale-ABI/address refusals and unchanged caches.
> Four-vCPU KVM on existing stock #108: **3 simultaneous program loads / 3 unique
> fixture functions / 216 comparisons / duplication 1.0 / scope joins 0 /
> verification 720 us**. Preferred globals **3/0**, static controls **1/2** each.
> Raw-tracepoint type selection is diagnostic, with context-free entries and no
> native publication. Earlier retained #17 admits one but returns ENOTSUPP at
> test-run; raw failure retained, cumulative successful loads **4**.
> **Costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**.
> R's separate latest is **143/22/18 clean running of 991**; write_ibpb's 808
> unavailable-import roots remain U's assembly authority/compiler handoff.
> Recorded eight indirect cut units are no longer present, so no paired R
> comparison [context excerpt ends]

Recorded command/input/tool observations:

- `lk-indirect-members-20261005/collection-control/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-gbaxizl_/image.c -o /tmp/lk-collection-gbaxizl_/image.o
- `lk-indirect-members-20261005/collection-control/commands.log`: COMMAND pahole -J /tmp/lk-collection-gbaxizl_/image.o
- `lk-indirect-members-20261005/collection-control/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-gbaxizl_/image.o --out /tmp/lk-collection-gbaxizl_/types.json

Observed results (source statements, including failed attempts):

- `lk-indirect-members-20261005/collection-control/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-indirect-members-20261005/collection-control/commands.log`: actual linked import refused: foo: loading image BTF function type mismatch or unavailable
- `lk-indirect-members-20261005/collection-control/actual-cycle-plan.json`: summary.per_function_admitted=0
- `lk-indirect-members-20261005.tar.gz:artifact-counts`: member_bytes=321422
- `lk-indirect-members-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=16
- `lk-indirect-members-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 145 regular files and read 101 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-indirect-members-20261005/entry-unit-control/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-indirect-members-20261005.tar.gz.001.csv](lk-indirect-members-20261005.tar.gz.001.csv).
