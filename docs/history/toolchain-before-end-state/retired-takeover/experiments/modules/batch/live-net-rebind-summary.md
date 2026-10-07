# Old generated net packages in live KVM

The dummy and veth live runners now rebind a generated object's named effect
imports to the BTF of the kernel image they boot. They also omit the removed
`ebpfos-sha256.c` link input. The packages and BPF objects are unchanged.

Both old BPF v3 packages passed the stock verifier and completed live
takeover, fault fallback and return to native in KVM on the coherent
`f368cbacc` image. Raw logs and rebound bindings are under
`results/m3-live-rebind-20261002/{dummy,veth}/`. This preserves the existing
5/19 generated-only live count; it does not add a candidate. Incremental
cost: zero effects, arch headers or driver implementation lines.
