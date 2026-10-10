# A case input and a snapshot produced the same output key

Case inputs and observed snapshots shared a flat naming scheme, producing
duplicate keys with different meanings. A strict reader refused them; another
reader overwrote the input, despite retaining unique final CSV headers.

## What happened

On 2026-10-10 [81edbafc](https://github.com/eunomia-bpf/ebpfos/commit/81edbafce69de7bb09b1d7f15fd296c1cc198a4c)
published the two runs below. The data correction was published in
[2824b61c](https://github.com/eunomia-bpf/ebpfos/commit/2824b61cff8e917f436f808eca759d1fe79bd69b),
then [b215bde3](https://github.com/eunomia-bpf/ebpfos/commit/b215bde3d912deefd2dbde7dc4c494b4244b58ee)
consolidated the duplicate lesson into this file.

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

## Root cause

The input name and the seed snapshot's prefixed `bytes` field collided in
one record. The original raw `first-duplicate-client.cpp.gz` print loop
retains both occurrences; the later writer uses `queued_chunk_bytes`.
The [field-schema table](../history/data/px1-pipe-ring-shrink-rejection-20261010a.field-schema.csv)
keeps case 0's input 1 and observed warmed bytes 4,096 independently.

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

## Options and trade-offs

These reporting choices are inferred from the [repair](../../experiments/proto/pipe-ring-shrink-rejection/analysis.md).
Last-value dictionary parsing is cheap and loses an input dimension. Refusing
duplicates detects the observed bug but leaves extraction incomplete. Keeping
ordered occurrences until the actual source schema assigns names costs small
reader effort and preserves both original values. Renaming the future writer
prevents recurrence; rerunning it checks that repair but cannot replace original
measurements. Separate input/snapshot records cost reporting changes and avoid
the shared namespace. Guessing meanings from equal-valued cases is unsupported.
These choices change no Linux semantics or stock acceptance and measure no
product performance. They fit [Design P4 and Measurement](../design.md) by
retaining the stated test inputs and real failure rather than inventing data.

## Decision and rule location

The [producer extractor](../../experiments/proto/pipe-ring-shrink-rejection/extract.py)
and adjacent CSV retain literal first-label normalization and the failed
diagnostic; the data assessment and field-schema CSV retain its own names.
[AGENTS.md Execution evidence](../../AGENTS.md) owns honest evidence and
publication before deletion. No duplicate lesson is restored and no new
compiler admission or repository-wide identity gate is introduced.

## Notice it early

Inspect ordered raw occurrences before constructing a dictionary. Compare
requested inputs with queued-byte and warmed-page relationships, including
a case whose colliding values differ. Keep original writer/rows, strict-reader
failure and corrected names; unique CSV headers alone cannot reveal a prior
overwrite. Distinguish repairing extraction from executing the repaired writer.

## Related lessons

[Headerless tables](headerless-result-tables.md),
[request words versus arguments](differential-request-words-versus-call-arguments.md),
[pipe shrink rollback](px1-pipe-shrink-rollback.md).
