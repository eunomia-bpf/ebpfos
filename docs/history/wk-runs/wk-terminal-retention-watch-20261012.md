# Retain the frozen active wave without accumulating duplicate inputs

Raw: `results/wk-terminal-retention-watch-20261012/`. [CSV extract](wk-terminal-retention-watch-20261012.csv).

The active native-import wave still uses frozen orchestration and accumulates
compressed unit/object copies despite the producer repair for future processes.
Manual published subsets share 5,230 then 3,912 inputs, but continued compilation
and shared writes bring disk use to 85.29%. The below-85% target is not met at
that observation. A retention watcher handles subsequent closed subsets while
the full compiler continues unchanged.

The watcher checks disk every 30 seconds and shares eligible terminal inputs
when usage is at least 84%. Each pass saves a compressed selection and pushes
its analysis and small CSV before sharing only that subset with existing P9
blobs. It saves the actual allocation counter before diagnostics, verifies all
linked contents, then pushes the outcome before deleting unused readbacks.
Missing or invalid blobs leave original inputs in place. Failed publication
retains evidence and stops the operation; it never supplies a verifier verdict.
The full controller's existing live cache lease remains in use.

Five host controls pass: publication precedes mutation and raw retirement;
an inventory-push failure leaves original files; an outcome-push failure keeps
the saved operation/readback; a missing blob preserves its original; sharing
by the joined full checkpoint during publication preserves both real inputs.
No canonical IR/BTF/image is copied and no compiler or KVM run is started.
Admission, closure, BusyBox coverage and performance are not measured here.

After this step is pushed, the watcher is started for controller PID 1990491 and
`results/wk-20261012T212637Z/`. It stops when that run has a completed full audit
or the controller exits. The queued thirteen-import process uses the separately
verified producer/restoration links directly. Each actual sharing pass publishes
its own analysis/CSV and measured disk observation. Host control/source raw may
retire only after this analysis and CSV are pushed.
