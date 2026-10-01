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

This is a compile and verifier-load result. The L1 route does not yet commit
the staged queue wake, counter update, or timer forward; no live bandwidth
takeover has been run. Arena isolation is not used. Incremental compiler
cost is one 13-line contract and one generic queue-timer adapter; zero new
arch headers or driver-source edits. Next: add the generic block queue-timer
effect service and generated timer registration route, then exercise live
throttled null_blk I/O with fault fallback and return to native.
