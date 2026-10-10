# Stock call-chain stack limits depend on private-stack eligibility

Canonical stock KVM admits two 320-byte raw-tracepoint frames together, but a
visible possible tail call makes the same chain reject at combined 640 bytes;
256+256 still loads. No verifier limits changed. Evidence:
`results/proto-call-chain-stack-tail-control-20261010/` and stock commit
`2d3e88d9f`, `bpf_enable_priv_stack` / `check_max_stack_depth_subprog`.
Adaptive private stacks preserve the 512-byte per-frame limit for eligible
programs; tail-call presence disables that mode. Model stack cost by the real
entry type and call shape, not a universal combined-512 assumption.
