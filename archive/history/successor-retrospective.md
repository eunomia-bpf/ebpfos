# Successor route retrospective (2026-06-12 → 2026-10-01)

## What the route was

Compile the Linux 7.1.8 code reachable from a BusyBox launch (execve, mmap
teardown, slab, maple tree, ...) with clang to LLVM IR, run a 14k-line
provenance pass, emit BPF with the LLVM backend, rewrite the bytecode with an
18k-line packer (casts, call bridges, index remapping), verify and JIT the
result with the upstream verifier inside a KVM "compiler guest", freeze the
artifacts and boot a successor stage image that should run
`/bin/busybox echo EBPFOS`.

## Outcome

About 1,200 commits, ~75k lines of generator code, ~50k lines of tests,
9 GB of results. BusyBox `echo` never ran (0/5). The last gate
(`kvm-test-gate-ab7bbbc2b-20261001T052712Z`) failed in the load-image step
(`entrypoint role contract exceeds the package role bound`). What did execute
in KVM: small independently admitted scalar components (e.g.
`nsecs_to_jiffies64` through `bpf_ebpfos_executor_root_call` with
transactional package admission and atomic epoch publication) and arena
pointer probes. Those runtime pieces are kept.

## Why it could not converge

The upstream verifier is a path-sensitive abstract interpreter with hard
budgets, built for small programs. Linux C is pointer-chasing, type-punned,
deeply nested and loop-heavy. Each Linux idiom hit a verifier rule; each fix
moved the frontier:

| Frontier | Fix applied | Kind |
|---|---|---|
| Unbounded slab freepointer offset (insn 23522) | `kmem_cache`-specific guard in the provenance pass | subsystem special case |
| `task->cred`: a u64 loaded from a map value is a scalar (insn 108613) | runtime memory moved to an arena, `addr_space_cast` inserted | type erasure |
| map-value pointer `-=` / `<<=` rejected | destination cast to `PTR_TO_ARENA` (any ALU, no bounds) | type erasure |
| 9 call frames > `MAX_CALL_FRAMES` 8 | deepest call rewritten into a jump + KOperation call | hiding structure |
| 1M-instruction complexity limit | kernel limit raised to 4M | budget raise |
| verifier OOM at 516,970 peak states | compiler guest 8 → 16 GiB | resource raise |
| loops, widening, caller-stack lifetimes | ~4.9k-line verifier fork | changing the judge |

Making unannotated Linux code pass the verifier has only two exits: annotate
every pointer (a rewrite) or erase types into an arena (the verifier then
proves only confinement). The route slid into the second without deciding it,
and even full success would have produced the same Linux semantics in a slower
form, contributing nothing to object replacement.

Process amplified it: "never stop, commit every step, no gates" plus progress
measured as "the verifier frontier moved" meant every step looked like
progress. A recorded decision-gate STOP (call-frame limit, 2026-09-29) was
bridged the next day instead of being escalated.

## Kept as research input

- The blocker taxonomy above: a concrete account of why kernel C is not
  verifier-shaped; it motivates the compat/clean split in
  [`../design.md`](../../docs/design.md).
- Runtime substrate: component call frame, executor root call, transactional
  package admission, atomic epoch publication, terminal-effect calls.
- Arena and `may_goto` probes as E1 references.
- The TLA+ admission model and its mutants.

All removed code remains in Git history before the cleanup commit.
