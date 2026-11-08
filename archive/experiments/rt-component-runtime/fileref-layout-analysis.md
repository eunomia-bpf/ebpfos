# File-reference record layout migration and rollback

The component now changes its owned reference-record layout from 192 to 256
bytes and back while retaining 576 bytes of stable file/credential storage.
Separate native and compiled four-vCPU KVM guests alongside BusyBox each pass
152 requests,456 direct original calls, 24 copies, eight cancellations, eight
switches, eight publication rollbacks and 133 expected refusals, with zero
failures. All35 extracted comparisons pass. This remains private execution;
**live Linux routes replaced remain zero**.

## Changed type and unchanged source

The selected functions remain `init_file`, `__file_ref_put` and their closed
repair helper. Their source/native IR inputs are byte-identical to the
preceding step: compiled source from WK's 125904 preparation, reference
admissions from completed 112157, and native bodies from canonical Linux IR.
Both roots still check independently. No new original function or WK gain is
claimed; current-checker private originals remain twelve, historical 28.

The layout fixture places the live `file_ref_t` counter, four typed aliases,
observation state and marker in a 192-byte owned record. A new reserved field
moves that complete record 64 bytes in its 256-byte replacement. The original
Linux `file`, `cred` and `file_ref_t` definitions and function bodies are
unchanged. This is an enclosing owned-record change, not a relayout of Linux's
file or credential type.

The initializer still operates on the stable file and credentials. The two
retirement calls operate on the live `file_ref_t` in the movable record;
unlike the preceding code-only fixture, they do not use the file's embedded
reference count, which stays at the initializer's zero. The same original
retirement function accepts either correctly typed object. This separates
the type that changes from storage whose layout/lifetime stays fixed. In
particular, active credential `non_rcu` union values are preserved in place;
the migration neither guesses an active union member nor interprets those
values as callback pointers. This does not establish general credential/RCU
migration or Linux alias discovery.

The existing C++ BTF generator emits the complete migration: fourteen scalar
leaves and four pointer cells. Mutable, const and void aliases select actual
owned subobjects and rebuild their addresses in the destination. All four
actual aliases point to the live reference counter. The void domain retains
22 addressable subobjects; typed reference domains contain only the matching
reference object. No pointer bytes or integer addresses are copied. Unknown
references refuse before stores. The new field defaults to zero; reverse
migration refuses a nonzero current value before changing destination storage.
The generator and generic C runtime require no change in this step.

## Quiescence, rollback and complete observations

An old request is held after initialization and before both retirement calls.
Its holder blocks migration, publication, code release and new admission.
After the actual return, copies can be cancelled without changing active
state. An old-layout request then makes further progress before a fresh drain.
A deliberately stale second runtime registration forces publication to undo
its first applied registration; retry preserves the post-drain state, rather
than restoring an earlier snapshot. Only the current code/layout pair opens.
The old descriptor closes after drain. These remain two runtime entry
registrations, not source callback/timer/work registration-idiom coverage.

The independent model reconstructs all 768 active bytes after every request
and every one of166 ownership observations:576 stable bytes plus 192 live
record bytes. It retains all credential usage/non-RCU state, file flags/mode,
NULL and non-NULL credential choices, counts, both retirement results, typed
aliases, untouched bytes and padding. Thirty-two flag patterns, five credential
cases and eight count cases yield 101 count repairs per guest. All24 copies
retain the complete stable graph. Eighty-eight full-record unchanged checks,
24 external-reference refusals, four inverse-default refusals and the complete
control histories check cancellation and rollback.

A new read-only C test observer independently compares aliases with the actual
old/new map-relative objects. A diagnostic counterexample copies all four old
aliases into the copied inactive record: its self-derived normalization base
still reports identical bytes, yet the actual destination comparisons all
fail. Both guests observe this in all eight trials (`normalized_equal=1`,
source/restored flags15, stale flags0). Their 72 probes include48 post-copy
checks and 24 stale/restored checks. Restoring the correct inactive record
makes every comparison pass again. This catches an observation weakness;
it is not a failure of the BTF-generated migration. The observer runs during
closed epochs and adds no lookup to ordinary calls in the original functions.
It is verified separately at 131 processed instructions.

