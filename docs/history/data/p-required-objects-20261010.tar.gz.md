# p-required-objects-20261010.tar.gz

Recorded 2026-10-10 from `results/p-required-objects-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Required-object CSV cites
> `results/p-required-objects-20261010.tar.gz`
> (expanded run `results/p-required-objects-20261010/`). LLVM 18.1.3,
> retained MC compiler snapshot, canonical IR/BTF/features read in place.
> The old missing-archive behavior reproduces the explicit linked-only catalog
> and its 19 definitions; normal preparation restores 29 objects and ten more
> definitions, with none lost. Missing/empty archives now fail before replacing
> the catalog. Both MC overlays pass LLVM verification; no backend batch,
> stock load, KVM execution or new instruction rule. WK alone measures admission.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-required-objects-20261010/linked/report.json`: failure_clusters.REP MOVSB exception recovery requires its image descriptor=1
- `p-required-objects-20261010/linked/report.json`: failure_clusters.call requires a linked scalar C register ABI=3
- `p-required-objects-20261010/linked/report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .text offset 5260=1
- `p-required-objects-20261010/restored/report.json`: functions[119].decode_failure=
- `p-required-objects-20261010/restored/report.json`: functions[119].failure=no observed caller ABI
- `p-required-objects-20261010/restored/report.json`: functions[119].status=unavailable

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 58 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-required-objects-20261010.tar.gz.001.csv](p-required-objects-20261010.tar.gz.001.csv).
