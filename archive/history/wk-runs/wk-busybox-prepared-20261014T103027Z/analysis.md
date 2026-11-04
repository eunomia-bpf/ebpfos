# Prepared-batch setup stopped before KVM

The intended 64-root load-only check stopped at guest-build directory creation:
the launcher had already created `.build/wk-busybox-prepared-20261014T103027Z`
to hold its controller and log, while the verifier helper requires that same
workspace to be fresh. `FileExistsError` occurred before loader/codec setup,
analysis generation or any guest. No compilation, own-body verdict, closure
count or BusyBox execution came from this attempt. The parent scope continues
with unchanged compiler, image and real callee bodies.

Raw: `results/wk-busybox-prepared-20261014T103027Z/` contains the exact failed
controller/log and launch record. [Key counts](counts.csv). The next attempt
keeps its controller outside the guest workspace rather than treating this
empty directory as a completed load or overwriting another process's files.
