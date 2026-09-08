# Source task-context destinations (v60)

The source adapter compiles using init/init_task.o Kbuild flags and pinned Linux
headers. It joins the ordinary portable LLVM link, provenance and BPF generation.
The helper is inlined: preemption-count and init_task.flags destinations are
compiled symbol/GEP identities, not scalar pointer slots or Python field offsets.
The two-layout regression compiles real BPF and checks symbol relocations and
field-store offsets. Focused suite: 53 tests passed.

Full source image, portals and request passed. Real four-vCPU KVM accepted both
writes, then failed at alloc_fs_context trace 115202, writing through the scalar
credential pointer loaded at task offset 1360. 477 instructions processed. Raw
command, identities, stdout and failure status are in sibling
upstream-jit-busybox-compiler-20260908-source-task-context-v60. No JIT artifact or
BusyBox success. This reuses the existing compiler kernel and v32 runtime layout;
it is not the authoritative source-to-workload gate.

Next: current-task KOperation and credential member provenance. Its existing
compiler projection is not a verified native task-object contract. No scalar
retag, donor fallback or hard-coded source member offset was added here.
