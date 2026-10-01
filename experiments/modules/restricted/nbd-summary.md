# Restricted block completion: second driver

The generic builder now extracts either a softirq-only callback or a
timer-plus-softirq pair from unchanged driver C. It reads the command size
and status/timer offsets from the callback object's DWARF, so the wrapper
does not need a driver-private header. The compile-time context filter
reports zero imports for both `nbd_complete_rq` and the existing null_blk
callbacks.

NBD (`drivers/block/nbd.c`) produced one five-instruction, non-sleepable
`BPF_PROG_TYPE_RAW_TRACEPOINT` program. Its generated PDU layout is 48 bytes
with status at offset 28. The stock verifier in the real KVM guest loaded it
(`fd=3`, guest exit 0):
`results/m3-restricted-next-20261001/nbd-load-final/guest.log`.
The same loader accepted both rebuilt null_blk programs:
`results/m3-restricted-next-20261001/nullblk-load-final/guest.log`.

The rebuilt null_blk programs also passed the existing live takeover,
executed-fault fallback, and return-to-native oracles in both softirq and
timer modes: `results/m3-restricted-next-20261001/nullblk-live/mode-{1,2}/guest.log`.
NBD itself has only been compiled and verifier-loaded; live NBD routing and
I/O have not yet run. Arena isolation is not used.

NBD incremental cost: 0 new effects, 0 arch headers, 0 driver source edits,
and one 7-line contract. The generic builder and reusable KVM loader are
shared with null_blk. Next: generate the NBD `.complete` route from its
native build and exercise live NBD I/O with fallback and return to native.
