# eBPFOS

eBPFOS asks whether a running Linux machine can replace the operating system
beneath unmodified applications, one live object at a time, until Linux is
only the bootstrap implementation.

> Object identity and abstract state persist; implementations may die.

Every file, pipe, socket, task policy and device queue is reached through a
stable handle and a typed contract. Its implementation can be swapped at run
time with checked state migration, atomic cutover and rollback. Linux boots
the machine, supplies the first implementation of every object, and serves as
the semantic oracle for its successors.

Two problems are solved together:

1. **Replaceable components** — the runtime that admits, publishes, migrates
   and rolls back component packages (L1).
2. **Automatic componentization** — turning Linux code into isolated compat
   components by discovering object ownership and replacing cross-boundary
   pointers with handles (L2), which verifier-strict clean components then
   replace (L3).

See [`docs/design.md`](docs/design.md) for the architecture and the arena
trade-off, and [`docs/implementation.md`](docs/implementation.md) for the
current lanes and experiments. This is an early research prototype.

## Build and test in KVM

```sh
git clone --recurse-submodules https://github.com/eunomia-bpf/ebpfos.git
cd ebpfos
make kvm-test
```

Execution results count only from a real 4-vCPU KVM guest; raw runs are
written under `results/`. The bounded admission protocol model is checked with:

```sh
make formal-setup formal-check formal-mutants
```
