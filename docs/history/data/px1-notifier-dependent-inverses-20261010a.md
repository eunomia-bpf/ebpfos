# px1-notifier-dependent-inverses-20261010a

Raw: `results/px1-notifier-dependent-inverses-20261010a/`. Date, storage and raw availability: [inventory](INDEX.md).

This native four-vCPU KVM fixture compares robust notifier compensation with explicit reverse-order compensation. Blocking chains and fixture-mutex-protected raw chains run priority-ordered callbacks that change shared scalar state. One callback adds a delta; another adds or multiplies; a final callback reports an apply failure. All callbacks and storage remain resident, with no concurrent writer or component replacement.

The CSV preserves apply/undo order, before/after values, original error, compensation returns, residual state and timing for every completed case. The guest reports a pass and zero exit. Robust forward-order compensation restores the additive control but leaves a residual after dependent multiplication even though individual undo callbacks succeed. Explicit reverse-order compensation restores both tested effects. These bounded scalar cases show why individually successful inverses do not establish a shared-state transaction.

Commands and guest identity retain the actual native diagnostic image and kernel/compiler scope. No BPF admission, general rollback proof, concurrent protocol, unload or performance gain is inferred; elapsed times include synchronous fixture operations and clock reads. This saved-data review ran no compiler or guest.

CSV extracts: [px1-notifier-dependent-inverses-20261010a.001.csv](px1-notifier-dependent-inverses-20261010a.001.csv).

Reader inspection version: 9.
Table format revision: 2.
