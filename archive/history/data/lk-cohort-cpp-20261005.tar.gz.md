# lk-cohort-cpp-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cohort-cpp-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 815,104 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/M3/U/S cohort planner handoff (2026-10-05):** `cohort.py` no longer
> selects membership/groups in Python or invokes the retired route producer;
> it only orchestrates `link.cpp`. New `--cohort` accepts a function-set table
> with coverage explicitly unmeasured; `--coverage` retains measured census
> semantics. Real current 39fd manifest/BTF/trace: **981 functions / 323 unique /
> 242 ambiguous / 416 unassigned / 107 candidate components**; full-graph
> **5,221 binary-image-checked bindings / 5,705 preserved refusals / 13 cyclic
> SCC schedules**. These are plans, not registration/runtime success. Real
> adapter, contracts, actual cut and compiled-collection host controls pass;
> invalid reruns remove stale successes. **Programs loaded 0 / admitted 0 /
> costs unmeasured / linked composed 0 / gain 0**; no KVM claimed. R's separate
> c775 result remains **16 clean running / 19 bound of 1,009**. Global/static,
> scope joins and dynamic cost remain unmeasured in this plan; general L1 import
> emission/full linked publication remain open. See LK STATUS and
> `results/lk-cohort-cpp-20261005.tar.gz`. Deleted producers remain absent;
> existing own build reused and completed results compressed.

Recorded command/input/tool observations:

- `lk-cohort-cpp-20261005/build-command.txt`: sh tools/componentizer/component_link/build.sh .build/lk-component-linker/link
- `lk-cohort-cpp-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-zopfybj3/image.c -o /tmp/lk-collection-zopfybj3/image.o
- `lk-cohort-cpp-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-zopfybj3/image.o

Observed results (source statements, including failed attempts):

- `lk-cohort-cpp-20261005/adapter-controls/controls.log`: subprocess.CalledProcessError: Command '['/workspaces/repository/.build/lk-component-linker/link', '--manifest', '/tmp/lk-cohort-adapter-2287n769/manifest.json.gz', '--plan-out', '/tmp/lk-cohort-adapter-2287n769/adapter/plan.json', '--coverage', '/tmp/lk-cohort-adapter-2287n769/coverage.tsv']' returned non-zero exit status 1.
- `lk-cohort-cpp-20261005/collection-controls/commands.log`: actual linked import BTF function type mismatch: foo
- `lk-cohort-cpp-20261005/canonical.json`: count=981
- `lk-cohort-cpp-20261005/collection-controls/actual-cycle-plan.json`: summary.per_function_admitted=0
- `lk-cohort-cpp-20261005/summary.json`: coverage_status=not_measured
- `lk-cohort-cpp-20261005/summary.json`: admitted_functions=0
- `lk-cohort-cpp-20261005/summary.json`: composed_count=0

The extract contains 12,938 observation/field/table rows from 19 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 42 regular files and read 27 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cohort-cpp-20261005.tar.gz.001.csv](lk-cohort-cpp-20261005.tar.gz.001.csv), [lk-cohort-cpp-20261005.tar.gz.002.csv](lk-cohort-cpp-20261005.tar.gz.002.csv).
