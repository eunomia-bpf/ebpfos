# Whole scheduler admission after image relinking, 2026-10-15

**Functions active together: 0. All 135 selected scheduler originals now load
in one component.** The complete 842-record source-write table reaches the
verifier, which checks all 135 originals and 14 support globals successfully.
This run does not activate or execute the component. Whole-set direct binding,
quiescence, rollback, compiled differentials and per-call TSC costs remain open.

Raw evidence is `results/rt-scheduler-reemit-20261015-04/`.
[Counts](../../archive/experiments/rt-live/reemit-data/counts.csv), [all functions](../../archive/experiments/rt-live/reemit-data/functions.csv),
[coordinates](../../archive/experiments/rt-live/reemit-data/coordinates.csv), [host controls](../../archive/experiments/rt-live/reemit-data/controls.csv),
[complete write table](../../archive/experiments/rt-live/reemit-data/write-authority.csv),
[guest clocks](../../archive/experiments/rt-live/reemit-data/guests.csv) and
[preparation repeat](../../archive/experiments/rt-live/reemit-data/preparation-repeat.csv) are committed.
Regenerate with `reemit_extract.py --raw
results/rt-scheduler-reemit-20261015-04 --out archive/experiments/rt-live/reemit-data`.

## Complete-object KVM result

The fixed cohort is the same 135 retained WK scheduler units used in the
[preceding component](component-analysis.md), [publication](publication-analysis.md)
and [transport](transport-analysis.md) steps. Each original input hash is
checked against that selection. It is not the newer WK cohort and no refused
member is removed. There is no whole-image BPF batch.

| Measurement | Result |
|---|---:|
| Selected originals / independently checked originals | 135 / 135 |
| Linked library bodies / checked support globals | 152 / 14 |
| Internal direct call sites / native boundary call sites | 38 / 24 |
| Existing instruction sites / unresolved IR call sites | 79 / 0 |
| Source-write records / `wait_bit_init` array records | 842 / 768 |
| Whole-object load result | 0 |
| Load instructions / verifier processed instructions | 3,533 / 15,517 |
| Functions active together / source differential runs | 0 / 0 |

`kvm-01/preflight/component.json.gz` reports successful loading, with a complete
6,569,455-byte verifier log in its 8 MiB buffer. Every selected name has its
own successful global-function check in `component.verifier.gz`; the three
remaining support bodies are private helpers, rather than additional
independently checked globals. The maximum instruction budget remains
1,000,000. The existing once-only load root is never executed and supplies no
claim about compatibility with Linux's existing callers. Native source globals
use their existing kernel storage; diagnostic argument maps belong only to
that unexecuted root.

The four-CPU KVM admission guest and a separate native Linux BusyBox guest use
the preceding transport-fixed image, SHA-256
`1e7b550a4476b75d38c22a97a600f6c6182c818b8647bcab0eae54693f945e96`, kernel
`05b8a1dbb6b9f4a0a7fb9b05e3b45e151b4054b0`. Both actual clock readbacks remain
TSC before and after; neither kernel log contains an Oops or panic. Native
BusyBox exits 0. The admission guest does not execute a compiled BusyBox arm,
so this is not a native/compiled differential or per-call timing comparison.
The per-function median and tail columns remain empty for all 135 functions.

## Resolve storage and instruction bindings before emission

The retained WK units are already past symbolic per-CPU lowering. Running U's
normal global binding pass again cannot recover a symbol from an erased
absolute per-CPU displacement. The rebuilt native image changes the complete
area from 159,104 to 159,040 bytes and moves its members by different amounts:
`runqueues` −64 bytes, `kernel_cpustat` −704, `sched_clock_data` +3,712 and
`cpufreq_update_util_data` −3,880. A blanket adjustment would address the wrong
Linux storage.

The generic C++ `component_link/image_link.cpp` therefore runs before U's
normal typed-global pass and ordinary static IR linking. It recovers the
original allocation member name and relative displacement from the source
image's BTF, then resolves that member in the actual execution image. Both
images must retain its C storage layout, pointer qualifications, variable and
member declaration contracts. Complete load/store spans must remain inside
that allocation. Constant GEP operands and existing instruction payloads use
the resolved coordinates. Unknown whole-root arithmetic/escapes, incompatible
members and inconsistent source declarations refuse. It adds no pointer,
nonnull, lifetime or trusted-argument fact and no executable instruction or
source guard is added or removed.

Existing KOperation symbolic records select their actual target IDs after
prototype comparison; original descriptor bytes must agree with the source
record. No new instruction primitive is introduced. Native kfunc metadata also
retains matching original symbol/prototype records. The external per-CPU
template's existing debug extent and image-local BTF annotations are updated
together; this does not allocate private storage. Across the 135 source units,
10 GEPs and 98 instruction descriptor occurrences change. Duplicated support
bodies merge normally, leaving 79 instruction sites in the linked library.
All 3,213 source IR instructions retain their operations and source guards.
The read-only final library audit has zero descriptor-binding failures.

`component.py` applies this image linker to every selected unit, enables U's
current typed-global storage pass, links all members, retains the existing
publication-argument obligations and emits one component. Its source snapshot
is the complete committed componentizer/ownership tree at `b2f4836cf`, with the
owned linker changes overlaid; there is no mixture with foreign working-tree
compiler headers. The complete source authority is then relocated through the
same allocation-coordinate resolver and joined with fresh compiler discovery.
Source write ownership remains attached to the owning function. The existing
physical-ABI rediscovery limitation still loses eight original constructor
records; retaining them is necessary, rather than accepting only the 834
rediscovered rows.

## Refusals and host controls

The first full preparation emitted the same final object but refused the old
scalar storage wrapper shared by `calc_load_update` and unrelated globals.
An unrelated sibling (`phys_base`) no longer appears in the rebuilt BTF. All
surviving allocations of that shared wrapper select the same compatible target
wrapper; absence of an unreferenced sibling need not invalidate their C type.
Actual referenced globals must still bind by name through U's normal pass.
The relocator now handles this case while retaining ambiguous/different actual
allocation refusals. The successful preparation reproduces the first object's
SHA-256 exactly:
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`.
The complete table is supplied only after all 842 rows validate.

Fourteen image-link controls and fourteen storage-layout controls pass. They
cover matching/moved allocations, absent coordinate annotations, differing
names/layouts/contracts, cross-allocation reads, dynamic/escaped roots,
inexact source GEPs, descriptor-byte mismatches, root-extent mismatches,
qualifier/target changes, removed unrelated siblings and failed suffixes that
must create neither IR nor authority output prefixes. These are host controls,
not additional source executions or verifier proofs.

An initial shared-plugin build incorrectly selected the executable-only static
libbpf archive and failed with `R_X86_64_TPOFF32`. The retained failed command is
`storage-build-static-failure.log.gz`. The successful plugins use the existing
shared libbpf, as documented in the existing PIC linkage lesson. This host
packaging repair receives no verifier gain. Both complete preparation attempts,
the raw KVM log and native output remain retained.

## Runtime continuation

Whole-set admission is now available for joint publication. The existing PX2
direct-binding result applies to checked scalar fixtures; it does not by itself
establish arbitrary scheduler native-entry ABIs, pointer input contracts or
execution contexts. Set-wide binding must preserve those contracts and keep
quiescence/version work outside ordinary calls. A stop-machine pause alone
does not establish that suspended old frames have drained. Init-only entries
also cannot be counted as patched live text after Linux frees their section.
No per-entry fallback, subset activation or fabricated latency is credited here.
