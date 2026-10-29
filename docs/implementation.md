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
- **Formal.** The movable Lean project proves scoped consistency, local composition, mixed trust and conditional return, including snapshot and in-place byte-copy algorithms. Three instance interpretations and the paper name checked declarations; native allocation, compiler/JIT and weak-memory interfaces remain explicit.
- **Tooling.** There is one evaluation command, a KVM guest package, and the pytest and lit tests.

## Schedule

| # | Item | Lane |
|---|---|---|
| C1 | **Done.** Per-CPU `%gs` rule in the production compiler: existing KOperation, then inlined `bpf_this_cpu_ptr`, then the whole function stays native; [compiler and KVM evidence](../experiments/p-compiler/c1/analysis.md) | P |
| C2 | **Done.** Indirect calls as callx: LLVM emits callx, the verifier types the call by the field's BTF prototype at load time, the JIT emits a native indirect call; [production compiler and KVM evidence](../experiments/p-compiler/c2/analysis.md) | P |
| C3 | **Done.** Frames over 512 bytes in LLVM, the JIT and the verifier; configurable native-stack budget and full-width slot tracking; [compiler and KVM evidence](../experiments/p-compiler/c3/analysis.md) | P |
| C4 | **Done.** Native INTEGER/MEMORY register and stack arguments, by-value records and results retain the x86 ABI through global contracts, native entry links, kfuncs and callx; pointer fields keep their contracts. Merged; make test and KVM pass. [Evidence](../experiments/p-compiler/c4/analysis.md). | P |
| C5 | **In progress.** Kernel-global storage is the largest remaining class in the latest completed records. Linker labels keep scalar addresses; encoded scalar loads and stores need no run-time check; constant copies lower to stores before binding. Continue the remaining layout cases and re-rank when WK publishes its refreshed census. [Class order](../experiments/p-compiler/c5/class-order.csv). | P |
| L1 | **Done:** entry-replacement bpf_link, native and trusted program ABI, one journal transaction for reserved/ftrace entries, update/detach/pin; ioctl interface removed. Merged; make test and KVM pass. [CSV](../experiments/v-linking/l1/results.csv). | V |
| L2 | **Reopened — COMPFIX in progress:** replace caller unioning with private inline, noinstr and unpatchable members per component; republish every holder of a changed shared member in one L1 transaction. Regenerate the W2 catalog and validate its entry transaction in KVM. | COMPFIX |
| L3 | **Done:** cgroup entry attachments compose disjoint syscall and operations selections; update, pin/reopen, detach, fork/exec, inheritance and retirement pass KVM. Merged; make test passes. [CSV](../experiments/v-linking/l3/results.csv). | V |
| L4 | **Done:** eligible constant tables supply generated Native/BPF operations-map objects; live BTF resolves named fields; per-object update/pin/detach and bpftool listing pass KVM, including native padding. Merged; make test passes. [CSV](../experiments/v-linking/l4/results.csv). | V |
| L5 | **In progress:** production ownership facts across shared private holders, configured source users with every private holder and declared opaque population-lifetime functions prepare atomic publication across component objects; scalar field offsets relocate through native record arguments; static added fields use shared side storage beside retained pointer and aggregate fields, and bounded live populations of nested records and arrays migrate within declared allocation capacity while protocol fields stay in place. Owned-type/population admission, dynamic side fields and general layout-policy integration remain V work. [CSV](../experiments/v-linking/l5/results.csv). | V |
| L6 | **In progress:** verified context-only rule programs, bpf_link update/removal, prepared version sets, retained decisions and generic pointer caches pass make test and focused KVM cgroup/object-sampling, NET_RX inheritance and cached-dispatch counter checks ([CSV](../experiments/v-linking/l6/results.csv)). Production syscall/object/shared-slot quiescence, general deferred-work integration and replacement of L3 remain open. | LATEBIND |
| X1 | **Done.** Production ownership analysis and BTF tag emission feed the upstream bounded scalar-region rule for allocated and kernel-BTF objects. Merged; make test and KVM pass. [Evidence](../experiments/u-verifier/x1-production/analysis.md). | U |
| X2 | **Done.** Whole-source constructors and writer bounds emit field-range BTF tags; the upstream verifier refines scalar reads and preserves ranges at writes. Merged; make test and KVM pass. [Evidence](../experiments/u-verifier/x2-fields/analysis.md). | U |
| X3 | **Done.** Default source progress contracts and E/F policy; source-unit scopes and named verifier uses are recorded per function. Merged; make test and KVM pass. [Evidence](../experiments/u-verifier/x3-defaults/analysis.md). | U |
| X4 | **In progress.** Work from the latest completed failure records, largest first; caller-argument contracts are the current verifier class. Direct-callee and retained-declaration requirements are merged and validated. Explicit source BTF non-NULL forwarding is now implemented with compiler-emitted contracts excluded from source inference; focused checks and paired KVM pass, while detached make test is running. Whole-image gain remains unmeasured; re-rank on WK refresh without waiting. [Class order](../experiments/u-verifier/x4-required-calls/class-order.csv), [CSV](../experiments/u-verifier/runs.csv). | U |
| W1 | **Done.** Privileged trusted load path: rewriting and fixups without the safety proof, with the tier recorded; [code and KVM evidence](../experiments/wk-whole-kernel/w1/analysis.md) | WK |
| TIER | **In progress, outside lane order.** Source plans request `auto`: normal verification before a trusted retry, with function counts and rejection reasons. Rebuild `image-link` for these plans and use matching image/BTF inputs. KVM loader and source-C import controls pass; the full W2 component build is running. | TIER |
| W2 | **Done.** Every prepared compiled function linked in place through one L1 transaction, BusyBox output matched native Linux, and all entries restored in KVM; merged code passes make test. Whole native exceptions remain declared ([analysis and tiers](../experiments/wk-whole-kernel/w2/analysis.md)). | WK |
| W3 | **Done.** Full prepared source image boots, runs BusyBox and evaluation workloads, matches separate native Linux outputs, and compares direct trusted-source call cost, mixed-image syscall cost and parallel hash throughput. Merged; make test and KVM pass. [Evidence](../experiments/wk-whole-kernel/w3/analysis.md). | WK |
| W4 | **Blocked on operator action.** do_syscall_64 requires STI, for which the approved plan has no existing KOperation and explicitly defers new KOperations. The low-level C paths remain native; W3 functional workloads are not eBPF-path evidence. [Blocker](../experiments/wk-whole-kernel/w4/runs.csv). | WK |
| W5 | **Done.** Source mmap cgroup canary with peer selection and rollback under the full prepared image; matching native/eBPF/livepatch/sched_ext workloads and whole-image performance across separate boots. Merged; make test and KVM pass. Native exceptions remain. [Evidence](../experiments/wk-whole-kernel/w5/analysis.md). | WK |
| A1 | **In progress.** Shared kernel JIT ELF export, KVM source-batch export, strict objtool and scalar/per-CPU regressions work. The first linked boot exposed a W2-versus-defconfig source-layout mismatch. Building a pilot from W2 configuration and the current JIT before re-export/link/native comparison. [Object contract and input paths](../runtime/aot/a1-format.md); raw failed boot: `results/aot-a1/linked-pilot-first/`. | AOTJIT |
| A2 | **In progress.** The function-section identity image boots in KVM and matches native BusyBox, low-level, direct-call and hash workloads. JIT object import, image/CSV tiers, patch-table replacement and final BTF-ID resolution are implemented in [the AOT linker](../tools/aot/README.md). Full checks are running; A1's original-function objects are the next image input. | AOTLINK |
| F1 | **Done:** one-buffer transfer refines snapshot semantics under proved static order; arbitrary finite growth/compaction fields, frames, counts and bounds check; recovered full tests and final KVM pass; [completed item](../experiments/formal-f1/analysis.md). | FORMAL |
| F2 | **Done:** one-buffer epoch and available continuation; current-data compaction and explicit retired-tail clearing, exact zero-tail return and added-field independence are proved; recovered full tests and KVM pass; [completed item](../experiments/formal-f2/analysis.md). | FORMAL |
| F3 | **Done:** concrete same-heap growth/return epochs, certified original store steps and local rolling batches are proved; native current-data/clear/exactness guards and final KVM pass with recovered full tests; [completed item](../experiments/formal-f3/analysis.md). | FORMAL |
| F4 | **Done:** paper and supplied RELWORK positioning name in-place ordering, bounded record effects, explicit spare-capacity return and three same-buffer interpretations; recovered full tests and final proofs/paper KVM pass; [completed item](../experiments/formal-f4/analysis.md). | FORMAL |
| F5 | **Done:** native arena allocation, typed pointer-graph migration and current-data retained return; x86-TSO publication and switch linearizability with instruction serialization proved. Merged; make formal, recovered make test and KVM pass. Compiler/JIT excluded. [Result](../experiments/formal-obligations/analysis.md). | FORMAL |
| F6 | **Blocked on U pointer-contract compiler prerequisite, full retry running:** outermost rule decisions now compose with concrete native graph transfer/return; queued work blocks movement even when a cache is idle, and publication makes old caches stale. Three instances/paper and make formal/KVM pass. Earlier test_btf_readonly_memory order/idempotence failures remain recorded. Compiler/JIT fixes excluded. [CSV](../experiments/formal-selection/results.csv). | FORMAL |

Later, and not scheduled now:
- new KOperations, which are deferred.

## Lanes

Five lanes work the items above in order: P, V, U, WK and FORMAL. Each lane lands code for its current item every hour. When an item is blocked, the lane moves to its next item and records the blocker in its lane CSV.
