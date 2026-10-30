# Residual native frame intrinsics

## Question

Can the existing BPF backend emit source frame and return-address intrinsics
when the source image has no matching frame KOperation, while keeping the
native frame distinct from an aligned local workspace?

## Setup

IMAGE's completed October 30 source compilation reports `unimplemented opcode:
22` for `perf_trace_initcall_start` and `unimplemented opcode: 21` for
`perf_callchain_kernel`. Their retained lowered inputs contain depth-zero
return/frame intrinsics and no bound frame KOperation. This is compiler
feedback from the completed source run, not a lane census or frozen replay.

The existing LLVM 18.1.3 BPF target is rebuilt through its normal patch pipeline
in `/workspaces/asm-inputs/build`. `backend-errors.patch` extends its existing
`LowerOperation`: both intrinsics start from the reserved incoming-frame alias
(BPF register 14). Frame depth walks use ordinary loads; a return address uses
the x86 return slot. The source pass continues to prefer a matching KOperation.
No second lowering pipeline, new descriptor, helper or runtime check is added.

The shared source control is
[`inlineasm_case_frame_addresses`](../../../runtime/tests/fixtures/inlineasm_cases.h).
It compares the intrinsics with direct x86 RBP/return-slot observations within
each invocation, updates an aligned local and writes its observations to the
context. Native and JIT physical addresses are compared within their respective
invocations, not across separate stacks. The existing source builder, actual
compiler BTF loader and native/JIT checker run unchanged.

KVM uses Linux `7.1.8+ #10 SMP PREEMPT`, built October 30 at 14:56:54 UTC,
from `/workspaces/asm-inputs/transport/alignstack.bzImage`, with the existing
module build at `/workspaces/asmjit-inputs/build`. This is the shared dirty
kernel build already documented by the inline-assembly PoC, not a clean kernel
snapshot or a kernel change in this step. The test loads the real compiler's
frame tag, requests the privileged trusted tier and checks actual JIT emission.

## Results

| Check | Result | Raw output |
|---|---|---|
| Focused intrinsic controls with the prior backend | Ordinary compiler rejection, reproduced | `results/asm/frame-intrinsics-before-unit.log` |
| Normal patch configure and backend build | Pass | `results/asm/frame-intrinsics-configure.log`, `frame-intrinsics-patch-build.log` |
| Intrinsic depth and incoming-frame object controls, existing backend and native-format units | Pass | `results/asm/frame-intrinsics-unit.log` |
| Shared source native versus trusted JIT in KVM, aligned local, complete context memory and caller state | Pass | `results/asm/frame-intrinsics-kvm/run/` |
| Ordinary verification of native asm and missing-frame JIT negative control | Actual intended rejections; no rejected program invoked | Same KVM run |

The initial post-change object test expected a separate frame-register move.
LLVM legitimately folds that move into the first load. The corrected test
accepts either encoding and still requires the incoming frame and exact frame
chain/return-slot offsets. The initial diagnostic remains in
`results/asm/frame-intrinsics-unit-first.log`.

The run extract is [results.csv](results.csv). Module load, comparison,
negative control and unload all complete successfully. The positive loader
checks the trusted tier and nonempty JIT output; native fallback does not earn
this result.

## Limits

Execution covers depth zero. Nonzero constant depths receive object checks;
their source precondition is a valid x86 frame chain, which this ORC guest does
not establish for arbitrary callers. No pointer authority, new verifier rule,
private-stack configuration or new AOT execution claim follows. Source asm
remains trusted. The full source functions named above are feedback, not newly
executed Linux workloads. MEASURE owns whole-image acceptance and coverage.

## Conclusion

The backend now emits the residual frame-intrinsic class with the existing
native frame mapping. Focused units and real native/JIT KVM comparisons pass,
including a local frame whose alignment differs from the incoming frame.
