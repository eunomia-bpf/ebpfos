# p-machine-typed-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-machine-typed-20261002.tar.gz.header-audit.csv](p-machine-typed-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-machine-typed-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/module-machine/typed-summary.md](../../../docs/history/retired-experiments/p-planner/module-machine/typed-summary.md):

> All 240 retained executable assembly sites in U's ten component candidates
> are 48 distinct `__SCT__tp_func_*` trampolines. Each symbol has one consistent
> LLVM function declaration across P's in-Kbuild inventory. Each declaration
> matches the coarse ABI shape of its initial `__traceiter_*` target in the same
> build's `vmlinux` BTF: **48/48 symbols, covering 240/240 sites**. Of these,
> 73 sites across 21 symbols have direct references in the retained non-module
> IR. Per-symbol declarations, BTF IDs, and counts are in the untracked raw
> report at `results/p-machine-typed-20261002/typed-symbols.tsv`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-machine-typed-20261002/typed-symbols.tsv`: counts.status.coarse_abi_match=48
- `p-machine-typed-20261002/typed-symbols.tsv`: outcomes[0].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: outcomes[1].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: outcomes[2].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: outcomes[3].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: outcomes[4].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: small_rows[42].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: small_rows[43].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: small_rows[44].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: small_rows[45].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: small_rows[46].status=coarse_abi_match
- `p-machine-typed-20261002/typed-symbols.tsv`: small_rows[47].status=coarse_abi_match

The extract contains 2,265 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-machine-typed-20261002.tar.gz.key-001.csv](p-machine-typed-20261002.tar.gz.key-001.csv).
