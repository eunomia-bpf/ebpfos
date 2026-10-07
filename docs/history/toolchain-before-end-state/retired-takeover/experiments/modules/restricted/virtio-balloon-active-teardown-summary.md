# Active restricted-work route teardown (2026-10-02)

The unchanged `virtio_balloon.c:stats_request` provider passed native,
fault-fallback, source and rollback phases in a real 2-vCPU KVM guest.
After a first driver unbind/rebind, new route ID 2 entered the source program
in hard IRQ context with `native=1`, `component=1`, `hardirq=1`, `faults=0`
and `active=1`. The guest unbound the virtio balloon driver while that route
was still active. ID 2 disappeared. Rebinding created route ID 3; its next
stats request ran natively with `native=1`, `component=0`, `active=0`.
QMP `guest-stats.last-update` advanced through each of the seven workload
phases, including from 1790906144 before active teardown to 1790906147
after rebind. Raw guest and QMP logs:
`results/m3-balloon-active-teardown-20261002/live-final/`.

The guest ran Linux `7.1.8-00209-g5062a5178938` built with Ubuntu
Clang/LLD 18.1.3. The source provider was non-sleepable and loaded on the
stock verifier; its per-CPU private image is a compilation fixture, not
arena isolation. This step adds no kernel effect, arch header, driver-source
change or verifier change. It extends the lifecycle oracle to exercise
unregister with a live BPF program and subsequent registration.
