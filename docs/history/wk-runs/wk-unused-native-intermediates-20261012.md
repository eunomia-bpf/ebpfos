# Unused native intermediates retain finished guest assets

Raw: `results/wk-unused-native-intermediates-20261012/`. [CSV extract](wk-unused-native-intermediates-20261012.csv).

Two inactive image trees contain 6,442 selected generated object/archive/dependency/module/order/temporary-vmlinux files occupying 984,965,120 allocated bytes. Selection excludes image/ELF/configuration assets, tools, headers and every other file kind. All six retained guest asset hashes are in the CSV. The tree with an active guest is excluded entirely and recorded as retained.

State: **inventoried, not removed**. This analysis/extract is pushed before retirement. Recheck broad process references, captured file/link metadata and retained guest hashes immediately before unlinking only captured paths. Native intermediates are rebuildable after the preceding source-copy restoration; the finished images remain usable. No canonical asset is copied, no compiler/KVM call starts and no verdict changes.
