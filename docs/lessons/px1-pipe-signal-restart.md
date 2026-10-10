# Signal restart re-enters a method; it does not preserve the abandoned wait frame

[This native KVM prototype](../../experiments/proto/pipe-signal-restart/README.md)
interrupted inherited ring/linear readers after their creator changed its
creation selector. In all 24 cases the old wait returned kernel `-ERESTARTSYS`.
Without `SA_RESTART`, all 12 reads exposed EINTR and left no registered waiter
while explicit retry was held. With `SA_RESTART`, all 12 automatically entered
the read method again and installed one new waiter without exposing EINTR.
Both outcomes retained the inherited object's original file operations, layout
and wait queue, delivered matching payloads and then EOF. All 48 objects were
freed and native module unload succeeded.

Linux's wait path removes an interrupted waiter before propagating the internal
restart error. The x86 signal path either converts that error to EINTR or arranges
another syscall entry according to the action's restart flag. Entry counters
show the old method returned before a second method entry; the restarted wait
is not the original kernel frame remaining active indefinitely.

Replacement/restart rules must preserve user-visible interruption policy.
Restarting every interrupted component entry would suppress observable EINTR.
Keeping every interrupted wait counted as an old live frame would also differ
from Linux's unwinding. Object/file lifetime remains separate: an unchanged
inherited fd still selects its old object's operations on the new entry even
when the task's creation selector has changed.

Task names are a native diagnostic selector, not a kernel-view runtime. No
signal handler rebound the fd, no partial I/O was committed before interruption,
and no actual code replacement, compiled eBPF or migration was tested. The
bounded device does not establish the entire Linux restart contract. Timing
outliers and unchanged compressed output remain available.

[Analysis and retained raw path](../../experiments/proto/pipe-signal-restart/analysis.md)
and [24-row CSV](../../experiments/proto/pipe-signal-restart/measurements.csv)
provide the evidence. Lane LS maintains the lesson index.
