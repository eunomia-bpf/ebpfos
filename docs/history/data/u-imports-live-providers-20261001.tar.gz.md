# u-imports-live-providers-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-live-providers-20261001.tar.gz`. Run date 2026-10-01 (name); lane U; stored allocation 15,704,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Four objects still emit BPF ELF after the ramfs expansion. A real four-vCPU
> KVM guest (Linux `7.1.8-00168-g8d3607b8e544-dirty`, image SHA-256
> `94de0acf10766dd424c260c1ff353965a514fc514f98757d74854bcc47d2d680`)
> tried all four: two stop at
> missing external BTF, one at a missing program type, and one loads an object
> with no recognized program. **Zero programs reached the stock verifier; no
> component ran or took over.** Arena compat would provide isolation, not
> verification. Raw output: `results/u-imports-p-live-20261001/`,
> `results/u-imports-live-providers-20261001/`,
> `results/u-imports-auto-20261001/`,
> `results/u-imports-auto-frontier-20261001/`, and
> `results/u-imports-auto-kvm-20261001/guest.log`.
> The guest image was built after P's Clang IR snapshot; full layout parity
> between them was not re-established in this trial.

From [docs/history/retired-experiments/p-planner/koperations-frontier/summary.md](../../../docs/history/retired-experiments/p-planner/koperations-frontier/summary.md):

> `merged-asm-table.tsv` preserves the 688 original forms and appends the
> 780 new forms for the same strict generator and LLVM pass. The committed
> `classes.tsv` ranks classes; per-provider inventory logs are under
> `results/p-kop-20261001/transitive-frontier-round8/raw/`. Inputs are U's
> `results/u-imports-live-providers-20261001/provider-compile.tsv` and P's
> `experiments/p-planner/x86-asm-table-round7.tsv`. U's handoff is a current
> shared-checkout snapshot, not a committed provider contract yet.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 122 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-live-providers-20261001/providers.tsv: structured text exceeds the preview; full table extraction pending
- u-imports-live-providers-20261001/provider-compile.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [u-imports-live-providers-20261001.tar.gz.key-001.csv](u-imports-live-providers-20261001.tar.gz.key-001.csv).
