# Explicit CPU-instance capacity closure, 2026-10-07

**`arch_scale_cpu_capacity`: one new admitted/running configured-image
source function, 2,048 paired cases and forty-word states, zero differences.**
It is the first scoped explicit-index per-CPU pilot.
The complete original source closure contains one body, three defined source
globals, no assembly, no callees and no indirect sites. The pilot uses whole
source-layout objects and an ordinary owned region, not a manufactured
`MEM_PERCPU` kind or imported Linux storage. Broad rollout remains stopped.

## Source and inputs

Source Linux is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, Clang 18.1.3.
Original IR SHA256 is
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
saved source BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The configured-image symbol exists, but the function is outside the canonical
1,012-function BusyBox trace: its traced admission gain is zero.

The source pointer slot `arch_cpu_scale` is ordinary `.bss` storage. Its
actual BTF chain is pointer → `percpu` TYPE_TAG → 16-byte
`arch_hybrid_cpu_scale`, with two unsigned-long fields, `capacity` and
`freq_ratio`. It is not a pointer-valued VAR in `.data..percpu`. The source's
eight-element offset table selects the pointee instance, not the pointer slot.

The eBPF and separate native drivers initialize eight whole BTF-generated
objects, both fields, all eight offset entries and the actual pointer slot.
Each offset is `i * sizeof(instance)`. The original source gets indices
0–7, the original key predicate's two alternatives, and varying full-width
capacity/frequency bit patterns; the live setter's numeric protocol is not
claimed by this query test. The key object also comes from source BTF.
The fixture uses actual closure-owned data-map storage; no Linux object is
borrowed and no unrelated integer is trusted as its address.

The selected query closure has no constructor export. The related source
`arch_set_cpu_capacity` exists, but writes two fields, has five arguments and
source division preconditions. It is outside this read-only rule and this
completed query pilot. Its original selected IR is retained as a follow-up
diagnostic, not counted as compiled/admitted/running. Shared initialization,
the real allocator/owner API and a write-producing closure remain obligations.
The later [composed update/query pilot](TYPE-CLOSURE-PERCPU-UPDATE.md) completes
that scoped writer closure; the counts on this page describe the earlier step.

CASE compares the default-capacity predicate; STATE keeps the full original
64-bit result, selected index, key value, pointer identity, all sixteen field
words and all eight offsets, with the remaining words initialized to zero.
It distinguishes unchanged second fields from the selected first field.

## Generic compiler rule and soundness

The opt-in C++ LLVM pass `ebpfos-private-global-facts` recovers facts about
ordinary private slots. It contains no kernel function or variable names.

1. Enumerate every pointer/array-slot use in the closed module. Address
   escapes, unknown writers, volatile/atomic slot observations, variable
   stores, partial overlapping stores and conflicting constant writers do
   not qualify. The pointee is actual defined private global storage.
2. For every direct caller of a private read-only leaf, walk every predecessor
   path backwards to the same reaching store for every required slot. Stop at
   unknown memory writes, aliases or cycles. Every cell must be initialized
   before every call; the global's initial zero is not a substitute.
3. A pointer slot with one proved constant producer can use that actual
   capability directly. A complete integer table with values `a + b*i` can
   use the same scalar arithmetic only after all callers' SSA facts prove
   their source index nonnegative, within the positive pointer-index range,
   and valid for the table. There is no added mask, guard or `assume`.
4. Express pointer-width `inttoptr(ptrtoint(p)+offset)` as a non-inbounds byte
   GEP on the same `p`, for integral equal-width pointer/index types and
   unflagged addition. Keep the actual region, offset and access visible.

All slot writers store the same proved value for that cell; none has an
escaped address. Once the complete caller initialization has occurred,
the selected ordinary loads have those values. Replacing them does not
change an encoded byte or initialization store. The source's capacity load
and key load remain volatile, in their original control-flow alternatives;
LLVM's conservative volatile memory-clobber classification does not allow
erasing or moving them. Writes and opaque callees inside the measured leaf
are excluded. Vector inspection loads remain untouched.

The recovered base is the real pointer stored by the constructor. Its
bounded CPU index and complete offset table select the same whole instance.
The source return, branch, access width and BTF prototype remain; the measured
root is still a named direct BPF body. The source BTF `percpu` qualification
is retained, but this ordinary bounded representation does not claim a new
stock pointer kind. No L1 selection service is used by this closed subset.

