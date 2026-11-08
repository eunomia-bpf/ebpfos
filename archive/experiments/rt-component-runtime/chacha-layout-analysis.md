# ChaCha group layout migration and rollback

The compiled runtime now replaces the two-function ChaCha group while moving
its owned container between 64 and 72 bytes. BTF generates both migration
directions; the Linux state and both source bodies remain unchanged. Separate
native/eBPF KVM runs compare all output bytes, complete state and migration
histories. All four guests pass: each layout guest completes eight replacements,
152 requests, 304 calls to each Linux member and eight registration rollbacks,
with zero failures. A fresh preceding-switch regression retains its 144 requests.
Live Linux routing and WK's pending open-boundary total remain open.

## Changed type and compiled code

The [preceding group](chacha-group-analysis.md) selected BusyBox-executed
`chacha_block_generic` and `chacha_permute`. Both have recorded successful
WK body/path verdicts. WK's open-boundary measurement is still pending at
selection; no new WK numerator is inferred from this experiment.

`chacha_layout_types.h` declares `rt_chacha_record`, containing the original
64-byte `chacha_state`, and `rt_chacha_record_v2`, adding an eight-byte unsigned
`reserved` prefix. The inner state moves from offset zero to eight. This is a
change to the component's owned container, not to Linux's `chacha_state` or
its temporary stack copies. The abstract state is the sixteen original words;
the prefix is semantically reserved at zero. No algorithm, pointer encoding,
source loop or native-set declaration changes.

`run_chacha.py --layout` emits both schemas as BTF and invokes the existing
C++ `typed_migration.cpp` tool. It checks recursive integer-only storage and
matching retained member representation, then generates complete `state`
copying, a zero prefix default and a reverse guard. Reverse copying with a
nonzero prefix returns `ERANGE` before any destination store. The actual BTF
layout versions in both emitted component contracts equal the generator's
source/destination versions. The entry prototype stays fixed; the owned
layout hashes differ. BTF establishes representation and correspondence;
retaining these words and the declared zero default supplies this test's
state interpretation, not a general semantic proof.

The generated C, storage adapter and existing `migration`/`program_migration`
policy are compiled through the project's retained LLVM pipeline into the
admitted runtime owner. Its existing copy claim checks candidate identity,
epoch token and object ordinal before calling the generated migration and
advancing the completed-object count. Publication requires that count to
cover the declared one-object inventory. The migration domain's export
registry is the actual two-entry registry, not an observation copy.

One persistent map holds each layout, with a shared diagnostic hold map.
Each version reuses its corresponding actual storage. Only the selected layout
is reachable from runnable entries; the other is inactive migration storage.
Both Linux members stay direct static subprograms of the checked entry, using
the validated scalar captured for the whole request. The entry computes its
inner-state address at the compiled constant offset. There is no per-call
state transfer or switching lookup in the Linux bodies. The original provider
executable sections remain byte-identical to the preceding group.

The complete private users are both entry versions and the compiled migration
owner. This supplied root/user inventory does not discover Linux objects,
escaped aliases or external callers. The native guest runs the original Linux
algorithm on the same inner record in its separately compiled native container;
it does not use the eBPF result as its oracle. C++ prepares ELF/BTF/maps,
issues commands and observes results; Python orchestrates and reports. All
migration, publication and rollback policy runs as compiled C in the eBPF arm.

## Quiescence, failure and current state

Each of eight trials first runs sixteen ordinary two-block requests through
both entry slots. A real old request then completes its first source call and
pauses before its second. Candidate loading occurs during this hold. The
old counter has advanced once; entry closure rejects new work, migration and
old-code retirement. The held request resumes in the old program and finishes
both source calls before its entry record is released and a fresh drain succeeds.

Each drained trial exercises these transitions:

1. On a reverse transition, set the diagnostic prefix to seven. The generated
   inverse refuses, retaining every source and poisoned destination byte and
   leaving completed copies at zero. Abort retains those bytes. Clearing only
   that diagnostic prefix permits a rebuilt selection and fresh drain.
2. Poison inactive storage and begin migration. Incomplete publication,
   wrong candidate, stale token and wrong object ordinal refuse. A real copy
   completes, then cancellation retains the complete active state and registry.
   Duplicate cancellation refuses. Old entries reopen and an additional real
   two-block request advances the current state. The stale inactive copy is
   never restored over that completed work.
3. Close and drain again. Code-only publication refuses a layout replacement.
   Rebuild the candidate ledger, corrupt its second predecessor and copy the
   latest state. Publication applies the first entry, fails the second and
   reverses the first. Old code/state and both registry cells remain retained;
   admission stays closed. Another entry refuses.
