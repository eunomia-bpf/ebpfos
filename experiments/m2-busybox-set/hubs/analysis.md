# Shared-blocker table analysis

This directory contains the saved TSV tables used by the [parent analysis](../CORE.md). Each filename retains its original cut or revision identity. This index describes those records; it adds no compiler, verifier or guest execution.

Rows name a `blocking_callee` and its recorded `roots_blocked` count. The original `form_class`, `own_body` and `callee_only` attribution remains in each table. A shared dependency count ranks source blockers; it does not establish admission of those roots.

The table below gives the number of data rows and the smallest and largest recorded `roots_blocked` values. Ranges are existing TSV cell values, not sums across overlapping cuts. A dash denotes an empty table: no value is recorded there, and no zero-residue conclusion is inferred.

| Original table | Data rows | Smallest recorded value | Largest recorded value |
|---|---:|---:|---:|
| [0679b774-cut.tsv](0679b774-cut.tsv) | 94 | 1 | 1 |
| [0b21cf16-selected-cut.tsv](0b21cf16-selected-cut.tsv) | 91 | 1 | 1 |
| [0d1227e5-cut.tsv](0d1227e5-cut.tsv) | 89 | 1 | 1 |
| [1e4cc0c1-cut.tsv](1e4cc0c1-cut.tsv) | 90 | 1 | 1 |
| [26931561-closure.tsv](26931561-closure.tsv) | 119 | 1 | 236 |
| [3fab1c72-cut.tsv](3fab1c72-cut.tsv) | 90 | 1 | 1 |
| [46c4c954-cut.tsv](46c4c954-cut.tsv) | 89 | 1 | 1 |
| [46c4c954-selected-cut.tsv](46c4c954-selected-cut.tsv) | 88 | 1 | 1 |
| [7650a00e-closure.tsv](7650a00e-closure.tsv) | 117 | 1 | 237 |
| [9185fb2a113a.tsv](9185fb2a113a.tsv) | 79 | 1 | 144 |
| [b03cb703-closure.tsv](b03cb703-closure.tsv) | 119 | 1 | 236 |
| [b691a797-closure.tsv](b691a797-closure.tsv) | 119 | 1 | 236 |
| [c7172f31fc4a.tsv](c7172f31fc4a.tsv) | 75 | 1 | 245 |
| [cd66fbfe-cut.tsv](cd66fbfe-cut.tsv) | 90 | 1 | 1 |
| [cd66fbfe-selected-cut.tsv](cd66fbfe-selected-cut.tsv) | 92 | 1 | 1 |
| [d3a743d9-closure.tsv](d3a743d9-closure.tsv) | 114 | 1 | 237 |
| [eaeef4d0-closure.tsv](eaeef4d0-closure.tsv) | 114 | 1 | 237 |
| [fff43dcd-closure.tsv](fff43dcd-closure.tsv) | 117 | 1 | 237 |
| [fullfeatures-preflight.tsv](fullfeatures-preflight.tsv) | 74 | 1 | 245 |

Files may describe overlapping functions, different cuts or different compiler states. Their counts remain separate. Runtime settings for the individual cuts are not reconstructed by this table index. All original rows and labels remain in the linked TSVs.
