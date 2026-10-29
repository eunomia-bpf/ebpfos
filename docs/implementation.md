# Current implementation work

Decisions are in [design/README.md](design/README.md) and [../formal/design.md](../formal/design.md). Rules are in [../AGENTS.md](../AGENTS.md).

This file is the schedule. An item is done when three things hold:
- it is merged on main;
- `make test` passes;
- it works in a KVM run.

Progress is measured by items done, not by function counts. Each lane works its items strictly in order, with no dates, and aims to finish them tonight (operator, 2026-10-28).

## What exists

- **Compiler.** The compiler builds the whole image from unmodified source through one driver. A function that cannot be lowered stays native as a whole.
- **Verifier.** Its rules include the typed-pointer store, kfunc-style argument contracts and raised budgets. Source protocol-loop contracts (option E) and type authority (option F) are the defaults; per-function scope records distinguish policy from actual use.
- **Entry links.** The kernel journal patches function entries in place, with generations, multi-function transactions, rollback and stack-checked retirement.
- **Binding.** Binding works per task (through the syscall table) and per object (at open).
- **Native versions.** Native versions are built from source and relinked live, including syscall entry, page fault, `__switch_to` and virtio-blk.
- **Components.** The component command packages entry programs with their members. It checks callback selection and link-time compatibility. Disjoint table bindings compose.
- **Formal.** The Lean development has the core consistency results and a plugin-host instance, and the paper is started.
- **Tooling.** There is one evaluation command, a KVM guest package, and the pytest and lit tests.

## Schedule

