# sc-core-null-span-screen-20261011.tar.gz

Recorded 2026-10-10 from `results/sc-core-null-span-screen-20261011.tar.gz`. Run date 2026-10-11 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/STATUS.md](../../archive/experiments/sc-static-calls/STATUS.md):

> The NULL-span screen reads only eight leading CORE writers from canonical IR:
> `rb_erase`, `dequeue_entities`, `shrink_folio_list`, `handle_mm_fault`,
> `update_cfs_rq_load_avg`, `pcpu_block_update`, `__perf_event_overflow`,
> `reclaim_list_global`. All eight NULL-bearing merge spans are in `rb_erase`;
> LLVM proves none non-null at the store. The proposed exclusion is withheld.
> Other caller/producer bodies remain unread, so scoped store classifications
> cannot replace WK's complete writer ledger. Key data;
> raw `results/sc-core-null-span-screen-20261011.tar.gz` retains the C++ query,
> outputs and failed early launch followed by the successful completed build/run.
> LLVM/Clang 18.1.3; canonical assets read in place, no full-image round or execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-core-null-span-screen-20261011/manifest.json`: pass.cpp=d97db74bb452c2d93d7ae58d5b48e141956be21e703402346eea915b645a3fae

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 10 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [sc-core-null-span-screen-20261011.tar.gz.001.csv](sc-core-null-span-screen-20261011.tar.gz.001.csv).
