# Active wave terminal-input cache sharing

Raw: `results/wk-20261012T163930Z-terminal-input-links/`. [CSV extract](wk-20261012T163930Z-terminal-input-links.csv).

The sole active whole-image compiler has 17,374 complete emitted terminal rows with 34,748 paired unit/object paths occupying 6,471,372,800 allocated bytes. This subset is frozen in `selected-rows.json.gz` and `inventory.json.gz`; full compilation and KVM admission/closure remain pending. Only rows with matching IDs, emitted status and both outputs present qualify; unfinished outputs remain separate.

The established [terminal-row boundary](wk-20261012T115821Z-terminal-input-links.md) applies: output writes and CAS saves finish before each terminal row appears. `compiled_calls.retain` reads objects and updates the dependency table, leaving unit/object bytes unchanged. After this inventory and CSV are pushed, the existing helper may atomically replace only these captured paths by equal existing compressed CAS blobs. Recheck terminal states and metadata; validate every decoded linked body against its content address. Preserve the live cache lease. Missing/invalid blobs leave original files in place. No canonical input is copied and no compilation, verifier call or verdict is added by cache sharing.

State: **shared after pushed inventory**. 34,748 paths now reference equal existing compressed CAS blobs; 0 missing and 0 invalid blobs. All 34,748 linked inputs pass decoded content-address readback. Net reclaimed allocation is 6,329,044,992 bytes, including symlink allocation; disk measured 81.42%. `outcome.json.gz` and `share.py.gz` retain the operation. The full compiler continues; unselected outputs remain separate.
