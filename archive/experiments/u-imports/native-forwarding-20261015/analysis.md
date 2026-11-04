# Embedded native lock requirements: ownership group 17

The complete largest U group from WK `221552Z`, **17 ownership failures**,
has **0 → 0 original-body admissions, new 0 / lost 0**, in the final **34-load
paired KVM scope**. One first failure clears: `add_wait_queue` passes its
native lock argument, then rejects `R3 invalid mem access
'untrusted_ptr_or_null_'` at instruction **21** (20 processed). Its baseline
rejects the native argument at **13** (12 processed). **All 17 remain
unadmitted**. [Group counts](groups.csv), [complete membership](membership.csv),
[all verdicts](verdicts.csv). This is a compiler requirement repair, not a
completed ownership-group repair or a new BusyBox admission.

The native `_raw_spin_lock_irqsave` call receives the original embedded lock
address. Requirement inference stopped at an anonymous union in that lock's
layout. After allowing the scalar storage path, a second stop remained: BTF
has both `T *` and `typedef_T *` descriptions of the same enclosing record.
The compiler treated their spelling difference as an ambiguous allocation.
The actual image IDs and flags are retained in `4820-*-inspect*.gz` and trace
logs; no stale native ID repair was needed.

The generic C++ rule in
[`forwarded_trusted_arguments.h`](../../../../tools/componentizer/native_set/forwarded_trusted_arguments.h)
now derives the enclosing allocation requirement through **pointer-free union
storage for a scalar-only native consumer**. It checks every alternative for
pointers and retains the complete enclosing source layout, constant offset,
qualifier exclusions and the native call's own type/offset checks. Different
unqualified typedef spellings of the **same exact BTF record ID** identify one
requirement; different record IDs remain ambiguous. Pointer-bearing consumers,
pointer overlays, array elements, padding, qualified members and unresolved
offsets remain excluded. The [canonical rule](../../../docs/idioms/memory-model.md)
is an incoming checked contract. It chooses no active union arm and grants no
loaded-pointer, linked-phase or write-authority fact.

Only **one ELF changes**, `add_wait_queue`; its first argument changes from
`arg:untrusted` to the checked `arg:trusted` requirement, while its second
memory argument retains `arg:nonnull`. The generated test caller can then
supply the actual permanently allocated `log_wait` object. All **17 complete
`.text` sections and writer tables match byte for byte**, and LLVM diff finds
zero instruction differences between both typed/ABI units
([operation checks](operations.csv)). Original roots and retained real support
bodies remain present. The other 16 ELF files are identical across the pair.

The later list reload is still nullable and untrusted. Requiring an actual
queue head does not prove its mutable list links live or non-null in a linked
phase. Source NULL checks, complete writer/phase obligations and a valid
destination remain separate requirements. The remaining 16 ownership failures
include untrusted formal inputs, callback containers, loaded task fields and
per-CPU pointers; none is promoted by this rule. The two walk regressions,
`legitimize_links` and `terminate_walk`, still need V/U source-typed producers
and pointer-preserving callback transport. Their stronger step requirement
is retained; this change supplies no such producer.

**65 host compiler controls pass**, including 32 checked trusted requirements,
unchanged forwarder instructions, typedef aliases, nonzero embedded offsets,
conditional-call exclusions, wrong offsets, qualified inputs and pointer-bearing
union refusals. The baseline fails the newly added scalar-union forwarding
control. An initial candidate checked only the consumer's pointer-freedom;
a new scalar/pointer-overlay control exposed that insufficient condition.
The final rule checks every union alternative and passes that control. The
counterexample's binary/header/output are retained separately. No unsupported
overlay candidate is published as a passing control.

A diagnostic source function acquires and releases the existing native lock
pair on the real **`log_wait.lock`**, observes the held lock and the presence of
the original `head.next`, then updates only its private output record. It
changes no queue link and executes neither original `add_wait_queue` nor any
other original target mutator. In separate real KVM guests, an independently
compiled native Linux module and the BPF control produce **512 equal complete
records**, covering four CPUs and private progress/guards. The existing
executor also confirms userspace cannot overwrite the owned output map.
[All records](differential.csv), [controls](controls.csv).

The baseline fixture uses an ordinary-memory interface and **does admit**;
it is **not executed** and supplies no fixture admission gain. The successful
native/BPF comparison checks the candidate's actual typed-storage path, not
equivalence to a zero-filled baseline caller. Three candidate callers instead
substitute **map storage, NULL and a nonzero scalar**. All reject before
execution at the stronger global contract ([raw refusals](invalid-callers.csv)).
The initial baseline fixture omitted the authority-loader argument, causing a
different native-call permission stop; that attempt is archived separately.
The corrected loader uses the same component/section setup, admits the baseline,
and prevents a false gain claim. An initial source-only fixture setup asserted
that the baseline would select native storage; that unexecuted host expectation
was removed. Final guarded product typing reproduces the executed candidate ELF
byte for byte, so the safety refinement requires no repeated execution claim.

The final group reuses the exact measured WK `200028Z` pre-type units for the
current 17 root names. Both arms use a coherent frozen product source snapshot
at `fc48c0260` plus this header change, the same driver and ABI pass, LLVM
18.1.3 and matching L1 image `51a53f1c3344` / ELF-BTF `8390e5cc1ae1`.
The original first replay omitted the common ABI pass: `do_open_execat` stopped
earlier on its pointer-return description. That entire first scope is retained
in `initial-no-abi-scope.tar.gz` and receives no final-count credit. Restoring
the common pass and checking the complete group again reaches all 17 original
ownership stops in the baseline. The final candidate has 16 ownership failures
and one nullable reload. Both final guests use four CPUs / 4 GiB and unchanged
limits; differential/invalid-control guests use four CPUs / 1 GiB. Native oracle
image is `af0d0727a7a3`. [Complete artifact identities](identities.csv).

WK's latest completed headline remains **704 compiled / 91 own-body / 78
closed**. The newer `003254Z` preparation stopped with SIGSEGV before compilation
or KVM; WK has published its repair and controls and owns continuation. No
whole-image batch runs here, and no scoped gain is transferred to that headline.
The two allocator blockers are unchanged and not rechecked:
`pcpu_next_md_free_region` rejects scalar R0 access **76**;
`pcpu_chunk_refresh_hint` rejects the native `pcpu_chunk` scalar-only pointee
check **35**. These remain pointer/interface work.

Production annotations **+0 / total 1**
(`__percpu_layout.current_task:nonnull`); test annotations **+0**. One generated
original trusted precondition is a checked compiler result. No kernel,
KOperation, native registration, source NULL check or verifier budget changes.

Compressed raw remains in `results/u-native-forwarding-20261015/`: both scoped
attempts' receipts/serial/commands, source cache mappings, derived units,
before/after objects, compiler/control logs, the pointer-overlay counterexample,
three fixture guests, three invalid caller triplets, native module/executor,
and complete frozen compiler sources/tools. Canonical IR/BTF/images are read
in place. The sole U build is under 150 MiB; checked phase intermediates are
compressed as they finish. After evidence commit `5dc6a6c50` was pushed, its archived build was removed,
freeing 120,840,227 file bytes ([retirement receipt](retirement.csv)). Raw output
remains. Every committed CSV is below 1 MB.
