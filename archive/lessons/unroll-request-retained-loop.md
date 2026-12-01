# An unroll request left an admitted bounded inspection loop

An unroll request is not evidence that a compiler removed the loop. A warning can leave an ordinary bounded loop that the stock verifier accepts, without making the experiment invalid or requiring an implementation repair.

## What happened

On 2026-10-10 [b0190943](https://github.com/eunomia-bpf/ebpfos/commit/b0190943), the [kernel copy-prefix prototype](../experiments/proto/archive/native-abi/nofault-copy-prefix/README.md)
compiled three Clang 18 BPF v3 callers, each with `#pragma unroll` on a
32-byte destination inspection loop. Each compilation warned `loop not
unrolled`. The emitted programs retained a bounded inspection loop, and
the stock verifier admitted all three without changes to its analyses or
limits. Each program had 142 BPF instructions and 627 JIT bytes, including
reporting work, and delivered 1,600 measured copies in KVM.

## Root cause

A source unroll request does not describe the final control-flow graph.
Inspect actual compiler output and the admission log before making a code
shape or cost claim. Here the warning required an honest description of the
remaining loop; it did not invalidate the measured copy or require a repair.

Raw: `results/px3-nofault-copy-prefix-20261010-01/`; compressed build and
verifier logs retain the warnings and accepted instructions. The README
analyzes the run, and its CSV records admission, sizes and delivered calls.

## Options and trade-offs

Forcing unrolling adds compiler effort and code size and may worsen verifier work; retaining a proven bounded loop preserves the inspection semantics under stock limits. Silencing the warning without recording emitted control flow hides evidence but changes no code. Here inspection is diagnostic work, so its loop/size cannot be assigned to the underlying Linux copy operation's isolated cost. Reporting the retained loop fits [Design P2–P4/Measurement](../../docs/design.md), with no product rule or performance gain claimed.

## Decision and rule location

The prototype retains actual build warnings, bytecode and stock logs. [Design Verification/Measurement](../../docs/design.md) owns real code/admission claims, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failure and scope reporting. The accepted bounded loop needs no repair merely because a source hint was not honored.

## Notice it early

Compare warnings with the final branch targets and verifier verdict. Separate inspection loops from source loops and measure actual emitted sizes rather than inferring them from pragmas.

## Related lessons

[Copy-prefix effects](kernel-nofault-copy-prefix.md), [source-byte widening](px2-paired-byte-counter.md#px2-paired-byte-up-counter), [branch encoding](px2-exported-loop-branch-encoding.md).
