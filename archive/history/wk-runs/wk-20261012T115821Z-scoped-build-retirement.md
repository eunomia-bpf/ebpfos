# Completed scoped-build retirement

Raw: `results/wk-20261012T115821Z/scoped-build-retirement/`. [CSV extract](wk-20261012T115821Z-scoped-build-retirement.csv).

The completed `wk-hubs-20261012T124925375596Z` check left its private build after the remote rejected publication with `fatal error in commit_refs`. Its analysis and CSV now match pushed `origin/main`; the compressed consumed result and comparison remain. The inventory finds 573 generated files occupying 517,824,512 allocated bytes under `.build/wk-hub-checks/20261012T124925375596Z`, with no process argv, mapped file, descriptor, executable or working directory referencing it. The board's four referenced verdict records pass ZIP CRC checks in the compressed P9 cache. Build restoration consumes that cache, not this old build directory.

State: **retired**. The pushed inventory precedes removal. The immediate inactivity, exact inventory and retained-result hash checks pass; 573 generated files and 517,824,512 allocated bytes are removed. Both consumed compressed results retain their hashes. Actual outcome: `retirement.json.gz`; disk is 84.19% after removal (concurrent writes remain outside this measurement). Canonical IR/BTF/images, the current full/hub builds, comparison data and cache records remain in place. This is host disk housekeeping; no compiler or KVM run, admission or closure gain.

The first inventory stopped before deletion because unavailable APIC binding rows omit `measurement`; the corrected projection selects only existing verdict receipts. The failed source/error remain compressed here. The observed disk percentage is 84.44% (the rounded `df` display is 85%); concurrent writers can change it.
