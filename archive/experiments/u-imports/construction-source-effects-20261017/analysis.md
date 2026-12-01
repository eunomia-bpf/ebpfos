# Check source calls before retaining constructor field values

**Replaceable-in-place gain0; scheduler linked in place271/827,new0.**
This fixes a remaining source-proof shortcut before generated field invariants
can use constructor evidence. The current named union is2,340/20,965, with its
published source/residency limits; that board is independent of this experiment.
There is no new original-function admission or live-link claim. Per-call timing
and the per-process/agent demonstrations receive no new measurement.

## Counterexample and common rule

The ordinary field-writer census already refuses to trust read-only LLVM call
attributes. Sequential constructor summaries still filtered calls through
`mayWriteToMemory` and AA before inspecting the source. A direct call marked
`memory(none)` or `memory(read)` could therefore conceal an opaque writer, or
skip an actual retained body that writes the field. A mapped summary separately
trusted external declarations' attributes and available-externally bodies.
MemorySSA could also forward a saved pointer cell past an attributed writer.
These are unsupported source facts, even though no read was promoted by them.

The shared C++ call-effect analysis now examines every call before accepting a
sequential field value. It checks retained exact bodies, fixed LLVM intrinsic
semantics, actual memory spans and the preceding complete assembly-value proof.
Opaque declarations, unretained bodies, indirect calls, unknown bundles and
unresolved effects stay open. Before using MemorySSA's saved cell, the analysis
checks every potentially intervening source call against that slot; it does not
assume the forwarded value while proving that exclusion. Lifetime transitions
retain their separate effect. A later actual store may re-establish a value.
The rule changes neither instructions nor field permission, and adds no work cap.

Fifteen paired host constructor cases expose seven previously unsupported
direct summaries and four mapped summaries. The corrected controls keep real
source readers/pure bodies and fixed intrinsic semantics usable. Three paired
saved-cell counterexamples reject the old forwarding past read-only/no-memory
opaque declarations and an attributed retained writer. Neither misleading
attribute case is loaded or executed. [Paired controls](paired-controls.csv).

## Whole-source result

This is a read-only metadata traversal of the same21,046 source bodies, not a
whole-image compilation/admission batch. Both field tools and their complete
source/header closure are frozen. All11 before metadata outputs match the
preceding published assembly-value-effect batch. The new run also requests
normal-return and mapped construction summaries.

Of4,265 normal-return summaries,66 change across19 real functions:
**63 unsupported summaries withdraw, three justified values recover**.
Five withdrawn records previously claimed a nonzero address. Core examples
include `dup_task_struct`, `init_pwq` and timer initialization; the recovered
values are `timer_init_key.pprev` (NULL), its function pointer argument, and
`__d_instantiate.d_inode`. None of the three supplies a nonzero read fact.
All11,873 mapped construction results remain byte-identical in the real image;
the synthetic mapped counterexamples explain why that path still needed fixing.
[Every changed field](postcondition-changes.csv), [all19 functions](functions.csv).

The real `pcpu_create_chunk` family retains all seven sequential values on its
two successful source returns, including six source-guarded nonzero addresses
and `md_blocks`; `base_addr` remains unproved nonzero. That does not prove the
first-chunk constructor, published phase, every writer, lifetime or replacement.
[Retained family](pcpu-family.csv).

Every173,418 writer/initializer observation, numeric bound, field-authority,
load-authority, source-site, pointer/nullability/hint/effect and unknown-writer
table is unchanged byte for byte. The sole changed whole-source output is the
optional normal-return summary. Initializer, alias, bulk/assembly and phase
obligations remain; every3,812 scalar-field graph is still open.
[Table identities](tables.csv), [preceding tables](preceding-metadata.csv),
[borrowed inputs and tools](inputs.csv), [counts](counts.csv).

Hints remain **inference0 / existing Linux annotations213 / proposals1**
(135RCU,78per-CPU). Read promotions0; production annotations added0,total1;
runtime checks added0. The negative host modules contain deliberately misleading
LLVM memory attributes, not new field hints. The reused execution fixture keeps
its existing standard allocator attribute. No kernel, KOperation, verifier rule
or instruction/state budget changes. No per-call instruction is introduced;
per-call cost remains unmeasured.

