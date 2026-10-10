# A sleeping inherited reader retains its object, operations and writer lifetime

[This native KVM prototype](../../experiments/proto/sleeping-pipe-views/README.md)
created ring and linear pipe-like objects with distinct private layouts and
object-bound file operations. A child in the opposite creation view inherited
the reader and slept on its wait queue. The parent changed its creation view
while that reader slept; new objects used the other implementation, and old
objects retained theirs in all 12 cases. All 24 payload transfers matched.

Each writer endpoint had fork/dup aliases. After the child closed its inherited
writers and the parent closed one alias, writer-file count stayed one and no
EOF arrived during the 30.118–34.190 ms observation. Only closing the last alias
invoked final writer release, woke the original object's wait queue and returned
EOF, 67.390–252.310 us after close started. All 24 objects were freed and native
module unload succeeded with no wrong-layout access or live object.

A task's current creation selector cannot choose an inherited object's layout
or replace the wait queue used by an entered sleeping operation. Preserve that
object's operations, state and synchronization relationships through its actual
lifetime. Closing a descriptor is also not necessarily retiring a writer:
aliases reference the same open file description, and only its final release
updates the writer lifetime and EOF condition. Native anonymous endpoint files
retain their module owner's code reference until those file lifetimes end.

Task names are a diagnostic selector, not a product kernel-view mechanism.
This test is a bounded native device, not full Linux pipe semantics, a signal
restart test, layout migration or compiled eBPF code replacement. The summary
printk split one console row; extraction joins the observed fragments while
retaining the unchanged compressed console and all timing outliers.

[Analysis and retained raw path](../../experiments/proto/sleeping-pipe-views/analysis.md)
and [12-row CSV](../../experiments/proto/sleeping-pipe-views/measurements.csv)
provide the evidence. Lane LS maintains the lesson index.
