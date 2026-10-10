# lk-provider-availability-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-provider-availability-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 2,486,272 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3/S available-provider handoff (2026-10-05):** C++
> `link --provider-components FILE` separates available export owners from M3's
> prospective manifest exports. Empty file preserves outside calls as native
> candidates requiring U's counted transition and normal authority; it does not
> change membership or authorize a native import. Selected bad/ambiguous
> contracts refuse without native fallback. Build/cohort/collection adapters
> forward the same file; actual represented imports still require matching
> provider objects. Real cut/dispatch controls count 12 native calls over six
> host comparisons, and actual ELF/BTF collection closure/order controls pass.
> Current dc7d planning: 992 functions, 324 unique / 242 ambiguous / 426 unassigned;
> default 5,221 bindings / 5,705 refusals / 13 cyclic SCCs. No available providers:
> 0 bindings / 30,112 native candidates / 0 component cycles, same membership;
> these are prospective counts, not admission or authority gains. Actual cached
> 6dff `cputime_adjust` component compiles in frozen R typed-export form but
> four-vCPU stock KVM rejects `R3 type=scalar expected=fp`, **1,236 us**. Identical
> ELF with either provider setting; planned global/static 1/0, duplication 1.0,
> scope joins 0. **Programs loaded 0 / admitted functions 0 / costs unmeasured /
> linked composed 0 / gain 0.** R's separate completed 6dff count stays **16 clean
> running / 19 bound of 994**. General L1 import emission/full linked publication
> and shared-member placement measurements remain open. Raw
> `results/lk-provider-availability-20261005.tar.gz`; completed own outputs removed.

Recorded command/input/tool observations:

