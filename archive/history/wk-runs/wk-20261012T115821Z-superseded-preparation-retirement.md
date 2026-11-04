# Superseded WK preparation builds

Raw: `results/wk-20261012T115821Z/superseded-preparation-retirement/`. [CSV extract](wk-20261012T115821Z-superseded-preparation-retirement.csv).

Two inactive preparation builds remain: `.build/wk-whole-kernel/20261012T030301Z` has 32 generated files occupying 17,195,008 allocated bytes; `20261012T030425Z` has 40 files occupying 321,265,664 bytes. The former failed while building the field tool; the latter was superseded by the published descriptor refresh before per-function compilation or KVM. Their existing incomplete-run analyses/CSVs match pushed `origin/main`; neither is a completed verifier run. Current argv, descriptors, mappings, executable and working-directory checks find no references to either directory.

State: **retired**. After the inventory push, all captured file/link inventories and process references are rechecked; both directories are removed (72 files, 338,460,672 allocated bytes). Retained compressed failure/preparation records keep their hashes. Outcome: `retirement.json.gz`; disk measured 85.38% after removal. Active full/hub builds, compressed P9 cache, canonical IR/BTF/images and the queued verifier image remain untouched. No new compilation, KVM run or verdict delta is claimed. Inventory disk use is 85.25%; concurrent writers can change it.
