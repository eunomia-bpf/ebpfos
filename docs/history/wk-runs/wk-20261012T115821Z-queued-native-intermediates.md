# Queued guest discards unused native build intermediates

Raw: `results/wk-20261012T115821Z/queued-native-intermediates/`. [CSV extract](wk-20261012T115821Z-queued-native-intermediates.csv).

After the [source-copy retirement](wk-20261012T115821Z-queued-guest-remaining-source.md), the queued SC image tree still contains 3,224 generated object/archive/dependency/module/order/temporary-vmlinux files occupying 486,068,224 allocated bytes. Selection excludes all image tools and headers, `vmlinux`, `arch/x86/boot/bzImage`, `.config`, all extracted source and every other file kind. No selected file appears in live process argv, descriptors, cwd, executable or mappings. This is rebuildable output for pin `7939ca97abd7be6d7b3b7d781c57eaf11b928883`, not a canonical asset copy or a verifier delta.

The actual queued image, ELF, configuration and matching companion library hashes are recorded in the CSV. Recheck selected file/link metadata, active references and consumed-asset hashes immediately before unlinking only these captured paths; newly created files remain untouched. Later Kbuild also needs source re-extraction documented in the preceding record. The sole full run keeps its current guest until the normal boundary.

State: **retired**. After the inventory push, all immediate file/link/reference checks pass; 3,224 files/links and 486,068,224 allocated bytes retire. Consumed asset hashes are unchanged before and after. Only empty directories are removed, so concurrent new files would remain untouched. Outcome: `retirement.json.gz`; disk measured 84.99%. No compiler/KVM call, admission or closure gain is claimed.
