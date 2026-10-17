# U / V / P / RT

Emit an exact read-only scalar field view at link time:

1. From a retained volatile/nonvolatile integer load, recover its external
   static global and constant byte displacement. Resolve the original native
   BTF VAR and unique native ELF allocation. Refuse init/exit/per-CPU storage.
2. Check source `ebpfos.btf.access` record/offset/type, LLVM allocation size,
   native scalar leaf, alignment and complete4/8-byte span. Refuse pointers,
   bitfields, unions and incomplete/variable spans.
3. Add a symbol alias at original allocation+offset and an appended BTF scalar
   VAR with the exact leaf type. Allocate no storage and mutate no original BTF
   records. Retain original typed globals and source-write metadata.
4. Replace only the LLVM load's address with an external `.ksyms` scalar of
   that alias. Keep load width, volatile/atomic properties, source ordering and
   predicates. The ordinary checker sees fixed-size read-only memory and
   checks the access; do not patch bytecode/JIT code or verifier behavior.

Measured cases are `housekeeping.flags` at32/8 and the clock key's counter
at0/4. Both remain the actual mutable Linux fields. Read-only describes BPF's
access capability, not immutability of the underlying bytes. Normal verification
refuses both stores and an oversized read. Existing writer rows842,slots3533,
processed15,517 and all135 independently checked originals remain unchanged.

Normal JIT sizes become43B from82/75B, losing one range-check branch each.
Alternating both resident objects/native controls in one KVM gives0.94ns median
savings for both getters, copy medians0.63–0.94ns. Separate native/compiled
guests agree on complete test-object bytes and scalar results. Every tail and
unchanged-control placement reversal remains reported; this is not an isolated
branch-latency estimate.

U/P own the generic image/compiler integration. `shape.cpp`, `views.h` and
`append_views.cpp` are the exact C++ prototype; source and metadata checks emit
the measured full ELF identically. Regenerate from the actual current image's
BTF and machine object rather than reusing these image-local IDs/aliases.
Nothing enters tools/ or product sources in this prototype.

RT can retain the same direct binding and rollback mechanism: no extra entry,
helper or call-path operation is introduced. The two new image metadata aliases
must be present before loading the transformed object. All original physical
function ABIs/135 exports remain. This supplies no real-entry activation or
quiescence evidence and changes no active-together count; your linked scheduler
switch remains the milestone owner.
