# XSAVE64 destination faults

Question: does faulting XSAVE leave mapped destination bytes untouched,
and does a zero save mask still require memory?

Setup: one native module in a four-vCPU KVM guest, CPU 1 worker; four
buffer layouts × five masks × two upper-register patterns × eight trials ×
task/hard-timer context. A vmalloc page has an unmapped guard after it.
The task owns the FPU scope; its timer only samples that state. The probe
never restores the canary-filled save images. Raw bitmaps record changed
bytes across the entire owned page.

Result: 640 calls, including 320 hard timers, guest exit 0.

| Destination | Masks | Calls | Result / changed mapped bytes per call |
|---|---|---:|---|
| Aligned page start | 0 / 1 / 3 / 7 / `bit63 \| 7` | 160 | Success / 0 / 153 / 417 / 673 / 673 |
| Misaligned start + 1 | All five | 160 | General protection (13) / 0 |
| End − 576 | 0 / 1 / 3 | 96 | Success / 0 / 153 / 417 |
| End − 576 | 7 / `bit63 \| 7` | 64 | Page fault (14) / 0 |
| Unmapped guard start | All five | 160 | Page fault (14) / 0 |

All 384 faults retained the measured mapped bytes; this establishes no
atomicity guarantee. Register, XMM0, flags and context checks passed. One
clock-watchdog notice is retained. Successful-window task/hard medians
were 90/90 ns including snapshots/clocks, not isolated instruction cycles.

What it teaches: zero masks still need aligned header memory and preserve
faults. XSAVE intersects the requested mask with XCR0; adding bit 63 matched
the measured mask-7 effects. This differs from XSETBV's validity checks.
These native AMD/KVM results establish no BPF admission, boot handoff,
generic interrupt-side FPU permission or complete FPU restoration.

[Analysis and reproduction](analysis.md) records exact scope, toolchain and
all measurements. [measurements.csv](measurements.csv) has 647 rows,
320,576 bytes. Raw is retained compressed:
`results/px3-xsave-fault-memory-20261010-01/` (host compilation failed before
KVM because `linux/mm.h` was missing; original sources/error retained) and
`results/px3-xsave-fault-memory-20261010-02/` (the successful KVM run).
Both have audited extracts and analyses here. No whole-image batch ran.