The host regression compares 256 inputs / 3,328 observations, zero
differences and idempotence. Ten excluded controls cover volatile slots,
escaped addresses, a missing caller initializer, conflicting writers,
an unknown alias, a non-affine table, an unbounded caller index, partial
initialization, an address stored into its own slot, and a narrow signed GEP
index. It is a compiler diagnostic, not a kernel execution claim.

The final paired run exercises 1,024 default-capacity results and 1,024
selected-instance results, across all eight storage indices and 128 distinct
full-width field patterns. Both bodies remain named and admitted.

The final escape control first exposed an extra recovery: a slot storing
its own address lets a loaded pointer reach that slot through an unenumerated
indirect writer. Storing an address is an escape even when the destination
is the same slot. The corrected use scan rejects it. Another control exposed
an unsigned-bound error: GEP sign-extends a direct `i1 true` index to -1.
The final rule proves nonnegativity and the positive pointer-index range,
also excluding truncation of wider indices. The host control executes only
the valid zero-index path; the observed erroneous recovery is retained as
IR and a pass log, not claimed as a negative-index execution. The final compiler
was reapplied to the archived whole-object IR and emitted a **byte-identical
object** to the one admitted and executed in KVM; no new execution is claimed
for the host diagnostic.

## Failures and scope correction

The source baseline loses both slot and table relations and rejects at:

```text
R1 invalid mem access 'scalar'
```

Its native run completes; there is no paired eBPF execution for that rejected
object. This is class (a), not an invalid instruction form.

An initial fixture supplied only scalar first fields at an eight-byte
stride. Its paired values matched, but review of the source setter and BTF
showed the full pointee has two fields and a sixteen-byte stride. That
fixture, its baseline and canonical load are archived as **superseded
scalar-view diagnostics**, and contribute zero additional accepted functions
or cases. The final baseline and pilot are rebuilt with whole source objects
and observe both fields. This correction is in the driver, not a source
algorithm rewrite or relaxation of the upstream checker.

## Evidence and limits

The stock execution bed is Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Retained executing verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
it identifies the saved image, not whichever kernel source is currently in
the shared checkout. The native and eBPF guests each use four vCPUs.
Canonical admission uses the exact same object and image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Source types come from the saved raw BTF; the drifted shared ELF is not
used for declarations or re-pinned.

The exact whole-object BPF object also passes canonical stock admission and
M2 source/BTF/body/execution joining. Both admission logs report:

```text
processed 169 insns (limit 1000000) max_states_per_insn 0 total_states 2 peak_states 2 mark_read 0
```

Raw evidence is compressed under:

- `results/v-percpu-capacity-2d3e88d-20261007.tar.gz`: final original/native/BPF
  artifacts, source/compiler/driver snapshots, full paired outputs and states.
- `results/v-percpu-capacity-canonical-admission-2d3e88d-20261007.tar.gz`:
  exact object, stock load, retained bodies and M2 joined outcome.
- `results/v-percpu-capacity-baseline-2d3e88d-20261007.tar.gz`: final whole-object
  source baseline and unmodified raw rejection.
- `results/v-private-global-facts-unit-20261007.tar.gz`: host compiler regression
  and excluded controls, plus the source BTF shape and original setter audit.
- `results/v-private-global-facts-final-unit-20261007.tar.gz`: final
  3,328-observation regression and exact-object re-emission with the corrected
  escape and signed-index rules.
- `results/v-private-global-self-escape-20261007.tar.gz`: observed pre-fix
  extra recoveries and IR, original plugin/source for the escape bug, and both
  control fixtures. The intermediate plugin used for the signed-index
  diagnostic was not retained.
- `results/v-percpu-capacity-scalar-view-2d3e88d-20261007.tar.gz`,
  `results/v-percpu-capacity-scalar-view-baseline-2d3e88d-20261007.tar.gz` and
  `results/v-percpu-capacity-scalar-view-canonical-2d3e88d-20261007.tar.gz`:
  superseded partial-layout diagnostics, excluded from final counts.

This proves no current-CPU/GS access, preemption query, migration exclusion,
shared publication, writes, SMP ownership protocol, `MEM_PERCPU` producer,
independent public export or all-eBPF boot. Only one per-CPU source root has
this scoped pilot; the requested two or three complete pilots remain unfinished.


**End counts: +1 accepted/running configured-image source function, +0
BusyBox-traced. V totals 17 accepted/running, eight traced and 31,552 paired
cases. Final selected closure classes (a)/(b)/(c): 0/0/0; the corrected
whole-object baseline is 1/0/0. Superseded scalar-view runs are not counted.
Per-CPU is one scoped admitted/running source root; RCU and user-copy remain
zero. No broad cohort recount or all-eBPF boot is claimed.**
