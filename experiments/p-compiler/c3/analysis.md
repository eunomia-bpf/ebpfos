C3 is complete. The compiler forwards LLVM's existing frame-size option and
defaults to the 32 KiB BPF offset range; the x86-64 JIT and verifier share a
configurable 512-byte–8-KiB frame and combined-stack budget, defaulting to 8 KiB.
Liveness, precision masks, iterator slots and jump history retain full slot
indexes, including six linked scalar records spanning two words. Paired real
KVM guests run the same production-compiled object: the earlier kernel admits
one of nine cases, while the new kernel admits six, executing 1,536 comparisons
with no failures. The 16-KiB frame, excessive combined stack and unbounded
table index still reject. Linked high-slot scalar aliases pass, and machine
code uses the native stack without GS storage. The one global member, `part`,
verifies once independently; zero fixture members fall back to static caller
context. The kernel builds and `make test` passes 1,556 host and 346 compiler
tests, with five host skips and 201 unsupported compiler cases. The build
warns about a 1,392-byte native verifier frame against `FRAME_WARN=1280`.
An initial build missed one empty-history argument, and the first guest
fixture omitted the production always-inline step; both failures remain raw.
The tested kernel is base `155aced8be10f22078bc44285dc2dd63e58945c6` plus the
C3 patch, with Clang/LLVM 18.1.3. Raw output is `results/p-c3/`, reusable inputs
are under `/workspaces/ebpfos-p-inputs/c3/`, and [config](config.json),
[KVM decisions](kvm.csv) and the [workstream CSV](../results.csv) retain the extract.
No new whole-image Linux count or whole-image static-member count is claimed;
WK owns the milestone census.
