# Opcode and section residue table analysis

This directory contains the saved TSV tables used by the [parent analysis](../IDIOMS.md). Each filename retains its original cut or revision identity. This index describes those records; it adds no compiler, verifier or guest execution.

Rows retain an `opcode_or_section` class and its recorded `functions` count. These are per-table compiler classifications. The parent record supplies the closure scope and its limitations; this index does not turn a class count into an execution or admission result.

The table below gives the number of data rows and the smallest and largest recorded `functions` values. Ranges are existing TSV cell values, not sums across overlapping cuts. A dash denotes an empty table: no value is recorded there, and no zero-residue conclusion is inferred.

| Original table | Data rows | Smallest recorded value | Largest recorded value |
|---|---:|---:|---:|
| [0679b7746aae.tsv](0679b7746aae.tsv) | 17 | 1 | 33 |
| [0b21cf16-selected.tsv](0b21cf16-selected.tsv) | 15 | 1 | 33 |
| [0b21cf16c612.tsv](0b21cf16c612.tsv) | 0 | — | — |
| [0d1227e54ac8.tsv](0d1227e54ac8.tsv) | 15 | 1 | 32 |
| [1e4cc0c1758d.tsv](1e4cc0c1758d.tsv) | 15 | 1 | 33 |
| [26931561a73c.tsv](26931561a73c.tsv) | 18 | 1 | 302 |
| [2c5f6c7c46b3.tsv](2c5f6c7c46b3.tsv) | 22 | 1 | 256 |
| [317f586783a9.tsv](317f586783a9.tsv) | 0 | — | — |
| [3fab1c72ab8c.tsv](3fab1c72ab8c.tsv) | 15 | 1 | 33 |
| [418a1799934c.tsv](418a1799934c.tsv) | 0 | — | — |
| [46c4c954-selected.tsv](46c4c954-selected.tsv) | 15 | 1 | 32 |
| [46c4c9548535.tsv](46c4c9548535.tsv) | 15 | 1 | 32 |
| [49efde9add70.tsv](49efde9add70.tsv) | 21 | 1 | 275 |
| [4cc2a32269a2.tsv](4cc2a32269a2.tsv) | 15 | 1 | 33 |
| [52a3e325eea7.tsv](52a3e325eea7.tsv) | 22 | 1 | 256 |
| [63de711bfb5f.tsv](63de711bfb5f.tsv) | 15 | 1 | 33 |
| [74a0f8c9e3b2.tsv](74a0f8c9e3b2.tsv) | 22 | 1 | 255 |
| [7650a00e406d.tsv](7650a00e406d.tsv) | 17 | 1 | 303 |
| [83ce4df89cb2.tsv](83ce4df89cb2.tsv) | 22 | 1 | 255 |
| [9185fb2a113a.tsv](9185fb2a113a.tsv) | 22 | 1 | 156 |
| [96e37b4d4610.tsv](96e37b4d4610.tsv) | 0 | — | — |
| [9c9ef676f941.tsv](9c9ef676f941.tsv) | 17 | 1 | 33 |
| [9e3eed14da86.tsv](9e3eed14da86.tsv) | 17 | 1 | 33 |
| [a501c0287986.tsv](a501c0287986.tsv) | 15 | 1 | 33 |
| [abf46c7e3d80.tsv](abf46c7e3d80.tsv) | 0 | — | — |
| [ad788e7afd9a.tsv](ad788e7afd9a.tsv) | 22 | 1 | 256 |
| [af17ef5c0a74.tsv](af17ef5c0a74.tsv) | 22 | 1 | 256 |
| [b03cb7032e2a.tsv](b03cb7032e2a.tsv) | 18 | 1 | 302 |
| [b691a79765ff.tsv](b691a79765ff.tsv) | 18 | 1 | 302 |
| [c56afd5f8a95.tsv](c56afd5f8a95.tsv) | 21 | 1 | 262 |
| [c7172f31fc4a.tsv](c7172f31fc4a.tsv) | 20 | 1 | 262 |
| [c8bd1c71fb58.tsv](c8bd1c71fb58.tsv) | 22 | 1 | 255 |
| [cd66fbfe-selected.tsv](cd66fbfe-selected.tsv) | 16 | 1 | 33 |
| [cd66fbfe2fbc.tsv](cd66fbfe2fbc.tsv) | 15 | 1 | 33 |
| [ce07c858f5eb.tsv](ce07c858f5eb.tsv) | 18 | 1 | 302 |
| [d3a743d95928.tsv](d3a743d95928.tsv) | 16 | 1 | 304 |
| [ddf17dc8df06.tsv](ddf17dc8df06.tsv) | 22 | 1 | 256 |
| [eaeef4d0be00.tsv](eaeef4d0be00.tsv) | 16 | 1 | 304 |
| [f119bb670d1d.tsv](f119bb670d1d.tsv) | 21 | 1 | 262 |
| [fd4fd6325201.tsv](fd4fd6325201.tsv) | 0 | — | — |
| [fff43dcd34c9.tsv](fff43dcd34c9.tsv) | 17 | 1 | 303 |

Files may describe overlapping functions, different cuts or different compiler states. Their counts remain separate. Runtime settings for the individual cuts are not reconstructed by this table index. All original rows and labels remain in the linked TSVs.
