# Queue-wake timer compiler step

The next restricted callback is unchanged `nullb_bwtimer_fn` in
`drivers/block/null_blk/main.c`. It owns `struct nullb`, rather than a
request, and its non-sleepable hrtimer path updates a counter, wakes stopped
block queues, forwards the timer, and returns the restart decision.

Recursive extraction exposes three imports:
`blk_mq_start_stopped_hw_queues`, `hrtimer_cb_get_time`, and
`hrtimer_forward`. The generated private-image adapter stages the queue-wake
and timer-forward effects and links the unchanged callback. The context
filter then reports zero unresolved imports. The resulting 23-instruction
`BPF_PROG_TYPE_RAW_TRACEPOINT` program loaded on the stock verifier in the
real KVM guest (`fd=3`, guest exit 0):
`results/m3-restricted-bw-20261001/verifier/guest.log`. The prior NBD loader
path still passes: `results/m3-restricted-bw-20261001/nbd-loader-regression/guest.log`.

The generic L1 queue-timer effect service commits the counter update, queue
wake and timer forward only after a valid BPF return. An invalid return
disables the route and calls the unchanged native callback once. Native BTF
generates the owner offsets (timer 288, queue 32, counter 280, device 0,
rate 404), and source IR supplies the 20 ms forward interval. The in-Kbuild
pass found one `hrtimer_setup` registration for each null_blk timer.

With `mbps=1`, the KVM oracle held `/dev/nullb0` open across native, executed
fault, attached-native, component and return-to-native I/O. A bounded fsynced
write made each request fit the driver's roughly 20 KiB tick budget while
the full phase crossed it. The fault phase recorded `faults=1`, `active=0`,
`native=6`, `queue_timer=0`. The component phase recorded `native=4`,
`queue_timer=1`, `hardirq=1`, `faults=0`; switching back raised native entries
to 9. The guest exited 0. Raw:
`results/m3-restricted-bw-live-20261001c/guest.log`. Earlier oversized-I/O
attempts stalled in the workload and are retained under `...20261001a/` and
`...20261001b/`; they are not takeover passes. The existing null_blk
softirq/request-timer oracle passed both modes on the updated image:
`results/m3-restricted-bw-live-20261001c/old-route-regression/mode-{1,2}/guest.log`.

Incremental cost: one generic queue-timer effect kind (no kfunc), 0 arch
headers, 0 driver-source edits; 77 kernel L1/UAPI/declaration lines, one
13-line contract, a generic BTF/IR route generator and an LLVM route-pass
extension. The adapter is generated from unchanged source; arena isolation
is not used. Next: broaden to an IRQ callback with a distinct effect kind.
