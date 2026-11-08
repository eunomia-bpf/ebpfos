# Exact scalar callback globals

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain typed initializers and store/atomic producers of escaped scalar callback globals; attribute complete writes to their exact slot | Pending WK; four unrelated field-writer effects removed, no closed set claimed | Three canonical bodies LLVM-verified; 46 native-record, 11 static-call and 50 indirect-suite pass groups (overlap); no KVM |

The paired C++ query materializes only `start_kernel`, `time_init` and
`retbleed_apply_mitigation` from canonical IR in place. Four identical stores
formerly affected every nominal callback field. They now belong to
`late_time_init` or `x86_return_thunk`, each with native prototype 823. Known
targets and writers are retained; both globals remain explicitly open.
Partial writes, overruns, weak definitions and unresolved producers retain
their barriers. The existing compiler control also checks that atomic writers
are published with open global bindings. Executable source stores are unchanged.

This resolves source effects on the leading clock/APIC path, not their remaining
unknown key updates or writers. Latest complete WK `052645` remains **2,948
own-body / 2,729 closure-complete**, zero losses; its combined compiler/loader/
guest movement is not credit to this rule. CORE/image priorities remain the
[clock and APIC hubs](PRIORITY.md). Acceptance awaits WK's next full run and a
separate native/eBPF differential test.

[Key CSV](scalar-callbacks-20261011.csv). Raw `results/sc-scalar-callbacks-20261011/`
is compressed after publication to `results/sc-scalar-callbacks-20261011.tar.gz`:
frozen source pair, query, paired JSON, commands, comparison and suite logs.
Foreign varargs/unit-reader edits were normalized between snapshots before the
final comparison. Initial query and filtered-clone build failures are retained;
they ran no guest. No canonical IR/BTF/image copy or whole-image batch.
