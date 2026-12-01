# Completed raw-run retirement

On October16, after the three results were committed and pushed, removed
all three owned raw trees listed in [retirement.csv](retirement.csv):
52,071 regular files,3,258,484,525 logical file bytes,3,222,978,560 allocated
bytes counted once per inode. There were no external hard links. These are
file-system counts before removal, not a disk-wide before/after estimate.

The committed result analyses/CSVs are in1ef14b1267a,00e7df19d0f and134cd783ce1.
Each was confirmed as an ancestor of origin/main before deletion. A process
file-descriptor/mapping scan found no reader of the owned trees, and all KVM
runs had completed. All three paths were confirmed absent after removal.
No own .build tree existed. No canonical IR, BTF, image, WK checkpoint,
other workstream's result or borrowed SDK was removed; directory symlink targets
were not followed.

The committed source and small data remain. Complete verifier logs, loaded
machine-code bytes, exclusions, generated units, private compiler builds and
guest outputs in those trees have been retired at the maintainer's request.
The original commands now need the earlier runs regenerated in dependency
order before the later incremental prototypes can run. Counts and timings in
this retirement step are unchanged; it makes no new execution claim.