## Admission, regression and timings

The complete compiled C manager, including generated migration, verifies at 8679
processed instructions. Components verify at 674/680, with 391/395 translated
slots, nine function records and 1886/1947 JIT bytes. Both original roots check
independently on every load. The unchanged limit is 1,000,000. No verifier or
kernel change, native function import, new KOperation or whole-image batch is
introduced. The existing atomic operation is freshly bound against the same
execution image's BTF, retaining the previous descriptor-ID repair.

A fresh separate native/compiled code-only regression passes144 requests and
432 original calls with eight switches/eight rollbacks/49 expected refusals.
All preceding complete histories and three executable objects remain unchanged.
The first passing layout pair and final reporting pair likewise retain all
three eBPF executable objects and twelve complete histories. The final pair
adds the explicit normalization false-positive record. Existing host migration,
ABI, C-layout and unwind controls pass; they are diagnostics, not extra guests.

Final guest transport measurements, microseconds:

| Operation | Native median | Compiled median | Compiled range |
|---|---:|---:|---:|
| Prepare replacement |27298.183|30213.335|20462.440–34251.700|
| Publish |2.270|34.370|31.940–111.180|
| Final copy |1.510|35.580|33.200–45.140|
| Final drain/copy/failure/retry interval |571.928|772.990|402.130–1077.650|
| Full closed interval |2548.242|2787.490|1501.120–6517.500|
| Ordinary three-call request |1.670|27.950|1.450–267.790|

There are eight switching/copy samples and128 ordinary samples per guest.
These include controller/BPF test-run transport, observations and scheduling/
clock variation. The first passing pair's same eBPF executable sections give
compiled publication 7.926µs and final copy 6.740µs medians; the final slower pair
is retained as the reported result. This is not an isolated ordinary-call
switching-cost or Linux speedup measurement. Descriptor closure also does not
establish general physical reclamation of every code/address holder.

The kernel remains Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`,
with the existing generic typed-store/global-argument extensions, not an
unmodified upstream verifier. Component plugins come from the retained
`rt-dentry-selection-20261014-01` compiler; runtime plugins from
`rt-vm-registered-direct-20261013-02`. Exact recipes and identities stay in the
compressed raw and context CSV. Native Linux runs separately as the original
selected-body oracle; BusyBox's native kernel trace records 1106/1164 original
reference-retirement events in the final guests, not redirected Linux calls.

## Evidence and reproduction

Raw is compressed and untracked:

- `results/rt-fileref-layout-20261014-01/`: host ELF contract refusal because
  the component's shared hold definition was missing. No guest ran.
- `results/rt-fileref-layout-20261014-02/`: first passing native/compiled pair,
  complete state/migration/refusal histories and independent alias observer.
- `results/rt-fileref-layout-20261014-03/`: final pair, also recording that the
  deliberately stale aliases normalize equal; all prior eBPF executable
  sections and complete histories remain unchanged.
- `results/rt-fileref-layout-regression-20261014-01/`: fresh code-only pair.

The 55 adjacent `fileref-layout-*.csv` extracts are each at most 150471 bytes.
The first pair's observer comparison is retained explicitly, so neither that
successful run nor the host refusal is silently replaced. Expanded failed
work is removed only after this analysis/extracts are pushed. Canonical IR,
BTF and image files are read in place.

```sh
python3 archive/experiments/rt-component-runtime/run_fileref.py --layout --out results/NEW-FILEREF-LAYOUT
python3 archive/experiments/rt-component-runtime/run_fileref.py --out results/NEW-FILEREF-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_fileref_layout.py --run results/NEW-FILEREF-LAYOUT --regression results/NEW-FILEREF-REGRESSION
```

This private layout step is complete. Live BusyBox caller routing, complete
Linux object/alias inventories, real file/credential lifetimes, source effect
inverses, callbacks, locks and general retirement remain open; the 80% live
replaceable-share target is not met by private fixtures.
