# Ramfs page-cache mapping identity, 2026-10-02

The optional generic page-cache kprobes now record the mapping pointer and
folio index at lookup, insertion and read-batch entry. In real KVM on clean
kernel `7.1.8-00226-gda9178954994`, the mounted ramfs checksum oracle passed
all three 16 KiB rounds while keeping one file open. Every recorded lookup,
insertion and read batch used the same `address_space` pointer. The first
write inserted four distinct folios at indices 0–3; across the three writes
there were twelve folio lookups, and the three reads each requested the 0–3
batch. Later writes did not insert another folio in this run.

Raw guest trace and parsed rows:
`results/m3-ramfs-mapping-20261002/{kvm/guest.log,mapping.tsv}`. The pointer
value is only a within-guest identity for this run. The trace supports a
generic boundary keyed by a stable mapping handle and folio index; handing
that native pointer directly to a BPF component would not transfer ownership.
The required folio lifetime, locking and iterator effects remain unresolved.

This is a native-path diagnostic, not a verifier load or component takeover.
Incremental cost: zero effects, zero arch headers, zero route methods, zero
ramfs source edits; only the trace probe arguments changed. No arena ran.
