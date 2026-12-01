# Large constant memory moves

Can the existing memory-loop rule lower constant `memmove` operations that
exceed the BPF backend's inline store capacity, while preserving overlap?

The existing ranked failure table in [C5](../../../../experiments/p-compiler/c5/class-order.csv) assigns
built-in-function backend errors to the compiler workstream. Its retained raw
records include `memmove` rejections. A focused constant-size reproducer
still fails through the current prepared memory plugin and modified LLVM
18.1.3 BPF backend with the actual unsupported built-in diagnostic.

The shared source is [memory_move.h](../../../../runtime/tests/fixtures/memory_move.h).
Native kernel C and BPF consume the same bodies. The existing fixture adapter
retargets the scalar ABI and strips x86 tuning attributes. The production
memory plugin uses LLVM's overlap-aware loop expansion for dynamic and large
constant moves alike, at its existing backend inline-capacity boundary.
Small inline operations and volatile semantics retain their existing paths.
No function list, helper call, safety check or copy truncation is added.

The guest is the prepared Linux `7.1.8+ #3 SMP PREEMPT` image built October 30
at 01:25:40 UTC with Clang/LLD 18.1.3. It includes predecessor patches and is
not a clean snapshot of current kernel HEAD. KVM uses the host CPU, BusyBox
initramfs and `noapic`. The module compares the trusted JIT body against the
native C body, including the entire input/output allocation. The loader checks
that the body actually JITs and reports the trusted tier. Inputs cover constant
lengths 1025 and 4096, dynamic boundary lengths including zero, both overlap
directions, equal addresses and unaligned offsets. Full-buffer comparisons
include guard bytes. [config.json](config.json) records commands and inputs;
[results.csv](results.csv) retains verdicts from `results/compiler-memory-move/`.

| Control | Result | Evidence |
|---|---|---|
| Old rule and large constant move | Backend reports unsupported `memmove` libcall | `before.log` |
| Existing loop regression helper, extended for constants and overlap | Host semantics and final BPF emission pass | `unit.log` |
| Native versus trusted JIT, constant and dynamic moves | Pass; complete allocation matches | `kvm/run/check.stdout.gz` |
| Module load, guest execution and unload | Pass | `kvm/run/*.rc.gz` |
| Current memory-loop compiler test retry | Pass | `results/asm/shared-compiler-retry.log` |
| Full `make test` | Shared libbpf/integration failures retained; full retry invoked | `results/asm/make-test-continue.log`, `make-test-repaired.log` |

An initial module setup failed because Linux's `noinline` macro expanded
inside the fixture attribute spelling. Using the standard underscored
attribute spelling repairs setup; that attempt receives no execution credit.
The raw setup failure is retained separately.

These are finite native comparisons, not a proof of arbitrary memory programs
or a configured-image gain. The loaded body is trusted. Ordinary verifier
acceptance and whole-image acceptance remain separate; MEASURE owns them.
Unsupported forms still reach the actual backend, verifier or JIT decision.

The generic memory-loop rule now includes large constant moves and preserves
the tested overlap semantics. Full repository validation and publication are
pending; missing GitHub credentials block pushes. No coverage claim is made.