| # | Item | Lane |
|---|---|---|
| C1 | **Done.** Per-CPU `%gs` rule in the production compiler: existing KOperation, then inlined `bpf_this_cpu_ptr`, then the whole function stays native; [compiler and KVM evidence](../experiments/p-compiler/c1/analysis.md) | P |
| C2 | **Done.** Indirect calls as callx: LLVM emits callx, the verifier types the call by the field's BTF prototype at load time, the JIT emits a native indirect call; [production compiler and KVM evidence](../experiments/p-compiler/c2/analysis.md) | P |
| C3 | **Done.** Frames over 512 bytes in LLVM, the JIT and the verifier; configurable native-stack budget and full-width slot tracking; [compiler and KVM evidence](../experiments/p-compiler/c3/analysis.md) | P |
| C4 | **In progress.** Native stack arguments, by-value records and hidden integer result buffers pass ordinary global verification and KVM calls through native entry links, kfuncs and field-typed callx. Pointer words in record arguments preserve non-NULL, span, const and address-space contracts; bare native entries require the matching BTF field declaration. Buffer/count contracts follow source argument indices. The production compiler and native BTF encoder use the x86 layout. Pointer-bearing record result contracts remain open. | P |
| C5 | Remaining compile-failure classes, largest first, one generic rule each | P |
| L1 | **Done:** entry-replacement bpf_link, native and trusted program ABI, one journal transaction for reserved/ftrace entries, update/detach/pin; ioctl interface removed. Merged; make test and KVM pass. [CSV](../experiments/v-linking/l1/results.csv). | V |
| L2 | **Blocked on P C4 entry ABI completion:** minimal components, one-object packaging and final native-symbol bindings are merged and pass focused KVM. One source entry can update multiple native targets atomically. WK owns the full-set W2 integration. [CSV](../experiments/v-linking/l2/results.csv). | V |
| L3 | **Done:** cgroup entry attachments compose disjoint syscall and operations selections; update, pin/reopen, detach, fork/exec, inheritance and retirement pass KVM. Merged; make test passes. [CSV](../experiments/v-linking/l3/results.csv). | V |
| L4 | **Done:** eligible constant tables supply generated Native/BPF operations-map objects; live BTF resolves named fields; per-object update/pin/detach and bpftool listing pass KVM, including native padding. Merged; make test passes. [CSV](../experiments/v-linking/l4/results.csv). | V |
| L5 | **In progress:** configured archive recipes supply source layout users for atomic publication across component objects; static added fields use shared side storage, and bounded live populations of nested records and arrays migrate while protocol fields stay in place. Owned-type/population admission, dynamic side fields and general layout-policy integration remain V work. [CSV](../experiments/v-linking/l5/results.csv). | V |
| X1 | **Done.** Production ownership analysis and BTF tag emission feed the upstream bounded scalar-region rule for allocated and kernel-BTF objects. Merged; make test and KVM pass. [Evidence](../experiments/u-verifier/x1-production/analysis.md). | U |
| X2 | **Done.** Whole-source constructors and writer bounds emit field-range BTF tags; the upstream verifier refines scalar reads and preserves ranges at writes. Merged; make test and KVM pass. [Evidence](../experiments/u-verifier/x2-fields/analysis.md). | U |
| X3 | **Done.** Default source progress contracts and E/F policy; source-unit scopes and named verifier uses are recorded per function. Merged; make test and KVM pass. [Evidence](../experiments/u-verifier/x3-defaults/analysis.md). | U |
| X4 | **In progress.** Instruction/state budgets and checked read-only global results, including in-place permanent kernel data, composed calls and bounded offsets, are merged, pass make test and work in KVM. Remaining failure order and whole-image gain still require WK's current census. [CSV](../experiments/u-verifier/runs.csv). | U |
| W1 | **Done.** Privileged trusted load path: rewriting and fixups without the safety proof, with the tier recorded; [code and KVM evidence](../experiments/wk-whole-kernel/w1/analysis.md) | WK |
| W2 | Every compiled function linked in place as eBPF through L1, in one transaction, then restored. **In progress:** catalog source intake uses V component packaging and the native storage binder; Linux source with native direct imports and callbacks executes and restores in KVM. The complete transaction is being repaired through generic load and ABI rules. Unlowerable whole components remain native; remaining transaction integration is WK work ([lane CSV](../experiments/wk-whole-kernel/w2/runs.csv)). | WK |
| W3 | Boot, BusyBox and the evaluation workloads running on the eBPF kernel, compared with native Linux for output and per-call cost. Pending W2; the separate-boot runner is implemented and KVM tested. | WK |
| W4 | The page-fault, context-switch and syscall C paths running as eBPF. Pending the preceding items; retained privileged-instruction/exception lowerings need P C5, while new KOperations remain operator-deferred ([lane CSV](../experiments/wk-whole-kernel/w4/runs.csv)). | WK |
| W5 | Evaluation: a per-cgroup canary with rollback, a comparison with livepatch and sched_ext, and whole-kernel performance. Pending the preceding items; the cgroup canary is implemented and KVM tested. | WK |
| F1 | **Done:** observation-preserving byte read/store commutation, full-byte scope framing and retained-field resource composition are proved; full host/compiler tests and final KVM pass; [completed item](../experiments/formal-f1/analysis.md). | FORMAL |
| F2 | **Done:** whole field-store ISA/source refinement, exact byte effects, current-memory return, original write authority and visible-byte framing are proved; full tests and KVM pass; [completed item](../experiments/formal-f2/analysis.md). | FORMAL |
| F3 | **Done:** actual LLVM/ELF field-reader certificates and byte decoder contracts are checked; full shared-tool tests, KVM proofs/native examples and verified/JIT native comparisons with interleaved private updates pass; [completed item](../experiments/formal-f3/analysis.md). | FORMAL |
| F4 | **Done:** paper and supplied RELWORK positioning name finite byte contracts, complete exported field-reader traces, all-byte authority and the private/public decoder distinction; full tests and final proofs/paper KVM pass; [completed item](../experiments/formal-f4/analysis.md). | FORMAL |

Later, and not scheduled now:
- bootstrap (P8): a loader admits every component before handoff, and the verifier and JIT themselves run as components;
- new KOperations, which are deferred.

## Lanes

Five lanes work the items above in order: P, V, U, WK and FORMAL. Each lane lands code for its current item every hour. When an item is blocked, the lane moves to its next item and records the blocker in its lane CSV.
