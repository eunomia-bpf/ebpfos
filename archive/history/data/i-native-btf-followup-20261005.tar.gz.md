# i-native-btf-followup-20261005.tar.gz

Recorded 2026-10-10 from `results/i-native-btf-followup-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 286,720 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md](../../../docs/history/toolchain-before-end-state/i-indirect-metadata/GLOBAL-VAR-BTF.md):

> Compact comparison, candidate inventory, actual VAR names, prototype logs and
> copies of both R guest consoles are in
> `results/i-native-btf-followup-20261005.tar.gz`. Own obsolete builds and
> extracted completed results are removed; disk use is about **79%**, with
> production pahole and one small active BTF diagnostic directory retained.
> No removed generator is restored or invoked; product-path Python/regex added
> or removed in this measurement step: **0 / 0**.

Recorded command/input/tool observations:

- `i-native-btf-followup-20261005/round/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 14:58:21 UTC 2026
- `i-native-btf-followup-20261005/round/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 14:58:21 UTC 2026

Observed results (source statements, including failed attempts):

- `i-native-btf-followup-20261005/comparison.json`: new_missing[0].first_failure_stage=resolve
- `i-native-btf-followup-20261005/comparison.json`: new_missing[0].first_failure=missing_extern_variable_btf
- `i-native-btf-followup-20261005/comparison.json`: new_missing[1].first_failure_stage=resolve
- `i-native-btf-followup-20261005/variable-coverage.json`: [50].new_failure=unavailable_native_import
- `i-native-btf-followup-20261005/variable-coverage.json`: [51].new_failure=missing_extern_variable_btf
- `i-native-btf-followup-20261005/variable-coverage.json`: [52].new_failure=

The extract contains 13,057 observation/field/table rows from 16 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-native-btf-followup-20261005.tar.gz.001.csv](i-native-btf-followup-20261005.tar.gz.001.csv), [i-native-btf-followup-20261005.tar.gz.002.csv](i-native-btf-followup-20261005.tar.gz.002.csv).
