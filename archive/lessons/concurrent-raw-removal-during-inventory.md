# A raw archive disappeared between enumeration and inspection

An inventory of a shared results directory can observe a file before its owner
retires it and then fail while inspecting that same name. The 2026-10-10 repair
preserves published records without treating a disappearing file as new disk
space reclaimed by the inventory workstream. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/2178a97065af2320b96460a027d73840c774d72c).

## What happened

The data inventory enumerates the shared `results/` directory, reads allocated
storage, then observes each entry. During the October 10 continuation, another
workstream retired `p-byte-regions-20261009.tar.gz` after enumeration. The later
`Path.lstat()` raised `FileNotFoundError` and aborted the scan. That archive's
analysis and retirement were already published by its owner; this was a
concurrent filesystem change, not missing compiler output.

The inventory now catches disappearance at this observed boundary, preserves
any prior analysis/extract record, and marks externally removed raw as missing
unless its prior record already documents deletion. It reports the vanished
name and continues. Retrying the previous implementation also succeeded after
the owner removal completed, confirming that the membership observation was
temporary. No archive was recreated or deleted by this repair.

Treat directory enumeration as an observation that can become stale. Preserve
published data references and prior retirement credit rather than reconstruct
raw or count someone else's deletion as newly freed space. Other filesystem
errors remain visible. [Execution evidence rules](../../CONTRIBUTING.md) and the
[retirement index](../history/data/INDEX.md) retain publication-before-deletion
and protected-input requirements; this repair adds no cleanup permission.

## Root cause

Enumeration and `lstat()` are separate filesystem observations, with no lock
covering another workstream's authorized retirement. The failing call assumed stable
membership. This follows directly from the exception boundary added in the
[inventory repair](https://github.com/eunomia-bpf/ebpfos/commit/2178a97065af2320b96460a027d73840c774d72c).

## Options and trade-offs

- Stop all retirement while scanning: stable membership, but coordination and
  waiting would delay independent workstreams; this is unnecessary for a data report.
- Restart every scan: small implementation effort and the observed retry
  succeeded, but repeated removals could prevent completion and lose prior
  publication information.
- Preserve the prior record at the observed missing-file boundary: modest
  effort, continued progress and honest missing-raw status. Other filesystem
  errors still fail visibly. None of these options changes Linux behavior,
  stock verifier admission or program performance; this is evidence handling
  under the [design's measurement obligations](../../docs/design.md).

## Decision and rule location

The repair is in [results-records.py](../../scripts/results-records.py).
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns publication before deletion; the
[data index](../history/data/INDEX.md) owns the retirement record. Catching a
concurrent disappearance supplies neither a deletion permission nor a new
freed-space claim.

## Notice it early

Inspect the failed syscall and retain its filename before retrying. Compare
the owner-published retirement and prior record; a retry succeeding after the
removal settles distinguishes this observed race from a persistent read error.
This diagnostic follows the repair's recorded sequence, rather than a new test.

## Related lessons

- [Publish evidence before retiring raw](raw-retention-before-data-publication.md).
- [A refresh deleted report-owned extracts](refresh-deleted-report-owned-extracts.md).
