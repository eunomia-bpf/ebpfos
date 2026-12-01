# A reader restart left record references ahead of their files

An interrupted reporting batch can leave its inventory ahead of the files published in Git. Preserving those inventory rows on restart is not enough: the referenced analysis and CSV files must also be recovered and pushed before any raw cleanup.

## What happened

On 2026-10-10 [d0d47faf](https://github.com/eunomia-bpf/ebpfos/commit/d0d47faf), the data lane interrupted its own archive reader to repair table handling.
The interrupted batch had written the inventory and 40 complete analyses,
but had not published all of their files. A later batch preserved those
inventory rows while publishing different record paths. A check against HEAD
found 182 referenced analysis/CSV paths missing from that commit.

The complete local files were recovered and pushed with explicit path
commits before further cleanup. No raw from that affected group was removed
on the basis of those missing files: cleanup was held during the table audit,
and its publication comparison also refused unpublished/staged record paths. The commit's record attributes those observations to the data lane; this lane did not repeat the archive extraction or delete raw.

## Root cause

Local file creation, inventory publication and pushed-file availability were separate operations. Restart preserved the references without completing the corresponding publication, leaving 182 named paths absent from HEAD. A reference's presence in an index therefore did not establish that the reviewable data had reached Git.

## Options and trade-offs

The batch runner now recovers explicit unpublished record paths before a new
index update. Analysis, extracts and index changes are then published together
for each batch. Cleanup independently requires the named files to exist in
the pushed commit and to have no pending changes. This protects the observed
loss risk rather than introducing a compiler admission requirement.

Restarting only from inventory rows is cheap but can strand unpublished files. Recreating everything repeats archive work and may be impossible after unrelated raw expires. Recovering existing complete files through explicit paths costs host comparison and Git operations while preserving review evidence; keeping cleanup refused until publication succeeds uses disk longer. These choices leave Linux semantics, stock rules and runtime performance unchanged and fit [Design P9/Measurement](../../docs/design.md). They protect the observed publication gap, not a hypothetical product provenance property.

## Decision and rule location

The implementation is [result-record-batches.py](../../scripts/result-record-batches.py).
The Git and execution-evidence rules remain in [AGENTS.md](../../AGENTS.md);
LS owns the lesson index.

## Notice it early

Interrupt between local extraction and publication, then compare every inventory reference with the pushed commit and local pending changes. Recover named complete files before publishing another inventory update. A successful extraction or index commit alone cannot authorize raw removal.

## Related lessons

[Publication before retention](raw-retention-before-data-publication.md), [headerless tables](headerless-result-tables.md), [shared checkout commits](../../docs/dev/lessons/shared-checkout-commits.md), [outcome-column selection](result-outcome-column-selection.md).
