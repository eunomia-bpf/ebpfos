# p-import-callable-generic-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-import-callable-generic-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 6,561,792 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-callable/summary.md](../../../docs/history/retired-experiments/p-planner/import-callable/summary.md):

> The harness now derives unique provider names from
> `experiments/p-planner/import-btf-checks.tsv` (or an explicitly supplied
> third-argument report). A rerun under
> `results/p-import-callable-generic-20261002/` produced the same seven live
> BTF IDs, load errors, verifier denials, and positive-control argument error.
> This removes the copied provider-name list from the guest loader; it does not
> change the independent-image limitation above.

Recorded command/input/tool observations:

- `p-import-callable-generic-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `p-import-callable-generic-20261002/guest.log`: calling kernel function __trace_set_current_state is not allowed
- `p-import-callable-generic-20261002/guest.log`: calling kernel function alloc_pages_noprof is not allowed
- `p-import-callable-generic-20261002/guest.log`: calling kernel function bio_endio is not allowed
- `p-import-callable-generic-20261002/guest.log`: calling kernel function capable is not allowed
- `p-import-callable-generic-20261002/qemu-exit-code.txt`: 1
- `p-import-callable-generic-20261002/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `p-import-callable-generic-20261002/guest.log`: [    0.660011] Kernel command line: console=ttyS0 init=/init panic=-1
- `p-import-callable-generic-20261002/guest.log`: processed 2 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-import-callable-generic-20261002/guest.log`: calling kernel function dev_lstats_read is not allowed
- `p-import-callable-generic-20261002/guest.log`: calling kernel function ether_setup is not allowed
- `p-import-callable-generic-20261002/guest.log`: calling kernel function kfree is not allowed
- `p-import-callable-generic-20261002/guest.log`: CALLABLE_SUMMARY attempted=7 missing=0 admitted=0 not_allowed=7 control_reached_args=1

The extract contains 23 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-import-callable-generic-20261002.tar.gz.key-001.csv](p-import-callable-generic-20261002.tar.gz.key-001.csv).
