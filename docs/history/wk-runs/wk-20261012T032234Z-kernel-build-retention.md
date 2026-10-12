# WK kernel image build retention

Raw: `results/wk-20261012T032234Z/kernel-build-retention/`; [CSV extract](wk-20261012T032234Z-kernel-build-retention.csv).

The operator's new [build-tree retention rule](../../implementation.md) permits retirement of older rebuildable kernel image trees after a newer image is verified. The inventory selects `.build/wk-typed-store-abcf8e9b6`, pin `abcf8e9b6474ac9997fc68ea261256926bba0a27`, and retains the newer `3fde97bea` and `5c4c21634` trees. Their live image/BTF hashes match the compressed committed-build states; configuration differences are empty. The newer `3fde97bea` image also supplied the [published completed KVM batch](wk-20261011T210138Z.md). No new KVM result is claimed by this housekeeping.

State: **inventoried; deletion pending publication**. The CSV reports allocated bytes per tree. The observer checks active process arguments, executables, working directories and open files; the retired tree has no active reference. Before removal it rechecks pushed analysis/CSV, the selected tree's exact file-stat inventory and the newer image/BTF hashes. The whole-image and hub controllers continue using the newer P guest outside this build prefix. Existing compressed image-build evidence and committed pins remain; canonical IR/BTF/images are neither copied nor archived by this action. Older generated images are explicitly disposable under the new rule.

`inventory.json.gz` retains the selected paths, allocation and image-state readbacks; `observer.py.gz` retains the executed recipe. This retires rebuildable host output, with zero compiler calls, verifier changes or admission/closure claims.
