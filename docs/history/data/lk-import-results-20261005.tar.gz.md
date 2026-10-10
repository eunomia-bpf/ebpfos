# lk-import-results-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-import-results-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 860,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S nullable-result handoff (2026-10-05):** component linking clears
> inferred return non-NULL/alignment/dereferenceable summaries before downstream
> optimization. Actual source and U-cut replacements kept eight calls but
> folded all NULL checks to zero. Removing only `nonnull` still fails after
> real leaf-only Attributor inference of `dereferenceable(8)`. The complete C++
> fix passes **56 before/after host comparisons**, native-only controls and
> unchanged caches/BTF; current-only replay passes 32. Existing returned/effect,
> collection/refusal and SCC controls pass; the test joins the host aggregate.
> Latest matching M3/canonical 636e plan: **990 cohort, 324 unique / 243 ambiguous /
> 423 unassigned, 107 candidates; 5,221 bindings / 5,705 refusals / 19,188 native
> candidates / 13 cyclic SCCs**. Image matching accepts all resolved contracts;
> step-scope spin-lock/unlock imports stay native candidates, not granted calls.
> Canonical four-vCPU #24 stock verifier rejects the pointer-return fixture's
> global `middle` (**83 us**); a static member retry exposes global `imported`
> (**85 us**). That pending import boundary correctly refuses a static retry.
> Planned policies 4/0 and 3/1 global/static, copies 4, duplication 1.0, scope
> joins 0. **Programs loaded 0 / admitted 0 / costs unmeasured / linked composed
> 0 / BusyBox gain 0**. R's newly completed separate array count is **18/1,062**,
> 21 bound, 2,739 calls and zero fallbacks; verified in its raw
> `results/r-unified-array-20261005.tar.gz`, on the preceding array pin. General
> non-sleepable L1 import emission/full linked publication remain [context excerpt ends]

Recorded command/input/tool observations:

- `lk-import-results-20261005/returned/commands.log`: COMMAND clang -g -O0 -Xclang -disable-O0-optnone -emit-llvm -c /workspaces/repository/.build/lk-component-linker/import-results/returned/source.c -o /workspaces/repository/.build/lk-component-linker/import-results/returned/raw.bc
- `lk-import-results-20261005/returned/commands.log`: COMMAND opt -passes=function(mem2reg),cgscc(function-attrs),verify /workspaces/repository/.build/lk-component-linker/import-results/returned/raw.bc -o /workspaces/repository/.build/lk-component-linker/import-results/returned/source.bc
- `lk-import-results-20261005/returned/commands.log`: COMMAND clang -g -O1 -emit-llvm -c /workspaces/repository/.build/lk-component-linker/import-results/returned/replacement.c -o /workspaces/repository/.build/lk-component-linker/import-results/returned/replacement.bc

Observed results (source statements, including failed attempts):

- `lk-import-results-20261005/cut-baseline-observation.log`: AssertionError: ('before-cut', [0, 0, 0, 0, 0, 0, 0, 0], 8)
- `lk-import-results-20261005/nonnull-only.log`: AssertionError: ('after-strong', [0, 0, 0, 0, 0, 0, 0, 0], 8)
- `lk-import-results-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-import-results-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-import-results-20261005/plan-controls.log`: LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation
- `lk-import-results-20261005.tar.gz:artifact-counts`: member_bytes=10711844
- `lk-import-results-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=14
- `lk-import-results-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 113 regular files and read 81 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-import-results-20261005/returned/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-results-20261005/kvm/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-results-20261005/current-only/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-import-results-20261005/control/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-import-results-20261005.tar.gz.001.csv](lk-import-results-20261005.tar.gz.001.csv), [lk-import-results-20261005.tar.gz.002.csv](lk-import-results-20261005.tar.gz.002.csv), [lk-import-results-20261005.tar.gz.003.csv](lk-import-results-20261005.tar.gz.003.csv), [lk-import-results-20261005.tar.gz.004.csv](lk-import-results-20261005.tar.gz.004.csv), [lk-import-results-20261005.tar.gz.005.csv](lk-import-results-20261005.tar.gz.005.csv), [lk-import-results-20261005.tar.gz.006.csv](lk-import-results-20261005.tar.gz.006.csv), [lk-import-results-20261005.tar.gz.007.csv](lk-import-results-20261005.tar.gz.007.csv), [lk-import-results-20261005.tar.gz.008.csv](lk-import-results-20261005.tar.gz.008.csv), [lk-import-results-20261005.tar.gz.009.csv](lk-import-results-20261005.tar.gz.009.csv).
