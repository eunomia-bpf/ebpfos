# lk-cpp-packages-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-cpp-packages-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **M3/U/R/S:** manifest IR extraction remains the product handoff; selected-package
> mode only repairs the historical diagnostics, not native-context entry lowering,
> L1 publication or admission. Binary controls and the retained three-member VMA
> package check pass. Full old collection check stops at deleted package inputs;
> failure retained in `results/lk-cpp-packages-20261005/`. No new KVM/composed gain:
> retained 29 active / 32 cumulative programs, 30 admitted, 28 initially composed,
> 3 global / 11 static linked members, duplication 1.071, one scope pair joined /
> zero admitted; old 50–60 / 960–1,170 ns call-plus-helper medians. R gain zero.

Recorded command/input/tool observations:

- `lk-cpp-packages-20261005/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `lk-cpp-packages-20261005/compat-test-legacy-failure.log`: ModuleNotFoundError: No module named 'generate'
- `lk-cpp-packages-20261005/retained-single.json`: summary.per_function_admitted=0
- `lk-cpp-packages-20261005/packages-test.log`: LK_CPP_PACKAGES_HOST_PASS selected exports, private copies, SCCs, binary ELF/image ABI and status-layout refusals, Python orchestration
- `lk-cpp-packages-20261005/compat-test.log`: LK_CPP_PACKAGES_HOST_PASS selected exports, private copies, SCCs, binary ELF/image ABI and status-layout refusals, Python orchestration
- `lk-cpp-packages-20261005/plan-test.log`: LK_CPP_PLAN_HOST_PASS typed bindings, refusals, SCC order, members, counted-native separation
- `lk-cpp-packages-20261005/image-test.log`: LK_CPP_IMAGE_HOST_PASS binary BTF match, stale prototype/interface/shared layout and bool encoding refusals, IDs ignored

The extract contains 46 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [lk-cpp-packages-20261005.tar.gz.001.csv](lk-cpp-packages-20261005.tar.gz.001.csv).
