# Blank table separators were counted as malformed records

A results reader can mistake a table's blank separator records for broken data and hold back otherwise complete evidence. Dropping physical blank lines indiscriminately can instead corrupt a quoted multiline field; the decision must use the parsed CSV/TSV record. [Observed reader repair](https://github.com/eunomia-bpf/ebpfos/commit/ef9fd35100ac7c3f3fae49c1e04b03257855c68d).

## What happened

The October 4 U import-registration archive retains `u-cut-register-20261004/denied-ir-attrs.tsv` with a named `symbol`, `attributes`, `definition` header. During October 10 recovery, the generic reader reported 442 records and 221 width mismatches, keeping an extraction hold. The committed [original extract](../history/data/u-cut-register-20261004.tar.gz.003.csv) and [archive analysis](../history/data/u-cut-register-20261004.tar.gz.md) preserve that warning. At 14:53 UTC on October 10, [ef9fd351](https://github.com/eunomia-bpf/ebpfos/commit/ef9fd35100ac7c3f3fae49c1e04b03257855c68d) added an empty-record skip before table counts and width checks.

This history review streamed that single retained table through `csv.reader` without copying the archive or canonical inputs. All 442 parsed records are accounted for: 221 empty separators and 221 nonempty three-column records. Ignoring only empty parsed records leaves zero width mismatches. The committed [key-data CSV](../history/2026-10-01-to-06-blank-separators.csv) retains these counts and three host parsing controls. This is a reporting diagnostic, not a compiler run, stock admission or source execution. Raw remains `results/u-cut-register-20261004.tar.gz`; no raw was removed by this lane.

## Root cause

The width check ran on every list returned by the CSV reader. An empty separator is `[]`, which disagrees with a three-column header; an explicit empty cell is still an element in a nonempty list. The complete table diagnostic isolates the false mismatches to those empty lists. A blank physical line within a quoted field belongs to that field and is not a separate parsed record. [Two-line reader patch](https://github.com/eunomia-bpf/ebpfos/commit/ef9fd35100ac7c3f3fae49c1e04b03257855c68d), [complete-table counts and host controls](../history/2026-10-01-to-06-blank-separators.csv).

## Options and trade-offs

Counting every parsed list is simple but inflated malformed-record totals and blocked this recovery. Skipping only `[]` costs a small reader change and preserves explicit missing cells, quoted newlines and real width errors. Stripping blank physical lines before parsing is also simple but can change field contents. Accepting every width mismatch would hide genuinely lost fields. These choices concern Python reporting; they change neither Linux code nor the stock verifier's acceptance. No runtime speed, compiler gain or guest admission was measured. Preserving the original warning alongside the corrected diagnostic costs a small CSV and keeps the reporting mistake reviewable. [Observed patch](https://github.com/eunomia-bpf/ebpfos/commit/ef9fd35100ac7c3f3fae49c1e04b03257855c68d), [key data](../history/2026-10-01-to-06-blank-separators.csv).

## Decision and rule location

The reader now skips empty parsed records before counting or checking widths. The defect is **fixed in that reader** and the single-table diagnostic confirms its effect; this review does not claim a new full-archive extraction or removal of the published hold. The existing [AGENTS.md execution-evidence rule](../../AGENTS.md#execution-evidence) owns honest observations and publication before raw deletion; [Design Measurement](../design.md#measurement-and-testing) separates reporting diagnostics from actual compiled-source admission. Historical native-import results remain retired architecture, even after their data is readable. [Reader repair](https://github.com/eunomia-bpf/ebpfos/commit/ef9fd35100ac7c3f3fae49c1e04b03257855c68d), [retained archive limits](../history/data/u-cut-register-20261004.tar.gz.md).

## Notice it early

When a named table has many width errors, inspect parsed empty lists separately from incomplete nonempty records. Check a separated complete row, an explicit three-cell empty record and a quoted value containing two newlines. The host diagnostic here retains `f/a/d`, three empty cells and `g\n\nh/a/d` as three nonempty records; its results are in the [key CSV](../history/2026-10-01-to-06-blank-separators.csv). Keep source-member coordinates and complete values when publishing the actual extract. The separate [field quoting lesson](report-field-quoting.md) owns embedded tab/newline preservation; an empty-separator fix cannot repair unquoted fields.
