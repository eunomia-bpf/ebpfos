# Additional native output retires after the image user exits

Raw: `results/wk-additional-native-intermediates-20261012/`. [CSV extract](wk-additional-native-intermediates-20261012.csv).

The `.build/u-image-nonnull` tree was excluded from the previous native-output selection because a guest was using it. That guest has exited; broad process-reference checks now find no users. Its 3,222 selected generated objects/archives/dependencies/modules/orders/temporary-vmlinux files occupy 486,211,584 allocated bytes. Actual image/ELF/configuration assets, tools, headers, private sources and other files remain. All three guest asset hashes are recorded in the CSV. This is build-output retention, with no new compiler/KVM call or verdict.

State: **retired**. After the inventory push, every immediate metadata/reference/hash check passes. 3,222 captured files/links and 486,211,584 allocated bytes retire; all three guest asset hashes remain unchanged. Outcome: `retirement.json.gz`; disk measured 85.31%. Only captured paths were removed; newly created files remain untouched. Later Kbuild restores the omitted source copies before regenerating native intermediates; finished guest assets remain usable.
