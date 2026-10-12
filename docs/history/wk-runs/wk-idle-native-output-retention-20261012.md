# Idle experimental native-output retention

Raw: `results/wk-idle-native-output-retention-20261012/`. [CSV extract](wk-idle-native-output-retention-20261012.csv).

The selected inactive experimental image trees contain 9,638 generated object/archive/dependency/module/order/temporary-vmlinux files occupying 1,610,829,824 allocated bytes. Broad process-reference checks exclude active trees. Image/ELF/configuration assets, tools, headers, sources and all other file kinds remain; retained asset hashes and per-tree counts are in the CSV. No canonical asset is copied and no compiler/KVM call or new verdict is claimed. Source restoration from each experiment's committed pin precedes any later Kbuild where earlier cleanup removed matching source copies.

State: **retired**. After the inventory push, every immediate metadata/reference/hash check passes. 9,638 captured files/links and 1,610,829,824 allocated bytes retire; all nine guest asset hashes remain unchanged. Outcome: `retirement.json.gz`; disk measured 85.28%. Only captured files were removed; concurrent new output remains untouched.
