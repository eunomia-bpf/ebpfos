# u-tagged-context-20261005.tar.gz

Recorded 2026-10-10 from `results/u-tagged-context-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 8,986,624 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md](../../archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md):

> The final-image table now emits **two raw-spinlock pairs and four kfunc IDs**,
> matching the generated definitions used for the instrumented image byte for
> byte. The image SHA-256 is
> `b52235807a62030c9f800fa9785af05dd21f60b30e9f4b75fbafd26e0a2e6cc1`.
> Host evidence, BTF records, build command and logs:
> `results/u-tagged-btf-fix-20261006.tar.gz`. The 981-root matching-image
> codegen and four-vCPU stock-KVM admission are running separately in
> `results/u-tagged-context-20261005/`; this step has **no measured admission
> or composition delta yet**. The latest completed U round remains 761
> compiled / 20 admitted / 17 clean running on the older 1,009-root dd9ff
> cohort, which is not a same-image control for this change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-tagged-context-20261005/authority-bootstrap/whole-0.log`: indirect_candidates	__traceiter_x86_fpu_xstate_check_failed	263	388	type
- `u-tagged-context-20261005/authority-bootstrap/whole-0.log`: indirect_candidates	__do_trace_x86_fpu_xstate_check_failed	277	740	static:__SCK__tp_func_x86_fpu_xstate_check_failed:type
- `u-tagged-context-20261005/native-identities.tsv`: rows=42298
- `u-tagged-context-20261005/native-declarations.json`: account_process_tick=declared
- `u-tagged-context-20261005/native-declarations.json`: account_system_time=declared
- `u-tagged-context-20261005/whole-0.log`: indirect_candidates	tty_ldisc_failto	2934	2	struct.tty_ldisc_ops:2
- `u-tagged-context-20261005/whole-0.log`: indirect_candidates	input_pass_values	3613	74	type
- `u-tagged-context-20261005/whole-0.log`: indirect_candidates	input_pass_values	3614	74	type

The extract contains 11,593 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 38 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-tagged-context-20261005.tar.gz.001.csv](u-tagged-context-20261005.tar.gz.001.csv), [u-tagged-context-20261005.tar.gz.002.csv](u-tagged-context-20261005.tar.gz.002.csv).
