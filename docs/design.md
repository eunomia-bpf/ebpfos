# Design

This document is current as of 2026-10-25. It replaces [history/2026-10-12-design.md](history/2026-10-12-design.md), which still holds the full property arguments (P1–P10), the proof plan and the prior-system comparison; those still apply except where this page changes a decision. The operator's statements behind each change are in [user-instruction.md](user-instruction.md).

## End state (unchanged)

eBPFOS is a kernel in which every piece of kernel code is an eBPF program, produced automatically from unmodified Linux source, statically verified, JIT-compiled, and replaceable while the system runs. The only machine code that is not compiled eBPF is the set of KOperations: single machine instructions whose semantics an eBPF proof sequence states and the verifier checks.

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

## Architecture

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
  - `task_views.c`: a task selects its syscall versions at its own syscall boundary, and fork inherits the selection.
  - `function_views.c` and `file_views.c`: an object resolves its operations once at creation. Asynchronous work on the object follows the object's version.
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
| Differential contract: effects that depend on the change stay within the original's effects | changed versions | `tools/componentizer/effects`, `runtime/compatibility.py` |
| Co-running compatibility of shared state | per-process and per-object versions | `runtime/source_checks.py`, `tools/rt.py object-link` |
| Link-unit completeness | inlined functions | `runtime/link_units.py` |

A version that fails a check is not linked. Nothing is inserted into a version to make it pass.

## Scale: current numbers (whole image, 20,965 functions)

| Dimension | Value | Source |
|---|---|---|
| Compiled to eBPF | 16,540 | census 2026-10-24 |
| Running in place as verified eBPF | 1,465 (3,707 on 10-19; regression under repair) | census, regression matrix |
| Relinkable with a native version | pending (F1) | V |
| Bindable per process or per object | pending (F2) | RT |
| Real fixes reaching the verifier | 57/100 | change study |
| Changed pairs decided by the differential contract | 20/103 checkable, 6 allowed | change study |

## Code map

| Area | Location | Owner | State |
|---|---|---|---|
| Journals, generations, retirement | `kernel/kernel/ebpfos/function_entries.c` | RT, V | current |
| Per-process and per-object views | `task_views.c`, `function_views.c`, `file_views.c` | RT | current; merge into one views module |
| Handle runtime (executor roots, bundles, epochs) | `executor_root.c`, `component_graph.c`, `core.c`, `step_scope.c` | RT | superseded by journals; retire what current paths do not use |
| Program admission (map leases, sealing) | `admission.c` | RT | shared by views and KOperations; keep |
| KOperations | `koperation.c`, `fault_*`, `percpu_*`, `locked_*`, `buffer_*`, `rdmsr.c`, `wrmsr.c`, `sfence.c`, `user_access_window.c`, `irq_restore_if.c`, `invalid_opcode.c`, `pointer_tag.c` | P | current |
| Native boundary | `checked_dispatch.c`, `native_set.c`, `native_inline.c` | P | current |
| Compiler | `tools/componentizer` | P; `effects/` U | current |
| Linker CLI and host runtime | `tools/rt.py`, `runtime/` (217 flat files), `runtime/host` | RT, V | group into `runtime/link`, `runtime/process`, `runtime/native` and `runtime/measure` |
| Census and evaluation | `tools/whole_image`, `tools/change_study*.py`, `experiments/wk-whole-kernel/*.py` | WK | move into `tools/eval` |
| Guests | `tools/kvm_guest.py`, `runtime/guest*.py` | WK | merge into one |

Every code move runs the frozen in-place lists (the 3,707 and 1,465 names) and loses nothing.

## Not in the design

- Run-time checks inserted into versions: the checked compile mode, index guards and loop budgets (retired 2026-10-25).
- Per-address-space private kernel text views.
- Per-process private copies of whole callee graphs.
- A per-call invocation path (executor root, handle table) for replaced functions.
- Switching a whole module at once under stop-machine.

## Evaluation

- **RQ1 coverage:** verified eBPF in place, and relinkable with native versions, across the whole image.
- **RQ2 cost:** per-call cost (a direct jump), switch time against livepatch, memory for per-process versions.
- **RQ3 switching:** per-process and per-object consistency, transactions and rollback.
- **RQ4 safety:** the verifier refuses faulty versions (done).
- **RQ5 usefulness:** agent evolution, and real fixes trialled per process against livepatch.
