# Unconsumed extracted kernel-source copies

Raw: `results/wk-20261012T115821Z/image-source-retirement/`. [CSV extract](wk-20261012T115821Z-image-source-retirement.csv).

The active e538 image build retains extracted kernel `source/drivers`, `source/Documentation` and `source/sound` copies occupying 1,326,604,288 allocated bytes in 51,335 files. Every file/link matches its blob at committed kernel pin `e538a77cc8a35f90582decefc2301e79445fe9a1`; no authored changes are selected. The captured runner consumes `image/vmlinux`, `image/arch/x86/boot/bzImage`, `image/.config` and `source/tools/lib/bpf/libbpf.a`, rather than those three source directories. No live argv, descriptor, executable, mapping or working directory references a selected directory.

State: **retired**. After the inventory push, immediate inventory/inactivity checks pass. All 51,335 files (1,326,604,288 allocated bytes) are removed; retained image/ELF/configuration/library hashes match before and after. Outcome: `retirement.json.gz`; disk measured 83.53% after removal. The verified image tree remains active; canonical IR/BTF/images, current compiler/load objects, source tools/headers and compressed P9 cache remain in place. No compiler, guest or verdict delta is claimed.

These generated copies are rebuildable from the committed pin. Before rebuilding this same partial image tree, re-extract the three omitted paths from that pin; a bare `--resume --rebuild` is insufficient after source retirement. The normal queued transition uses SC's separately completed image. The full batch continues unchanged.
