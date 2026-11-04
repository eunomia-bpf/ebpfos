# Preserve Native variable linkage names in BTF

Question: can automatic callback-holder binding retain a variable whose C name
and linker name differ, including an initialized flexible tail, without
inventing an identity from its address or layout?

Setup: extend the existing upstream pahole linkage-name and static-storage
patches. Functions already retain their DWARF linkage names. Variables instead
used their C names; a renamed global therefore reached native storage
normalization under the wrong name and lost its allocated BTF declaration.
The focused old-encoder controls reproduce the missing Native name for bounded
and flexible callback arrays in linked and relocatable ELF.

The same DWARF loader now retains standard variable linkage names with the
existing MIPS fallback, including the existing abstract-origin propagation.
The BTF encoder preserves a defining variable's linkage name before following
a separate specification and otherwise uses that specification's linkage name
or the ordinary source name. It changes no type, annotation, storage extent or
function body. A specification control also exposed lexical depth being used
as local storage identity. External linkage now distinguishes globals from
local statics, including namespace globals. Local allocation checks remain.

The existing storage normalizer still checks the actual ELF allocation and
completes a valid flexible tail separately from its nominal record type.
Alias, incomplete-stride and changed-extent controls retain their outcomes.
A stale explicit linkage name is omitted even when another symbol has the
same address and layout. The new rule does not infer a replacement name from
that address.

The encoder is upstream dwarves/pahole v1.31, rebuilt in the existing LINK
build directory with the repository's native ABI, linkage and storage patches.
A clean patch-application control confirms the combined source matches the
built inputs. The upstream source and its pinned libbpf source were restored
from their archives after the node cache had removed older input files; no
branch, worktree, clone or second encoder pipeline was created.

The real KVM input rebuilds the existing operations module with its renamed
global and flexible declaration. The ordinary Kbuild encoder and storage
normalizer now retain the actual Native VAR, its incomplete nominal array and
its full initialized allocation. Source preparation reuses the shared component
reader, compiler, lowering, binder and packager against the linked module ELF.
The retained compiler-entry convention and compatible loader are unchanged
from the Native flexible-tail PoC. The guest uses that retained LINK Linux
7.1.8 image, not a clean build of current kernel HEAD. No new kernel or runtime
call-path code is added by this change.

| Focused control | Result | Raw evidence |
|---|---|---|
| Old encoder, explicit variable linkage names | Native name missing | `results/autobind-l9/variable-linkage/before-unit.log` |
| Corrected C definitions and namespace variable specifications, both ELF forms | Pass | `results/autobind-l9/variable-linkage/scope-unit.log` |
| Existing local allocation and distinct function-name controls | Pass | Same log |
| Existing storage extent/alias controls and renamed flexible allocations | Pass | `results/autobind-l9/variable-linkage/storage-unit.log` |
| Stale explicit linkage with a same-address renamed symbol | Allocated declaration omitted | Same storage log |
| Allocated machine sections before/after encoding | Unchanged | Both unit logs |
| Combined upstream patch application | Matches built input | `results/autobind-l9/variable-linkage/final-patch-application.log` |
| Fresh Native module and Source preparation | Native declaration retained; Source emitted | `results/autobind-l9/variable-linkage/native-bindings.json`, `preparation.log` |
| Renamed Native holder through the cgroup mapping | Verified eBPF; pass | `results/autobind-l9/variable-linkage/image-kvm/image/run/` |
| Unchanged other method, original table address and detach | Native behavior retained or restored; pass | Same guest |
| Invalid field and conflicting loaded targets | No workload; Native behavior retained | Same guest |

The earlier Native flexible-tail PoC retains the original renamed-holder lookup
failure. This run repairs its metadata producer and rebuilds the ordinary
module. The passing guest does not use a hand-written BTF declaration or an
object-owner adoption interface.

An exploratory static class-member specification control did not produce a
VAR and is retained under `member-specification/` with the intermediate unit
logs. That specification form is outside this Linux C binding claim. The final
specification control uses an ordinary namespace variable. The first namespace
attempt also retains the lexical-scope failure; the external-linkage repair
makes the final control pass.

Limits: explicit DWARF linkage names and the existing supported variable
specifications supply identity here. This does not recover arbitrary missing
DWARF declarations, objcopy-only data renames or every static flexible
allocation. It adds no new original ext4, socket, scheduler or workqueue
execution claim. Mutable holders, preinitialized/reused deferred inheritance
and complete L9 remain unfinished before L5. No coverage, census, performance,
general instruction-parity or full-suite result is reported.

Conclusion: one existing encoder path now carries declared variable linker
identities into Native BTF. The renamed callback holder publishes verified eBPF
and rolls back through the existing per-view mapping, with no added ordinary
call-path instruction, reserved entry, padding, wrapper or owner cooperation.
