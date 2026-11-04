# XRSTOR64 with selected absent state and an unmapped AVX area

Question: does marking selected AVX state absent in the saved-state header
allow XRSTOR64 to initialize it without a mapped AVX data area?

Setup: one four-vCPU KVM guest, native Linux module, task worker on CPU 1.
Three source layouts × headers 0/3/7 × masks 0/1/2/4/7 × eight trials give
360 calls per initialization. The complete source has 832 mapped bytes;
the shortened source has 576 bytes ending at an unmapped guard page;
the third source starts in that guard. Linux FPU ownership covers each
case. Assembly snapshots all four YMM0 words and MXCSR, then restores
the original full-mask image before C resumes.

Result: **absent AVX state did not avoid the missing mapped area here**.
Selecting AVX faulted in all 96 shortened-buffer calls, including 64 with
AVX absent. Those 64 cases contradicted the source prediction, which is
preserved in the published module. One BusyBox `insmod` command produced
two complete initializations: 720 total calls, 384 successes and 336
page-fault recoveries. Each initialization reported 32 prediction failures;
guest exit was 1 and the runner raised `RuntimeError`.

All 720 cases restored the four original YMM0 words and MXCSR. Source
buffers remained unchanged; other register, attempt-flag and context checks
passed. Successful/fault window medians were 280/1,120 ns, including
snapshots and original restoration. One pre-probe clock-watchdog notice
was retained. No instruction-cycle comparison or general fault-atomicity
claim follows from these measurements.

What it teaches: a header-directed initialization is not a guarantee that
the selected state area need not be mapped. Compiler and bootstrap memory
reasoning must keep register effects separate from permitted memory
accesses. This native control measured no BPF verifier admission, JIT,
hard-interrupt execution or bootstrap handoff.

Raw: `results/px3-xrstor-selected-footprint-20261010-01/`, 15 gzip files
retained, including executed sources, failure trace, module and console.
[Analysis](analysis.md) cites that run; adjacent [measurements.csv](measurements.csv)
contains 728 key rows, 528,360 bytes. The audit matches every exported
field against 4,324 raw records and checks all compressed files.
[Lesson](../../../../../archive/lessons/xrstor-absent-state-does-not-shorten-mapped-footprint.md).
Existing kernel image read in place; no whole-image batch ran.