- `lk-provider-availability-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-08r_3yc4/image.c -o /tmp/lk-collection-08r_3yc4/image.o
- `lk-provider-availability-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-08r_3yc4/image.o
- `lk-provider-availability-20261005/collection-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-08r_3yc4/image.o --out /tmp/lk-collection-08r_3yc4/types.json

Observed results (source statements, including failed attempts):

- `lk-provider-availability-20261005/cut-controls/return-abi.log`: component cut import ABI mismatch: foo
- `lk-provider-availability-20261005/controls/plan.json`: refused_bindings[0].reason=missing, ambiguous or mismatched BTF function type
- `lk-provider-availability-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-provider-availability-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-provider-availability-20261005/current-plan/plan.json`: ambiguous_members.put_ucounts[0]=struct:hlist_nulls_node
- `lk-provider-availability-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10
- `lk-provider-availability-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `lk-provider-availability-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 192 regular files and read 117 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-provider-availability-20261005/fixture-inputs/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-provider-availability-20261005.tar.gz.001.csv](lk-provider-availability-20261005.tar.gz.001.csv), [lk-provider-availability-20261005.tar.gz.002.csv](lk-provider-availability-20261005.tar.gz.002.csv), [lk-provider-availability-20261005.tar.gz.003.csv](lk-provider-availability-20261005.tar.gz.003.csv), [lk-provider-availability-20261005.tar.gz.004.csv](lk-provider-availability-20261005.tar.gz.004.csv), [lk-provider-availability-20261005.tar.gz.005.csv](lk-provider-availability-20261005.tar.gz.005.csv), [lk-provider-availability-20261005.tar.gz.006.csv](lk-provider-availability-20261005.tar.gz.006.csv), [lk-provider-availability-20261005.tar.gz.007.csv](lk-provider-availability-20261005.tar.gz.007.csv), [lk-provider-availability-20261005.tar.gz.008.csv](lk-provider-availability-20261005.tar.gz.008.csv), [lk-provider-availability-20261005.tar.gz.009.csv](lk-provider-availability-20261005.tar.gz.009.csv), [lk-provider-availability-20261005.tar.gz.010.csv](lk-provider-availability-20261005.tar.gz.010.csv), [lk-provider-availability-20261005.tar.gz.011.csv](lk-provider-availability-20261005.tar.gz.011.csv), [lk-provider-availability-20261005.tar.gz.012.csv](lk-provider-availability-20261005.tar.gz.012.csv), [lk-provider-availability-20261005.tar.gz.013.csv](lk-provider-availability-20261005.tar.gz.013.csv), [lk-provider-availability-20261005.tar.gz.014.csv](lk-provider-availability-20261005.tar.gz.014.csv), [lk-provider-availability-20261005.tar.gz.015.csv](lk-provider-availability-20261005.tar.gz.015.csv), [lk-provider-availability-20261005.tar.gz.016.csv](lk-provider-availability-20261005.tar.gz.016.csv), [lk-provider-availability-20261005.tar.gz.017.csv](lk-provider-availability-20261005.tar.gz.017.csv), [lk-provider-availability-20261005.tar.gz.018.csv](lk-provider-availability-20261005.tar.gz.018.csv), [lk-provider-availability-20261005.tar.gz.019.csv](lk-provider-availability-20261005.tar.gz.019.csv), [lk-provider-availability-20261005.tar.gz.020.csv](lk-provider-availability-20261005.tar.gz.020.csv), [lk-provider-availability-20261005.tar.gz.021.csv](lk-provider-availability-20261005.tar.gz.021.csv), [lk-provider-availability-20261005.tar.gz.022.csv](lk-provider-availability-20261005.tar.gz.022.csv), [lk-provider-availability-20261005.tar.gz.023.csv](lk-provider-availability-20261005.tar.gz.023.csv), [lk-provider-availability-20261005.tar.gz.024.csv](lk-provider-availability-20261005.tar.gz.024.csv), [lk-provider-availability-20261005.tar.gz.025.csv](lk-provider-availability-20261005.tar.gz.025.csv), [lk-provider-availability-20261005.tar.gz.026.csv](lk-provider-availability-20261005.tar.gz.026.csv), [lk-provider-availability-20261005.tar.gz.027.csv](lk-provider-availability-20261005.tar.gz.027.csv), [lk-provider-availability-20261005.tar.gz.028.csv](lk-provider-availability-20261005.tar.gz.028.csv), [lk-provider-availability-20261005.tar.gz.029.csv](lk-provider-availability-20261005.tar.gz.029.csv), [lk-provider-availability-20261005.tar.gz.030.csv](lk-provider-availability-20261005.tar.gz.030.csv), [lk-provider-availability-20261005.tar.gz.031.csv](lk-provider-availability-20261005.tar.gz.031.csv), [lk-provider-availability-20261005.tar.gz.032.csv](lk-provider-availability-20261005.tar.gz.032.csv), [lk-provider-availability-20261005.tar.gz.033.csv](lk-provider-availability-20261005.tar.gz.033.csv), [lk-provider-availability-20261005.tar.gz.034.csv](lk-provider-availability-20261005.tar.gz.034.csv), [lk-provider-availability-20261005.tar.gz.035.csv](lk-provider-availability-20261005.tar.gz.035.csv), [lk-provider-availability-20261005.tar.gz.036.csv](lk-provider-availability-20261005.tar.gz.036.csv), [lk-provider-availability-20261005.tar.gz.037.csv](lk-provider-availability-20261005.tar.gz.037.csv), [lk-provider-availability-20261005.tar.gz.038.csv](lk-provider-availability-20261005.tar.gz.038.csv), [lk-provider-availability-20261005.tar.gz.039.csv](lk-provider-availability-20261005.tar.gz.039.csv), [lk-provider-availability-20261005.tar.gz.040.csv](lk-provider-availability-20261005.tar.gz.040.csv), [lk-provider-availability-20261005.tar.gz.041.csv](lk-provider-availability-20261005.tar.gz.041.csv), [lk-provider-availability-20261005.tar.gz.042.csv](lk-provider-availability-20261005.tar.gz.042.csv), [lk-provider-availability-20261005.tar.gz.043.csv](lk-provider-availability-20261005.tar.gz.043.csv), [lk-provider-availability-20261005.tar.gz.044.csv](lk-provider-availability-20261005.tar.gz.044.csv), [lk-provider-availability-20261005.tar.gz.045.csv](lk-provider-availability-20261005.tar.gz.045.csv), [lk-provider-availability-20261005.tar.gz.046.csv](lk-provider-availability-20261005.tar.gz.046.csv), [lk-provider-availability-20261005.tar.gz.047.csv](lk-provider-availability-20261005.tar.gz.047.csv), [lk-provider-availability-20261005.tar.gz.048.csv](lk-provider-availability-20261005.tar.gz.048.csv), [lk-provider-availability-20261005.tar.gz.049.csv](lk-provider-availability-20261005.tar.gz.049.csv), [lk-provider-availability-20261005.tar.gz.050.csv](lk-provider-availability-20261005.tar.gz.050.csv), [lk-provider-availability-20261005.tar.gz.051.csv](lk-provider-availability-20261005.tar.gz.051.csv), [lk-provider-availability-20261005.tar.gz.052.csv](lk-provider-availability-20261005.tar.gz.052.csv), [lk-provider-availability-20261005.tar.gz.053.csv](lk-provider-availability-20261005.tar.gz.053.csv), [lk-provider-availability-20261005.tar.gz.054.csv](lk-provider-availability-20261005.tar.gz.054.csv), [lk-provider-availability-20261005.tar.gz.055.csv](lk-provider-availability-20261005.tar.gz.055.csv), [lk-provider-availability-20261005.tar.gz.056.csv](lk-provider-availability-20261005.tar.gz.056.csv), [lk-provider-availability-20261005.tar.gz.057.csv](lk-provider-availability-20261005.tar.gz.057.csv), [lk-provider-availability-20261005.tar.gz.058.csv](lk-provider-availability-20261005.tar.gz.058.csv).
