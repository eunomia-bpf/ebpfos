# Older nonnull guest retains images and SDK inputs while source copies retire

Raw: `results/wk-old-nonnull-source-retention-20261012/`. [CSV extract](wk-old-nonnull-source-retention-20261012.csv).

The `.build/u-image-nonnull/source` tree contains 58,351 selected files/links occupying 948,260,864 allocated bytes. Each selected body/link matches its committed blob at `823c942741abd813969c0b53986da811f4a77a28`. Selection excludes kernel-specific code, tools, all headers/include paths, source-root files and every image/build output. Equality identifies only selected paths, not the complete private tree.

Image/ELF/configuration hashes are retained in the CSV. The broader tree had no active reference at inventory time; a guest subsequently began using the preserved image. Immediately check the source tree for active users before removal, retain the image assets unchanged, and leave headers, tools and private kernel code in place. Future Kbuild restores removed matching paths from the recorded pin while preserving retained files. No canonical asset is copied and this cleanup starts no compiler or guest or changes a verdict.

State: **retired**. After the inventory push, all immediate metadata and broad process-reference checks pass; 58,351 files/links and 948,260,864 allocated bytes retire. All retained guest asset hashes are unchanged; the active guest, excluded headers and private kernel sources remain in place. Outcome: `retirement.json.gz`; disk measured 85.25%. Only captured paths were unlinked and empty directories removed; retained headers, private files and concurrent new files remain untouched.
