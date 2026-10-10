# u-imports-multi-root-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-multi-root-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 36,642,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The out-of-cut `seq_file.o` provider also supplies `seq_putc` and
> `seq_write` to `proc_root`. Discovery now emits one multi-root bundle for
> all three selected callbacks and their `strlen` dependency. It verifies the
> combined IR has no undefined symbol, writable state, indirect call, or
> machine operation. All three closed-leaf rows point at that same bundle;
> their selection no longer depends on iteration order. The new bundle replay
> again gives `proc_root` 116 donor edges and the same state table. An in-cut
> `proc_mounts` replay still compiles its six sibling `seq_file.o` callbacks,
> with 15 resolved original imports, 55 donor edges, and the same state table.
> Raw bundles and focused replays: `results/u-imports-multi-root-20261002/`.

From [experiments/u-imports/P-RECURSIVE-LEAF.md](../../../experiments/u-imports/P-RECURSIVE-LEAF.md):

> Recorded raw evidence: `results/u-imports-recursive-leaves-20261002/`, `results/u-imports-multi-root-20261002/`, `results/u-imports-two-deps-20261002/promotions.tsv`, `results/u-imports-two-deps-20261002/coverage-reconciled.tsv`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 364 regular files and read 203 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-multi-root-20261002/closed-leaves.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/machine-c-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/provider-slices.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/donor-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-multi-root-20261002/proc-mounts-trial/components/fs/proc_namespace.c_proc_mounts_operations/koperations.tsv: no unambiguous named header; cells retained by position, column meanings need review

24 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-multi-root-20261002.tar.gz.key-001.csv](u-imports-multi-root-20261002.tar.gz.key-001.csv), [u-imports-multi-root-20261002.tar.gz.key-002.csv](u-imports-multi-root-20261002.tar.gz.key-002.csv), [u-imports-multi-root-20261002.tar.gz.key-003.csv](u-imports-multi-root-20261002.tar.gz.key-003.csv).
