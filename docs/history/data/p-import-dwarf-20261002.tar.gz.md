# p-import-dwarf-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 2 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive is retained for a complete reread. See [p-import-dwarf-20261002.tar.gz.header-audit.csv](p-import-dwarf-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/p-import-dwarf-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/import-dwarf/summary.md](../../../docs/history/retired-experiments/p-planner/import-dwarf/summary.md):

> The same in-Kbuild objects used for the four planner targets retain DWARF C
> prototypes for native handle imports. Comparing each consumer declaration with
> its provider definition yields **9/9 matching consumer/provider pairs** across
> the contract's 28 local-plus-combined import occurrences. This includes the
> `fs/splice.c` imports in pipe's combined closure. Return types, argument
> types, pointer pointee names and qualifiers agree; examples include
> `void (bio *)`, `void (net_device *, u64 *, u64 *)`, and
> `void (const void *)`. The provider BTF FUNC ABI shapes matched in the prior
> audit. Raw per-pair output: `results/p-import-dwarf-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-import-dwarf-20261002/fixture-result/import-dwarf-checks.tsv`: counts.status.c_prototype_mismatch=1
- `p-import-dwarf-20261002/fixture-result/import-dwarf-checks.tsv`: small_rows[0].status=c_prototype_mismatch
- `p-import-dwarf-20261002/fixture-imports.tsv`: counts.status.coarse_abi_match=1
- `p-import-dwarf-20261002/fixture-imports.tsv`: small_rows[0].status=coarse_abi_match
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: counts.btf_abi_status.coarse_abi_match=9
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: counts.status.c_prototype_match=9
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: small_rows[0].btf_abi_status=coarse_abi_match
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: small_rows[0].status=c_prototype_match
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: small_rows[8].btf_abi_status=coarse_abi_match
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: small_rows[8].status=c_prototype_match
- `p-import-dwarf-20261002/fixture-result/import-dwarf-checks.tsv`: counts.btf_abi_status.coarse_abi_match=1
- `p-import-dwarf-20261002/fixture-result/import-dwarf-checks.tsv`: small_rows[0].btf_abi_status=coarse_abi_match

The extract contains 146 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-import-dwarf-20261002.tar.gz.key-001.csv](p-import-dwarf-20261002.tar.gz.key-001.csv).
