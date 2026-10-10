# A reader restart left record references ahead of their files

The data lane interrupted its own archive reader to repair table handling.
The interrupted batch had written the inventory and 40 complete analyses,
but had not published all of their files. A later batch preserved those
inventory rows while publishing different record paths. A check against HEAD
found 182 referenced analysis/CSV paths missing from that commit.

The complete local files were recovered and pushed with explicit path
commits before further cleanup. No raw from that affected group was removed
on the basis of those missing files: cleanup was held during the table audit,
and its publication comparison also refused unpublished/staged record paths.

The batch runner now recovers explicit unpublished record paths before a new
index update. Analysis, extracts and index changes are then published together
for each batch. Cleanup independently requires the named files to exist in
the pushed commit and to have no pending changes. This protects the observed
loss risk rather than introducing a compiler admission requirement.

The implementation is [result-record-batches.py](../../scripts/result-record-batches.py).
The Git and execution-evidence rules remain in [AGENTS.md](../../AGENTS.md);
LS owns the lesson index.
