# kfifo-ir-capacity-layout-plan-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-layout-plan-20261002.tar.gz`. Run date 2026-10-02 (name); lane KFIFO; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> A replacement layout adds a leading `epoch` field, moving all existing
> fields by four bytes and changing the map value from 116 to 120 bytes.
> `results/kfifo-ir-capacity-dynamic-layout-v2-20261002/` independently
> passed the same 58-call KVM sequence using a newly generated descriptor
> binding for its moved offsets. The DWARF migration generator produced an
> old-to-new plan with eight field copies and `epoch=2` initialization in
> `results/kfifo-ir-capacity-layout-plan-20261002/`. The standalone v2 run
> does not by itself test migration of live state.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-layout-plan-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-layout-plan-20261002.tar.gz.key-001.csv).
