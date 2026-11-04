# Batched retention publications

Raw: `results/wk-retention-publication-batching-20261012/`. [CSV extract](wk-retention-publication-batching-20261012.csv).

The former terminal-retention watcher committed an inventory and outcome for each 30-second collection, flooding shared history and contending for the index. It is paused with no child or unpublished retention directory. The full controller continues independently.

The publisher now accumulates compressed selection, operation and readback files under one phase directory. One analysis and CSV cover every input in that phase, with one explicit-path commit and push. Retention publication completions are at least 900 seconds apart; the cooldown reads the previous retention commit and persists the completed push time across restart. Pending phases resume after restart, and controller completion waits for the permitted final publication. Already committed phases retry a failed push without a second commit.

Storage sharing continues during collection: only closed outputs with equal decoded P9 blobs share their existing compressed allocation, and consumed raw paths/bytes remain readable under the live cache lease. Unused phase readbacks remain until the phase analysis and CSV are pushed and read back. Missing blobs retain their original inputs. This changes publication frequency, not compiler/verifier semantics, identities or limits.

Eight host controls pass, including two collections/four distinct inputs producing one commit, the fifteen-minute boundary, persisted cooldown, restart recovery, failed-push raw retention, missing-blob preservation and push retry without another commit. An initial test fixture lacked its results parent directory; directory creation now handles that layout and the complete suite passes. No KVM run or admission/closure change is claimed. Live first-phase publication remains pending until its cooldown expires; host-control raw retires only after this analysis and CSV are pushed.
