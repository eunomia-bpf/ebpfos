# Serial-status and kernel-log entry costs

The corrected compiler's four-boot pilot captures common real-entry classes
for both io_serial_in and prb_next_seq, with 512 retained samples and zero observer
recursion losses. All four windows pass and both bindings activate/restore.
[Pilot counts](pilot-summary.csv), [functions](pilot-functions.csv),
[entry counters](pilot-counter-totals.csv), [workloads](pilot-workloads.csv).

The C++ client performs 128 TIOCMGET serial modem-status requests, checking each
against the initial status (16,742 in all four boots), then the existing 128
unchanged pipe-limit writes/readbacks, kernel-log end seeks and same-mode sysfs
changes. Native Linux boots separately with the same requests; checked outputs
match. These regular ioctls and seeks exercise the real helpers, with no direct
artificial helper call. The shared monotonic clock has TSC readbacks before and
after each boot. Pointer arguments match NULL state, not mutable object contents.

Pilot observed body class medians are native/compiled 15,910/16,150 ns for the
serial read and 50/60 ns for the log sequence. They include tracing and hardware
or callee work and exclude the entry binding jump. They supply no fixed overhead
bound or zero-overhead proof. No price is pooled with the prior compiler or
broader workload profile. A longer comparison in both orders follows; none of
its unfinished results is claimed here.

Raw sources, binaries, manifests, commands, authority, clocks and compressed KVM
serial/results are under `results/u-overhead-serio-20261019/serial-pilot/`; the
parent retains `serial-controls-manifest.json.gz` and `affected-inputs.zip`.
The generic narrow-result repair is 995de65d1. Source annotations: **0**; no verifier
or budget changes. This remains a partial-kernel measurement.
