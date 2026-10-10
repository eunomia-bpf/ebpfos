# p-funcinfo-current-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-funcinfo-current-20261002.tar.gz.header-audit.csv](p-funcinfo-current-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-funcinfo-current-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 23,080,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/koperations-round-22/summary.md](../../../docs/history/retired-experiments/p-planner/koperations-round-22/summary.md):

> Raw build log, config, image, both guest logs, image-specific IDs, rebuilt
> object, command script, and disassembly comparison are under
> `results/p-funcinfo-current-20261002/`. The kernel build used an archived
> commit in `/tmp` to leave the shared checkout untouched. Arena compat
> isolation is not verification. Next generic work is a verifier-recognized
> entry-root contract; the synthetic null pointer correctly fails.

Recorded command/input/tool observations:

- `p-funcinfo-current-20261002/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026
- `p-funcinfo-current-20261002/inputs.txt`: compiler=Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-funcinfo-current-20261002/guest-rebound.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-funcinfo-current-20261002/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-funcinfo-current-20261002/build.log`: CC      drivers/net/net_failover.o
- `p-funcinfo-current-20261002/guest-rebound.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-funcinfo-current-20261002/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `p-funcinfo-current-20261002/guest.log`: [    0.029004] Kernel command line: console=ttyS0 init=/init panic=-1
- `p-funcinfo-current-20261002/guest.log`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-funcinfo-current-20261002/guest.log`: LOAD_RESULT -2
- `p-funcinfo-current-20261002/build.log`: CC      block/blk-timeout.o
- `p-funcinfo-current-20261002/guest-rebound.log`: [    0.028724] Kernel command line: console=ttyS0 init=/init panic=-1
- `p-funcinfo-current-20261002/guest-rebound.log`: processed 12 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `p-funcinfo-current-20261002/guest-rebound.log`: LOAD_RESULT -13
- `p-funcinfo-current-20261002/outcome.txt`: old object on new image: KOperation ID 61322 unregistered, processed 0 insns; no admission.
- `p-funcinfo-current-20261002/outcome.txt`: rebound object on new image: func_info accepted; R1 invalid mem access scalar at instruction 80; processed 12 insns; no admission or execution.

The extract contains 45 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-funcinfo-current-20261002.tar.gz.key-001.csv](p-funcinfo-current-20261002.tar.gz.key-001.csv).
