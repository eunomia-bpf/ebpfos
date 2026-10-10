# XRSTOR64 header checks and state selection

Question: how does XRSTOR distinguish loading saved state from initializing
absent state, and which checks survive an empty restore mask?

Setup: one native module in a four-vCPU KVM guest, task bound to CPU 1.
Eight image variants × seven masks × two upper-register patterns × eight
trials give 896 calls. The task owns a Linux FPU scope. Each attempt uses
a mapped, aligned image derived from a fresh XSAVE64. Original state is
restored inside the assembly window before C resumes; no timer runs.

| Image | Calls | Measured result |
|---|---:|---|
| State bits 7, valid control word | 112 | Success; 64 selected XMM0 loads use the image's words |
| State bits 0, valid control word | 112 | Success; 64 selected XMM0 restores initialize both words to zero |
| Four malformed headers | 448 | General protection (13), including 64 zero-mask calls |
| Invalid MXCSR, masks 0 or 1 | 64 | Success; original XMM0/MXCSR retained |
| Invalid MXCSR, SSE or AVX selected | 160 | General protection (13), including state marked absent |

All 608 faults retained observed XMM0/MXCSR here; no general atomicity
claim follows. Original/restored XMM0 and MXCSR, attempt register/flag effects, and
context checks pass in all 896 calls. Input images remain unchanged. No build or guest
warning, watchdog notice, recovery or semantic failure occurred; exit 0.
Instrumented successful/fault median windows were 290/4,420 ns.

What it teaches: selected absent state is initialized rather than skipped.
A zero mask does not bypass header validity, and standard-format AVX-only
selection still loads MXCSR. Valid buffer bounds alone do not establish a
valid restore image. These are native AMD/KVM observations; BPF admission,
bootstrap handoff and complete FPU-state preservation were not tested.

[Analysis and reproduction](analysis.md) gives the exact cases, toolchain,
limitations and raw audit. [measurements.csv](measurements.csv) has 900
rows, 471,108 bytes. Raw remains compressed under
`results/px3-xrstor-header-selection-20261010-01/` (13 files).
No whole-image batch ran; existing image and inputs were read in place.