## Controls and separate KVM differential

The source-call, mapped-construction, returned-object, confinement and saved-cell
suites pass36/67/26/34/25 cases; the same15 adversarial constructor inputs run
against both versions. Twenty-five field-tool controls preserve the input IR,
ordinary writer/nullability output and repeatability. Unknown aliases, partial
writes, NULL construction, atomic updates, lifetime end, reentry and opaque
calls remain negative controls. Existing tests now treat a read-only opaque
call as unresolved and an empty barrier as having no assignment; source-defined
readers remain positive. The intrinsic control initially expected the wrong old
result, then explicitly mutated both declaration/call attributes; the corrected
old result is unresolved. Both failed assertion transcripts are retained.
[Control suites](controls.csv).

Two fresh, separate four-CPU/1GiB KVM guests run the existing valid private
construction fixture: native on canonical Linux and eBPF on the matching L1
runtime358 image. The complete eBPF entry loads with129 processed instructions
under the unchanged1,000,000 budget; its global body is independently checked.
All2,048 complete outer records match, including1,638 allocated records.
They cover self-links, neighboring scalar words, successful allocation and skipped-construction
selection, a nested initializer/stage call, output prefixes and release.
[Record hashes/matches](private-differential.csv), [image identities](inputs.csv).

This is the unchanged valid private shape, with allocation/drop through existing
stock BPF services. It has no native-forwarded source logic and no new runtime
check. It is not the real per-CPU allocator, a live kernel-object invariant,
an original-entry replacement, a malicious-writer execution, or a forced
fault/exhaustion/suspension test. It establishes no acceptance of PoCs#1/#3.
The analysis emits no transformed program, so no execution delta is attributed
to the metadata correction. Original kernel admissions were not rerun; no
unmeasured advanced/admitted/lost count is inferred.

## Remaining work and retention

PoC#1 still needs a real field family with every initializer/writer, publication,
lifetime and replacement obligation closed before a justified read fact.
PoC#3 still needs a complete live retry/nofault closure with exact effects and
cleanup under forced faults, exhaustion, suspension and nesting. The saved
allocator/zone/printk executable stops were not rerun: the scan last has own
admission with incomplete callee closure; refresh retains an unbounded pointer
offset. No stale first stop is credited as a new gain. WK's next containing
measurement remains pending; no other workstream or operator is being waited on.

Raw evidence is `results/u-construction-effects-20261017/`: compressed source
metadata, actual commands, paired counterexamples (including failed assertions),
KVM serial/verifier logs and complete record output. `build.tar.gz` retains the
member-checked frozen compiler, tools, fixtures, generated tables and guest
artifacts; [archive identity](archives.csv). Canonical IR, BTF and images are
borrowed and absent from that archive. The older32-name live source/authority
packet and differential summary remain unchanged under `previous-live-handoff/`;
[locations/hashes](retained-handoff.csv), without new historical execution credit.
After push, retire this owned build and preceding published raw only with a
persisted inventory, keeping the current compressed evidence.

After2b053e59b reached origin/main, retired the owned build and preceding pushed
assembly-proof raw root: **3,879 files/233,611,392 logical bytes**. All3,805
regular archive members matched; its pushed SHA was checked again and the
inventory fsynced before removal. Zero U build trees remain. Current compressed
compiler/source/paired metadata and fresh KVM evidence remain, with the unchanged
older32-name source handoff. [Inventory](retirement.csv).

The later [normal-return batch](../field-return-control-20261017/analysis.md)
retired this already-pushed raw root after checking its complete13 output
hashes against the later before tables. The current before tables retain that
metadata exactly. This raw archive and its private-construction KVM transcripts
are now gone; the committed analysis/CSVs retain the historical observations.
The unchanged32-name source/authority/differential-summary packet moved to
`results/u-field-return-control-20261017/previous-live-handoff/`; the later
report records its exact hashes. No historical execution is newly repeated.
