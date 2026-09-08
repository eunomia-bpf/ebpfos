# Independent BPF backend, 2026-09-08

The source frontend remains LLVM 18. Selecting isolated upstream clang 19 now
builds the complete successor image. No system compiler or kernel source changed.
The image records distinct source and BPF compiler hashes; old reused objects
cannot be relabeled with a different backend identity.

LLVM 19 rejects legacy textual constant-expression comparisons, including PHI
incoming values. Serializing with source-side opt lets upstream's bitcode reader
perform the upgrade, without a custom semantic rewrite. The real compiler tests
exercise this case and a typed arena address-space cast. Actual clang 18 and 19
indirect-call fixtures exposed the immediate-versus-destination-register encoding
change; request packaging preserves both and rejects malformed mixed encodings.
All 65 focused tests pass (no skips).

Full image v66: 417 canonical providers, 100787 relocations. Portals: 1125.
Full BusyBox compiler request: 1465 components, 146608 instructions, 7334 calls.
These are build results, not application-continuity evidence. Image readiness
remains zero. Compiler package provenance is retained in
`../arena-pointer-storage-20260908-v3/compiler-packages.sha256`.

Real four-vCPU compiler KVM ran against the original matching compiler kernel.
It failed after 471 instructions: 115193 loads current_task as scalar and 115194
reads its member at +1360. No JIT artifact or BusyBox completion. Raw failure
remains uncommitted under
`../upstream-jit-busybox-compiler-20260908-clang19-v66/` per project rules.
Earlier failed text-IR build and callx packaging logs remain under
`/tmp/opencode/v65-image.log` and `/tmp/opencode/v66-request.log`.
Next implementation must carry real LLVM object identity, lifetime and authority
through stored task/credential pointers into an admitted storage representation.
Arena containment alone is insufficient; no pointer retag or native fallback
was added by this compiler integration.
