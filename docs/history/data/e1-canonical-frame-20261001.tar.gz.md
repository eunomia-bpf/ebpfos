# e1-canonical-frame-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-canonical-frame-20261001.tar.gz`. Run date 2026-10-01 (name); lane E1; stored allocation 401,408 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> The effects-mode read/write entries now use the canonical 304-byte
> `ebpfos_component_call_frame` layout: they validate the method and lengths,
> read the requested byte count from the eight-byte input, translate the route's
> nonblocking flag, and return the operation status plus an eight-byte moved
> count. Static size/offset assertions match the native ABI. These entries
> still construct fresh synthetic pipe state on every call, so the change is
> ABI wiring rather than a semantic pipe implementation. Both effects-mode
> objects compile (`results/e1-canonical-frame-20261001/`), and the four
> diagnostic baseline objects still load on stock 7.1.8 in KVM
> (`results/e1-canonical-frame-stock-20261001/guest.log`).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-canonical-frame-20261001.tar.gz.key-001.csv](e1-canonical-frame-20261001.tar.gz.key-001.csv).
