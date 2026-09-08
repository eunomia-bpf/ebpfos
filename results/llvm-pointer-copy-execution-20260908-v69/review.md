# Preserved LLVM object copies

The production pass restores the original llvm.memcpy intrinsic for exact
bounded source copies. It retains arguments, alignment/dereferenceable
attributes, metadata and the nonvolatile input flag. It does not infer opaque
pointer types or emit integer copy pairs. Sidecars distinguish preserved
intrinsics from legacy expanded copies and report zero pass-emitted loads and
stores for the intrinsic variant; the upstream backend selects actual code.

The real four-vCPU KVM diagnostic executed the production transform's output:
73 verifier-processed instructions, 254 upstream JIT bytes and probe_exit=0.
copy-operation.ll explicitly initializes two distinct live map pointers in a
stack object, copies that object, dereferences both copied pointers and checks
41/73 plus a neighboring integer 123. It then restores the two map words to
zero and runs the existing per-CPU two-value exchange. The guest additionally
checks that only the selected eight-byte CPU slot remains changed. The shared
marker names the storage probe; the return-value oracle includes all copy
checks. operation.disassembly.txt shows the real copies and dereferences,
without an external memcpy relocation.

All 69 focused tests passed, including both sidecar variants, hybrid rejection
and the actual transformed call operands. This is operation evidence, not
BusyBox admission, application continuity, allocator lifetime or reclamation.
The current ARRAY-stored task pointer still needs a separate authority contract.

LLVM's memory-copy intrinsic retains its specified memory-copy semantics;
see https://llvm.org/docs/LangRef.html#llvm-memcpy-intrinsic . This change makes
no claim that current AS0 pointers carry external capability metadata.

Full v69 image, portal and request generation passed: 234 restored exact-copy
contracts, maximum 512 bytes; the actual prepare_creds 136-byte call is retained
in prepare-creds-copy.ll.txt. The request contains 1,466 components, 146,398
instructions and 7,085 compiler-call records. No repeated negative compiler
KVM gate was run, and execution_ready remains zero.

Independent code/evidence review found no blocker, with this qualification:
the fixture calls lower_exact_aligned_copies directly. In the complete pass,
stack-local copies run through the older expansion first. Thus this diagnostic
validates the production exact-copy function and upstream backend, not full
pipeline preservation of all stack copies. The non-stack prepare_creds copy
uses the new path. Stack-local preservation and the loaded allocation's
identity/lifetime remain open work; a review is not an acceptance guarantee.
