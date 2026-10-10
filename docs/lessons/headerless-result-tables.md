# Some compiler result tables have no header row

Assuming that a historical CSV/TSV begins with named columns can turn its first data record into a schema. That loses a row from counts and can overwrite cells when the inferred names repeat, making the committed extract less complete than its raw evidence.

## What happened

On 2026-10-10 [49a899ed](https://github.com/eunomia-bpf/ebpfos/commit/49a899ed) recorded the first-row mistake and reader correction below. [11b72e0a](https://github.com/eunomia-bpf/ebpfos/commit/11b72e0a) records the 198-table/59-run audit snapshot. The [retained data index](../history/data/INDEX.md) links each run's analysis, extract and applicable header-audit CSV; this lane repeated no archive extraction or guest run.

During the October 10 data review, the extract from
`results/p-atomic8-20261002.tar.gz` represented the first row of
`whole-forms.tsv` as column names: `module_asm`, a base64 assembly field,
empty fields, `<module>`, `1` and `module`. The archive remains retained.
That is a data record, not a header. A `csv.DictReader` default lost one
record from the count; duplicate inferred names could also overwrite cells.

## Root cause

The data reader now counts the first record unless the initial row has
unambiguous, distinct named columns. Unnamed tables keep positional cells
and an explicit unresolved-schema note. Counts include all data records;
no verdict meaning is inferred from unnamed columns. Malformed row widths
are counted and retain the raw archive for review.

Earlier extracts were produced before this correction. Their first-record
fields and row counts must be audited; an already removed raw archive cannot
be described as available for a new read. Small tables with distinct inferred
keys can be reconstructed from those keys and saved rows. Duplicate keys
can lose information, so recovery limits must remain explicit. The data
index records those limits rather than turning incomplete evidence into a
complete result.

## Options and trade-offs

Declared table schemas are convenient for aggregation, but inferring them
from a filename or merely assuming a header is unsafe for historical output.
Positional retention is less convenient and preserves the actual cells. Reconstructing distinct first-row keys from saved small tables can recover records, but repeated keys cannot reconstruct cells already overwritten. Holding retained raw during the audit costs shared storage and permits full repair; already deleted archives cannot be promised for a new read. This changes reporting effort and completeness, rather than Linux semantics, stock acceptance or runtime performance, and fits [Design Measurement](../design.md).

## Decision and rule location
The report reader is [results-records.py](../../scripts/results-records.py).
The publication-before-deletion rule remains in
[AGENTS.md](../../AGENTS.md); LS owns the lesson index.

The initial audit corrected 198 confirmed headerless tables in 59 runs. In
38 of those runs, raw had already been removed after the earlier records were
pushed. Each affected analysis now links its header-audit CSV, distinguishes
restored first records from later inferred-key coordinates, and identifies
possible duplicate-key loss. Cleanup was held during this audit. These counts
refer to that audit snapshot, not a claim that every later table was reviewed.

## Notice it early

Inspect the first record before choosing named or positional parsing. Assembly encodings, module names, empty repeated cells and numeric values in the supposed header warrant schema review. Compare raw row counts and first-row values with the extract, and retain explicit malformed-width and recovery limits rather than guessing verdict meanings from positional columns.

## Related lessons

[Streaming archive adapters](streaming-tar-text-wrapper.md), [bounded log extracts](bounded-log-previews.md), [CSV publication format](csv-writer-git-whitespace.md), [evidence count versus validation](recursive-evidence-count-versus-direct-validation.md).

The retained `i-array-unified-20261005` tables also showed two report-reader cases. Its 1,062-row outcome tables use `first_failure_stage`/`first_failure`, and build tables use `stage`/`reason`; selecting only exact `status`/`verdict` column names preserved aggregate categories but omitted their function pairs from those tables. These named columns are now selected together with function names. Its 33,371-row `native-identities.tsv` is headerless: the output loop in `072b381e:tools/componentizer/indirect/native_identity.cpp` writes symbol then hexadecimal address. This source-defined format is recorded as a retired native-route input inventory, not as an admission result or a mechanism to restore. Retained earlier records are reread with both corrections.
