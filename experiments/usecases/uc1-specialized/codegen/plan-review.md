# Independent CODEGEN plan review

Reviewer: /root/codegen_plan_review. Read-only PLAN REVIEW, 2026-11-03. Reviewed the current plan, Native49/AOT51 application/profile and codegen records, the current x86 JIT prologue/epilogue and native-sequence layout, the recorded af64 kernel stack convention, and the shared LLVM stack-argument contract producer. No build, compiler, guest, measurement or source modification was performed.

## Verdict

**Admit the corrected experiment. No unresolved scientific or executability blocker remains in the reviewed plan.** This admits testing the generic alignment-cost hypothesis, not a claim that alignment is the largest measured slowdown or that a performance benefit will occur. The existing profiles locate relevant process/memory work; the source/disassembly exposes a specific removable operation sequence. Same-input before/after JIT emission on real workloads can distinguish a benefit from a false explanation. This has greater decision value than more fixed-argument specializations or unchanged timing repetitions.

## Findings and corrections consumed in this review

1. The first plan proposed unchanged image_canary_probe --uc1 active=0 for minimal Native49. That is inapplicable: uc1() still unconditionally mounts cgroup2, opens /merged/shared and creates Unix sockets; the target configuration lacks the needed cgroup/overlay setup. The corrected plan reuses the existing low_level_workload.c ordinary syscall benchmark with only a ramfs file adapter and freezes one executable/oracle for all arms. These new file controls must be reported as a fresh common-filesystem cohort, not pooled with the older ext4/overlay specialization results.
2. The old prepared BPF directory has been retired. Comparing a new compiler's after image to historical AOT51 would confound compiler/cohort changes with the JIT change. The corrected plan reconstructs ONE common BPF set from retained source inputs, then emits both arms with matched before/after exporters. This resolves the comparison defect. Historical profiles motivate the candidate; they are not its causal baseline.

## Alignment and layout assessment

The proposed eight-byte native-frame fast path is structurally sound for the declared kernel frame contract. The recorded af64 x86 Kbuild selects -mstack-alignment=8 for Clang, and the captured source IR retains override-stack-alignment=8. This is positive ABI evidence; a maximum-local-alignment field or the kernel_init_pages name alone would be insufficient. LLVM CCState AllocateStack invokes ensureMaxAlignment for wider stack slots, while the shared byval lowering explicitly updates MachineFrameInfo. Keep declared wider requirements intact, including i128/byval outgoing arguments, local alignment and the existing native-sequence alignstack flag.

The existing non-realigned branch reserves native scratch spill_size after the original local area, records sequence spills below the original local extent, then places callee saves below the augmented stack_depth. Native outgoing space lies below the saves in the total reserved frame. RBP can then serve both the incoming-argument base and private BPF frame, so a separate R12 private-frame save/base is unnecessary. Incoming fixed stack arguments remain above the unchanged incoming RBP. A source sequence's scratch R12 is still saved/restored by native_scratch when its existing mask declares it. The review found no inherent local/scratch/callee/outgoing overlap in this layout.

The current bpf_int_jit_compile already refuses native-frame combinations with arena, tail calls, exception boundary and exception callback before entering this emitter; do not add another policy layer or attribute the optimization to those unsupported modes. Maintain the existing wider-alignment path. If any sequence has flags bit 8, retain at least 16-byte alignment even when the function tag says eight. When inspecting resulting code, keep the effective alignment and native-sequence RBP-binding assumptions consistent.

These are source-level reasons to test the patch, not executed correctness evidence. The focused preflight must actually exercise both incoming stack parities, native/component/callx calls, i128/byval stack arguments, over-aligned locals, scratch saves, alignstack and return preservation through the existing function checks. Any failure invalidates the candidate until repaired; static code-size reduction cannot substitute for those checks.

## Execution risks and interpretation

Exporter/BTF/source compatibility is the main setup risk. The exact matching source, producer flags and target bindings must be retained for both arms; substituting the current kernel for the frozen source or silently leaving bodies native would invalidate attribution. The production exporter and Kbuild paths already exist, so this is a repairable execution risk rather than grounds for demanding another baseline or a new harness.

The real-workload matrix is appropriately small: process workflows and upstream lmbench fork/exec plus ordinary read/write/stat paths, matched native controls, and the same-source AOT-before/AOT-after ablation. Five paired boots, rotated orders, per-boot medians and full spread are sufficient for this bounded shared-host test. Report clean latency/throughput/CPU accounting separately from instrumented profiles. The official lmbench source/protocol references are already retained by the owning PERF record. Do not add more baselines solely to increase count.

A positive result supports this generic overhead removal on the tested paths; a null/mixed result bounds the alignment hypothesis and redirects diagnosis toward addressing, allocation, inlining or remaining ABI work. Neither outcome answers all AOT performance questions or establishes verified specialization. Retain failures, native exceptions, non-reproduction and host variation literally. No optional plan polish or additional coverage is required before implementation.
