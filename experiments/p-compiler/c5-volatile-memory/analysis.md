# Volatile memory transfers through the existing loop rule

## Question

Can the generic memory-loop rule lower volatile transfers without unsupported
BPF libcalls, losing volatile accesses or changing neighboring operations?

## Setup

The retained C5 ranking assigns built-in-function backend failures to COMPILER.
A focused current-backend reproducer uses a real C assignment between volatile
1025-byte aggregates. Clang emits a volatile LLVM memcpy. The existing loop
pass excluded it, and the modified upstream LLVM18.1.3 BPF producer returned
its ordinary emission failure with `A call to built-in function 'memcpy' is not
supported.` This is an actual current rejection, not a population replay.

The same shared `memory_loops.cpp` now expands volatile constant/dynamic
memcpy, memset and memmove through LLVM's existing utilities. Small constants
retain the target's normal inline path. The overlap-aware memmove algorithm
remains LLVM's implementation. Focused units found that its LLVM18 utility
omits volatile flags; the pass restores them only on newly generated memory
accesses. Existing neighboring source accesses retain their flags. No runtime
check, helper, length restriction or second copy implementation is introduced.

Object/host controls verify all expanded volatile accesses, unchanged ordinary
neighbors, byte fills, zero lengths, unaligned offsets and overlapping moves.
The original volatile C reproducer now emits through the current modified BPF
backend. The existing shared memory-move C fixture also includes the aggregate
assignment with disjoint source/destination regions for defined C behavior.
The final fixture declares the source/destination aggregates as actual fields
and initializes the entire allocation, including padding. Its existing KVM
control compares the complete input/output allocation and returned value against
the native C body; guard bytes remain in that comparison.

The guest is retained Linux7.1.8+ **#10**, built October30 at14:56:54 UTC, with
host CPU, BusyBox, 2048 MiB and `noapic`. The existing prepared SDK and module
loader are reused. Current shared source/header inputs and the prepared guest
are not a clean source cohort. [config.json](config.json) records commands and
the pinned plugin; [results.csv](results.csv) records focused verdicts.

## Results

| Control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Before: volatile C aggregate after the existing pass | Unsupported memcpy backend rejection | `volatile-memory-before-retargeted.log` |
| First LLVM memmove expansion property check | Fails: generated accesses lost volatility | `volatile-memory-adapter-unit.log` |
| Final constant/dynamic volatile accesses and neighboring ordinary operations | Pass | `volatile-memory-final-adapter-unit.log` |
| Host zero-length, fill, copy and overlap comparisons | Pass, with volatile and ordinary forms | Same final unit log |
| Original C reproducer through the modified BPF producer | Emission succeeds | Same final unit log |
| Real KVM native versus trusted JIT aggregate copy and existing moves | Complete buffers and return values match; module/check/unload succeed | `volatile-memory-declared-objects-kvm/` |

The initial direct command lacked the required lowered target/data layout;
`volatile-memory-before.log` retains that setup refusal. The corrected adapter
then reproduced the built-in error above. An initial direct execution of the
Python regression helper did not call its `main`; that invocation receives no
unit-test credit. The final log invokes the existing lit adapter explicitly.
Earlier aggregate-copy KVM trials matched, but formed aggregate views by
casting a byte array. Their source-type alias question remains unresolved, so
`volatile-memory-kvm/` and `volatile-memory-final-kvm/` supply diagnostic
observations only. The final run above uses declared aggregate objects and
the complete corrected pass.

## Limits

KVM executes the volatile C aggregate memcpy in ordinary RAM. Volatile memset
and overlapping memmove have host and IR controls; these do not prove device
MMIO protocols, particular access widths, atomicity or every hardware ordering
requirement. The loaded body is trusted. No full-suite pass, whole-image boot,
coverage measurement, general memory-safety proof or native-to-verified gain
is claimed. Storage references remain with their assigned lane.

## Conclusion

The remaining volatile built-in-call case now uses the existing LLVM memory
loop rule. Volatile accesses and overlap are retained without changing
neighboring operations. Focused object/host controls and actual native/trusted
JIT KVM comparisons pass.
