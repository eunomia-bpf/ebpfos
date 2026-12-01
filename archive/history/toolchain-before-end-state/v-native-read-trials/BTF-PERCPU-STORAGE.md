# Native per-CPU storage recovery, 2026-10-06

C++ LLVM/libbpf rule `84583b2e` preserves the native VAR storage type across
`bpf_this_cpu_ptr`. Paired stock KVM loads remain **790 built / 22 accepted**;
**zero additional functions pass load or run composed**. The candidate's
first-failure classes (a)/(b)/(c) are **71/45/652**, versus **123/44/601** for
the control. Clearing a first scalar error is a diagnostic change, not a gain
in the BusyBox compiled-and-composed metric.

## Rule and actual origin

The per-CPU helper changes the CPU instance of a native variable's storage.
The compiler previously failed to carry that storage type through its return.
For a pointer-valued VAR, the helper addresses a pointer slot; a subsequent
full-width load obtains the pointer stored there. Confusing these two types
would type the slot as the enclosing record and give field accesses wrong
addresses.

The shared BTF storage analysis now recognizes the actual LLVM helper call,
its native per-CPU ksym operand, and an already established matching-image
VAR fact. It retains the slot's type and offset. Ordinary load/field/cast
propagation then recovers the loaded pointee. This works for native aggregate
storage too. No function-specific source transformation or source/IR text
matching is used.

The call must have the flat, non-variadic one-pointer ABI and helper ID 154.
The operand must be the declared external per-CPU `.ksyms` global emitted by
machine lowering. Other helpers, loaded/arbitrary addresses, component-owned
storage, missing per-CPU markers, other address spaces and unsupported native
layouts/tags do not provide that fact. Pointer fields still require a complete
native struct and a full-width value. Narrowed values, atomic pointer loads
and unknown origins remain excluded.

Actual failure inspection found **83 reads and one store** among the previous
84 scalar first failures. Examples include a volatile `current_task` slot
load lowered with alignment 1, whose emitted bytes are reassembled as a
scalar, and `__irq_regs`, loaded as an aligned integer before a `pt_regs`
field read. The new rule handles the LLVM storage origin without changing
alignment, volatility, the stored value or its source null tests.

Core type analysis carries these facts. The existing **experimental** read
consumer uses them to type only dereference addresses through stock
`bpf_rdonly_cast`. It retains raw comparisons, stores and returned values;
the cast supplies untrusted read authority. It adds no writable/trusted
pointer authority. The experimental consumer is not added to the default
recipe. Kernel code, stock verifier semantics/limits and the upstream
classifier remain unchanged; there is no ELF rewriting.

## Paired measurement

This uses the frozen completed **1,006-root 6531 cohort**, rather than the
earlier 110-container/67-scalar snapshot. Previous container and join trials
are recorded in [enclosing reads](BTF-ENCLOSING-READS.md) and
[pointer joins](BTF-POINTER-JOINS.md). Both arms freshly compile all **84**
remaining scalar targets from identical retained source units. The other
**922 build outcomes**, including **706 emitted objects**, are explicitly
reused. This is a fresh paired full load, not a fresh whole-cohort build.
The retained `1320` unit is the same input used by the prior paired trial;
its difference from a fresh extraction remains uncharacterized.

Both recipes retain the protected `db39f5fc` pipeline, callable linkage and
experimental enclosing reads. Both run the read consumer after native
global/per-CPU lowering and type analysis. The control compiles the recorded
`7c3965fe` join-aware consumer against the same current analysis headers;
only the candidate seeds it with the new per-CPU storage fact. The stable
pre-entry consumer is identical in both arms. Compared with the previous
pre-entry-only result, moving the consumer later clears three first scalar
errors but gains no admissions.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 123/44/601 | 71/45/652 |
| Scalar first failures | 81 | 24 |
| Container first failures | 37 | 41 |
| Reads typed / target roots with reads | 66 / 18 | 310 / 72 |
| Target functions accepted | 0 / 84 | 0 / 84 |

The rule adds **244 typed reads** and changes executable sections in **66**
paired objects. It clears **57** first scalar errors against the control
(**60** against the preceding recorded trial). Their next barriers are
37 native-kfunc permissions, 14 other raw verifier diagnostics, four
container/variable offsets, one unknown effect-pointer type and one readonly
pointer operation. The 14 include stores, atomics and four requirements for
referenced/trusted pointers. There are **zero paired admission changes**.
The [complete table](btf-percpu-storage-6531-20261006.tsv) retains every build,
verdict, class, cluster and raw terminal diagnostic.

Real composition loads/binds the unchanged **22** admitted objects, exercises
**21 clean providers**, executes **4,386 compiled calls / zero fallbacks**,
and produces successful BusyBox output equal to native.
`tracefs_d_revalidate` is not exercised. None of the 84 changed targets runs;
the workstream's compiled-and-composed gain is **zero**.

Both form audits cover **790 objects / 2,639 functions / 790 published exits /
50 KOperation sidecars**, with zero indirect-call forms, reserved-register
operands or invalid terminals. The legitimate native fatal-bug no-return
terminal remains identified by native BTF flags. The prior IR-origin fixes
for the original invalid forms remain in force.

Eight LLVM API fixtures pass, including integer-carried/unaligned volatile
pointer-slot recovery, original null guards, idempotence, helper/ABI/address-
space exclusions and component-storage exclusions. Existing pointer/global/
aggregate BTF regressions pass, including the existing 2,000 native join
comparisons. These are host diagnostics, not new kernel execution evidence.

LLVM **18.1.3**, Linux **7.1.8**, protected matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests own the shared KVM lock, use four vCPUs / 2 GiB, finish
`F_GUEST_END`, exit zero and require no console recovery. Four compiler
workers are used; no kernel build or LTO link occurs.

## Raw evidence and disk

`results/v-scalar-origins-6531-20261006.tar.gz` contains both recipes, compiler
artifacts, 168 fresh objects, compiler logs, all three guest transcripts,
form audits, source-unit hashes, the complete decision table and summary.
Its **7,744 files / 48,652,526 bytes** were content-hash checked after packing,
and `gzip -t` passes. SHA-256:
`3b7bff848fcd6849024c33012039f6ecd1571bd67edeaa80d196f35012c0d54d`.

The prior container/enclosing/join archives supply the reused objects and
baseline compiler. Reconstruction first restores the base archive, then
applies its outer linkage delta and subsequent deltas in chronological order.
All **790** restored hashes match the recorded last census. An initial
archive-order mistake overwrote 66 deltas with base objects; the hash check
caught it and it was corrected before any guest loaded them. No deleted
product-path Python generator was restored or invoked.

Completed build outputs and expanded results are removed after archive
verification. Large transient IR/images are not retained in results. The
single active V build root and the 84 scalar source cuts remain for the next
step. **End counts: 22 accepted; classes 71/45/652; 21 clean composed; gain 0.**
