# Generated cut-import kfunc set (2026-10-04)

`cut_register.c` reads the cut splitter's `bindings.tsv` and the guest
image's BTF. It emits one standard `BTF_KFUNCS` set for unique BTF `FUNC`
names with no arguments and a scalar result of at most eight bytes. The
set is filtered to sleepable syscall component programs. Each entry uses
the native function's BTF prototype; there are no manually named imports
in the generator. The output report keeps all candidates and explains
those deferred for a missing or ambiguous BTF name, an effect contract,
or registration capacity. The kernel retains the existing generated
`fget`/`fput` acquire/release pair.

The pinned cut manifest has 1,352 distinct native candidates. On the
matching `f696333e3` image BTF, 18 meet this first contract. The current
kernel branch has room for 17 of them in this experiment: its 18-entry
trial loaded only 127/855 cut objects, including failures on formerly
permitted kfuncs; the bounded 17-entry image preserved the focused
controls. The kernel's standard per-hook set limit remains 256. The
generator's `max_entries` argument bounds the one generated set without
changing that limit. The omitted current-branch entry is recorded as
`deferred_capacity` in the raw report.

| Four-vCPU KVM load, same 855 cut BPF objects | Compiled | Stock verifier | Composed |
| --- | ---: | ---: | ---: |
| Original pinned `f696333e3` image | 855 | 140 | Not rerun |
| Same-source current-branch control, no new set | 855 | 138 | Not rerun |
| Committed current-branch 17-entry set | 855 | 140 | Not rerun |
| Current-branch 18-entry capacity trial | 855 | 127 | Not rerun |
| Pinned `f696333e3` source plus 18-entry set | 855 | 142 | Not rerun |

With provider-selected objects, the pinned-source variant loaded **171 of
867** compiled units versus **169 of 867** in the prior selected round after
correcting two console-interrupted `PROGRAM PASS` records from their raw
`LOAD_RESULT 0` and successful case returns. The prior table reported 167;
the two affected units were `anon_vma_clone` and `alloc_vfsmnt`. The corrected
rounds gain only `arch_align_stack` and `randomize_stack_top`, with no lost
admissions.

The matching-source result gains **0 compiled / 2 admitted** against the
original image, with no lost admissions: `arch_align_stack` and
`randomize_stack_top` newly load. The committed current-branch comparison
also gains **0/+2** against its own control, with no losses. Compilation
counts reuse the same pinned
Clang 18.1.3 BPF objects; kernel registration changes load admission only.
The pinned-source variant was built from `f696333e3` with only the
generated include added, using `LLVM=1` and the canonical config (SHA-256
`b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`).
Its image SHA-256 is
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.

The committed current-branch 17-entry set uses
`rcu_is_cpu_rrupt_from_idle` instead of `wait_for_random_bytes` in its
last slot; its focused guest admits
both new calls and existing `send_ipi` controls. Loading the same two
objects without the component
flag makes the stock verifier reject the imports as not allowed. Raw
output: `results/u-cut-register-20261004/` (`guest-scalar-probe`,
`guest-scalar-denied`, `bounded-final-focused`, `baseline-full`,
`registered-full`, `current-final-full`, `final-cut-full`,
`f696-focused-18`, `f696-full`, `f696-provider-full`).
The two latter full directories each have nine pinned-source guest batches with
begin/end markers and per-case load results. The guest exit device reports
`ioperm` unavailable, so the driver exits nonzero after the final marker;
admission counts come from per-case `LOAD_RESULT 0` and a successful case
return, which also covers console-interrupted `PASS` lines.

Pointer-bearing imports remain outside this generated set: BTF alone does
not prove lock pairing, reference lifetime, or that a scalar represents
a non-address value. The splitter still compiles missing-BTF native
callees into the caller; it does not strip LTO suffixes to guess another
symbol's BTF type. Packed ABI externs, static calls and missing global
BTF names account for some of the separate libbpf-open failures. The
existing provider pass binds admitted callees by copying their body and
re-verifying the combined unit; this is static composition, not a call
between independently loaded BPF programs.

The latest separate composed route run substituted 23 functions and
exercised 20 on its own route image. No composed workload was run on the
new registration image, so this step moved the measured compiled/admitted
counts by **0/+2**, while its composed change and runtime `D_L` remain
unmeasured. Arena compatibility provides isolation, not verification.
