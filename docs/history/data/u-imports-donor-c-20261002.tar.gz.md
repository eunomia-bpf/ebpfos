# u-imports-donor-c-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-donor-c-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 64,778,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The strict zero-undefined closure hides C providers whose next calls are
> donor-dependent. With `--allow-donor-frontier`, the same generator includes
> only state-free, machine-free, direct-call C slices while preserving their
> unresolved symbols as counted donor edges. Two of the 16 three-dependency
> parents qualify: `blkdev_issue_flush` closes through `bio_init` and
> `submit_bio_wait` but exposes five donor calls; `find_task_by_pid_ns` closes
> through `idr_find`, whose `radix_tree_lookup` call compiles in under the
> existing `lib` boundary. Both bundles pass LLVM assembly and have no retained
> writable state, inline assembly, module assembly, or indirect call. Raw
> bundles and frontier: `results/u-imports-donor-c-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 585 regular files and read 336 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/machine-c-roots.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/module-assembly.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/imports.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/provider-slices.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/donor-edges.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/frontier.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/koperations.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-imports-donor-c-20261002/fat-trial/components/fs/fat/file.c_fat_file_operations/state.tsv: no unambiguous named header; cells retained by position, column meanings need review

36 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-imports-donor-c-20261002.tar.gz.key-001.csv](u-imports-donor-c-20261002.tar.gz.key-001.csv), [u-imports-donor-c-20261002.tar.gz.key-002.csv](u-imports-donor-c-20261002.tar.gz.key-002.csv).
