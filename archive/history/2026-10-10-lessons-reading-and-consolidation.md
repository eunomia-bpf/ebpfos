# A short reading list and consolidated lesson records

On 2026-10-10 the coordinator asked for at most thirty current lessons at the
top of the index, merging records of the same problem without losing content.
The exact request is retained in [user instructions](../../docs/user-instruction.md#lessons-reading-and-consolidation-2026-10-10).
Earlier LS work was already committed and pushed; this step changes reading
and organization rather than extending the chronological compiler review.

[Must read](../../docs/dev/lessons.md#must-read) now contains 28 single-line entries for
process, verification, compilation/lifting, measurement and infrastructure.
[59fc3a32c](https://github.com/eunomia-bpf/ebpfos/commit/59fc3a32c)
inserted that section without changing the existing index bytes. The grouped
catalog remains a reference. Its deliberately repeated links in the shortlist
are checked separately from unique targets within the catalog.

Thirteen overlapping files were moved into five surviving lessons:

- [Duplicate output keys](../lessons/case-input-snapshot-name-collision.md)
  keeps both fault counters and input/snapshot collisions, including strict
  reader failures, the silent overwrite and ordered source-schema recovery.
- [Repeated cache compression](../lessons/cached-log-recompression.md)
  keeps archive writing and terminal restoration as separate controls of
  repeated host work, including validation, storage and downstream-reader costs.
- [Incomplete compiler snapshots](../../docs/dev/lessons/frozen-compiler-header-layout.md)
  keeps missing, flattened and mixed live/archive headers, with failed
  preparation separated from compilation, admission and unexplained retries.
- [Shared index maintenance](../lessons/shared-index-maintenance.md#shared-document-rewrite-lost-entries)
  keeps both dropped entries and duplicate manual insertions, their distinct
  causes and the actual failed checks.
- [Timing across loaded copies](../lessons/px2-resident-jit-timing-spread.md)
  keeps workload, window reversal, separate/shared maps, retained phases,
  group reversal, alternating precedence, recurrence work and warmup controls.
  Contradictory rankings, descriptive quartiles, clock distinctions and
  bounded snapshot observations remain distinct within the common lesson.

Each former file is a named section in its surviving file. Its complete text
was moved, with heading depth adjusted and local links retargeted. No evidence,
numeric observation, root-cause qualification, design alternative or related
lesson was discarded. Short reading guidance was added ahead of the records.
The [adjacent CSV](2026-10-10-lessons-reading-and-consolidation.csv) maps every
source to its destination/anchor and actual merge commit, and records checks.
Historical Git URLs and original source-path mappings remain historical.

The broader cost is deliberate: a surviving lesson can retain a long evidence
history, while its beginning explains the recurring trap. Replacing evidence
with only a short summary would save reading but lose the observations needed
to assess the compiler/OS trade-offs. Keeping every new control as a separate
lesson obscured recurrence. Neither organizational choice changes Linux
semantics, stock acceptance or performance; the records retain their original
limits under [Design Measurement](../../docs/design.md#measurement-and-testing).

Seven already published files described distinct problems and lacked catalog
entries. [530d76819](https://github.com/eunomia-bpf/ebpfos/commit/530d76819)
adds their lines by hand: lambda return deduction, native probe frame capacity,
version-specific verifier structure layout, sleeping pipe resize, progress
after capacity restoration, absent-state XRSTOR footprint and actual XRSTOR
fault addresses. Native process stack exhaustion and a native kernel frame
diagnostic remain separate failure domains; memory footprint and the reported
exception address are also different semantic obligations. No new lesson file
was created by LS in this step.

[AGENTS.md Rule hygiene](../../AGENTS.md#rule-hygiene) remains the sole owner
of the recurrence guidance: read the shortlist first, update the existing
lesson for the same problem, create a file only for a genuinely new problem,
and preserve content during consolidation. The index continues to use hand
edits. No index generator or product admission gate is introduced.

Checks cover all thirteen moved bodies (6,771 words), the original paragraphs
of all five surviving files, former local links and their new section anchors,
the 28 shortlist entries, and unique catalog entries. Publication membership
is fixed at `530d76819513556d5a4755ad74a828997c880f4f`, less the merged sources;
later lane publications are outside that membership check. The CSV records
1,279 surviving publication targets and 45 links to moved records. This is a documentation check and a bounded merge review,
not a fresh complete reading of the remaining catalog or producer histories.

All steps use explicit paths, preserve other lanes' work and are pushed in
small commits. LS ran no compiler, verifier or guest, created no results
directory, copied no canonical input and deleted no raw evidence. Prior review
analyses, CSVs and retained raw keep their original scopes; rewritten local
links merely locate their now-consolidated lesson records.
