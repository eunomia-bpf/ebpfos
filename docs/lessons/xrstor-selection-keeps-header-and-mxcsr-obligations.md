# XRSTOR selection keeps header checks and MXCSR obligations

The [native XRSTOR64 prototype](../../experiments/proto/xrstor-header-selection/README.md)
ran 896 task-side calls in one four-vCPU KVM guest. Its
[analysis](../../experiments/proto/xrstor-header-selection/analysis.md) cites
`results/px3-xrstor-header-selection-20261010-01/`; adjacent
[900-row CSV](../../experiments/proto/xrstor-header-selection/measurements.csv)
retains full instruction inputs, selected-state results, actual recoveries,
restoration snapshots and timings. No build or guest warning occurred.

With valid header state bits 7, all 64 selected XMM0 restores loaded the
image's known words. With state bits zero, all 64 selected XMM0 restores
instead initialized both words to zero, despite nonzero image contents.
Unselected XMM0 stayed unchanged. Absence in the saved-state header does
not permit dropping a selected initialization.

Four malformed headers caused 448 general-protection recoveries,
including 64 with restore mask zero. Header validity therefore remains
separate from selected-component data. Standard-format MXCSR handling
also differs from simply testing the saved SSE bit: all 32 valid AVX-only
calls loaded MXCSR while retaining low XMM0; all 32 invalid-MXCSR AVX-only
attempts faulted. Zero header state bits did not suppress 80 invalid-MXCSR
faults across SSE/AVX selections.

The [Intel XRSTOR reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=604)
distinguishes selecting, loading and initializing components and specifies
standard-format MXCSR access. These facts are part of instruction semantics
under [design.md](../design.md), alongside valid source FPU ownership.
A typed bounded buffer alone does not establish a valid restore image.
No product compiler or verifier rule was introduced.

All 608 faulting attempts retained observed XMM0/MXCSR here, but this
finite result supplies no general transactional restore guarantee. Every
call restored the original image inside assembly before C resumed; known
XMM0 words, MXCSR, registers, flags and context checks passed. Other FPU
registers and internal tracking were not measured. No hard interrupt,
NMI, BPF admission, full FPU-preservation proof or boot handoff ran.
