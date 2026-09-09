# Cold constructor initialization

The previous runtime only initialized radix-tree constructor state. The LLVM
analyzer now derives finite writes for all four actual source constructors and
binds their helpers and replay addresses. Unsupported effects fail closed.
Requires the matching LLVM18 development headers (`llvm-18-dev`) and library.

`commands.txt` records the actual generation, source execution and request path.
`runtime-final.log` is the final frozen image build (24,617,792bytes);
`runtime-image.manifest.json` pins source, compiler, analyzer and driver identities.
`source-comparison.json` compares all800objects against whole-object output from
native execution of original v32 and v82 LLVM constructors, using only certified
self-pointer locations for address normalization. Guard bytes remain intact.
This comparison executes source constructors on the host, not eBPF or KVM.
`slab-bytes.json` validates39pools/11,628objects and folio metadata.
Eight extraction tests, three cache tests, three geometry tests and the runtime
regression pass; their raw logs are retained.

The actual CPU1 request packages1461components/138070instructions/6972compiler
calls and rebinds all4canonical constructor pointers with no uncertified fields.
`request-comparison.json` confirms its canonical program is byte-identical to the
previous slab constructor request. Only frozen state changed. The unchanged
scalar-cache-pointer rejection remains; no redundant KVM rerun was performed.
`execution_ready=0`, compiler load acceptance and BusyBox execution remain false.
No Linux verifier weakening, native post-handoff constructor fallback, or formal
proof claim is introduced. Next: close actual descriptor publication/lifetime and
pointer representation, then execute the real compiler and BusyBox/KVM chain.
