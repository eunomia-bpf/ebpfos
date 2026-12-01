# v-btf-incomplete-20261005.tar.gz

Recorded 2026-10-10 from `results/v-btf-incomplete-20261005.tar.gz`. Run date 2026-10-05 (name); workstream V; stored allocation 145,485,824 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Compiler inputs remain the frozen base passes `f2e5abd4`, orchestrator
> `f0c2ba5e`, and publisher with the `.text` fix subsequently committed as
> `fbf1d53a`. The retained BTF pass is `46662a6d`. Candidate source, final plugin,
> forward-only plugin, emitted objects, tests, captured inputs and guest output
> are archived at `results/v-btf-incomplete-20261005.tar.gz`. The intermediate
> completion-only binary was not separately retained; its objects, compiler
> logs and guest output are retained. Removed generators were never restored
> or invoked; all 82 deleted paths remain absent.

Recorded command/input/tool observations:

- `results/v-btf-incomplete-20261005/completed/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-incomplete-20261005/completed/guests/3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `results/v-btf-incomplete-20261005/completed/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `results/v-btf-incomplete-20261005/completion-pipeline-tests.log`: FAIL: test_missing_nested_pointer_tag_reaches_export_btf (__main__.BTFRecipeTest.test_missing_nested_pointer_tag_reaches_export_btf) (tag='')
- `results/v-btf-incomplete-20261005/completion-pipeline-tests.log`: AssertionError: 0 != 1
- `results/v-btf-incomplete-20261005/completed-load.log`: completed 0 Counter({'a': 18, 'c': 17, 'b': 3, 'admitted': 2})
- `results/v-btf-incomplete-20261005/completed-load.log`: completed 1 Counter({'c': 39, 'a': 30, 'b': 6, 'admitted': 5})
- `results/v-btf-incomplete-20261005/completed-load.log`: completed 2 Counter({'a': 60, 'c': 46, 'b': 8, 'admitted': 6})
- `results/v-btf-incomplete-20261005/report-source/experiments/v-verifier/STATUS.md`: call behavior. U's section-convention pass owns the generic static-call-key
- `results/v-btf-incomplete-20261005/report-source/experiments/v-verifier/STATUS.md`: diagnostic: six report unbounded map-pointer arithmetic, six report an
- `results/v-btf-incomplete-20261005/report-source/experiments/v-verifier/STATUS.md`: infinite loop, nine report writes to read-only pointers, two report an

The extract contains 24,127 observation/field/table rows from 1425 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20,747 regular files and read 10,715 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [v-btf-incomplete-20261005.tar.gz.001.csv](v-btf-incomplete-20261005.tar.gz.001.csv), [v-btf-incomplete-20261005.tar.gz.002.csv](v-btf-incomplete-20261005.tar.gz.002.csv), [v-btf-incomplete-20261005.tar.gz.003.csv](v-btf-incomplete-20261005.tar.gz.003.csv).
