# A data refresh deleted CSVs still owned by live reports

A generic data reader can refresh its own extract while deleting a different
report's still-referenced tables. Raw availability does not make its replacement
complete: a numbered diagnostic extract does not replace a common-core member
list or a named admission-and-closure change table.

## What happened

On 2026-10-10, the retained-raw refresh in
[8116d85a](https://github.com/eunomia-bpf/ebpfos/commit/8116d85ae)
deleted `CORE-035509.csv`, `STATUS-035509-counts.csv` and
`STATUS-035509-changes.csv` under `archive/experiments/m2-busybox-set/`. CORE and STATUS
still linked those files. [159a3115](https://github.com/eunomia-bpf/ebpfos/commit/159a3115)
restored their exact preceding committed bytes while M2 joined the next
completed WK run. The [retained historical reports](../history/2026-10-10-m2-busybox-set-rounds.md)
preserve the old tables' meanings and report references.

[702c6f7f](https://github.com/eunomia-bpf/ebpfos/commit/702c6f7f)
then repaired the actual reader: extracts outside its data-record directory
remain supplements, and generated analysis links use their actual relative
paths. The patch changes extraction ownership and link handling, not CSV
values or stock outcomes. This review inspected the source and commits; it
ran no reader refresh, compiler or guest and created no execution evidence.

## Root cause

The reader treated old paths absent from its new extract set as obsolete,
even when another report owned them. Their replacement data had different
purpose and schema. Link construction also assumed every supplement lived
beside the generated analysis. [Observed deletion/restoration](https://github.com/eunomia-bpf/ebpfos/commit/159a3115),
[actual reader repair](https://github.com/eunomia-bpf/ebpfos/commit/702c6f7f).

## Options and trade-offs

- Replace every old extract with the reader's new set. This is easy but loses
  the measured core members and named verdict changes and breaks their consumers.
- Keep all old files indefinitely. This preserves the observations at extra
  clutter and possible stale references; it does not explain their ownership
  or permit an intentional schema migration.
- Preserve report-owned extracts, link them from their real paths, and migrate
  consumers together when a table really changes. This costs small orchestration
  work and preserves the published measurement without retaining large raw
  forever. The implemented change uses the existing directory distinction.

No option changes Linux semantics, stock acceptance or runtime speed. The
repair protects actual measured evidence required by
[design Measurement](../../docs/design.md) and [AGENTS.md](../../AGENTS.md), rather than
adding a new product gate or provenance checklist.

## Decision and rule location

[scripts/results-records.py](../../scripts/results-records.py) owns refresh
selection and relative links. [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence)
owns analysis/key-data publication before retirement. The report-owned tables
were restored; a refresh must preserve their observations or update the
reports with a real replacement. Retained raw distinguishes this deletion
from the separate absent-raw overwrite trap.

## Notice it early

Compare a refresh's proposed deletion set with the paths linked by active
reports. Confirm that replacement tables contain the same named measurements,
not merely a resolving generic extract. Exercise a report-owned path outside
the reader's output directory and check the generated relative link.

## Related lessons

[Absent-raw refresh overwrote observations](refresh-overwrote-published-observations.md),
[publication before deletion](raw-retention-before-data-publication.md),
[shared index entries lost to regeneration](shared-index-maintenance.md#shared-document-rewrite-lost-entries).
