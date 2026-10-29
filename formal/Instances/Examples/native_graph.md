# Native graph and x86 examples

Build with the local Makefile (`OUT` selects scratch output). `native-graph`
and `x86-publication` can also be built statically for a KVM guest.

`native_graph.c` implements the cold source-level algorithms in
`Core/NativeArena.lean`, `Core/NativePointer.lean` and
`Core/PointerTransfer.lean`. The backing `calloc` range is the initial owned
native arena. The allocator reserves and zeros its next segment; conversion
reads the current source fields and writes disjoint destination fields. A
pointer field scans a finite forwarding plan only during stopped preparation.
Ordinary methods use raw pointers. All roots publish after conversion; the
old range is retained until return and quiescence permit reclamation.

The concrete layouts have three retained words and one added word. Pointer
points include NULL, field interior bytes and one-past values. A guard word
keeps neighboring objects' one-past values distinct. The model does not
preserve integer observations of changed addresses, arbitrary pointer
arithmetic across reordered fields, hidden/untyped pointers or premature
freeing. The complete typed graph and stopped roots are deployment facts.
The initial native arena is an ownership contract; the concrete bump
allocation, initialization, failure, copy and return are proved algorithms.
No proof of libc, a kernel slab allocator or compiled C is claimed.

`x86_publication.c` stops readers at operation boundaries, changes two native
entry slots and one raw root, stores a release completion marker, acquires it
on readers, serializes instruction execution with CPUID and resumes direct
calls. Repeated upgrade/return exercises consistent entry/data combinations.
Its barriers are cold driver synchronization, not guards in ordinary methods.
Kernel text patching instead uses the existing stop_machine/text-poke/sync_core
code named in `Instances/EBPFOS/README.md`. TSO store-buffer ordering and
architectural instruction serialization are separate proof obligations.
The finite example does not prove the kernel patch-byte encoding or compiler/JIT.
