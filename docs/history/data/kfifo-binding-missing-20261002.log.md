# kfifo-binding-missing-20261002.log

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-binding-missing-20261002.log`. Run date 2026-10-02 (name); lane KFIFO; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> In `results/kfifo-binding-data-20261002/`, the generated `data→data`
> binding passed the stock verifier and executed eight calls with six direct
> map checks in four-vCPU KVM. The same source methods handled state across
> calls and unsigned counter wraparound. In
> `results/kfifo-binding-source-20261002/`, the deliberately wrong
> `data→source` binding also loaded but the first write left the real FIFO
> data byte at zero; the oracle expected three and stopped the sequence.
> The missing-binding rejection is recorded in
> `results/kfifo-binding-missing-20261002.log`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-binding-missing-20261002.log.key-001.csv](kfifo-binding-missing-20261002.log.key-001.csv).
