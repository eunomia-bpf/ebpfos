# Case5: published service-path and subsystem shares

The question is how much of the container service paths has a verified
definition. This report uses only existing census1502 results in the repository.
No image was built, switched or booted. No new verifier proof or performance
measurement is claimed.

The verdict input is the common publication
2026-11-18-06.csv and all its numbered pages. Its config names
raw/verified-census-20261118T211847Z, the frozen isolation census1502.
The source input is that publication's compilation-stage table and its pages.
These records belong to their original isolation image, not the image now
installed on either Workspace. Publisher result.json has no image byte/mtime
record, so this report does not invent one from current inputs.

The four retained service-path CSVs supply the historical reachable names.
Each name joins only one exact function in the published definition table.
No renamed or missing alias is guessed. Subsystems use the first two C-source
directory components below /ebpfos/source, or just one when the source is
directly in mm, lib, fs or kernel. Unknown source stays explicit. The grouping
does not change the common six measurement definitions.

| Retained service path | Matched definitions | Verified | Trusted | Unknown | Verified / matched | Unmatched names |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Read/write/fsync/mmap |2018|1292|597|129|64.0%|167|
| Copy-up |1527|974|463|90|63.8%|170|
| Lookup/permission |1226|785|377|64|64.0%|129|
| Union |2226|1446|640|140|65.0%|198|

Unknown verdicts remain in the matched denominator, and unmatched names are
separate. They are never relabelled verified. In the union, source was
available for every matched definition; all198 unmatched names remain in the
unknown-source group.

Selected union subsystems illustrate the gap; census1502-subsystems.csv
contains every group for every path, including very small groups.

| Source subsystem | Matched | Verified | Trusted | Unknown | Verified / matched |
| --- | ---: | ---: | ---: | ---: | ---: |
| fs/overlayfs |93|67|23|3|72.0%|
| fs (direct source files) |273|197|66|10|72.2%|
| mm |305|117|163|25|38.4%|
| lib (direct source files) |176|77|74|25|43.8%|
| kernel/sched |111|83|27|1|74.8%|
| kernel/cgroup |17|8|7|2|47.1%|
| kernel/locking |54|43|10|1|79.6%|

The data therefore puts much of this retained set's unverified gap outside
overlayfs itself, especially in memory management and the common library.
That observation describes this cohort, not every path a container executes.

Job960 ran the committed existing table reader with four parallel inputs
and a4GiB hard budget. It passed, with no build or guest stage. Per-path totals
equal the sum of their subsystem totals; every exact match is retained as
verified, trusted or unknown. The per-definition CSVs retain the source,
published cause, original status and matching outcome. Queue records and raw
JSON are retained alongside the compact tables.

Limits: the static path sets were not reconstructed from the1502 image.
Earlier diagnostics exposed omitted tail transfers and unresolved indirect
targets in those historical sets. These shares are thus census1502 labels
over retained service-path sets, not complete dynamic coverage, runtime
enforcement or newly measured image-wide coverage. The original static tables
and all historical raw remain unchanged. The case's table work is complete
with these limits; it establishes no execution claim.
