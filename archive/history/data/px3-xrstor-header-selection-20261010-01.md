# XRSTOR selection retains header and MXCSR requirements

Recorded from `results/px3-xrstor-header-selection-20261010-01/`. GCC 13.3/GNU ld 2.42 with frozen headers `b809cfaaf37b` runs a native task probe on CPU 1 in four-vCPU/512-MiB QEMU 8.2.2 KVM, existing Linux 7.1.8-b809cfaaf37b-dirty #63. [Commands](px3-xrstor-header-selection-20261010-01.commands.csv) retain actual tools/setup; host is AMD EPYC 7R12, Linux 6.8 #124. The worker holds one Linux FPU ownership scope; mapped standard-format buffers contain original state and modified attempted state. No hard timer or compacted/unmapped input is exercised.

[Cases](px3-xrstor-header-selection-20261010-01.cases.csv) preserve image variants, low EDX:EAX masks, upper-parent patterns, full registers/flags, XMM0 words, MXCSR, CR4/XCR0, unchanged source memory and restored/returned caller words. The assembly disables IRQs, attempts XRSTOR64, captures observed state, then restores the original full enabled mask before ordinary C. Linux type-2 exception recovery places the vector in RAX. Requested absent state initializes it rather than loading nonzero image contents; unselected low XMM state stays unchanged. AVX-only selection can load MXCSR while retaining low XMM words.

Malformed XSTATE/XCOMP/reserved-header variants fault even with zero request mask. Invalid MXCSR variants fault for SSE/AVX selections, including absent-state images, while tested zero/x87-only requests succeed. Dirty upper parent bits and the unsupported high request bit retain tested low-mask outcomes. Faults preserve the observed original XMM0/MXCSR; that bounded result is no general atomicity or rollback guarantee. Success retains full input registers; recovery replaces RAX with vector 13 while retaining RDX/RSI. Only the captured words/MXCSR establish restoration scope, not all FPU registers or tracking state.

[Audit groups](px3-xrstor-header-selection-20261010-01.audit-groups.csv) retain instrumented durations and failure classes. Value/flags/context/image checks pass and the guest exits successfully; clocks include attempt, restoration and observations, with no isolated instruction cost. Error codes/fault addresses remain unmeasured.

Current assessment: the [completed producer](../../../experiments/proto/archive/native-abi/xrstor-header-selection/analysis.md) and [selection lesson](../../lessons/xrstor-selection-keeps-header-and-mxcsr-obligations.md) retain header validity separately from state selection and initialization. This supplies no general interrupt FPU permission, ownership transfer, NMI API, BPF/JIT admission, boot handoff or WK gain.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
