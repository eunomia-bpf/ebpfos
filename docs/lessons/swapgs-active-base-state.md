# Kernel privilege did not identify the active GS base

An entry contract cannot infer the active GS owner solely from kernel privilege. An extra SWAPGS may select another mapped base at the same privilege, keeping accesses in bounds while directing them to the wrong state.

## What happened

On 2026-10-10 [92d811e2](https://github.com/eunomia-bpf/ebpfos/commit/92d811e2) ran a minimal ring-0 KVM guest with two mapped self-pointer slots. Sixty-four native SWAPGS instructions alternated GS reads between the bases with zero mismatches; CPL stayed zero and the final base matched the initial one. [The report](../../experiments/proto/swapgs-entry-state/README.md) and `results/px3-swapgs-20261010-01/` retain instruction, build and disassembly logs.

Nine warm batches measured a median 48.807 virtual TSC ticks per pair. These are neither core cycles nor product JIT costs. The control ran no BPF verifier and injected no real interrupt or NMI; this lane did not repeat it.

## Root cause

SWAPGS toggles active machine state independently of privilege. Treating mappedness and CPL as ownership facts loses that state distinction.

## Options and trade-offs

Inferring GS ownership from CPL is cheap but fails this control. Explicit active-base/context state requires entry compiler and KOperation contracts, particularly around interrupted entry sequences, and preserves Linux’s actual owner selection. Extra swaps would add instruction cost and can change semantics. P7/P8 require a sound context contract plus real entry/nesting evidence; the isolated control establishes no stock admission or complete entry implementation.

## Decision and rule location

[Design P7/P8](../design.md) owns entry/context correctness; [AGENTS.md](../../AGENTS.md) requires truthful machine and verifier evidence. The prototype demonstrates the need for active-state reasoning without adding an admission policy.

## Notice it early

Test both mapped bases at the same CPL, and distinguish active GS state from privilege in entry invariants. Actual NMI/user entry still needs separate evidence.

## Related lessons

[percpu pointer cpu identity](percpu-pointer-cpu-identity.md), [execution context](execution-context.md), [koperation scalar and irq token](koperation-scalar-and-irq-token.md).
