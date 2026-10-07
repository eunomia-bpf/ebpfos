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

The generic native-BTF route generator found NBD's status offset at 44 and
preserved null_blk's generated route. With the unchanged NBD module loaded,
the KVM oracle held `/dev/nbd0` open across read/write and `dd` phases,
checking 4 KiB readback against the in-guest server's storage. The executed
fault produced `faults=1`, `active=0`, `native=2`, `component=0`. Source
takeover then produced `native=2`, `component=2`, `softirq_context=2`,
`faults=0`; switching off raised native completions to 4. The guest exited
0. Raw: `results/m3-restricted-nbd-live-20261001d/guest.log`.
Arena isolation is not used.

NBD incremental implementation cost: 0 new effects, 0 arch headers, 0 driver
source edits, and one 7-line contract. The layout builder and native-BTF
route generator are generic. The NBD server/oracle and KVM script are test
fixtures. Next: extend the contract to another restricted callback signature
and effect kind.
