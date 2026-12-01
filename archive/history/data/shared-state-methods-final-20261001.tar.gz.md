# shared-state-methods-final-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/shared-state-methods-final-20261001.tar.gz`. Run date 2026-10-01 (name); workstream SHARED; stored allocation 380,928 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/shared-state-methods/README.md](../../../docs/history/retired-experiments/shared-state-methods/README.md):

> Four-vCPU KVM result: `results/shared-state-methods-final-20261001/`.
> The guest reports Linux `7.1.8-00167-ga9f8be595b78-dirty`, and the image,
> config, BPF object and runner hashes are in `identity.txt`. Component A loads
> and changes 10 to 11. Component B fails at BPF_PROG_LOAD with `EBUSY` (16).
> The ordinary-program control loads both methods and changes 10 to 13. Raw
> loader output is in `console.log`; `summary.txt` contains the result lines.

Recorded command/input/tool observations:

- `shared-state-methods-final-20261001/console.log`: [    0.000000] Linux version 7.1.8-00167-ga9f8be595b78-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #53 SMP PREEMPT_DYNAMIC Thu Oct  1 19:56:49 UTC 2026

Observed results (source statements, including failed attempts):

- `shared-state-methods-final-20261001/summary.txt`: SHARED_STATE_RESULT first_load=pass first_run_value=11 second_load=reject second_errno=16
- `shared-state-methods-final-20261001/summary.txt`: SHARED_STATE_CONTROL ordinary_programs=2 shared_value=13
- `shared-state-methods-final-20261001/summary.txt`: qemu_status=1
- `shared-state-methods-final-20261001/console.log`: [    0.000000] Command line: console=ttyS0 panic=-1 kunit.enable=0
- `shared-state-methods-final-20261001/console.log`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `shared-state-methods-final-20261001/console.log`: SHARED_STATE_RESULT first_load=pass first_run_value=11 second_load=reject second_errno=16

The extract contains 21 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [shared-state-methods-final-20261001.tar.gz.key-001.csv](shared-state-methods-final-20261001.tar.gz.key-001.csv).
