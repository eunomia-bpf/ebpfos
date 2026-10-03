# BPF trailing-zero lowering: BusyBox set result

The LLVM 18 BPF v3 backend stops on `ISD::CTTZ_ZERO_UNDEF` (opcode 191).
`lower_cttz.cpp` expands 32- and 64-bit `llvm.cttz` into ordinary integer
mask, shift, select, and add operations. The zero case returns the bit width;
that is also a valid refinement when LLVM marks zero as undefined. `run.py`
tries this rule only after the original BPF codegen fails with opcode 191.
It retains the original BPF object for every successful original compile.

| Same-image BusyBox set | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Baseline, 999 selected | 237 | 78 |
| With trailing-zero retry | 248 | 80 |
| Change | **+11** | **+2** |

This is an incremental recomputation of the 999 selected rows in
`results/p-atomicxor8-20261003/full/candidate-shared/coverage.tsv`. All 13
selected functions whose retained codegen logs contained opcode 191 were
recompiled in paired arms from the same linked IR. The new objects were loaded
in a real four-vCPU KVM guest using the same image (SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`).
The 986 unaffected rows and their previous guest admissions were retained.
The `rw_verify_area` control emitted the same object bytes in both arms and
the baseline (SHA-256 `7be487d80b1cb76a7fadaaa47b2fa72e46220411f1c4cd0368980f8014c535e8`).
The admission result is a synthetic load check; it does not establish live
BusyBox substitution or composed execution.

`sched_use_asym_prio` and `pcpu_block_update` are the two new admissions.
`select_task_rq_fair` advances to an unmapped inline-assembly failure;
`run_timer_softirq` still fails on unmapped inline assembly. Nine other new
objects fail at BTF, pointer or memory access checks, or timeout. No verifier
rule or budget changed. A host fixture checked the lowering against 100,000
32- and 64-bit inputs plus zero.

Raw paired coverage, the combined 999-row coverage, per-function compiler
logs, compressed guest consoles, and the calculation are in
`results/r-cttz-20261003/`. Compiler: Ubuntu LLVM 18.1.3; verifier: stock
kernel in the matching image. The next blocker among these newly compiled
functions is verifier pointer or memory access typing.
