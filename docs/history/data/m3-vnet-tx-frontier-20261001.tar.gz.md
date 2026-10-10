# m3-vnet-tx-frontier-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-vnet-tx-frontier-20261001.tar.gz`. Run date 2026-10-01 (name); lane M3; stored allocation 552,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-lowering-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-lowering-summary.md):

> With the rule, the source closure reports `changed=1 unmapped=0`; LLVM IR
> shows the volatile load/store and `llc -march=bpf` emits an ELF object.
> Raw original and revised lowering, plugin build, IR and codegen:
> `results/m3-vnet-tx-frontier-20261001/`. This is a compiler check only;
> the non-sleepable import filter, stock-verifier load, live TX takeover,
> fault fallback and native return remain untested for this callback.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-vnet-tx-frontier-20261001.tar.gz.key-001.csv](m3-vnet-tx-frontier-20261001.tar.gz.key-001.csv).
