# p-machine-module-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-machine-module-20261002.tar.gz.header-audit.csv](p-machine-module-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-machine-module-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/module-machine/summary.md](../../../docs/history/retired-experiments/p-planner/module-machine/summary.md):

> U's root-directory + `lib/` + `kernel/locking/` cut retained 240 executable
> module-assembly sites in ten components. P decoded U's
> `results/u-imports-machine-ir-ref-37-20261002/module-assembly.tsv` with
> `tools/componentizer/plan/module_machine_frontier.py`. All 240 sites (48
> exact forms) are x86 `.static_call.text` trampolines: a relative `jmp` to a
> `__traceiter_*` function followed by the static-call UD signature. The
> defining `__SCT__tp_func_*` symbols have 73 direct references in remaining
> non-module IR, spanning 21 symbols. The other 167 sites have no detected
> direct reference; this does not prove they are unreachable. Raw classified
> sites and counts: `results/p-machine-module-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-machine-module-20261002.tar.gz.key-001.csv](p-machine-module-20261002.tar.gz.key-001.csv).
