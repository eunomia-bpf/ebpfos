# Native user copy can mix mapping objects and overwrite an earlier prefix

Learned in PX1's [mapping-retry-copy prototype](../../experiments/proto/mapping-retry-copy/README.md).
Its [analysis](../../experiments/proto/mapping-retry-copy/analysis.md) cites
both KVM raw paths and accompanies a 32-row byte/count/timing CSV and a
one-row failed-attempt CSV. This is native Linux behavior, not a product fix.

A successful copy_from_user is not an atomic snapshot of the file currently
mapped at its source address. In all 32 measured cases, a native bulk copy
across a page boundary stopped in an original file's page-one callback.
That callback pinned its file, dropped mmap's read lock and slept. Another
thread unmapped it, installed a replacement object at the same address and
closed the replacement reader descriptor. After the old callback returned
VM_FAULT_RETRY, the copy finished with zero uncopied bytes while combining
original and replacement data.

With an 8-byte original-page prefix, the blocked destination already held
eight original bytes. Its final result held four original bytes followed
by 68 replacement bytes: resumption overwrote the last four previously
stored prefix bytes. With a 32-byte prefix, it initially held 28 original
bytes and untouched sentinels; its final result kept those 28 followed by
68 replacement bytes. Both original layouts, same/opposite replacement
layout and cold/prefaulted replacements behaved alike. All 64 objects,
192 pages and 32 explicit file pins were released.

An initial attempt exposed an invalid fixture check inherited from a scalar
load: requiring the *last* replacement fault to carry FAULT_FLAG_TRIED.
The completed run's cold copies faulted on both replacement pages and their
last callback did not carry TRIED. A last-fault field cannot identify the
first retry callback when an instruction can fault again. The failed attempt
printed no per-object state; its exact flags are not inferred. Its errno 9
was stale from an earlier deliberate EBADF check, not a user-copy error.

The observed boundary fits the native x86 word-copy fallback's overlapping
initial store and source-page-straddling word accesses. The actual selected
CPU alternative and faulting registers were not recorded, so the explanation
is an inference and the four-byte boundary is not universal. The next small
question is the effect of destination alignment.

For components and switching, track file/object lifetime, VMA lookup and
input consistency as separate properties. A file pin keeps an entered
callback's endpoint available; current-address lookup can select a new file,
and resumed native copy need not preserve every earlier destination byte.
Code references were independently retained in this prototype. It proves
neither code retirement nor a safe restart/migration scheme. Replaying an
operation from its entry must account for bytes already copied and possible
re-reading of changed addresses when matching native Linux behavior.
