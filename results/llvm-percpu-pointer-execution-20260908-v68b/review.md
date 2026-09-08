# Executed LLVM pointer storage

Production LLVM lowering and Clang 19 compiled two live pointer stores/loads.
Real four-vCPU KVM passed: 29 instructions processed, 102 upstream JIT bytes,
both values preserved and distinct, only the selected eight-byte map slot
changed. The guest never dereferences the loaded value. This is diagnostic
operation evidence, not BusyBox or the canonical full workload gate.

69 focused tests passed. The retained full source module passes LLVM verify
with 1,194 reads over nine roots and 14 stores to three of those roots;
source-accesses.json retains
the dynamic writers including __switch_to. Function/direct-call memory-effect
summaries are invalidated after materialization. The final correction produces
byte-identical operation.bin to the executed fixture (SHA256 in identity.txt
and compiler-identity.txt); applicable execution evidence is reused.

The reused runner's identity.txt also hashes its default operation.bpf.c even
when BPF_OPERATION is supplied. That default file was not this operation's
source. input.ll, transformed.ll, operation.o and operation.bin retained here
are the actual fixture chain; the shared production transform is pinned in
compiler-identity.txt. The final full LLVM file remains under .build-related
scratch /tmp/opencode/v68-pointer-storage-final/full-transformed.ll; its hash
and selected source sites are retained without committing 263 MB of generated IR.

The earlier v68 fixture attempt failed before VM execution because a typed
memory-operand GS read was not recognized. Raw failed attempt remains local.
This implementation adds that form. No loaded-object lifetime, BusyBox success,
zero-donor result, full proof or performance claim follows from this test.

Full v68 image and portal generation subsequently passed with the committed
production pass; BusyBox request generation passed with 1,466 components,
146,403 instructions and 7,085 compiler-call records. These are packaging
results, not a new admission or workload execution. No repeated negative KVM
compiler gate was run. Artifacts remain in
.build/selfhost-successor-load-image-compiler-kvm-v68,
.build/selfhost-successor-portals-compiler-kvm-v68 and
/tmp/opencode/v68-llvm-percpu. The reusable runner now omits the unused default
C source from future identity logs; historical raw identity.txt is unchanged.
