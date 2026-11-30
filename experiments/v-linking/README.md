# Native-entry linkage and execution evidence

These studies relate prepared selections,bound entries,actual switching and observed invocation. Each stage has its own unit;an installed binding alone does not establish execution of every prepared function.

[The bpf-execution-20261027 run](bpf-execution-20261027/analysis.md) selects14,635historical entries through44,088native bindings. All4switches/restores and220,440decoded entry states complete;5foreground comparisons match. The workload has197assertions per foreground window and658background rounds. Traces observe1,153distinct source bodies,with1,149own-body entries across selections and13,374selections lacking retained entry evidence. These native/API controls add0Linux-source eBPF admissions. The named run,not a queue job number,is the table's identity.

Run one current real-KVM scope-contract control:

```sh
python3 -m pytest -n4 --guest --kernel-image /workspaces/store/trees/edit-loop-native/inputs/native.bzImage --guest-results results/default-scope-example runtime/tests/test_default_scope_compiler_kvm.py
```

The test requires its configured compiler/runtime and matching kernel inputs. Its finite receipt is separate from the historical14,635-selection cohort. Original raw output,controller binaries,launch recipes and source snapshots are under `results/v-bpf-execution-20261027/`. [The execution analysis](bpf-execution-20261027/analysis.md) preserves trace loss,scope and changed-input comparisons;these limits prevent treating trace coverage as complete invocation or normal-verifier coverage.
