# i-native-identity-20261005.tar.gz

Recorded 2026-10-10 from `results/i-native-identity-20261005.tar.gz`. Run date 2026-10-05 (name); workstream I; stored allocation 17,960,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md):

> Rebuilding the 44 dispatch-link failures with R's frozen other passes gives
> **743 -> 766 compiled**, with **172 codegen / 65 entry / 11 extract / 2 lower**
> failures. All 44 link failures disappear; 21 reach later code-generation
> failures. The 743 prior object files are reused exactly. The final resolver
> also resolves three header-local identities absent from the initial trial;
> none is a symbol in the 44 affected units. Raw configuration, that audit,
> build tables, compiler logs and host-open audit are under
> `results/i-native-identity-20261005/`. The frozen recipe still has **88 host
> open failures** (81 missing/corrupt object BTF, six map relocations and one
> extern BTF error); **678/766** objects open. This recipe predates the later
> CU-root/map emission fixes; no object is repaired.

Recorded command/input/tool observations:

- `i-native-identity-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 09:53:14 UTC 2026
- `i-native-identity-20261005/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 09:53:14 UTC 2026
- `i-native-identity-20261005/cohort-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 09:53:14 UTC 2026

Observed results (source statements, including failed attempts):

- `i-native-identity-20261005/focused-unified-tests.log`: ..{"cohort": 2, "entry_ready": 1, "entry_failures": {"source_definition_missing": 1}, "built": null, "accepted": null, "loaded": null, "running": null, "compiled_calls": null, "fallbacks": null, "note": "Host LLVM entry diagnostic only; no BPF codegen or guest run."}
- `i-native-identity-20261005/composed/guest-wire.log`: COMPOSED_RESULT substituted=10 exercised=10 compiled_calls=637 fallbacks=0 first_divergence=-1 trace_calls=0 native_imports=0
- `i-native-identity-20261005/dispatch-tests.log`: PASS static call: live key changed target; installed set excludes unrelated same-type function; null faults
- `i-native-identity-20261005/dispatch-tests.log`: PASS extracted transitive static adapter: relay follows live target and propagates fault
- `i-native-identity-20261005/unified-tests.log`: self.assertIn('slot_result_not_u32_or_void', row['reason'])
- `i-native-identity-20261005/unified-tests.log`: AssertionError: 'slot_result_not_u32_or_void' not found in "LLVM ERROR: Could not load library '/workspaces/repository/.build/r-unified/lowering/route_slot.so': /workspaces/repository/.build/r-unified/lowering/route_slot.so: cannot open shared object file: No such file or directory"
- `i-native-identity-20261005/unified-tests.log`: FAILED (failures=5, errors=1, skipped=3)

The extract contains 54,267 observation/field/table rows from 834 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,182 regular files and read 1,516 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [i-native-identity-20261005.tar.gz.001.csv](i-native-identity-20261005.tar.gz.001.csv), [i-native-identity-20261005.tar.gz.002.csv](i-native-identity-20261005.tar.gz.002.csv), [i-native-identity-20261005.tar.gz.003.csv](i-native-identity-20261005.tar.gz.003.csv), [i-native-identity-20261005.tar.gz.004.csv](i-native-identity-20261005.tar.gz.004.csv), [i-native-identity-20261005.tar.gz.005.csv](i-native-identity-20261005.tar.gz.005.csv), [i-native-identity-20261005.tar.gz.006.csv](i-native-identity-20261005.tar.gz.006.csv), [i-native-identity-20261005.tar.gz.007.csv](i-native-identity-20261005.tar.gz.007.csv), [i-native-identity-20261005.tar.gz.008.csv](i-native-identity-20261005.tar.gz.008.csv), [i-native-identity-20261005.tar.gz.009.csv](i-native-identity-20261005.tar.gz.009.csv).
