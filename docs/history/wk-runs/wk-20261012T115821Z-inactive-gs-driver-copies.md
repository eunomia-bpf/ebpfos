# Inactive GS experiments retain images while duplicate driver sources retire

Raw: `results/wk-20261012T115821Z/inactive-gs-driver-copies/`. [CSV extract](wk-20261012T115821Z-inactive-gs-driver-copies.csv).

The extracted `kernel-source/drivers` directories in `.build/u-gs-xadd`, `.build/u-gs-compare` and `.build/u-narrow-gs-xadd` contain 111,669 files/links occupying 3,560,046,592 allocated bytes. Every selected file/link matches its committed kernel blob at `c51102437296ad5ad667760b0e7a0dd2cdbb54e4`. This equality concerns these selected directories only: all other source, including private test edits, tools and headers, remains untouched. No selected source is referenced by an active process at inventory time; check the broader source trees again immediately before retirement.

All three experiment images, ELF files and configurations are read and hashed in the CSV and preserved in place. No canonical IR/BTF/image is copied, and no new experiment or admission is claimed. Later Kbuild needs the selected driver directories re-extracted from the matched committed pin; finished guest images remain available. Recorded metadata is rechecked before deleting captured files, then only empty directories are removed so new files remain untouched.

State: **retired**. After the inventory push, all metadata checks pass and the broader source trees have zero active references. 111,669 files/links and 3,560,046,592 allocated bytes retire; all retained image/ELF/configuration hashes are unchanged. Only empty directories are removed. Outcome: `retirement.json.gz`; disk measured 84.59%. The full WK verifier and hub watcher continue independently, with unchanged guests and limits.
