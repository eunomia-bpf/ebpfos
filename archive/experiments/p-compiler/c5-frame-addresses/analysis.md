# Residual native frame intrinsics

## Question

Can the existing BPF backend emit source frame and return-address intrinsics
when the source image has no matching frame KOperation, while keeping the
native frame distinct from an aligned local workspace?
Does the first saved-frame read also agree with native code without requiring
the test to dereference an arbitrary caller's frame?

## Setup

IMAGE's completed October 30 source compilation reports `unimplemented opcode:
22` for `perf_trace_initcall_start` and `unimplemented opcode: 21` for
`perf_callchain_kernel`. Their retained lowered inputs contain depth-zero
return/frame intrinsics and no bound frame KOperation. This is compiler
feedback from the completed source run, not a workstream census or frozen replay.

The existing LLVM 18.1.3 BPF target is rebuilt through its normal patch pipeline
in `/workspaces/asm-inputs/build`. `backend-errors.patch` extends its existing
`LowerOperation`: both intrinsics start from the reserved incoming-frame alias
(BPF register 14). Frame depth walks use ordinary loads; a return address uses
the x86 return slot. The source pass continues to prefer a matching KOperation.
No second lowering pipeline, new descriptor, helper or runtime check is added.

The shared source control is
[`inlineasm_case_frame_addresses`](../../../../runtime/tests/fixtures/inlineasm_cases.h).
It compares the intrinsics with direct x86 RBP/return-slot observations within
each invocation, updates an aligned local and writes its observations to the
context. The follow-up also compares `frameaddress(1)` with a direct read of
the saved frame slot at RBP. This reads this invocation's own frame; it never
dereferences the value stored there. The existing backend rule already emits
this first chain step, so the follow-up changes only the shared control.
Native and JIT physical addresses are compared within their respective
invocations, not across separate stacks. The existing source builder, actual
compiler BTF loader and native/JIT checker run unchanged.

The same compiled source is also exported by the existing AOT helper and
installed in its original native object context with `finish` and
`replace_functions`. Normal Kbuild validates and links the AOT test module.
The existing controller compares direct calls to those actual linked bodies
with the original native oracle, including full C return values and context
memory. The complete source manifest supplies the replacement request; this
comparison does not earn credit from a native body left in the AOT path.

KVM uses Linux `7.1.8+ #10 SMP PREEMPT`, built October 30 at 14:56:54 UTC,
from `/workspaces/asm-inputs/transport/alignstack.bzImage`, with the existing
module build at `/workspaces/asmjit-inputs/build`. This is the shared dirty
kernel build already documented by the inline-assembly PoC, not a clean kernel
snapshot or a kernel change in this step. The test loads the real compiler's
frame tag, requests the privileged trusted tier and checks actual JIT emission.

## Results

| Check | Result | Raw output |
|---|---|---|
| Existing frame-depth, native-sequence and format unit controls | Pass with the extended source control | `results/asm/frame-chain-unit.log` |
| First saved-frame read with aligned locals, actual compiler BTF and trusted JIT | Native/JIT parity, full context memory and caller state pass | `results/asm/frame-chain-export-kvm/run/` |
| Same source linked as AOT through the existing export/replacement path | Native/AOT parity, full C returns, context memory and module lifecycle pass | `results/asm/frame-chain-aot-kvm/run/` |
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

Execution covers depth-zero frame/return addresses and the first saved-frame
read in both JIT and AOT. Deeper frame reads and nonzero-depth return addresses
receive object checks only. This ORC guest does not establish arbitrary caller
frame chains. Observing a saved pointer's bits does not establish that the
pointer is valid to dereference. No pointer authority, new verifier rule,
private-stack configuration, whole-kernel AOT boot or coverage gain follows.
The follow-up changes no compiler or JIT implementation. Source asm remains
trusted. The full source functions named above are feedback, not newly
executed Linux workloads. MEASURE owns whole-image acceptance and coverage.

## Conclusion

The backend now emits the residual frame-intrinsic class with the existing
native frame mapping. Focused units and real native/JIT KVM comparisons pass,
including a local frame whose alignment differs from the incoming frame.
The first saved-frame step now also matches native in JIT and AOT execution,
without adding a caller-chain validity assumption to the test.
