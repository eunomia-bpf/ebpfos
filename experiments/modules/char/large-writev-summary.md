# Vectored write frame-limit regression, 2026-10-02

The generic generated file wrapper caps both `read_iter` and `write_iter` at
65,536 bytes. The earlier L1 route only bypassed the component for oversized
`read_iter`; it still entered the provider for oversized `write_iter`.

In real KVM, a 131,072-byte `writev` on the held `/dev/null` descriptor
returned 65,536 bytes during the generated-provider epoch, while native
returned 131,072. The failing guest stopped with `M3_CHAR_ORACLE_RC=1`.
Raw baseline: `results/m3-char-large-writev-20261002/generated-128k/guest.log`.

The generic file route now executes either iterator method natively before
provider entry when its count exceeds the generated frame quantum. On clean
kernel `7.1.8-00226-gda9178954994`, the same unchanged-source package passed
the stock verifier and all live null/zero/full phases. At 65,536 bytes,
`writev` to null and zero returned the full count with zero new native
entries. At 131,072 bytes, both returned the full count; the route recorded
two native null entries (scalar write and writev) and three native zero
entries (read, readv and writev). Fault fallback and return to native passed.

Raw fixed runs: `results/m3-char-large-writev-20261002/fixed-clean-{64k,128k}/`.
Incremental cost: zero new effects, zero arch headers, zero driver code;
one generic L1 route condition and char oracle/runner coverage. Oversized
calls use native execution; component ownership beyond 65,536 bytes remains
open. The provider does not use an arena.
