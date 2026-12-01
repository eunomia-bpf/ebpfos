# m2-sole-forms-20261002

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-sole-forms-20261002`. Run date 2026-10-02 (name); workstream M2; stored allocation 0 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/empty-asm-preflight.md](../../../experiments/m2-busybox-set/empty-asm-preflight.md):

> Raw compiler objects, complete guest log and coverage table:
> `results/m2-busybox-empty-asm-20261002/`; diagnostic no-preflight run:
> `results/m2-sole-forms-20261002/`. The latter points to
> `/tmp/ebpfos-m2-sole-forms-20261002`. Verifier admission is not live
> execution; arena compat isolation is not verification.

Recorded command/input/tool observations:

- Link target: `/tmp/ebpfos-m2-sole-forms-20261002` (target bytes were not followed).

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files available in this entry; link targets were not followed.

CSV extracts: [m2-sole-forms-20261002.key-001.csv](m2-sole-forms-20261002.key-001.csv).
