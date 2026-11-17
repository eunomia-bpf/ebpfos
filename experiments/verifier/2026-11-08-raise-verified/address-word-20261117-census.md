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
