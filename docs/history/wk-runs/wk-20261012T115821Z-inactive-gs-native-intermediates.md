# Inactive GS experiments discard unused native intermediates

Raw: `results/wk-20261012T115821Z/inactive-gs-native-intermediates/`. [CSV extract](wk-20261012T115821Z-inactive-gs-native-intermediates.csv).

After the [driver-copy retirement](wk-20261012T115821Z-inactive-gs-driver-copies.md), `.build/u-gs-xadd/kernel`, `.build/u-gs-compare/image` and `.build/u-narrow-gs-xadd/image` still contain 9,648 generated object/archive/dependency/module/order/temporary-vmlinux files occupying 1,460,592,640 allocated bytes. The inventory excludes all tools and headers, `vmlinux`, `arch/x86/boot/bzImage`, `.config`, every source tree and all other file kinds. No process references any of these three broader experiment build trees through argv, descriptors, cwd, executable or mappings at inventory time.

All nine image/ELF/configuration assets are hashed in the CSV and retained in place. All private source edits, tools, libraries and generated headers remain. Later Kbuild regenerates these native intermediates and first needs the omitted drivers restored as documented in the preceding record; no claim identifies an entire private source tree with the driver-only matching pin. No canonical IR/BTF/image is copied, and no compiler or verifier result follows from this inventory.

State: **inventoried, not removed**. This analysis/extract is pushed before retirement. Recheck broad process references, every captured file/link's metadata and retained asset hashes immediately before unlinking only these paths. Concurrent new files remain untouched. The sole full KVM wave and scoped watcher continue with their existing guests and unchanged limits.
