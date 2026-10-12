# Third completed load-input reuse subset

Raw: `results/wk-20261012T115821Z/prepared-input-links-3/`. [CSV extract](wk-20261012T115821Z-prepared-input-links-3.csv). Previous outcomes: [first](wk-20261012T115821Z-prepared-input-links.md), [second](wk-20261012T115821Z-prepared-input-links-2.md).

Another 1,275 completed compressed ELF inputs occupy 154,005,504 allocated bytes; all decode identically to existing P9 blobs. The inventory excludes 16,109 already linked objects; no active folder, open output, invalid gzip or missing/invalid blob is selected. Frozen runner `e9379fd46a0119f18f25411e38b481c8a98bfd37` and the retained preparation code establish the same one-job-per-ID, closed-output, failure-only-retry boundary as earlier subsets. Actual compiled callee bodies stay in each ELF; canonical assets are unchanged.

State: **inventoried, not linked**. This analysis/extract is pushed before replacing duplicate allocation with atomic symlinks to equal existing compressed blobs. Metadata, inactivity and byte equality are rechecked immediately before replacement, with the live cache lease retained. Every linked ELF receives a decoded readback. No compiler, KVM, admission, closure or isolated timing delta is claimed.
