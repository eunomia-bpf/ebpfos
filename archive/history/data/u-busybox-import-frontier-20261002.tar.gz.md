# BusyBox import frontier and aliases, October 2

Raw: `results/u-busybox-import-frontier-20261002.tar.gz`. This is a host audit of the matching linked IR and failures from the earlier [BusyBox compile-in experiment](../../archive/experiments/u-imports/BUSYBOX-COMPILE-IN.md), not a new guest run. That experiment records pinned kernel `860ca4a0`, Clang/LLVM 18.1.3, compiler pass `c300741f` and the earlier Linux 7.1.8 KVM batches. This follow-up archive has no fresh invocation or guest log; those identities and admissions belong to the linked earlier experiment.

The [named diagnostic CSV](u-busybox-import-frontier-20261002.tar.gz.diagnostics.csv) preserves alias names/targets, IR line references, call and other uses, missing symbols and their classified source uses. `aliases.tsv` and `alias-uses.tsv` have explicit headings; the earlier reader missed `alias` in its heading vocabulary. The supplemental data excludes headings from records and resolves those cells. The [original extract](u-busybox-import-frontier-20261002.tar.gz.001.csv) remains as the earlier positional interpretation.

The first unresolved externs are an assembly static call, mutable `jiffies` reads, callback-address comparisons against native operation tables and a callback-address store. The alias table reports no direct calls through its function aliases; the recorded other use is the `cpu_show_ghostwrite` address in a device attribute initializer. Thus this exact audit supports the original conclusion that aliases hide no additional direct C callee here. Copying a function body would not itself preserve the native address used by these instructions. The table classifies first failures, not every possible future blocker or all indirect targets. Assembly listings and objects are host diagnostics, not an extra stock admission result.

The source-address observation remains valid for this saved IR. Native/eBPF coexistence, native table imports and transitional arena mechanisms from that experiment have been retired by [the current design](../../design.md); this data supplies no current compiler gain or component authority. No compiler or guest was rerun. The archive was streamed without copying images, IR, BTF or objects; storage and retirement are in the [inventory](INDEX.md).

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
