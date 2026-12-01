# u-authority-paired-20261005.tar.gz

Recorded 2026-10-10 from `results/u-authority-paired-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The recipe now builds `split.cpp` from that same committed revision too.
> Previously an external splitter binary could omit indirect inventory imports
> that the pinned C++ authority tool would otherwise classify. On the same
> three-root matching-image cohort, the paired binaries were byte-identical to
> the separately tested ones, the authority and field tables matched byte for
> byte, and the result remained **51 candidates / 1 of 3 objects built**.
> `notifier_call_chain` and `filp_flush` still stop at an unavailable source-less
> target. Raw: `results/u-authority-paired-20261005/`. This is a host compiler
> check; no stock-verifier admission or composed execution was measured.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-authority-paired-20261005/round/outcomes.tsv`: counts.first_failure_stage.extract=2
- `u-authority-paired-20261005/round/outcomes.tsv`: counts.first_failure_stage.=1
- `u-authority-paired-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `u-authority-paired-20261005/config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `u-authority-paired-20261005/config.json`: steps[1].passes=ebpfos-indirect-dispatch,verify
- `u-authority-paired-20261005/round/whole-0.log`: indirect_candidates	tty_ldisc_failto	2898	2	struct.tty_ldisc_ops:2
- `u-authority-paired-20261005/round/whole-0.log`: indirect_candidates	input_pass_values	3577	121	type
- `u-authority-paired-20261005/round/whole-0.log`: indirect_candidates	input_pass_values	3578	121	type

The extract contains 194 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-authority-paired-20261005.tar.gz.001.csv](u-authority-paired-20261005.tar.gz.001.csv).
