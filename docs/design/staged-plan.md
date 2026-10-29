# Staged plan

The [frozen end-state design](../design.md) remains the goal. This page owns
the delivery stages; [changes.md](changes.md) retains the dated decisions.
Repository work and evidence rules live in [AGENTS.md](../../AGENTS.md).

## Delivery order

1. **Dyn link of the running kernel.** Replace component versions live,
   globally, per process or per object, with rollback. The interfaces and
   checks are in [linking.md](linking.md).
2. **Whole kernel in eBPF form.** Compile unmodified source and build the
   image ahead of time: the verifier and JIT run at build time, and their
   machine code replaces the native body of every compiled function, boot
   code included. Run a workload and compare it
   with native Linux. Uncompilable functions remain whole native functions,
   under [compilation.md](compilation.md).
3. **Grow the verified tier.** Expand independent function proofs and complete
   closures through generic compiler and verifier rules. Changed functions
   also satisfy the differential effects contract. The whole-image failure
   table determines the work, as specified in AGENTS.md.
4. **End state.** All kernel code is verified eBPF except single-instruction
   KOperations. Native and trusted exceptions are zero. New KOperation work
   is deferred during the current stages.

## Program tiers

| Tier | Meaning |
|---|---|
| Verified eBPF | The program passes the verifier under its recorded contracts and [scope options](verifier-scope.md). Only this tier carries the corresponding verifier safety claim. |
| Trusted eBPF | Unmodified kernel source compiles but does not yet verify. A privileged load performs verifier rewriting and fixups (call resolution, relocations and inlining), without the safety proof. The administrator trusts the source, compiler and supplied stack sizes, as with native kernel modules. |
| Native | Original or rebuilt source executes natively while compilation or verification coverage is incomplete. It is a counted staged exception. |

Inspection and results report all three counts separately. A program's tier
is recorded; moving to trusted eBPF does not establish verification. ALLBPF
uses the existing entry link and transaction interface, without a separate
journal or a false proof flag.

## Constraints

Nothing is inserted on an ordinary call path that the original Linux
function did not run. Checks happen at load or link time. Compiler and linker
rules are generic, with one framework for all versions and bindings.
A compiled function stays native only when the LLVM BPF backend cannot emit
it or the JIT cannot emit it. Inline assembly is carried as native instruction
bytes in the trusted tier; a KOperation is needed only for the verified tier. A verifier rejection places it in the trusted
tier, not in native. No tool refuses a function or component before the
compiler, verifier or JIT decides. A check that predicts or repeats their
decision, keeps a stale limit, or encodes a policy with no design reason is
not added, and is deleted when found. Every mechanism applies to all
instances at once: all functions, all binding points, all types and all
objects, derived automatically from the source and BTF. No mechanism is
adopted, configured or reviewed one instance at a time. A failure class is
fixed by one generic rule, however small the class.
[Shared data](shared-data.md) describes the separately specified update and
first-access migration work.

Excluded routes are private kernel text per address space, private copies of
whole callee graphs, executor-root/handle dispatch per invocation, inserted
index guards or loop budgets, and whole-module replacement under
stop-machine.
