# A verifier walk exhausted the native task stack

The TIER W2 transaction must attempt normal verification before trusted retry.
COMPFIX's verifier-first transaction hit the native task stack guard while
`analyze_subprog()` recursively followed ancestor-frame pointers. Increasing
the BPF stack budget also enlarged the C stack-mask values used by that walk.
A legal BPF call depth therefore exhausted the kernel's native task stack
before admission returned. Trusted-only loading hid this failure by skipping
the safety analysis.

The focused controller in `runtime/tests/liveness_depth_check.c` reproduces
the fault on the retained image in a real KVM boot. Its initialized ancestor
stack pointer passes through eight BPF frames. The serial output is retained
at `results/tier-liveness-before/liveness-depth-serial.log.gz`.

The fix stores suspended analysis frames on the heap and preserves the
depth-first order, per-call argument tracking, liveness merges and existing
complexity limits. The new image verifies and runs the initialized case and
rejects an out-of-bounds ancestor-stack read. Raw output is under
`results/tier-liveness-03/`. This proves the focused regression; full-image
execution is a separate W2 requirement.

An initial negative control used an uninitialized scalar stack read. The
privileged upstream verifier permits that read, so it was not a valid
rejection control. The final test uses stack bounds instead. The failed
initial controls remain under `results/tier-liveness-01/` and
`results/tier-liveness-02/`.

Verifier work happens at link time. Raising a BPF resource budget must also
leave the verifier's own native memory use bounded; bypassing normal
verification would defeat the tier rule instead of repairing it.
