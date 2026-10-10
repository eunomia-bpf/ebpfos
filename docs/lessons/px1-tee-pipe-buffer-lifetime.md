# A duplicate pipe queue keeps page references and methods beyond RCU

The [native KVM prototype](../../experiments/proto/tee-pipe-buffer-lifetime/README.md)
used actual `tee` to duplicate anonymous or file-backed pipe buffers, with
independent writes as controls. All 48 duplicates shared the original page
and operations table, and every `tee` added one page reference. Closing the
original pipe and source file in either order left reference count 1 in the
survivor. An actual `synchronize_rcu` and a 3/20 ms hold did not change it.

All 24 file-page duplicates retained their confirm/release operations after
the file-cache mapping disappeared. They returned the byte changed through
the source file, while independent queues and anonymous seeds retained their
original byte. All 96 survivors returned every queued byte and reached EOF.
The native grace periods lasted 5.45962–73.19402 ms without removing the live
queue reference.

A completed grace period ends preexisting RCU readers; it does not dispose of
an object that another queue still owns. Runtime retirement must follow
operation-bearing objects created by duplication and handoff, beyond the
original registration or data owner. Removing the original object and
waiting for entered calls does not remove those stored future call targets.
The duplicated buffer also carries altered metadata: `tee` clears its merge
flag even when the original anonymous buffer remains mergeable.

[Analysis and its adjacent 59,278-byte CSV](../../experiments/proto/tee-pipe-buffer-lifetime/analysis.md)
cover `results/px1-tee-pipe-buffer-lifetime-20261010a/`, with compressed raw
retained. There are 96 cases, 864 snapshots and 131,328 returned bytes. This
bounded experiment kept all native code resident and did not retire code,
rebind methods, migrate layouts or demonstrate compiled eBPF admission.
