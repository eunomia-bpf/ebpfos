# W1 upstream preparation (RQ2)

The retained primary API captures identify NeilBrown pdirops-next at
d92c3d7e9857cdb53fd59d527bd345d50e77335b. It is103 commits beyond the
pdirops preparation tip, and110 commits beyond their mainline merge base.
Git ancestry differs from semantic merging: release source must also be
checked for equivalent prep changes before labeling an individual patch.
The full branch is not yet selected for execution. It contains VFS/dcache
protocol and data-layout changes; ext4 parallel writer locking is an
independent requirement, not established by this branch's existence.

Current inputs are six retained commit-list pages, pinned v7.2-rc1/v7.3 tag
objects, current mainline commit metadata, five core protocol patches and
comparison metadata. The v7.2 comparison exceeds the API's10000-commit and
300-file presentation limits; it is not used as a complete touched-file
inventory. The bounded103-commit branch interval is the input for that work.

Next: source-level membership by release, touched functions grouped by
component, shared-object protocol conditions, and selection of an actually
unmerged series. No guest/compiler/producer runs; image CC/LD/AR0/0/0.
