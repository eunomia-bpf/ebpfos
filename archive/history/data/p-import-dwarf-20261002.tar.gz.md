# p-import-dwarf-20261002.tar.gz

Recorded 2026-10-10 from `results/p-import-dwarf-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/import-dwarf/summary.md](../../../docs/history/retired-archive/experiments/p-planner/import-dwarf/summary.md):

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
- `p-import-dwarf-20261002/fixture-imports.tsv`: rows=1
- `p-import-dwarf-20261002/fixture-imports.tsv`: counts.status.coarse_abi_match=1
- `p-import-dwarf-20261002/import-dwarf-checks.tsv`: rows=9
- `p-import-dwarf-20261002.tar.gz:artifact-counts`: regular_files=9
- `p-import-dwarf-20261002.tar.gz:artifact-counts`: member_bytes=7169
- `p-import-dwarf-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-import-dwarf-20261002.tar.gz.001.csv](p-import-dwarf-20261002.tar.gz.001.csv), [p-import-dwarf-20261002.tar.gz.header-audit.csv](p-import-dwarf-20261002.tar.gz.header-audit.csv).
