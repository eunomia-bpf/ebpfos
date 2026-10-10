# Executing pre-admitted code has fewer dependencies than loading new code

A Linux-admitted two-instruction component's exact 27 JIT bytes returned the
expected value at a minimal KVM guest's first init call, with no in-guest
allocator, tasks, interrupts, verifier or JIT. The loader had already supplied
long mode, mappings, executable text and a stack. This establishes only a
self-contained entry; it is not a Linux boot or a compiled-verifier result.

Linux loading still uses allocation, task/capability state, BTF registrations,
synchronization, timing, randomness and executable text publication. These are
source-audited prerequisites, not experimentally determined earliest boot
points. Mitigation return thunks can be external dependencies of JIT code; the
existing minimal export image was built without mitigations and emitted RET.
Bootstrap architecture remains in `docs/design.md` P8.

Evidence: `experiments/proto/bootstrap-precompiled/README.md` and compressed
raw output in `results/px3-bootstrap-20261010-02/`.
