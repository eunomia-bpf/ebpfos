# Kbuild helper variables are not nested composite objects

The [RT Kconfig discovery record and CSVs](../archive/experiments/rt-linking/component-kbuild-20261027/analysis.md)
retains a whole-image accounting failure in a new reader: GNU make succeeded
in every directory, yet discovery remained incomplete. A diagnostic found a
false object cycle in `fs/ramfs`.

Linux declares `ramfs.o` as the selected composite and expands its `ramfs-objs`
list once. A helper variable `file-mmu-y` chooses `file-mmu.o` when MMU is
selected. That primitive object has a name matching the helper variable; it
is not another selected composite. Recursively expanding every `<name>-y`
therefore misreads valid Kbuild and drops the primitive object.

The generic correction follows `scripts/Makefile.build`'s `real-search`:
GNU make evaluates conditions and variables; a selected `obj-y` or `obj-m`
composite expands once with the appropriate active suffixes. Its parts are
primitive. `lib-y` objects are primitive too. Conditional component lists that
are already parts of a composite do not expand again. Generated sources need
an actually selected object declaration before their compilation units are
attributed to a feature.

The compiler control uses the same self-naming variable pattern and ordinary
conditional assignments, without a ramfs case in the reader. The whole-image
comparison records the corrected feature coverage and every frozen name;
component replacement and Linux-body execution are not claimed. Raw diagnosis,
pre-correction catalogs and make output remain under
`results/rt-component-kbuild-20261027-01/`. A diagnostic must state why accounting
is incomplete; a false completeness bit without a reason hid this error until
the readback.

Current work and safety rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).
