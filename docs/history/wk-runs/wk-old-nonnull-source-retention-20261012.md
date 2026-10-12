# Older nonnull guest retains images and SDK inputs while source copies retire

Raw: `results/wk-old-nonnull-source-retention-20261012/`. [CSV extract](wk-old-nonnull-source-retention-20261012.csv).

The `.build/u-image-nonnull/source` tree contains 58,351 selected files/links occupying 948,260,864 allocated bytes. Each selected body/link matches its committed blob at `823c942741abd813969c0b53986da811f4a77a28`. Selection excludes kernel-specific code, tools, all headers/include paths, source-root files and every image/build output. Equality identifies only selected paths, not the complete private tree.

Image/ELF/configuration hashes are retained in the CSV. The broader tree had no active reference at inventory time; a guest subsequently began using the preserved image. Immediately check the source tree for active users before removal, retain the image assets unchanged, and leave headers, tools and private kernel code in place. Future Kbuild restores removed matching paths from the recorded pin while preserving retained files. No canonical asset is copied and this cleanup starts no compiler or guest or changes a verdict.

State: **inventoried, not removed**. This analysis/extract is pushed before retirement. Recheck captured metadata and retained guest hashes, unlink only captured paths and remove only empty directories.
