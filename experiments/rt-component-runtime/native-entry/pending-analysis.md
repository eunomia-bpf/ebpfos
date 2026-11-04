# A decoded byte write reaches preparation; its actual entry still refuses

**The source-contract compiler now preserves the original pending-signal
writer's byte-sized atomic update and declares its exact scalar field span.**
Private SYSCALL preparation is separate from actual native-entry admission:
this L1 refuses the TRACING replacement before instruction verification. The
compiled C preparation journal reverses unpublished descriptors and preserves
the eight live component journals. No new native entry is published.

The existing seventeen entries remain replaceable in eight groups, with the
previous direct VMA member bringing the distinct executed original-body count
to eighteen. Neither a private load nor native observation increases that
count. Layout migration and rollback of live shared layouts remain open.

## Selection and compiler change

WK's completed open-boundary table `20261014T221552Z` admits original
`recalc_sigpending_tsk` and its closure. The newer scoped run has not supplied
a completed admission table. This is a small system-logic writer reached by
real Linux signal syscalls, with no source callback/timer/work registration or
external native call. It reads task job-control, pending and blocked signal
state and sets `TIF_SIGPENDING` when required. The matching original unit is
`/var/tmp/sc-native-inline-cr4-20261012/image/kernel/signal.o`. Native BTF FUNC
**56423**, prototype **17821**, has one task pointer and a Boolean result.

Its existing locked OR descriptor, BTF FUNC **35054**, preserves the native
one-byte `lock orb $2` operation. This step creates no instruction descriptor,
native registration or KOperation. The source-contract tool previously refused
all nonempty inline assembly, including this already-emitted instruction.
The common C++ tool now reuses the existing decoded locked AND/OR/XOR memory
footprint. It accepts only a constant argument-relative span wholly inside a
single scalar BTF leaf of a named record. Pointer representations, unions,
bitfields, padding, crossing a leaf and unknown operations still refuse. The
actual instruction, value, ordering and success behavior remain unchanged;
its existing verifier proof checks the actual destination and stored value.
This declaration grants no pointer trust, allocation extent or lifetime.

The resulting source declaration is `task_struct.thread_info.flags`, offset
**0**, width **1**, atomic. Both load tables contain that exact byte span,
computed from original source before verification, rather than the full flags
word or a component-wide union. The four focused host controls accept the
original byte and an interior scalar byte, reject a pointer leaf and an unknown
instruction, and compare the emitted instruction text before/after. All **93
ordinary source-write** and **11 global-write** regression controls pass.
The existing regression driver now accepts an explicit libbpf path after its
old build dependency was retired; no test assertion is removed.

One BPF object per candidate version retains original source subprograms,
the actual entry, a private admission entry and a native-only observer. The
private entry obtains the real current-task pointer but is **never invoked**:
calling this source outside Linux's original signal lock would not be a
valid execution test. This is admission evidence only. The other eight groups
retain their frozen compiler recipe; the new common source-contract tool has
its complete local include snapshot and real LLVM identity in the raw output.

## Actual context and preparation ownership

The retained image exposes this operation to component SYSCALL/raw-tracepoint
contexts; its filter excludes the actual TRACING replacement context. Both
actual candidate entries return **ENOENT (-2)** with:

> kfunc btf_id 35054 is not registered as a KOperation

Each processes **0 instructions** under the unchanged **1,000,000** limit.
Descriptor existence in BTF does not satisfy the execution-context contract.
No candidate entry is attached, run or counted as a replacement.

Private versions have **43 BPF slots**, **four functions**, **327 JIT bytes**
and admit after **48 processed instructions** each. The third, later
preparation has the same shape. The native read-only observer admits after
**105**, and the compiled C runtime manager after **3,986** instructions.
These are actual program contexts, not transferred WK verdicts.

The compiled `ebpfos_program_batch` first observes refusal with an empty
preparation, then owns two accepted private descriptors. A stale release
returns ESTALE without closing either. The second actual-entry refusal closes
both accepted descriptors; `fcntl(F_GETFD)` confirms EBADF. A later accepted
descriptor survives another stale inverse and closes only with its own epoch.
Eight recorded transitions finish at epoch six with an empty preparation,
no recovery/cleanup error and byte-identical live journals throughout.
Closing unpublished preparation does not undo completed signal operations.
No source-effect discovery, source registration rebinding or physical code/map
reclamation is claimed.

The old link archive has **39 missing inputs among 1,046 members**, including
native bodies with adjusted call interfaces. The complete missing-input record
is under `results/rt-busybox-pending-20261015-05/`. No original object or ABI
wrapper is substituted, no incomplete relink is attempted, and the existing
filter/image/kernel pin remains unchanged. The unchanged live groups and
preparation work continue independently of that missing-input constraint.

## Differential and run history

