# Publish callbacks in allocated Native flexible tails

Question: can the default per-view publisher bind callbacks in an initialized
Native flexible array while preserving its incomplete nominal BTF type and
keeping unrelated fields outside that array?

Setup: extend the existing shared layout helper, BTF method-path resolver and
kernel operations allocator. The Native C record has an incomplete tail; its
VAR/DATASEC entry records the complete initialized allocation. The previous
method resolver uses only the nominal record size and rejects its callback
path. The shared allocation helper now reads the concrete VAR's storage span.
Both publishers retain that VAR when resolving fields, and the kernel map
allocator uses the same helper. Neither changes the record type or invents an
array bound in BTF.

The existing kernel field walk enumerates complete elements only within the
known allocation tail. Fixed arrays keep their declared bounds; array elements
and non-tail embedded members keep their own extent. A type description or an
unallocated declaration alone cannot supply flexible storage, including when
alignment leaves padding in the nominal prefix. These checks run during map
preparation and linking, never during ordinary calls.

The focused host tests exercise the actual shared resolver and extracted
kernel field walk using libbpf. They cover flexible fields, split providers,
absent allocation records, padded prefixes, fixed arrays and an embedded
flexible member followed by another callback.

The real KVM guest uses the existing operations module fixture and Source
compilation pipeline. Native and Source both use the flexible declaration and
the same initialized storage. Native BTF retains the incomplete array and its
nominal prefix; the existing Kbuild storage normalizer retains the actual
ELF allocation separately. Source preparation uses the linked module ELF for
coordinates. Its selected callback publishes verified eBPF through the cgroup
kernel mapping, leaves the other method Native, and restores the original
behavior and table address on detach. The module needs no owner adoption API
or patchable callback entry. The flexible fixture's variable has ordinary
global linkage so its declaration is available in these Native BTF inputs.

The kernel is the retained LINK Linux 7.1.8 Source/configuration, rebuilt with
the cold allocation changes and the previously recorded committed context
header refresh. It is not a clean build of current kernel HEAD. The shared
Source extractor, lowering, storage binder, modified upstream LLVM BPF backend
and packager are reused with the retained compiler-entry convention compatible
with that prepared kernel. Unfinished changes to the loader's section-handler
protocol are excluded from the passing executable; its tested C input contains
only this change over its committed implementation. The existing load-only
compiler root is not published on the Native call path.

| Focused control | Result | Raw evidence |
|---|---|---|
| Previous resolver, concrete flexible allocation | Rejects callback path | `results/autobind-l9/native-flexible-initializers/before-unit.log` |
| Final resolver and kernel field-walk boundary controls | Pass | `results/autobind-l9/native-flexible-initializers/final-tail-unit.log` |
| Native incomplete BTF record and complete allocation | Retained separately | `results/autobind-l9/native-flexible-initializers/native-allocation.json` |
| Actual-module Source preparation | Emitted | `results/autobind-l9/native-flexible-initializers/final-preparation.log` |
| Flexible Native BTF, selected callback and unchanged other method | Verified eBPF; pass | `results/autobind-l9/native-flexible-initializers/compatible-kvm/image/run/` |
| Detach and original table address | Restored; pass | Same guest |
| Invalid field and conflicting loaded targets | No workload; Native behavior retained | Same guest |
| Existing bounded Native array with final publisher and rebuilt kernel | Pass | `results/autobind-l9/native-flexible-initializers/final-bounded-kvm/image/run/` |

The first Native module input used a renamed allocation. Its raw BTF retained
the Source spelling while ELF used the assembly spelling, and storage
normalization omitted that VAR. The guest failed lookup before publication.
The raw and normalized declarations and failed guest are retained. An ordinary
global with matching names supplies the intended allocation control; this
experiment does not repair that naming omission.

A later guest picked up an unfinished shared loader change while still using
the retained libbpf convention. Loading stopped with a missing program type,
before this publication path executed. The passing executable is built from
the committed loader plus the owned field-root changes; the foreign working
edits are preserved. The initial host loader command also lacked the existing
cgroup helper and failed linking; its corrected command links that shared
module. These setup failures are not backend, verifier or Native verdicts.

Limits: this is a concrete initialized global with an available Native BTF VAR
and complete element stride. Missing Native storage declarations, renamed
flexible-variable recovery, arbitrary dynamic allocations and mutable callback
stores remain open. The optional owner-boundary optimization is not exercised.
No new original ext4, socket, scheduler or workqueue execution is claimed.
Deferred-origin inheritance, complete L9 and L5 remain unfinished. There is no
coverage, census, performance, general instruction-parity or full-suite result.

Conclusion: the same concrete allocation span now reaches Source discovery,
Native field resolution and kernel publication without enlarging the nominal
type. Focused KVM confirms verified callback selection and rollback through the
existing per-view mapping. The mechanism adds no call-path instruction, wrapper,
reserved entry, padding or object-owner cooperation.
