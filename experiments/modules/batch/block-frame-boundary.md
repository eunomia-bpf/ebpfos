# Block package frame boundary (2026-10-02)

The generic block wrapper previously passed the route's `object_id` handle
as a `struct bio *` for `submit_bio`, or as both `struct blk_mq_hw_ctx *`
and `struct blk_mq_queue_data *` for `queue_rq`. The actual L1 routes put
sector, bytes and operation flags in the frame and keep those kernel pointers
native. Calling unchanged source with the handle as a pointer would not
preserve the callback contract.

The package planner still resolves `brd_fops.submit_bio` and
`null_mq_ops.queue_rq` from pinned-kernel BTF (both mask `0x2`). It now
emits a plan without an executable wrapper for those scalar block frames.
The null_blk package build records the precise unsupported reason under
`probes/queue_rq/unsupported.txt`; file and net plans still emit wrappers.
Raw plans and build log: `results/m3-block-frame-20261002/`.

This is a host package diagnostic, not a verifier load or takeover. The
existing source-derived null_blk no-storage KVM result remains valid; its
adapter calls `null_process_cmd` with a typed synthetic command and does not
use the removed generic wrapper. Batch live counts remain 6/19 source-derived
and 5/19 generated-only. Incremental cost: zero new effects, zero arch
headers, zero driver implementation lines.

Next: a generic block package needs a typed source-compatible adapter and
effect handling for the live request or bio state before its callback can
execute from the scalar route frame.
