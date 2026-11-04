# An odd direct-entry address selected the wrong x86 ftrace form

The x86 direct-ftrace interface reserves an address bit to select an entry convention. An automatically generated trampoline at an odd address therefore cannot be treated as an ordinary C entry merely because its source prototype looks correct.

## What happened

On 2026-10-03 [c8346e5f](https://github.com/eunomia-bpf/ebpfos/commit/c8346e5f) retained a discarded `live-four-direct/` KVM run with an odd trampoline address. The [full S record](https://github.com/eunomia-bpf/ebpfos/blob/c8346e5f/experiments/s-composed-perf/README.md#generic-route-optimization-and-set-growth) identifies x86's reserved low bit, aligns generated entries and rejects the observed invalid address form at registration. Corrected code had no objtool warnings, and its unwind hint described the stack after consuming the additional fentry return address. Four-provider four-vCPU KVM checks passed full results, forced fallback, re-enable and drain. Raw: `results/s-composed-perf-20261003/{live-four-direct,live-four-direct-aligned,live-four-direct-fallback,direct-final-patched,percpu-patched}/`. The ten-argument trampoline ABI fixture was a host diagnostic, not wider typed-provider KVM evidence.

## Root cause

The record directly identifies the ABI-selecting address bit. Inference: ordinary symbol placement was used for an interface with extra machine-level address and stack requirements.

## Options and trade-offs

Aligning generated entries and rejecting this address form preserves the observed native entry convention with small generation effort. Implementing another ftrace convention would require its actual register, stack and unwind semantics; ignoring the bit risks wrong execution. The later direct-jump continuation also had separate IBT/CFI restrictions, rather than disabling those protections. These native entry mechanisms are retired today: compiled component calls must preserve their actual ABI and source behavior, use policy-free instruction KOperations where needed, and pass the stock verifier. Neither alignment nor the host fixture establishes general Linux closure or a speedup; direct entry remained opt-in when no additional measured gain appeared.

## Decision and rule location

The generator aligned entries and registration refused the demonstrated invalid form. [Design Execution and Loading and linking](../../docs/design.md) owns today's compiled calls; [AGENTS.md Safety invariant](../../AGENTS.md) forbids a replacement executor or weakened verification. No native ftrace route is retained as the product architecture.

## Notice it early

Inspect actual generated symbol addresses, entry disassembly and stack/unwind conventions before registering machine entry points. Test fallback and indirect entry as well as a host call through the declared prototype.
