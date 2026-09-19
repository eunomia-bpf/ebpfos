# Real typed component-call focused result

An isolated x86_64 4-vCPU KVM guest activated an ephemeral signed admission
policy, verifier/JIT-loaded and sealed a mapless provider plus publisher and two
callers, published the provider at epoch 1, and invoked it through
`bpf_ebpfos_executor_root_call`. The provider changed the typed frame from
input 35 to output 42; the caller observed epoch 1 and the exact provider
program ID. A separately admitted caller targeting an absent role returned
`-ENOENT`, and the provider admission counter remained at one completed and
zero active invocations, proving the negative did not enter the callee.

This is a focused component-call execution result, not BusyBox execution and
not a claim that arbitrary source call-closure depth is total-termination safe.
