# u-imports-two-deps-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-two-deps-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 23,511,040 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> With discovery widened to at most two direct C dependencies, three more
> same-build `seq_file.c` helpers close through `num_to_str` and `strlen`:
> `seq_put_decimal_ll`, `seq_put_decimal_ull`, and
> `seq_put_decimal_ull_width`. The checked multi-root bundle includes all
> three, `__seq_puts`, `seq_putc`, and `seq_write`; it has no unresolved
> symbol, writable state, indirect call, or machine operation. Seventeen
> parents were examined, using 16 provider names; four parents closed,
> including the earlier `__seq_puts` case. Raw:
> `results/u-imports-two-deps-20261002/promotions.tsv` and `bundles/`.

From [experiments/u-imports/P-RECURSIVE-LEAF.md](../../../experiments/u-imports/P-RECURSIVE-LEAF.md):

> Recorded raw evidence: `results/u-imports-recursive-leaves-20261002/`, `results/u-imports-multi-root-20261002/`, `results/u-imports-two-deps-20261002/promotions.tsv`, `results/u-imports-two-deps-20261002/coverage-reconciled.tsv`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 237 regular files and read 128 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-two-deps-20261002/closed-leaves.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/machine-c-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/provider-slices.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/donor-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-two-deps-20261002/proc-root-trial/components/fs/proc/root.c_proc_root_operations/koperations.tsv: no unambiguous named header; cells retained by position, column meanings need review

14 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-two-deps-20261002.tar.gz.key-001.csv](u-imports-two-deps-20261002.tar.gz.key-001.csv).
