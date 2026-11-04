# Virtio block request-drain provider (2026-10-02)

`build_vq_request_drain.py` compiled unchanged
`drivers/block/virtio_blk.c:virtblk_done` from its saved x86 Kbuild command.
DWARF supplied the native virtqueue, owner, queue element, gendisk, request
and PDU layouts. In this kernel config `blk_should_fake_timeout()` folded to
false; the selected closure still contains the locked drain, per-request
`blk_mq_complete_request()` and one stopped-queue wake after any completion.
The private image lives in a per-CPU BPF array, not an arena.

The IRQ filter found zero unresolved imports. A real KVM guest running Linux
`7.1.8-00199-gaaf9b2265c6b-dirty` with Ubuntu Clang/LLD 18.1.3 admitted
the non-sleepable program on the stock verifier. Eight `BPF_PROG_TEST_RUN`
cases passed: 0–3 staged requests returned intent 1 for one-pass drain and
`UINT32_MAX` for the explicit retry fallback. Raw compiler/IR/filter output:
`results/m3-vblk-drain-20261002/provider/`; guest output:
`results/m3-vblk-drain-20261002/load3/guest.log`. The first guest attempt
(`load1/`) failed verifier admission because a mock completion helper lost
the typed owner pointer across a map lookup. A second run (`load2/`) ended
mid-serial output; the clean rerun passed every case.

The private image stages at most three requests and encodes its ordinal in
the callback's existing local `len` slot. This is verifier admission of a
bounded one-pass source closure, not live `virtblk_done` takeover. The live
effect must deliver each consumed request exactly once, preserve the
fake-timeout decision when configured, and start stopped queues once after
draining. Kernel callbacks must handle re-enable retries and fault fallback.

Per-target cost so far: zero new kernel effects, zero arch headers, zero
driver-source edits; one reusable request-drain builder, one target layout
contract and one guest oracle. No verifier semantics or limits changed.
