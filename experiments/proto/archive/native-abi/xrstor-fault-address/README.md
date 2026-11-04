# XRSTOR64 fault addresses across a shortened source

Question: where does XRSTOR64 report a page fault as the mapped source
boundary moves through the header and AVX area, and does any measured
YMM0/MXCSR state change before recovery?

Setup: one four-vCPU KVM guest, native Linux task worker on CPU 1.
Seven layouts × headers 0/3/7 × masks 2/4/7 × eight trials = 504 calls.
Mapped prefixes are 0, 512, 576, 640, 768 or 832 bytes, ending at an
unmapped guard; another complete buffer is the control. IRQ-disabled
assembly captures CR2, four YMM0 words and MXCSR around the attempted
restore, then restores the original full-mask image before C resumes.

Result: 216 successes and 288 vector-14 page-fault recoveries, zero
check failures; one initialization, guest exit 0. All 144 AVX selections
with 576/640/768 mapped bytes report **source offset 831**, the last byte
of the 832-byte enabled state area. This is 255/191/63 bytes past the
unmapped boundary, respectively, including all 96 selections of absent
AVX state. Unmapped sources report offset 0; header-unmapped sources
report offset 512. All faulting snapshots retain original YMM0/MXCSR.
All 504 original-state restorations and context checks pass.

What it teaches: the reported fault address need not be the first
unmapped byte of a multi-byte machine operation. It also does not reveal
the complete access order or prove fault atomicity. CR2 remains unchanged
on successful attempts; 144 successes retain a prior guard-page fault
address. An exception status must accompany that address.

Successful/fault window medians: 270/1,190 ns, including snapshots and
original restoration. No warning occurred. Native control only: no BPF
admission, JIT, hard interrupt or bootstrap handoff was measured.

Raw: `results/px3-xrstor-fault-address-20261010-01/`, 15 gzip files retained.
[Analysis](analysis.md) cites that run; adjacent [measurements.csv](measurements.csv)
contains 508 key rows, 388,516 bytes. Audit matches every exported field
against 3,530 raw records and checks compressed files.
[Lesson](../../../../../archive/lessons/xrstor-fault-address-is-not-first-unmapped-byte.md).
Existing kernel image read in place; no whole-image batch ran.
