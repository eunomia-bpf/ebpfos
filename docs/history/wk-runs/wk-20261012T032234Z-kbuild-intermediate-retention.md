# Superseded WK Kbuild intermediates

Raw: `results/wk-20261012T032234Z/kbuild-intermediate-retention/`; [CSV extract](wk-20261012T032234Z-kbuild-intermediate-retention.csv).

Five older WK kernel builds contain 16,807 disposable Kbuild files occupying 2,488,954,880 allocated bytes. The inventory selects only regular `.o`, `.a`, `.cmd` and `.tmp_vmlinux*` files under their generated `image/` directories, excluding libbpf. Each original image-build analysis and CSV matches its pushed publication. No active compiler or guest command references these build roots; unrelated read-only inventories do not consume their outputs.

State: **inventoried; not removed**. Retirement waits for this analysis and extract to be pushed. The observer then rechecks publication, inactivity and exact selected-file stat records before unlinking. SHA256 readbacks cover the retained `vmlinux` (BTF), `bzImage`, configuration, map and available source libbpf archive; these assets remain in place without copying or compression. Source trees, headers, other generated files and all raw evidence remain. Active full and scoped controllers use the newer P guest and continue without a restart.

This is host disk housekeeping, with no new compilation, KVM load, admission or closure claim. `inventory.json.gz` records every selected path and retained asset; `observer.py.gz` preserves the executed observer. The CSV reports allocation independently of the free-space change on the shared filesystem.
