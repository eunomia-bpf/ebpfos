# u-indirect-authority-20261005.tar.gz

Recorded 2026-10-10 from `results/u-indirect-authority-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 126,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> On three matching-image BusyBox roots, the provisional C++ authority report
> grew from **2 to 51 import candidates**. Both versions built **1/3 objects**:
> `rw_verify_area` built, while `notifier_call_chain` and `filp_flush` stopped
> at an unavailable source-less target after the authoritative cut. The new
> first unavailable target is `arch_bpf_timed_may_goto`. Raw before/after:
> `results/u-indirect-authority-20261005/{round-before,round-final}/`.
> This closes a manifest omission; it does not establish a compilation or
> admission gain. The latest full unified checkpoint remains 369 built, with
> stock admission and composed execution unmeasured.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-indirect-authority-20261005/round-before/outcomes.tsv`: counts.first_failure_stage.extract=2
- `u-indirect-authority-20261005/round-before/outcomes.tsv`: counts.first_failure_stage.=1
- `u-indirect-authority-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `u-indirect-authority-20261005/config.json`: steps[0].passes=ebpfos-indirect-dispatch,verify
- `u-indirect-authority-20261005/config.json`: steps[1].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,verify
- `u-indirect-authority-20261005/round/whole-0.log`: indirect_candidates	tty_ldisc_failto	2898	2	struct.tty_ldisc_ops:2
- `u-indirect-authority-20261005/round/whole-0.log`: indirect_candidates	input_pass_values	3577	121	type
- `u-indirect-authority-20261005/round/whole-0.log`: indirect_candidates	input_pass_values	3578	121	type

The extract contains 434 observation/field/table rows from 19 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 100 regular files and read 60 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-indirect-authority-20261005.tar.gz.001.csv](u-indirect-authority-20261005.tar.gz.001.csv).
