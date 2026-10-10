# A truncated MSG_PEEK does not discard the queued file suffix

The [partial-peek prototype](../../experiments/proto/scm-rights-partial-peek/README.md)
and its [36-case CSV](../../experiments/proto/scm-rights-partial-peek/measurements.csv)
ran in real KVM Linux. Two distinct reader files were queued in a Unix
datagram, with their source descriptors and sender closed. Peeks had ancillary
space for both files but only zero, one or two free descriptor slots.

Each peek installed exactly the available prefix and reported `MSG_CTRUNC`
when fewer than two slots were free. Both queued readers remained present
even after all peek-installed copies closed and a 30 ms hold. Every later
consuming receive installed both original files and passed both payload
checks. All 72 objects were eventually freed with clean reader releases.

The trap is applying consuming-receive cleanup to a peek. `unix_peek_fds` in
`kernel/net/unix/af_unix.c` uses `scm_fp_dup` to duplicate the entire queued
list. Partial installation and destruction in `scm_detach_fds` affect this
temporary copy. They leave the message's original list intact. Removing a
peek's installed descriptors cannot retire code still reachable through the
queued owners, including the suffix that the peek failed to install.

Keep those owner lifetimes distinct in the component effect ledger. This
native diagnostic executes no eBPF or replacement; writers and control also
retain native module code. It is a bounded observation rather than a proof
for every receive error. [Analysis and retained raw path](../../experiments/proto/scm-rights-partial-peek/analysis.md).
