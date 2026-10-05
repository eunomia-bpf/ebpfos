# Loop splitting through the C++ typed entry (2026-10-05)

The new `ebpfos-route-entry` producer emits a C function with the source's
native arguments and return type in `.text.ebpfos.entry`. The old loop pass
recognized only raw-tracepoint wrappers returning `i32`, and therefore
skipped these entries.

`p-loop-steps` now recognizes the producer's version-1 `ebpfos.route.entry`
metadata, including its entry/source identities and matching LLVM function
types. It uses `EBPFOS_ROUTE_SYMBOL`, as set by the unified driver;
`P_LOOP_ROOT` remains a diagnostic override. No source or IR text is parsed.

The completion guard preserves void and integer returns, and retains the
source call's ABI argument/return attributes on the private stepped call.
Source-only memory/progress promises are removed. The exported entry also
carries `ebpfos.resumable`: L1 must hold the original arguments, invocation
lease and per-CPU checkpoint until completion, and disregard the placeholder
return while the continuation flag is set.

An ordinary compiled caller still cannot call a yielding entry without
continuation propagation. `byval`, `inalloca` and `preallocated` arguments are
left unchanged because their call-local copies/allocations are not persistent
in-place memory. The native by-value fixture exposes a pointer argument in
LLVM despite the source passing a struct by value; treating that pointer as
persistent would reset the loop's memory on each step.

## Verification and limits

- Existing native differential: **5,000 cases pass**.
- New differential uses the actual C++ entry producer and binary fixture BTF:
  **3,000 cases pass** across void, `u64` and signed `i8` results. Full memory,
  prelude-once execution, early exits, 64-iteration chunk boundaries and final
  returns match the original functions. All three objects emit directly
  through LLVM BPF codegen. Ordinary-caller and by-value cases stay unchanged.
- Canonical `set_dumpable` source through the C++ producer, matching pinned
  BTF/native ABI dictionary, then loop split/inlining/codegen: BPF object
  emitted with an 8-byte frame. This is **host compiler evidence only**.
- Existing private per-CPU KVM regression passes the stock verifier and runs
  **252 entries / 84 logical calls**, final counter 128. It uses the diagnostic
  function route, whose existing L1 invocation scope already owns step state.

The new direct-slot kernel implementation does not yet initialize that step
scope or re-enter on pending. Thus **typed direct-entry KVM execution is not
claimed**. Compiler integration is ready for that runtime contract; enabling
the pass alone does not provide it. No verifier code or limits were changed.
Nested loops, pointer checkpoint state, pre-loop snapshots and bounded-loop
iterator lowering remain unsupported. Open resource scopes still cause
stock-verifier rejection at a yield.

LLVM/Clang **18.1.3**. The KVM regression reuses the Linux **7.1.8** image in
`.build/p-loop-kernel/arch/x86/boot/bzImage`, SHA-256
`fdbcccaffc174a184149d0f28484eef18e477f08fe55ff26292a27a144cbe3a6`.
Raw: `results/p-loop-typed-entry-20261005/{existing.log,typed-complete.log,
canonical-host.log,kvm-regression/}`. The canonical diagnostic object stays
under `.build/p-loop-steps/direct/`; large intermediate IR is deleted.

**Unified count movement remains unmeasured**: M2 still has no completed
full-cohort direct-entry KVM round. No compiled/admitted/running gain is
claimed. The legacy regression adds **zero** production substitutions.
Next: wire L1's step scope into the direct entry, run the unified cohort, then
use its first-stage loop/x86 failures to rank further lowering.
