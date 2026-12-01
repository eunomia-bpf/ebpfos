# Native storage read consumer, 2026-10-06

The experimental C++ LLVM consumer types **489 reads across 133 cuts**, but
adds **zero verifier admissions or composed functions**. It is retained under
`archive/experiments/v-verifier/` in `89d9b53a`; the trial additions to the product
pass have been removed. The stock checker and verifier limits are unchanged.

## Generic rule and exclusions

The consumer uses the matching image's libbpf BTF and existing native storage
analysis. A root must be an external `.ksyms` declaration whose source debug
type, actual LLVM storage and unique native VAR match. Its native DATASEC must
allocate exactly that storage once; extern-only and per-CPU storage are
excluded. Constant addresses may traverse arrays, full pointer-width
integer casts and constant addition/subtraction without overflow.

For an exact field read inside an allocated struct cell, it calls upstream
`bpf_rdonly_cast` on that cell with its actual native struct ID, then rebuilds
the field address through LLVM struct/array indices. The helper returns the
same address; the stock verifier supplies an untrusted BTF pointer. The
consumer grants no ownership, pointer trust or parent allocation extent.

It preserves each load's type, alignment, volatility and metadata. Stores,
atomic loads, variable indices, truncated addresses, unknown pointers,
ambiguous unions, partial fields and container-of conversions are excluded.
The native helper must have the ordinary pointer/pointer/u32 ABI. Function-level
`bpf_kfunc` and optional `bpf_fastcall` markers are supported through ordinary
calls; parameter tags and other annotations are excluded. No kernel C,
source/IR text or emitted ELF is rewritten.

Seventeen host fixtures pass before and after moving the consumer out of the
product plugin. They check exact address/native-ID preservation, load flags,
idempotence, unchanged native BTF and executable bytes for excluded cases.
The fixture with an atomic load is checked unchanged through LLVM; LLVM 18
cannot select that instruction, so the test removes only that fixture
function for its separate codegen check. Missing or wrong helper prototypes,
ambiguous allocation, wrong storage, per-CPU allocation and unsupported tags
remain unmodified. These are host diagnostics, not execution claims.

Reproduce the optional experiment with:

```
experiments/v-verifier/build-native-storage-reads.sh .build/v-btf-storage-reads/experiment
python3 experiments/v-verifier/test_btf_storage_reads.py --plugin .build/v-btf-storage-reads/experiment/native-storage-reads.so
```

Set `EBPFOS_TYPE_BTF` to the actual matching runtime ELF and run
`ebpfos-btf-native-storage-reads,verify` through LLVM `opt`.

## Fresh matching-image measurement

This is R's frozen **1,062-function** array-route cohort, not the current
canonical repin. The recorded C++ plugins, source cut archive, native ABI,
authority tables and runtime image are retained as the control recipe. The
consumer is the final LLVM lowering step. All **791 previously emitted cuts**
are freshly recompiled; the **271 non-emitted outcomes** are reused from the
recorded build and are not claimed as new compilation attempts. Completed
source IR is deleted as it is consumed. The build resumes 99 completed rows
when increasing from two to four workers.

The focused 27-cut stock load compiles **27 / admits 0**, classes **24/1/2**.
The full stock load compiles **791 / admits 21**, classes **205/46/519**, versus
recorded **791/21**, classes **206/46/518**. There are **zero verdict changes**,
one changed failure category (`ktime_get`) and ten changed raw diagnostics.
This is not an admission improvement. The full `ktime_get` first failure is a
nullable generic-memory dereference after the initial scalar read is typed;
other cuts still fail on variable/negative offsets, pointer bounds, unknown
effect pointers, native authority and unsupported global-call contracts.

The full consumer reports 387 allocated-root occurrences and 489 rewritten
loads in 133 cuts. ELF bytes differ in 226 cuts and executable sections in
137: the 133 rewritten cuts and the same four previously observed variable
emissions (`complete_walk` and three serial8250 helpers). Every admitted cut's
executable bytes match the recorded control; none has a rewritten read.

Real matching KVM then loads and binds **21**, exercises and runs **18** without
fallback, with **6,324 compiled calls / 0 fallbacks**. BusyBox output equals
native, the workload succeeds and QEMU exits zero. The three unexercised
providers are not counted as running. **V composed gain 0.**

## Original pinned cohort and emitted forms

The original **1,031-function f696333e3** check reloads the exact **784** prior
objects; every restored object's hash matches the earlier archive. Ordinary
FENTRY stock loads still admit **9**, classes **24/17/734**, with no verdict or
raw diagnostic change. This is a fresh load of recorded objects, not a fresh
source compilation or a trial application to that cohort. An initial reload
mistakenly requested newer component flags on the old image and admitted zero
before verification; its raw diagnostic is retained separately and excluded
from the comparison.

The original form audit is clean: **784 objects / 2,893 functions / 784 published
exits / 80 KOperation sidecars**. The matching frozen recipe has **791 objects /
2,247 functions / 791 published exits / 83 sidecars**, with zero callx or
reserved-register operands. The initial audit reports one private
`__get_user_pages` terminal, identical to its recorded control.
**Correction (2026-10-06):** actual BTF-ID matching in the sorted registration
set finds `KF_NORETURN` on the fatal call. The previous flags-zero claim read
the stale function-label position and is withdrawn; this terminal is valid.
See [the actual-image diagnostic](KOPERATION-RESULT-TYPES.md). Earlier current
compiler repairs of the
30 targeted invalid forms remain at their LLVM IR origins; this old frozen
recipe is not claimed to have every later repair.

## Evidence and identities

LLVM 18.1.3, real four-vCPU q35 KVM, 2 GiB guests, stock checker and existing
budgets. Every guest holds `/workspaces/.agent-state/locks/kvm.lock`; this run
performs no kernel build or LTO link and uses at most four compile workers.
Matching runtime image SHA-256:
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`.
Original image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.

The [complete 2,093-row comparison](btf-storage-reads-20261006.tsv) separates
original reloads from matching recompilation. Raw evidence is
`results/v-btf-storage-reads-20261006.tar.gz`: actual candidate objects, frozen
C++ producers, all stock/composed transcripts, compiler reasons, form audits
and comparisons. Cited `cited-ir/ktime-before.bc` and `ktime-after.bc` are the
actual matching-image cut before/after the consumer; replay emits exactly the
full-round object. The separately captured older ktime input is a host-only
diagnosis. Full-cohort IR and images are excluded from results. Removed Python
product generators are never restored or called.

Archive SHA-256:
`cbc7d133a1f224e2278ffc7c2cb45ed93000ec507f5325b785e547ab6e7ba970`.
All 31,128 archived files match their recorded hashes; gzip integrity passes.
The archive is 185,976,507 bytes. Expanded evidence and this workstream's completed
`.build/v-btf-storage-reads` directory are removed.

**End counts: original reload 784 / 9 accepted, (a)/(b)/(c) 24/17/734;
frozen matching 791 / 21 accepted, classes 205/46/519;
18 clean composed functions, V gain 0.**
