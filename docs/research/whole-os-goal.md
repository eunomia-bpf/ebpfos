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

The historical blocker `E3 forensic marker was not observable` reproduced on
both lab and Will with guest TSC/watchdog instability.  It was isolated to the
legacy recovery admission identity check and fixed by kernel commit
`96ac9a5280c4469fe9102e2622fd809239208ad1`: a legacy BPF route has a program
identity even when it has no signed binding.  Clean run
`goal-e3-final-20260817T184959Z` and later signed/split canonical runs observe
the marker and complete recovery despite the independent TSC warning.  Treat
any recurrence or missing marker as a hard failure; do not regress this gate.
Do not claim whole-OS replacement from compilation, attachment, hook coverage,
or partial guest markers. Measure application continuity, abstract-state
correctness, authority preservation, rollback, and remaining calls into retired
Linux implementations.


## Independent component-verifier unit entry adapter (2026-09-21)

An independent verifier unit extracted from the aggregate is a *component
provider*, not a bare subprogram: the kernel enters an admitted component with
`bpf_prog_run(provider, call->context)`, so `r1` is the 304-byte
`ebpfos_component_call_frame` and `r2..r5` are undefined. The unit's entry
component (`copy_strings` here) has LLVM ABI `(i32, ptr, ptr)`, so its body's
first instruction read an argument register the kernel never set and the load
failed at instruction 0 with `R3 !read_ok`.

`component_verifier_unit` now prepends a typed adapter derived solely from the
authenticated `component-entrypoint-contract.json`: one `frame->input` load per
declared argument (8-byte slot per contract index, 32-bit load for a scalar of
at most 32 bits, 64-bit for a koperation handle or arena offset), emitted in
descending register order so every load consumes the frame pointer in `r1`
before argument 1 overwrites it. The adapter is generated dispatch: it is
recorded as `entry_adapter_*` in the unit manifest and stays out of
`restoration_instruction_map`. Every projected record (kfunc relocations,
terminal pairs, bounded-memory KOperation, BTF globals, subprogram entries)
must be shifted onto the unit's axis by `entry_adapter_instructions`, and the
adapter owns `func_info` record 0 at offset 0 because the kernel requires the
first func_info record to be the program entry.

The compiler loads with `BPF_F_SLEEPABLE | BPF_F_EBPFOS_INVARIANTS`, so
`ebpfos_component` is false and `syscall_prog_is_valid_access` accepts any
offset below `U16_MAX`; the frame reads verify without changing the load flags.
Unsupported ABI kinds, unbound pointer arguments, and more arguments than
registers all fail closed. No function/address special case, invented scalar,
or verifier change is involved.

### Next frontier: unreached bounded loop in the entry component

With the adapter, func_info and arena association fixed, the unit loads and
verifies 507,983 instructions before the pinned verifier stops at
`127: (1d) if r2 == r6 goto pc-47` with `The sequence of 8193 jumps is too
complex` (`BPF_COMPLEXITY_LIMIT_JMP_SEQ` is 8192 in
`kernel/kernel/bpf/verifier.c`). Unit pc 127 is aggregate pc 111889 inside
`copy_strings`, byte-identical in both programs.

This is a genuine frontier, not an artifact of the adapter: no projection
family in the *aggregate* manifest names instruction 111889 either. The
aggregate never reached it because it previously failed much earlier (131131)
and because the unit is the first standalone program to run this component to
exhaustion.

Resolved as an explicit proof obligation rather than a projection. The loop is
`copy_strings`' inner page-chunk copy loop (`kernel/fs/exec.c:481-526`); a
second loop in the same function (unit pc 162 / aggregate 111924, back to
111827) is the same shape. `len` *is* bounded at `MAX_ARG_STRLEN` by
`valid_arg_len`, but `MAX_ARG_STRLEN` is `PAGE_SIZE * 32` = 131072 and the
verifier's unroll budget is `BPF_COMPLEXITY_LIMIT_JMP_SEQ` = 8192, so the loop
is bounded yet not unrollable. No pointer-provenance relation names
`copy_strings` at all -- it carries only `koperation-confined-pointer-argument`
and `bounded-arena-pointer-argument` -- and it appears in none of the
bounded-loop families, so the LLVM sidecar proves no iteration shape to lower.
The `strnlen_user` word scan in the same closure *is* covered and is
discharged, so the check discriminates.

The generator now reports every backward edge whose owning component no
bounded-loop projection covers, in the manifest's `unproven_bounded_loops`,
with the unit and source instruction of the edge and the missing proof. The
emitted program is unchanged; the obligation is named at compilation instead of
surfacing as a load-time jump-complexity failure. The next step is to give the
LLVM pass a relation for this copy loop shape (chunk-wise copy with a
page-aligned remainder) and lower it finitely, or to drop this component from
the unit closure; weakening the verifier or deleting the back edge is not a
step.

Never expose or commit assistant/GitHub credentials. Preserve unrelated work. If a
dependency or experiment is blocked, continue with the nearest independent
model, instrumentation, adapter, or test obligation instead of stopping.
