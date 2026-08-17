# Whole-OS composition goal

This is a persistent implementation goal, not a one-turn brainstorming task.
At the start of every turn, inspect `AGENTS.md`, the Git worktree, the kernel
submodule, recent commits, preserved `results/`, and the previous turn's
artifacts. Continue the highest-value unfinished step without repeating setup.

Build eBPFOS into an OS component model: Linux is the compatibility bootloader,
but after boot the implementation behind every stable OS object can be replaced
while unmodified applications continue to run. The target includes filesystems,
drivers, memory and I/O policy, networking, scheduling, security, and syscall
implementations. It is not a collection of `xxx_ext` hooks.

Treat the existing `kernel` submodule as the forked `eunomia-bpf/ebpfos-linux`
kernel tree. Verify its remote and pinned revision before changing it; do not
create a second vendored or generated kernel tree.

Drive implementation with a compact mathematical model. At minimum define:

- a component graph with typed imports, exports, stable object identities, and
  application-visible abstract state;
- an authority/capability lattice in which replacement cannot amplify rights;
- epochs and a linearization rule that place every in-flight operation wholly
  before or after a replacement;
- refinement obligations connecting an implementation to the abstract object;
- rollback, observation, and quiescence rules that work in production.

Use that model to choose the smallest end-to-end experiment that retires a real
Linux implementation for a measured workload. Prefer smart leverage over hook
count: shared dispatch, generated adapters, verifier-friendly state transfer,
profile-guided specialization, proof-carrying components, and reversible
cutovers are encouraged. Explore ambitious or strange designs when they reduce
engineering effort or reveal a stronger architecture, but convert each idea
into code, a falsifiable experiment, or a clearly rejected hypothesis.

Every turn must make concrete progress:

1. update the model or select one unresolved proof/implementation obligation;
2. implement the smallest meaningful vertical slice in eBPFOS or the pinned
   kernel submodule;
3. run the narrow test first and then `make kvm-test` when the change can affect
   the canonical path;
4. preserve raw KVM evidence under `results/` and report missing or failed
   oracles honestly;
5. commit validated work in small human-readable commits and push the current
   branch; leave a precise next step for the following turn.

The current reproduced blocker is `E3 forensic marker was not observable` on
both lab and will, with guest TSC/watchdog instability. Resolve or sharply
isolate that path before claiming the existing replacement experiment passes.
Do not claim whole-OS replacement from compilation, attachment, hook coverage,
or partial guest markers. Measure application continuity, abstract-state
correctness, authority preservation, rollback, and remaining calls into retired
Linux implementations.

Never expose or commit assistant/GitHub credentials. Preserve unrelated work. If a
dependency or experiment is blocked, continue with the nearest independent
model, instrumentation, adapter, or test obligation instead of stopping.
