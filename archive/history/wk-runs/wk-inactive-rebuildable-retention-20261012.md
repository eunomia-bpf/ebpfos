# Inactive rebuildable storage retention

Raw: `results/wk-inactive-rebuildable-retention-20261012/`. [CSV extract](wk-inactive-rebuildable-retention-20261012.csv).

Shared disk reached 86.20% while the sole WK full batch continued load preparation. Every emitted WK unit/object and completed prepared load ELF already used its validated compressed P9 allocation. The active source reader, native guests, canonical assets and live cache lease remain untouched.

Two inactive source trees previously had ordinary source copies retired, but their driver headers still occupied 1,240,440,832 allocated bytes. All 11,500 selected headers in `.build/u-core-cpu/kernel-source/drivers` match their git blobs at `ab9e145289a517a4b6ec67ce14169f7e6f45479c`; all 11,500 in `.build/u-image-nonnull/source/drivers` match `823c942741abd813969c0b53986da811f4a77a28`. Source-root files, include/tool/kernel-specific paths and private/unmatched files remain. No ordinary C source was selected in the initial scan; one unmatched candidate was retained.

The separate inactive `.build/u-cpu-image-172/fixture-free-image` retains its finished images, configuration, libbpf, tools, headers, boot subtree and native inline bodies. Remove only 2,601 generated `.o`, `.cmd` and `.unstripped` files outside those retained paths: 436,043,776 allocated bytes. These are rebuildable native outputs, not canonical IR or verifier raw.

Before each selection's mutation, no live argv, executable, working directory, memory mapping or file descriptor references the broader selected experiment trees. Driver-header blob equality is checked at selection and again immediately before removal; changed metadata or bytes preserve the file. Operation counters are saved before later diagnostics. All 13 retained image/configuration/library hashes remain identical after both removals. The compressed inventories preserve every selected path and header blob, along with the pinned restoration sources.

Actual removals total **25,601 files / 1,676,484,608 allocated bytes**. The final shared-volume observation is **84.78%**; this is a snapshot, and other writers can change it. No compiler, KVM, verifier or admission/closure result is added by storage retention.

Earlier source retirement already required restoring omitted C source before another Kbuild. Restore these matching driver headers from the recorded pin as well, merging rather than overwriting retained private edits. Preserve the current finished images and their actual dependencies. All new raw selection/readback evidence remains until this combined phase's analysis and CSV are pushed; one commit publishes the whole phase.