The final pair is `results/rt-busybox-pending-20261015-08/`; the fresh preceding
member/eight-group pair is `results/rt-pending-member-regression-20261015-01/`.
Both run native Linux separately from the compiled replacement workload in
four-vCPU, 1,024-MiB KVM guests. They borrow the retained L1 image SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`,
kernel pin `afcb9745d94a`, with its recorded generic typed-store/global-contract
extensions and exclusive-entry substrate. This is **not unmodified stock or
WK's current checker**. No new kernel/verifier rule, budget, native boundary,
KOperation, whole-image batch or RT build tree is introduced.

Every attempt retains compressed raw and its exact failure scope:

- `results/rt-busybox-pending-20261015-01/`: preparation stops before guests;
  early lowering omitted the existing binding pass, leaving one source atomic.
- `results/rt-busybox-pending-20261015-02/`: the binding pass recognizes that atomic; the closed-source ABI
  tool still refuses its emitted instruction as unlifted assembly.
- `results/rt-busybox-pending-20261015-03/`: the first compiler repair also visits an extractvalue because
  result classification follows it to its producer. Only an actual call
  records a memory effect; the original unsupported-pointer refusal remains.
- `results/rt-busybox-pending-20261015-04/`: source contract and field table succeed, but import binding
  refuses the BPF provider/x86 adapter target mismatch. Existing adapter
  lowering restores compatible targets before binding; the check stays.
- `results/rt-busybox-pending-20261015-05/`: native completes; actual compiled-entry load retains the operation
  context refusal at zero instructions. No candidate is published. The same
  raw directory records the missing native link inputs.
- `results/rt-busybox-pending-20261015-06/`: native completes; the copied controller asks for a nonexistent
  target name. Its real BTF lookup refuses before candidate submission. The
  target is corrected to the original function, not replaced by an alias.
- `results/rt-busybox-pending-20261015-07/`: both guests complete preparation reversal and the existing held
  switches. The report refuses to claim both source outcomes: the initial
  blocked/consumed queue cases execute only false predicates. That report
  failure and its counters remain raw. The final workload adds real delivery.
- `results/rt-busybox-pending-20261015-08/`: final queue and delivery comparison, preparation history and
  inherited switching reports, with the scope extracted in the adjacent CSVs.
- `results/rt-pending-member-regression-20261015-01/`: fresh preceding
  eight-group/member pair completes independently. Its original source,
  authority tables and executable sections supply the regression comparison.

The queue cases distinguish standard-signal coalescing from realtime operation
multiplicity, check pending bits before/after consumption and EAGAIN on an
empty queue, and query the restored signal mask. Delivery cases queue two
blocked signals, unblock them together, count each handler once, and restore
and query the exact raw signal actions. They preserve the source signal lock.
Both guests observe this candidate as **original_native**, with a byte-sized
Boolean return and a check that true returns leave `TIF_SIGPENDING` set. Native
invocation windows differ; unrelated total counts are not equated.

The final extract passes **109 candidate/workload checks**, plus **85 member**,
**95 timestamp**, **75 lifetime** and **430 current / 424 fresh inherited
report checks**. The six additional current checks read the new verifier logs
for the unchanged budget; they add no admission. These scopes overlap. There are **32 queue cases and
eight two-signal delivery cases per guest**, with sixteen accepted handler
deliveries; both native observers record **24 true predicates** and zero bad
flag observations. Final counts are 45,152 native and 45,470 in the compiled
guest, with 42,976 genuine BusyBox calls each. The complete unrelated call
counts are not equated.

All **64 existing held switches** complete across eight groups. Switch medians
range from **353.829 ms** to **3,612.907 ms** and include deliberate holds,
entry publication, grace periods and transport. The preceding pair ran on the
shared host during part of the final pair's preparation/native boot; these are
end-to-end observations, not isolated overhead or a causal speed comparison.
No zero ordinary-call-overhead result is claimed. The **74 executable sections
of all preceding sixteen objects** match the fresh preceding pair; all **82
sections of eighteen objects** match the successful pre-delivery run07. Eight
original source modules and sixteen authority tables remain byte-identical.
[Checks](../../../archive/experiments/rt-component-runtime/native-entry/pending-data/checks-summary.csv), [verdicts](../../../archive/experiments/rt-component-runtime/native-entry/pending-data/verifier.csv),
[signal cases](../../../archive/experiments/rt-component-runtime/native-entry/pending-data/pending-cases.csv),
[delivery](../../../archive/experiments/rt-component-runtime/native-entry/pending-data/pending-delivery.csv),
[preparation](../../../archive/experiments/rt-component-runtime/native-entry/pending-data/pending-candidate-history.csv) and
[switch costs](../../../archive/experiments/rt-component-runtime/native-entry/pending-data/group-switch-timings.csv) retain that scope.

Source layouts are unchanged. Complete source effects, containing allocations
and callers, every live user/alias, joint type migration and rollback,
waits/saved frames, independent handover and physical retirement stay open.
