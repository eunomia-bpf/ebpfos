# A case input and a snapshot produced the same output key

The first [occupied-pipe shrink run](../../experiments/proto/pipe-ring-shrink-rejection/analysis.md)
completed all 48 native KVM behavior checks, but each case emitted two
`seed_bytes` fields. The first described one queued file buffer's input
length (1, 7 or 4,096); the second described the warm seed snapshot's total
queued bytes (4,096 or 8,192). Turning those pairs directly into a dictionary
would silently replace the input dimension with a different measurement.

A strict host diagnostic returned 1 on row 0 with `ValueError: ambiguous CSV
keys`. Its original client, diagnostic source and exact failure output are
compressed under `results/px1-pipe-ring-shrink-rejection-20261010a/`.
The client repair changes only the input label to `queued_chunk_bytes`.
The corrected KVM run, `results/px1-pipe-ring-shrink-rejection-20261010b/`,
passes another 48 cases without duplicate labels.

The committed extractor also retains the first run's complete data. It
renames only the first literal label between `wrapped` and `path`, leaving
both original integer values intact, and marks those 48 records as repaired.
The adjacent CSV includes both runs and the failed diagnostic. A known
field-name repair can recover intact data without replacing measured values;
re-execution checks the repaired producer, but cannot stand in for the
original measurements.

Keep input names distinct from snapshot-stage names and check for duplicate
keys before constructing a record dictionary. That small reporting check
catches this observed overwrite risk; it is not a compiler admission rule,
image identity check or new provenance requirement. Separate typed records
could reduce name collisions at additional reporting effort. These choices
change neither Linux behavior nor verifier semantics. The executed native
controls establish no compiled migration or switching result.

[AGENTS.md](../../AGENTS.md) owns honest failures and execution evidence;
the [prototype analysis and CSV](../../experiments/proto/pipe-ring-shrink-rejection/analysis.md)
retain the 96 cases, exact label normalization and original failure separately.

The data-lane reader encountered the overwrite in its first published named extract of the original run: its dictionary retained warmed snapshot bytes but omitted a separate input-length column. Generic log extracts and compressed raw retained both original occurrences. The [corrected cases](../history/data/px1-pipe-ring-shrink-rejection-20261010a.cases.csv) name the first value `input_bytes_per_buffer` and retain `seed_bytes` for the warmed snapshot, while the producer's extractor uses `queued_chunk_bytes`. The [field schema](../history/data/px1-pipe-ring-shrink-rejection-20261010a.field-schema.csv) preserves both occurrences and meanings from the original writer. Independent queued-byte/warmed-page relationships confirm the recovered labels; no guest or numeric observation was changed. A unique final CSV header alone cannot detect input values already overwritten. [Original-run analysis](../history/data/px1-pipe-ring-shrink-rejection-20261010a.md), [related duplicated inferred headers](headerless-result-tables.md).
