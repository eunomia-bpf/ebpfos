# U: uniform import inventory and wrapper candidates

Run `sh experiments/u-imports/run.sh results/u-imports-<run> [vmlinux]`.
The tool reads undefined ELF symbols from the unmodified eventfd, pipe and
brd translation units. Dummy currently reaches LLVM IR but fails BPF codegen
at `alloc_netdev_mqs` (six arguments), so its undefined symbols come from
`llvm-nm -u` on the assembled IR. The C generator looks up each symbol in
kernel BTF, checks its global ELF symbol, and renders a typed native wrapper
candidate. `bindings.tsv` keeps every translation-unit import. `candidates.c`
is diagnostic output; it is not built or registered as a kfunc.

BTF alone does not say whether a pointer refers to owned arena memory or a
foreign kernel object, whether the caller holds a lock, whether an import may
sleep, or which get/put pair owns a reference. A blanket kfunc registration
would therefore grant unchecked authority. In particular, the stock verifier
requires `KF_ACQUIRE` to return a BTF struct pointer and `KF_RELEASE` to
consume a tracked reference. They cannot be attached directly to wrappers
that preserve the `void mutex_lock()` and `void mutex_unlock()` signatures;
a generated guard object and call-site transformation would be needed.
Linux spinlocks also require critical sections
across instructions, which the generated call prototypes do not express.
The typed candidates require an ownership and effect contract before they can
be registered or bound. Arena compat components provide isolation, not
verification.

The latest inventory is `results/u-imports-repro-20261001/`. A concurrent
arch-port edit changed pipe's mutex initializer import between two runs;
the raw guest probe used the earlier objects in `results/u-imports-20261001/`.
It loaded five
source-derived objects in a four-vCPU KVM guest using the F loader. One
pointer-free pipe control verified; eventfd, pipe, brd and dummy probes
failed to open because of unresolved sections or imports. This is an
admission probe, not execution or takeover of those components. See
`STATUS.md` for the counts and next step.
