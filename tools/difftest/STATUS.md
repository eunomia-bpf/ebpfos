# Lane D — differential pipe oracle

Outcome: reusable pipe differential tester in `tools/difftest/` (trace
generator, Linux reference adapter, adapter interface, replay + comparator,
buggy adapter, host and KVM runners). Lane oracle met.

What works:
- `check.sh`: linux-vs-linux = 0 divergences; linux-vs-buggy caught at the
  first divergent line. Host run, hashed byte logs.
- `kvm-run.sh`: real KVM guest (pinned `.build/kernel-K-substrate` bzImage,
  4 vCPU) replays the same trace; guest Linux log == host Linux log,
  0 divergences.
- Traces exercise writes 1 B..8192 B (> `PIPE_BUF`), partial writes/reads,
  `EAGAIN` (errno 11), `EPIPE` (32), `EBADF` (9), poll masks
  `POLLIN|POLLOUT`, `POLLHUP`, `POLLERR`, `POLLNVAL`.
- Component path: `component_adapter_example.c` + `DIFTTEST_COMPONENT_OBJ`
  gives lanes C/Z a 5-call C adapter; `kvm-run.sh` diffs guest vs host.

Raw evidence (untracked):
- `results/d-difftest-20261001/host-selftest.log`
- `results/d-difftest-20261001/kvm.log` (+ `kvm/console.log`)

Next step (handoff, not lane D work):
- Lane C/Z implement `difftest_component_adapter()` over their component and
  run `run.sh … linux component` / `kvm-run.sh`; any divergence is reported
  with op index and both lines.

Limits: comparator normalizes bytes moved as CRC-32 per operation, not the
full byte stream; both replay sides use the same deterministic write pattern,
so a pattern mismatch at a given offset is not itself distinguished.
