# Some compiler result tables have no header row

During the October 10 data review, the extract from
`results/p-atomic8-20261002.tar.gz` represented the first row of
`whole-forms.tsv` as column names: `module_asm`, a base64 assembly field,
empty fields, `<module>`, `1` and `module`. The archive remains retained.
That is a data record, not a header. A `csv.DictReader` default lost one
record from the count; duplicate inferred names could also overwrite cells.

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

Declared table schemas are convenient for aggregation, but inferring them
from a filename or merely assuming a header is unsafe for historical output.
Positional retention is less convenient and preserves the actual cells.
The report reader is [results-records.py](../../scripts/results-records.py).
The publication-before-deletion rule remains in
[AGENTS.md](../../AGENTS.md); LS owns the lesson index.

The initial audit corrected 198 confirmed headerless tables in 59 runs. In
38 of those runs, raw had already been removed after the earlier records were
pushed. Each affected analysis now links its header-audit CSV, distinguishes
restored first records from later inferred-key coordinates, and identifies
possible duplicate-key loss. Cleanup was held during this audit. These counts
refer to that audit snapshot, not a claim that every later table was reviewed.
