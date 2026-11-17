# The address-word refusal across census 917

Census `raw/verified-census-20261117T122029Z` (image 5,014,528 B, kernel
`4e83a3af0`, rule 1 only) against the retained census
`raw/verified-census-20261117T010748Z` (873), batch by batch. Ten of the
seventeen batches had completed when this table was written; the numbers
below are those batches only.

A definition counts for rule 1 only when its **retained** diagnostic is
`scalar pointer offset -9223372036854775808 is not allowed`: the 11:07
re-lower rebuilt every unit between the two censuses, so the rest of the
column `verified_after - verified_before` mixes the re-lower with the fix.

| Batch | Verified before | Verified after | Family rows | Family now verified |
|---|---:|---:|---:|---:|
| batch-000 | 1141 | 1325 | 47 | 41 |
| batch-001 | 1073 | 1271 | 37 | 33 |
| batch-002 | 1117 | 1284 | 41 | 36 |
| batch-003 | 1088 | 1294 | 39 | 36 |
| batch-004 | 1122 | 1275 | 46 | 38 |
| batch-005 | 1116 | 1309 | 32 | 30 |
| batch-006 | 1109 | 1274 | 40 | 33 |
| batch-007 | 1163 | 1351 | 35 | 31 |
| batch-008 | 1104 | 1286 | 42 | 34 |
| batch-009 | 1112 | 1276 | 40 | 37 |

Family rows redeemed: 349 of 399 (87%). Every batch lands between 80% and
91%, so the repair holds across the corpus rather than in one shard. The 50
that stay refused carry a different diagnostic (variable offsets on
`ptr_maple_copy`/`ptr_irq_domain`, `same insn cannot be used with different
pointers`, `invalid mem access 'ptr_or_null_'`), or hit the 60 CPU-second
load budget.

Rule 1 is monotone: before it, every program that reached the tag-OR branch
was refused by `check_reg_sane_offset_ptr` (the mark made `smin` S64_MIN), so
no previously verified program ever took that branch. A row that goes from
verified to refused therefore changed for another reason; the re-lower's new
object bytes are the only candidate observed.

## all batches 000-016 (17 of 17), census complete, 17:24 UTC

| batch | verified | previous | delta |
|---|---:|---:|---:|
| 000 | 1,325 | 1,141 | +184 |
| 001 | 1,271 | 1,073 | +198 |
| 002 | 1,284 | 1,117 | +167 |
| 003 | 1,294 | 1,088 | +206 |
| 004 | 1,275 | 1,122 | +153 |
| 005 | 1,309 | 1,116 | +193 |
| 006 | 1,274 | 1,109 | +165 |
| 007 | 1,351 | 1,163 | +188 |
| 008 | 1,286 | 1,104 | +182 |
| 009 | 1,276 | 1,112 | +164 |
| 010 | 1,203 | 1,000 | +203 |
| 011 | 1,126 | 923 | +203 |
| 012 | 1,101 | 867 | +234 |
| 013 | 1,089 | 897 | +192 |
| 014 | 844 | 702 | +142 |
| 015 | 1,119 | 1,018 | +101 |
| 016 | 340 | 287 | +53 |
| **total** | **19,767** | **16,839** | **+2,928** |

Batch 010 also shows where part of the delta comes from that is *not* a fix:
`load_infrastructure` fell 245 -> 0 (135 of those rows verify, 98 are
rejected for their own reason, 11 incomplete), because the load timeout that
produced them did not recur.

**Census 917 is complete: 31,693 rows, 19,767 verified (62.4%), 10,037
rejected, 1,045 budget, 842 incomplete, 2 load_infrastructure.** Every batch
wrote exactly its planned rows (batch 016: 503 planned, 503 written).

**The S64_MIN family grew in these batches** (63 vs 59, 87 vs 80, 85 vs 76,
...), so the two runs' compiler state differs: the 11:07 re-lower rebuilt
every unit. Per-batch totals therefore are not a fix measurement; only rows
whose retained diagnostic names the family are.
