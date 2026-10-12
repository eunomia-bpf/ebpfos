# Superseded WK preparation builds

Raw: `results/wk-20261012T115821Z/superseded-preparation-retirement/`. [CSV extract](wk-20261012T115821Z-superseded-preparation-retirement.csv).

Two inactive preparation builds remain: `.build/wk-whole-kernel/20261012T030301Z` has 32 generated files occupying 17,195,008 allocated bytes; `20261012T030425Z` has 40 files occupying 321,265,664 bytes. The former failed while building the field tool; the latter was superseded by the published descriptor refresh before per-function compilation or KVM. Their existing incomplete-run analyses/CSVs match pushed `origin/main`; neither is a completed verifier run. Current argv, descriptors, mappings, executable and working-directory checks find no references to either directory.

State: **inventoried, not removed**. This record is pushed before removing the 338,460,672-byte total. The captured file/link inventories are rechecked before removal; retained compressed failure/preparation records keep their hashes. Active full/hub builds, compressed P9 cache, canonical IR/BTF/images and the queued verifier image remain untouched. No new compilation, KVM run or verdict delta is claimed. Inventory disk use is 85.25%; concurrent writers can change it.
