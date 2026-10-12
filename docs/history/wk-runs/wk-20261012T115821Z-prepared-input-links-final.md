# Remaining completed load inputs share compressed P9 blobs

Raw: `results/wk-20261012T115821Z/prepared-input-links-final/`. [CSV extract](wk-20261012T115821Z-prepared-input-links-final.csv). Earlier subsets: [first](wk-20261012T115821Z-prepared-input-links.md), [second](wk-20261012T115821Z-prepared-input-links-2.md), [third](wk-20261012T115821Z-prepared-input-links-3.md).

Preparation has joined. The remaining 1,420 real load objects occupy 105,041,920 allocated bytes and decode identically to their existing compressed P9 blobs. The inventory excludes 17,384 previous links; no selected active preparation folder, open output, invalid gzip or missing/invalid blob was found. Together these subsets cover all 18,804 prepared objects, including actual compiled callee bodies. Canonical IR/BTF/images remain in place.

State: **inventoried, not linked**. This analysis/extract is pushed before replacing duplicate allocation with atomic symlinks to equal existing compressed blobs. The live verifier still consumes these object paths; immediate metadata/inactivity checks and decoded readbacks preserve its bytes and keys while the parent cache lease prevents collection. This storage operation adds no compiler or KVM call, admission, closure or isolated timing result. Full verification remains in progress.
