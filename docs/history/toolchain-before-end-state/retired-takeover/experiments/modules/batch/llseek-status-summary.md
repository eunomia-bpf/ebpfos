# Generated file llseek error status (2026-10-02)

The generic file wrapper previously put a negative source `llseek` return in
the output position with `frame.status = 0`. The L1 file route treats a zero
status as success and writes that position into the live file. The wrapper
now sends a negative return as the frame status with no output. Successful
seeks still return an eight-byte position.

The generated-wrapper ABI oracle exercised both cases: a source result of
18 produced status 0 and an eight-byte result; a source result of `-EINVAL`
produced status -22 and zero output. Raw:
`results/m3-llseek-status-20261002/{abi-oracle.c,host-result.txt}`.

A fresh package from unchanged `drivers/char/mem.c` built all 13 routed
methods (mask `0xce`, seven existing effects). In a 4-vCPU KVM guest with
Linux `7.1.8-00213-gf22125085ecf`, the stock verifier admitted it and all
three live `/dev/null`, `/dev/zero`, `/dev/full` FDs passed native, fault,
component and native-return phases. Their source `null_lseek` returns zero,
so the negative case is established by the ABI oracle, not by that guest.
Raw: `results/m3-llseek-status-20261002/char-kvm/guest.log`.

Cost: zero new effects, zero arch headers, zero driver implementation lines.
The completed batch count remains 6/19; generated-only remains 5/19.
