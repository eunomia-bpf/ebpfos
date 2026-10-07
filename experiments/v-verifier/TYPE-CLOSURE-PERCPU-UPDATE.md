# Explicit CPU-instance update/query closure, 2026-10-07

**The complete original `arch_set_cpu_capacity` and
`arch_scale_cpu_capacity` bodies are admitted together and run in KVM.**
Two separate four-vCPU guests compare 2,048 paired inputs and forty-word
states, with zero differences. Canonical stock admission retains both source
bodies and the test driver; M2's closure evidence join succeeds. The setter
is one new configured-image function, outside the BusyBox trace. The query
was already counted by the [read-only pilot](TYPE-CLOSURE-PERCPU-CAPACITY.md).

## Original closure and owner inputs

Source pin: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang 18.1.3.
The saved IR and raw BTF are the same inputs as the read-only pilot:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea` and
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Both source bodies are leaves: no assembly, source callees or indirect sites.
The selected storage definitions are the pointer slot `arch_cpu_scale`,
the eight-entry `__per_cpu_offset`, and the original static-key object.
Their actual definitions, source initialization and accesses remain.

The pointer slot is ordinary `.bss`. Its source BTF pointee carries the
`percpu` tag and is the complete 16-byte `arch_hybrid_cpu_scale`, with capacity
at offset zero and frequency ratio at offset eight. The driver owns eight
whole objects and initializes both fields, the actual base pointer and
offsets `16*i`. It then calls the original setter followed by the original
query. Thus selected payload updates are constructed through a source export;
allocation and initial storage construction are still fixture operations.
No Linux storage is borrowed, no object is copied per component call, and no
native code implements either export in the eBPF execution.

Every input executes both source functions. Two fixture groups cover the low
and high halves of the 2,048 seed space, with 1,024 inputs each. These are
input groups, not independently substituted function tests. Each root is
called on all 2,048 inputs. All eight indices and both static-key alternatives
are exercised: 1,024 enabled updates and 1,024 source no-op updates.

The setter keeps its original five-argument ABI. Inputs vary both numerator
pairs and include high bits in reference arguments: the original source
masks each divisor to 32 bits. Every masked divisor is nonzero. The original
two unsigned divisions, shifts and volatile stores remain, with no substituted
arithmetic. The query keeps its original one-argument ABI, branch, volatile
key/payload reads and full unsigned-long result.

STATE records the full query return, index, key value, real base identity,
both fields in all eight instances, all offsets and all four setter scalar
inputs. Remaining words are zero. The native oracle compiles the original
x86 source closure, runs separately, and produces the same logical input
state. Paired comparison observes both changed fields, seven untouched
instances, disabled-key preservation and the query's default result.

## Generic compiler proof

The opt-in C++ `ebpfos-private-global-facts` rule extends its private leaf
proof to stores into distinct owned objects. It contains no function-name,
variable-name or source-text cases.

1. The existing use scan establishes that each recovered pointer/table slot
   is local and defined, its address does not escape, every writer is known
   and every writer stores the same constant value for that cell. Every
   private caller must establish the complete initialization before its call.
2. A leaf's stores must have an actual defined private object as their base,
   directly or through a pointer slot whose reaching initialization is proved
   at that call. Constant subobject producers, unknown integer producers,
   unknown pointer arguments and atomic effects are excluded from this subset.
3. Bound the complete source address offset in each actual caller. Accept
   only nonnegative, nonwrapping source arithmetic, same-width initialized table values
   with valid indices, and supported GEP offsets. Every store's offset plus
   width must fit the actual complete object. The object must be distinct from
   the slot being recovered. An unknown offset cannot establish disjointness.
4. A call to such a defined leaf can be crossed while finding a slot's
   reaching initialization, because every original store is proved to touch
   another object's bytes. Unknown effects still stop that scan. This keeps
   the getter's slot facts valid after the setter, without treating every call
   as an arbitrary clobber or asserting a false read-only function attribute.
5. Recover the actual stored capability and affine table relation. Restore
   pointer-width address arithmetic as non-inbounds byte GEPs only in functions
   where slot facts were recovered. Keep the source store instructions, widths,
   volatility, order, branches and visible offsets intact.

The disjointness argument concerns storage identities and byte extents, not
function names or a metadata permission. Since source stores cannot touch
either recovered slot and the slots have no escape, their proved values hold
through the update. The setter still writes exactly its original two fields.
Its arithmetic is unchanged. The getter observes those same source writes.
Stock admission checks every access in the composed object. This grants no
general field-write authority, public export contract or concurrent lifetime.
The closed subset requires no L1 service and creates no `MEM_PERCPU` kind.

## Failures, controls and exact-object checks

The original complete source baseline compiles and its separate native guest
finishes all 2,048 inputs. The stock verifier rejects the first setter store:

```text
R1 invalid mem access 'scalar'
processed 128 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
```

This is one rejected composed object, class (a); independent failure classes
for its two roots were not measured. No paired eBPF execution is claimed for
that baseline.

The host compiler diagnostic compares 256 inputs / 4,608 observations,
zero differences and an idempotent second application. Fourteen excluded
controls include the prior ten read-only exclusions, unknown leaf writers,
atomic writes, unbounded address offsets and mixed-width table loads. An initial write scan recovered
the slot of an unbounded-offset writer; the log and transformed IR are retained.
The final rule excludes it. Only its valid zero-offset host input is exercised;
no invalid write or KVM execution of that control is claimed. A subsequent
control exposed a width mismatch: an `i64` load spanning two `i32` table
cells is not bounded by either cell's value. The final proof requires the
load type to match the table element. That host control skips the write;
its erroneous pre-fix recovery is retained as a log and IR.

The paired KVM run used the initial writer extension on this bounded fixture.
Its compiler/source snapshots are retained honestly. The final bounded rule
was then reapplied to the exact saved pre-pass IR and emits a byte-identical
BPF object, SHA256
`026f6a6e439a8a2e86f488459c70273ad4dc9bef54e442b063cc3bb8be715880`.
The earlier read-only query also re-emits its byte-identical executed object.
These are compiler replay checks, not additional KVM executions.
Input-group accounting was replayed against the recorded outputs; the original
execution orchestrator and the updated accounting script are both retained.

## KVM and raw evidence

The execution bed is the same retained stock Linux image as the read-only
pilot: Linux `7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0,
ld 2.42, image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Its retained executing verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`,
not whichever kernel source is currently in the shared checkout.
The native and eBPF guests each use four vCPUs. Canonical stock admission
uses the same object and the pinned matching image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Both stock admission logs report:

```text
processed 237 insns (limit 1000000) max_states_per_insn 1 total_states 4 peak_states 4 mark_read 0
```

Raw artifacts are compressed under:

- `results/v-percpu-update-initial-2d3e88d-20261007.tar.gz`: original source,
  compiler/driver snapshots, exact object, separate guest outputs, complete
  post-states and input-group accounting replay.
- `results/v-percpu-update-canonical-admission-2d3e88d-20261007.tar.gz`: exact
  object, stock load, all three retained bodies and M2's joined result.
- `results/v-percpu-update-baseline-2d3e88d-20261007.tar.gz`: source control,
  complete native output and raw stock rejection.
- `results/v-private-global-update-width-final-unit-20261007.tar.gz`: final compiler,
  all host controls, unit outcomes and both exact-object re-emission checks.
- `results/v-private-global-write-bound-control-20261007.tar.gz`: observed
  pre-bound recovery, its actual compiler/plugin and source diagnostic fixture.
- `results/v-private-global-write-width-control-20261007.tar.gz`: observed
  mixed-width recovery, its actual compiler/plugin and skipped-write fixture.

## Limits and counts

This is explicit selection and updating inside an owned ordinary region.
Current-CPU/GS contexts, preemption, migration, concurrent publication, the
source allocator and independent public contracts remain unfinished.
It establishes neither RCU protection, user-copy faults nor all-eBPF boot.
The stock verifier and upstream checker are unchanged; broad rollout remains
stopped. Two per-CPU source functions now have this scoped composed pilot.

**End counts: +1 new accepted/running configured-image function; +0 traced.
V totals 18 distinct accepted/running source functions, eight BusyBox-traced,
33,600 paired cases. Final selected closure classes (a)/(b)/(c): 0/0/0;
baseline composed-object classes: 1/0/0. RCU and user-copy remain zero.**
