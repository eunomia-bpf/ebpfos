# Native named registers

Can the compiler carry native x86 named-register reads and writes through its
existing BPF/JIT register ABI, without an abort or an added call?

The same valid stack-register IR aborted the old producer with `Named registers
not implemented for this target`. The existing upstream BPF lowering hook now
maps the native x86 names to the JIT's existing registers. Stack and frame names
include their low-word aliases; reserved-register names retain the native LLVM
backend mapping. Unsupported names retain IMAGE's ordinary body-error outcome
and raw diagnostic. IMAGE's separate error-handling change converts the earlier
abort to an ordinary rejection; this rule adds the accepted-name mappings.
There is no new pipeline, runtime check or instruction
emulation. This extends the existing target patch and shared C control.

## Setup

[config.json](config.json) records the LLVM 18.1.3 producer, reused build,
commands and inputs. Native Clang first accepts the C stack/frame reads and
self writes. Object tests inspect actual register moves and preserve negative
compiler outcomes, partial-output removal and following-function emission.
Native LLVM also removes a write-only callee-saved value at return; the original
assertion expecting that move was corrected against native code generation.

The real KVM control compiles the same C through native Clang and the rebuilt
BPF target. The prepared Linux `7.1.8+ #3 SMP PREEMPT` image is the predecessor's
modified October 30 image, not a clean current kernel build. The guest uses
host CPU, a BusyBox initramfs, 2048 MiB and `noapic`. Both fixture compilations
retain frame pointers. The native module annotates its deliberate SP/BP
write-back control with Linux's standard `STACK_FRAME_NON_STANDARD` marker;
objtool cannot track the saved-value equality. The first build failure is
retained and receives no guest credit. No production unwinder is disabled.

The source compares register values to assembly reads in the same invocation.
It stores the differences in the input object and writes only the original
full-width values back. Absolute frame addresses are deliberately not compared
between native and JIT invocations. The existing runner compares the return,
complete input object, saved registers and IRQ state, and retires the module.

## Results

| Control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Native C stack/frame aliases | Accepted | `named-register-native-aliases.json` |
| Same stack read before/after | Abort becomes emitted BPF object | `named-register-before.json`, `named-register-after.json` |
| Clean patch rebuild | Pass | `named-register-configure.log`, `named-register-build.log` |
| Register moves and unsupported-name isolation | Pass | `named-register-unit-retry.log` |
| Native versus trusted JIT register relation and self writes | Match, including complete memory and caller state | `named-register-kvm-corrected/run/check.stdout.gz` |
| Module load, execution and unload | Pass | `named-register-kvm-corrected/run/*.rc.gz` |

[results.csv](results.csv) retains the unsuccessful controls as well. The existing
[C6 CSV](../c6/results.csv) holds the raw comparison extract. Normal verification
rejects the fixture's native sequence; trusted load actually JITs and executes
it. No full `make test` was run by this workstream under the current operator policy.

## Limits

These are focused trusted-tier comparisons, not verification or a whole-image
gain. Narrow SP/BP writes would truncate a kernel address and are inspected only
as emitted objects. Arbitrary stack switching and asynchronous unwinding inside
the deliberately nonstandard native control are not tested. Native LLVM accepts
r14/r15 names at its IR boundary, but native Clang rejects them as C global
register variables here; their object checks receive no C execution credit.
The backend's existing register allocator retains native LLVM's dead write
behavior. This rule does not introduce global register reservation semantics.
Vector and floating-point inline-assembly operands remain separate backend
limits. Storage stays with STORAGE. MEASURE owns configured-image acceptance.

## Conclusion

Native-accepted stack/frame source no longer aborts at the BPF named-register
hook. Focused object controls and the real KVM native comparison pass using the
existing register ABI, with unsupported names still isolated as compiler
failures. The maintainer owns central regression checks and MEASURE owns
whole-image acceptance.
