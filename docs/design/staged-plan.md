# Staged plan

## Rules

- **No added run-time checks.** Nothing runs on the call path that the original Linux function did not run. Every check happens at link time: the verifier, BTF and ABI types, execution context, the differential contract and co-running compatibility.
- **Zero per-call cost from linking.** A linked function is entered by a direct jump at its own entry. The kernel's existing callers are unchanged.
- **Automatic.** Only generic compiler and linker rules. No per-function cases, no hand or AI rewriting.
- **One framework** for every function, version and binding.

## Delivery order

1. **Dyn link of the running Linux kernel (now).** Every function becomes a relinkable symbol. Any version switches in place, globally, per process or per object, at zero per-call cost, with rollback. Until a function's verified eBPF version exists, its version may be native code built from source. A native version is a counted, staged exception, not part of the end state.
2. **Verified eBPF versions grow toward the end state.** This happens from two directions:
   - unmodified functions compiled and verified (the whole-image census);
   - changed functions (agent edits, real fixes) verified and checked against their original by the differential contract.
3. **End state.** Every function runs as verified eBPF. Native exceptions are zero.

## Trusted eBPF tier

At the operator's request (2026-10-28), unmodified kernel-source programs may
load through a privileged trusted tier while verification coverage grows.
The existing verifier performs instruction preparation, call resolution,
relocations and JIT fixups, without the safety proof. The administrator trusts
the source, compiler and supplied stack sizes, as with native kernel modules.
Only the verified tier carries the verifier's safety claim. Program inspection
and run results distinguish verified, trusted and native counts. Trusted
programs use the existing entry link and transaction; no per-call checks are
added. The end state remains verified eBPF with zero native exceptions.

## Architecture as built

The interface in [linking.md](linking.md) supersedes the ioctl journal interface and the per-task table described here. The mechanism stays the same.

```
unchanged Linux callers
   │  call f   (unchanged instructions)
   ▼
entry of f: 5-byte NOP ── patched at switch time ──► jmp to f's active generation
   │                                                  ├─ native original (generation 0)
   │                                                  ├─ verified eBPF version (JIT)
   │                                                  └─ native version from changed source (staged)
per-task syscall table ──► the task's selected syscall versions
object creation (open, ...) ──► per-object operations table, resolved once
interrupts, softirqs, kernel threads ──► the global binding
```

- **Journals** (`kernel/kernel/ebpfos/function_entries.c`). A journal owns a set of entry slots and their generations. A switch is all or nothing:
  - cold preparation and checks;
  - one batched text update through the stock x86 text patcher or direct ftrace;
  - one visibility point;
  - rollback to the previous generation if any step fails.

  Old code is retired only after a stack check shows that no frame can still be inside it.
- **Link units.** A function that exists only inlined in the image is switched together with the callers it was inlined into. Units are computed from LLVM source declarations and the final ELF inline ranges.
- **Per-process and per-object bindings.**
  - `kernel/kernel/ebpfos/views.c`: a task selects its syscall versions at its own syscall boundary, and fork inherits the selection.
  - `kernel/kernel/ebpfos/views.c`: an object resolves its operations once at creation. Asynchronous work on the object follows the object's version.
  - Interrupts and kernel threads keep the global binding.
  - A per-process version contains only the changed functions; every other call goes through the global entry, so a global fix reaches every process.
- **Native boundary.** A compiled function calls functions outside itself directly at their existing kernel symbol or stock kfunc. The call is prototype-checked at link time and never re-provided by a compiled copy.
- **KOperations** (`koperation.c` and the per-opcode files). They lower assembly and privileged instructions for the eBPF tier.

## Link-time checks

| Check | Applies to | Where |
|---|---|---|
| BTF prototype and ABI of every binding | all versions | `function_entries.c` (`entry_export`), `tools/rt.py` |
| Execution context (sleepable, IRQ, RCU) | all versions | journal preparation |
| Stock verifier, with field invariants proved at every write site | eBPF versions | kernel verifier |
| Differential contract: effects that depend on the change stay within the original's effects | changed versions | `tools/componentizer/effects`, `runtime/link/compatibility.py` |
| Co-running compatibility of shared state | per-process and per-object versions | `runtime/link/source_checks.py`, `tools/rt.py object-link` |
| Link-unit completeness | inlined functions | `runtime/link/link_units.py` |

A version that fails a check is not linked. Nothing is inserted into a version to make it pass.

## Not in the design

- Run-time checks inserted into versions: the checked compile mode, index guards and loop budgets (retired 2026-10-25).
- Per-address-space private kernel text views.
- Per-process private copies of whole callee graphs.
- A per-call invocation path (executor root, handle table) for replaced functions.
- Switching a whole module at once under stop-machine.

## Trusted eBPF tier (supplement, 2026-10-28)

There are three tiers. Every function's tier is recorded, and the headline reports the tiers separately.

1. **Verified eBPF.** The end state.
2. **Trusted eBPF.** The function is compiled from unmodified source and has not yet passed the verifier. It is loaded through the privileged staged path, the same path as native versions. That path runs the verifier's rewriting and fixup passes but not the safety proof. Its trust equals that of the native code it came from.
3. **Native.** Functions whose assembly has no KOperation, and functions that do not compile yet.

A function moves up a tier as compilation and verification improve. The goal of this stage is the whole kernel running in eBPF form, every function behind a link, with verification as a separate, rising tier.
