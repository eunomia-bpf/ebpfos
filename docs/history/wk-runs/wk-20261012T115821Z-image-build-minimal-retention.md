# Retain consumed WK image assets, retire unused build files

Raw: `results/wk-20261012T115821Z/image-build-minimal-retention/`. [CSV extract](wk-20261012T115821Z-image-build-minimal-retention.csv).

The inventory selects 36,517 unused files/links occupying 966,709,248 allocated bytes in WK's private e538 build: remaining extracted source directories other than `source/tools`, and generated native image-build intermediates. Every selected extracted source file/link matches committed pin `e538a77cc8a35f90582decefc2301e79445fe9a1`; no authored changes are selected. No live argv, descriptor, executable, mapping or working directory references a selected file or source subtree.

State: **inventoried, not removed**. Publication precedes removal. Retain `image/vmlinux`, `image/arch/x86/boot/bzImage`, `image/.config`, all image tools/generated headers and all source tools, including the actual libbpf archive. The captured inventories and consumed-asset hashes are rechecked immediately before removal, then image/ELF/configuration/library hashes are checked again. Active compilation/prepared loads, canonical inputs, cache and other lanes' builds remain untouched. This establishes no compiler, KVM or verdict delta.

The one active image tree remains usable by the current runner. Rebuilding it requires re-extracting omitted source directories from the recorded committed pin before Kbuild; generated native intermediates then rebuild normally. This extends the earlier three-source-directory retirement, rather than claiming the partial build remains ready for bare `--resume --rebuild`.
