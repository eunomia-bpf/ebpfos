# kfifo-ir-capacity-variable-esize-run-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-variable-esize-run-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 28,672 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> `variable_esize_probe.bpf.c` allows both byte sizes (16, 32) and both
> element widths (1, 2). The host-only run in
> `results/kfifo-ir-capacity-variable-esize-run-20261002/` found a 32-byte
> upper bound and a two-byte element-width upper bound at the original-C
> initializer call. The generated binding accepts `data[32]`; the same
> bound is extracted from the wrapper after header insertion. Removing the
> element-width guard makes the analysis reject an unbounded or zero width.
> The earlier constant-width analyzer had rejected the bounded fixture, so
> this step widens the static subset. That host-only step did not establish
> verifier loading or KVM execution for a variable-width lifecycle.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-variable-esize-run-20261002/summary.txt`: KFIFO_VARIABLE_ESIZE_IR_PASS byte_bound=32 element_bound=2 values=1,2 unbounded=rejected
- `kfifo-ir-capacity-variable-esize-run-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-variable-esize-run-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 77 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-variable-esize-run-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-variable-esize-run-20261002.tar.gz.key-001.csv).