4. Rebuild and drain, poison and copy again from current state, then publish
   both entry registrations and the new layout in one epoch. New source work
   completes before the detached old descriptor is closed; `F_GETFD` confirms
   that close. Both storage maps remain resident for later inverse/cancellation
   tests. Physical storage reclamation is not established.

The ledger covers these two runtime entries. The Linux functions perform no
source callback, timer, work or operations-table registration; source idiom
ledger discovery is not added by this step.

## KVM evidence and scope

Raw roots retain compressed commands, exact inputs, objects, compiler records,
verifier logs, consoles and complete observations:

- `results/rt-chacha-layout-20261014-01/`: generated migration and eight
  alternating layout replacements, separate native/eBPF KVM guests.
- `results/rt-chacha-layout-regression-20261014-01/`: fresh separate native/eBPF
  guests for the preceding ordinary group switch without the layout option.

The image is P's open-boundary L1 image, SHA256
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`,
read in place. The guests use four vCPUs and 1 GiB; native and compiled arms
run separately. The actual resolved libbpf path/hash and complete compiler
identities are in the context extract. Canonical IR, BTF and images are not
copied. No whole-image batch, new KOperation, native boundary entry, kernel or
verifier change is involved; all verifier limits remain unchanged.

The image reports Linux 7.1.8 #6 and Clang/LLD 18.1.3. First builds and all
four guests pass. Each layout guest has nine loads, closes and publications,
eight held requests, eight cancelled copies, four refused reverse copies and
109 expected lifecycle refusals. Twenty-four successful whole-state copies
cover cancellation, failed publication and committed publication. The counter
wraps once and finishes at 300; every other original word remains unchanged.
There are 94 complete owner/container observations and 152 complete request
records per layout guest. Nine distinct program IDs use two actual storage
maps. Components process 14,013/14,105 verifier instructions with 776/762
instruction slots and four function records; the migration owner processes
6,740. Every limit remains 1,000,000.

Twenty-seven comparisons pass. The nineteen adjacent `chacha-layout-*.csv`
tables are each at most 556,017 bytes. The complete preceding four histories
and all five executable sections match the retained baseline; both primary
source-provider executable sections are also unchanged. Final source snapshots
match the delivered code.

The first extractor incorrectly expected the copy call's `ERANGE` return in
the transaction's error field. That field stays unchanged until abort records
its own result. The C controller already checks the actual `ERANGE` return
and both guests pass; no product defect is inferred. The extractor drops that
implementation-specific expectation while retaining completed-copy, phase,
full source/destination and subsequent abort checks. Initial extractor source
and failure remain compressed in the primary raw root; the correction uses
the same guest output, without rerunning or changing policy.

Final layout timing medians:

| Operation | Native oracle | Compiled runtime |
|---|---:|---:|
| Candidate preparation and load | 310.692 ms | 132.149 ms |
| Whole-state copy before commit | 1.585 us | 6.491 us |
| Successful publication | 2.230 us | 7.732 us |
| Detached old retirement | 91.302 us | 88.458 us |
| Final migration interval | 528.798 us | 199.115 us |
| Broad closed-entry interval | 1,830.408 us | 724.323 us |
| Ordinary two-block request | 1.455 us | 2.480 us |

`extract_chacha_layout.py` compares all 128 output bytes per request, all
64 original state bytes, complete owner/ledger prefixes and both actual
container histories. Descriptor values are normalized only in the owner
prefix; actual program/map identities are separate evidence. It independently
checks the unsigned counter progression and wrap, held partial progress,
inverse refusal before stores, cancellation, subsequent old-source progress,
latest-state copying, partial registration rollback and publication. The
regression compares the complete preceding histories and all five admitted
executable sections against the retained preceding run. Primary source
providers are also compared byte-for-byte with that baseline.

Timing includes clocks, scheduling and management/test-run transport. Candidate
preparation is measured while the old request is held. The broad closed-entry
interval includes that request's return, intentional refusals, cancellation,
old-source re-entry and retry; the final migration interval starts after
that re-entry and still includes intentional partial publication failure and
retry. Neither is an unfaulted downtime bound or an isolated source cost.
Separate guest timings do not establish a speed ranking.

BusyBox produces 128 acknowledged workload iterations per guest. Kernel
ftrace observations are original native kernel activity under that workload;
the replaceable group remains privately exercised alongside it. Privately
exercised BusyBox originals stay seven, live routes replaced stay zero and
WK's open-boundary metric receives no credit here. Whole-system discovery,
all-context quiescence, source registration idioms, non-null reference rebasing
and physical reclamation remain open. These finite executions establish the
reported cases, not all-interleaving safety.
