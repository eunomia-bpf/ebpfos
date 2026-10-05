# C++ matching-image BTF recovery (2026-10-05)

The optional [LLVM pass](../../tools/componentizer/btf_type_pass.cpp) reads
native BTF through libbpf's C API and retains source layout descriptions
through pointer/integer conversions, exact field loads and container offsets.
It restores missing prototypes as normal LLVM debug types when the native
BTF and actual LLVM ABI agree. LLVM emits those types into BTF; the existing
defined-call ABI pass consumes them when constructing argument frames.
No removed Python generator, IR text edit or post-codegen rewrite is used.
The stock loader/checker and verifier limits are unchanged.

The regression checks emitted BTF against native BTF structurally, including
recursive pointers, qualifiers, pointer type tags, union layouts and
bitfields. Truncated pointers, unknown integers, mixed joins and ambiguous
union accesses are skipped. Unsupported parameter/member declaration tags
prevent prototype import. A stripped six-argument native fixture passes
through recovery and the committed ABI compiler and emits two pointer-typed
frame members at the actual native offsets. The metadata-only fixture has
identical executable bytes before and after recovery; a repeated pass emits
identical BTF. All LLVM verification checks pass.

## Controlled cut trial

Inputs are the 100 captured final IR modules from the preceding
`candidate-v3` trial, selected from all 101 class (a) rows of the pinned
1,031-function BusyBox cohort. `proc_self_get_link` has no captured final
module because the preceding compiler stopped at a memory intrinsic. These
diagnostic inputs already contain typed fentry wrappers, cuts, compatibility
data and ABI lowering from the old experiment; this is not a fresh complete
build of the unified product pipeline.

The largest source cluster is 79 scalar dereferences. Recovery describes
524 pointer values, 17 integer-carried values, 376 field accesses and two
container relations there. Across all 100 modules it describes 572 pointer
values, 27 integer-carried values, 416 field accesses and two container
relations (`vma_complete`). No prototypes were missing in these captured
modules, so no prototype was replaced or added. The new prototype/frame
behavior is demonstrated by the regression, not a cohort admission gain.

| Same-input variant | BPF compiled | Admitted in KVM | (a) | (b) | (c) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Captured IR control | 77 | 0 | 14 | 28 | 35 |
| C++ BTF recovery | 77 | 0 | 14 | 28 | 35 |

All 77 compiled pairs have identical executable section bytes and identical
terminal decision classes. Every case finishes in four real four-vCPU KVM
batches (two per variant), using the pinned image and frozen stock loader.
The harness monitor terminates QEMU after `F_GUEST_END`: the pinned exit
helper cannot exit this guest, and its `ioperm` error/init panic and nonzero
harness status are retained. Every per-case decision precedes that failure.

Both variants have 23 LLVM 18.1.3 object-writer failures at `MCInst 26`.
Reading the actual LLVM instruction table identifies this opcode as
`FENTRY_CALL`; native `fentry-call=true` remains in the captured IR. Thus the
earlier report's numeric MCInst failures do not by themselves establish a
mixed-width move problem. Disabling ALU32 does not repair this example.
The planner lane already has an uncommitted IR attribute fix for native
ftrace instrumentation; this trial does not include or commit that lane's
edit. The 77 count is for direct opt/llc on these exact captured inputs and
is not comparable to older assembly-fallback compiler counts.

The original 30 assigned invalid-form roots remain repaired at their IR
origins by whole-LTO callback discovery, generic static-stack lowering and
ABI-prologue alloca placement ([previous report](ABI-TYPE-PROPAGATION.md)).
No instruction or final exit was appended by this BTF pass.

Raw inputs, compiler failures, structural test output, objects, wire logs,
decoded stock verifier logs and identities are archived in
`results/v-btf-pass-20261005.tar.gz`. Per-root counts and decisions are in
[the comparison table](btf-type-recovery-20261005.tsv).
Compiler: Clang/LLVM 18.1.3; guest: pinned Linux 7.1.8, KVM, four vCPUs.
Image SHA-256: `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
libbpf: `cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.

These C layout descriptions cannot establish native-pointer identity or
authority at a scalar/map boundary. Additional value/access metadata is not
consumed by verifier refinement. Recovery is available as an optional pass,
not a default enabled admission fix. Arena scratch provides isolation, not
verification. No candidate replaces an admitted selected object, no new
source-bearing admission is claimed, and no composed BusyBox run is claimed.

End counts: this controlled trial **77 compiled / 0 admitted;
(a)/(b)/(c) 14/28/35**, with 23 backend failures and one absent input.
The unchanged accumulated selection's last completed census remains
**892 compiled / 222 admitted; (a)/(b)/(c) 101/57/512**.
V adds **0 source-bearing admissions and 0 composed functions** in this step.
