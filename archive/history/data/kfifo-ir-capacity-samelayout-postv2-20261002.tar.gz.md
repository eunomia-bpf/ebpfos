# kfifo-ir-capacity-samelayout-postv2-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-samelayout-postv2-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 389,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> The old-to-new plan was then exercised with a pending wrapped queue at
> 32-byte capacity. `results/kfifo-ir-capacity-layout-migrate-20261002/`
> records two verifier-loaded programs, one generated migration, 44 calls
> and 24 map lookups; the replacement drained all sixteen pending elements
> in order. Its map value is 120 bytes and its generated descriptor binding
> uses the moved offsets. An old-to-new plan with the same field shapes but
> swapped `produced/consumed` reached the replacement program and failed its
> first read in `results/kfifo-ir-capacity-layout-migrate-swap-20261002/`.
> The original same-layout route passed again at
> `results/kfifo-ir-capacity-samelayout-postv2-20261002/`. The experiment
> uses sequential quiescence and a pointer-free copied value; it does not
> establish concurrent cutover, rollback or automatic semantic mapping.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-samelayout-postv2-20261002/sources.txt`: source_result=/workspaces/repository/results/kfifo-ir-capacity-dynamic-full-wrap-20261002
- `kfifo-ir-capacity-samelayout-postv2-20261002/sources.txt`: replacement_result=/workspaces/repository/results/kfifo-ir-capacity-dynamic-full-wrap-20261002
- `kfifo-ir-capacity-samelayout-postv2-20261002/summary.txt`: KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=3 migrations=2 calls=68 map_checks=38 sizes=2
- `kfifo-ir-capacity-samelayout-postv2-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-samelayout-postv2-20261002/summary.txt`: mapping_mode=correct
- `kfifo-ir-capacity-samelayout-postv2-20261002/console.log`: KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=3 migrations=2 calls=68 map_checks=38 sizes=2

The extract contains 71 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-samelayout-postv2-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-samelayout-postv2-20261002.tar.gz.key-001.csv).
