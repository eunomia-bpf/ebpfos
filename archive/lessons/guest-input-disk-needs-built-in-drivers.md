# Guest input disks need built-in drivers

The AOT export guest can use a read-only virtio input disk only when `CONFIG_BLOCK`, `CONFIG_VIRTIO_PCI` and `CONFIG_VIRTIO_BLK` are built in. Modules cannot supply the bootstrap input device. The shared exporter uses its existing initramfs input path for other native configurations.

A SECTION export using a block-disabled native image stopped before starting the exporter. Its serial output said `guest input disk is unavailable`, then the kernel halted while QEMU remained alive. Elapsed guest time was not evidence of export progress. The raw serial log is preserved under `results/section/native-abi-matching-source-export/`.

The host CLI controls cover missing, module-only and built-in drivers. Real KVM runs the canonical CLI with the block-disabled image, exports a source body and compares final linked execution with native. See [SECTION results](../../experiments/aot/section/results.csv).
