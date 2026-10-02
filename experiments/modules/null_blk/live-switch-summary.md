# Live null_blk queue switching under I/O, 2026-10-02

The null_blk oracle now keeps a throttled direct-I/O worker running while it
quiesces and switches the same request queue native→component→native. The
worker uses the held `O_DIRECT` descriptor and aligned 4 KiB `pwrite`/`pread`
pairs. The oracle waits for 32 completed pairs in each mode and checks route
counters after each switch. It also resumes the route gate if a switch ioctl
fails, so a worker cannot be stranded behind a test failure.

In real KVM on clean kernel `7.1.8-00226-gda9178954994`, the previously
admitted unchanged-source no-storage package passed the stock verifier and
the existing fault-fallback and takeover phases. The live worker completed
96 pairs; the component interval added 64 component requests with no native
entry increase, and the return interval added 64 native requests. The guest
reported `M3_NULL_ORACLE_RC=0`.

Raw guest output: `results/m3-nullblk-live-switch-20261002/generated-final/`.
This proves progress while a workload spans both switches; it does not prove
that a request was inside the gate at the precise quiesce instant. The package
is the source-derived `null_process_cmd` fixture, not a generated full
`queue_rq` callback package. It covers the no-storage mode only, with no
arena. Incremental cost: zero effects, zero arch headers, zero driver code;
only the oracle and runner changed.
