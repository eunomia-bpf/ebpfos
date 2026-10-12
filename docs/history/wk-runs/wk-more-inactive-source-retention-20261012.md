# Additional inactive source copies retain private variants and SDK inputs

Raw: `results/wk-more-inactive-source-retention-20261012/`. [CSV extract](wk-more-inactive-source-retention-20261012.csv).

The inactive `.build/u-core-cpu/kernel-source` and `.build/p-user-window-20261011/source` trees contain 116,701 selected files/links occupying 1,898,860,544 allocated bytes. Every selected body/link matches its committed blob at `ab9e145289a517a4b6ec67ce14169f7e6f45479c`. The broader experiment trees have zero active process references. Matching identifies only selected paths; it does not identify complete private trees.

Selection excludes `kernel`, `tools`, `include`, all headers/include paths, source-root files, image assets and other experiment output. One private/unmatched file remains, named in the CSV; existing companion libraries are hashed and retained. No image assets are located in these source copies, and the separate guest images remain untouched. Future Kbuild or source diagnostics restore removed matching paths from the pin while preserving retained private files and headers. No canonical input is copied and no compiler/KVM call or new verdict is claimed.

State: **inventoried, not removed**. This analysis/extract is pushed before retirement. Immediately recheck every selected file/link's metadata, broader process references, retained libraries and private source hashes. Unlink only captured paths; remove only empty directories so new files remain untouched. Full compilation and scoped checks continue independently.
