# A raw archive disappeared between enumeration and inspection

The data inventory enumerates the shared `results/` directory, reads allocated
storage, then observes each entry. During the October 10 continuation, another
lane retired `p-byte-regions-20261009.tar.gz` after enumeration. The later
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
errors remain visible. [Execution evidence rules](../../AGENTS.md) and the
[retirement index](../history/data/INDEX.md) retain publication-before-deletion
and protected-input requirements; this repair adds no cleanup permission.
