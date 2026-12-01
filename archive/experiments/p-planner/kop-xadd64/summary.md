# xadd64 KOperation, guest round 4

Kernel `596e8f0f5` registers a syscall-program KOperation whose verifier proof is `r0 = r2; r0 = atomic64_fetch_add(r1, r0)`. The x86 JIT emitter uses `mov %rsi,%rax; lock xaddq %rax,(%rdi)`. The descriptor binds both to one semantic identity.

Real KVM run: `results/p-kop-20261001/round-4/` (4 vCPUs, 2 GiB; raw `guest.log`, initramfs, image hash). The guest resolved BTF ID 61446, loaded the program, and the kernel verifier processed the expanded atomic proof (11 program instructions). JIT length was 102 bytes; the expected native byte sequence appeared once. Four pinned workers made 1,000 calls each: KOperation map value 4,000, native C atomic value 4,000, sum of old KOperation values 7,998,000 (exact expected sum). Probe exit 0.

The run tests one 64-bit fetch-add on a BPF array map value. It does not establish a formal proof of x86/eBPF equivalence, other pointer types, other atomic forms, or whole-tree component admission. The shared build image reported a dirty tree because another workstream had concurrent kernel edits; its SHA256 and full boot log are in the raw result.

Kernel `616c847ff` adds a generated 64-bit atomic family. `results/p-kop-20261001/round-7-atomic64-committed/` passed the original 4,000-call probe plus six verifier/JIT cases: exchange, compare-exchange success and failure, add, increment, decrement. Every case found its expected native bytes once and matched the old value and final map value. This extends bounded map-value execution evidence; the shared image still contains concurrent uncommitted kernel work, recorded by its hash and boot log.

Kernel `a9f8be595` adds the corresponding 32-bit family. `results/p-kop-20261001/round-9-atomic32-committed/` passed six 32-bit family cases, the six 64-bit cases and the original concurrent xadd64 probe. The generated native bytes appeared once in each JIT image and all returned old values and map states matched the expected operations. The guest image hash and boot log remain the execution record.
