# First worker-entry snapshot

Native job 2542 completed with return code 0 in 1413.394364904 seconds.
Its ended worker log contains CC/LD/AR 0/0/0. The hardware breakpoint armed
successfully and hit the exported private release worker at
0xffffffffa0000258. Current task was kworker/1:0, PID/TGID 23.

The actual RDI work argument's saved callback matches the armed function.
The observed journal has count 614, code_count 0, active 0, published 1.
All 1,228 declared program slots were read; all are nonzero. Each adjacent
pair contains the same pointer, giving 614 distinct bpf_prog objects rather
than 1,228 distinct graphs. Every observed aux reference count is 5, and
all 614 aux/id/refcnt reads succeeded.

The worker has mm NULL and active_mm 0xffff88807c4de540. This read does not
include active_mm's view state, so it does not identify an originating
application composition. The 70.060706 ms host observation interval includes
debugger reads and resume; it is not an application switch-pause measurement.

Raw witness/register/layout bytes, receipt and ended worker log are retained
here. Same-boot BTF, ID/inventory joins and complete application exports are
being collected separately. These primary counts do not establish all
published program ownership, per-request handoff, quiescence or reclamation.
The old cohorts and failures remain as recorded.
