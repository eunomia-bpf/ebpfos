# Native pointer-field consumer, 2026-10-06

The optional C++ LLVM/libbpf pass rewrites **109 reads across 40 cuts**, with
**zero new admissions**. Stock KVM still admits **21/791** on the frozen
matching cohort. Composition runs 19 functions cleanly, including two already
admitted functions whose reads are rewritten. It remains outside the product
pipeline; the stock verifier and its limits are unchanged.

A pointer must be loaded from an exact native BTF field. Origins are matching
native function parameters, checked `.ksyms` VAR storage, and matching native
import returns. Full pointer-width conversions and constant offsets propagate
that description. Reads of further pointer fields can propagate it again.
The consumer accepts only a complete native struct pointee and an exact field
boundary/read width within that struct. Variable offsets, negative parent
conversions, conflicting union alternatives, partial fields, atomic loads,
unknown scalars, unsupported tags and incompatible helper ABIs are excluded.

At each eligible dereference it casts the original loaded pointer with the
actual native struct ID and rebuilds that load's address. The standard helper
returns the same address with an **untrusted** BTF type. It grants no pointer
trust, ownership or enclosing-allocation extent. Stores, returns, comparisons,
branches and the original raw pointer SSA values remain intact. Alignment,
volatility, load types and debug metadata are retained.

The initial `f0cb9129` experiment replaced all uses of a pointer load. Review
found that stock non-null `PTR_UNTRUSTED` semantics could fold a later source
null comparison. That host batch was discarded without a guest run. The
correction `c42ba29d` restricts casts to dereference addresses. Eight host cases
pass, including chained fields, exact IDs, unchanged raw null comparisons,
atomic preservation, idempotence and emitted bytes for excluded cases. The
atomic fixture remains unchanged in IR; LLVM18 cannot select it, so only that
fixture function is removed from both separate codegen copies.

Reproduce the host checks with:

```
experiments/v-verifier/build-native-pointer-reads.sh .build/v-btf-pointer-reads
python3 experiments/v-verifier/test_native_pointer_reads.py --plugin .build/v-btf-pointer-reads/native-pointer-reads.so
```

The measurement uses the frozen 1,062-function matching R-array cohort and
its actual native runtime image, source units and frozen C++ producer recipe.
It is separate from the ongoing c850 992-function matching-source round.
Previously emitted cuts are rebuilt; recorded non-emitted outcomes are reused.
The original 1,031-function cohort is not rebuilt in this experiment.

A first guest run used the minimal image's address table instead of the
actual composed runtime's table. It admitted 237 objects and reported 35 clean
bindings, but 699 executable objects changed and many bodies collapsed to
fault returns. `mm_alloc` reproduced the collapse with the pass disabled;
restoring the actual runtime table reproduced the recorded object byte for
byte. **All results of that variant are excluded from workstream progress.** Its
raw stock/composed output, objects and counterexample are retained under
`invalid-runtime-symbol-table/`. The corrected full replay is reported below.

The corrected recipe freshly emits **791/791** previously emitted cuts;
**271** recorded non-emitted outcomes are reused, not newly compiled. Stock
loading admits **21**, with classes **203/46/521**, against the recorded
**21**, classes **206/46/518**. There are zero verdict changes and ten changed
raw diagnostics. Three first failures move from (a) to (c): `rcu_gp_slow`
reaches a denied native `schedule_timeout_idle` call, `ktime_get` reaches a
nullable-memory dereference, and `devtmpfs_get_tree` reaches a native atomic
operation. These movements are not admission gains.

All 791 emitted objects are compared against the recorded control: 143 whole
objects and 44 executable objects differ. The executable differences are the
40 rewritten cuts and the same four previously observed variable emissions
(`complete_walk` and three serial8250 helpers). No broad body collapse remains.
The control `mm_alloc` replay with the pass disabled matches the recorded
object exactly using the actual runtime table.

Real KVM loads and binds **21**, exercises and runs **19** cleanly, with
**5,140 compiled calls / zero fallbacks**, successful BusyBox output equal to
native, and QEMU exit zero. The rewritten `vruntime_eligible` executes 79
compiled calls and `is_mergeable_anon_vma` five, both without fallback. These
were already admitted and running providers. The extra exercised provider
relative to the previous 18-function run is `kernfs_active`, whose executable
bytes are unchanged; no new provider is admitted. **V admission/composed gain
0.** Unexercised bindings are excluded from the running count.

The corrected stock guest's first transcript was interrupted before a final
verdict table. Its partial wire output is retained under `load-interrupted/`;
the complete rerun supplies the reported counts. All guests use the shared
KVM lock and 2 GiB memory. The cohort compiler uses four workers; this run
performs no kernel build or LTO link.

## Original cohort and invalid forms

The original **1,031-function f696333e3 cohort is not rerun** here. Its last
verified exact-object reload remains **9/784**, classes **24/17/734**, as
reported in [the prior measurement](BTF-STORAGE-READS.md). No new original-cohort
acceptance or composition result is claimed.

The corrected frozen matching form audit reports **791 objects / 2,247
functions / 791 published exits / 83 KOperation sidecars**. There are zero
indirect-call forms or reserved-register operands. The initial audit reports
one private `__get_user_pages` terminal, identical to its recorded control.
**Correction (2026-10-06):** matching actual BTF IDs in the sorted runtime
registration set finds `KF_NORETURN` on the fatal call. The previous flags-zero
claim read the stale function-label position and is withdrawn; this terminal
is valid. See [the actual-image diagnostic](KOPERATION-RESULT-TYPES.md). Earlier repairs of the
30 targeted original-cohort forms remain at their LLVM IR origins, documented
in [the origin-repair report](ABI-TYPE-PROPAGATION.md), and the original audit
was clean. This frozen recipe predates some later repairs.

## Remaining type origin

A native BTF diagnostic identifies another lost type at the KOperation
emitter: `bpf_ebpfos_kop_current_task` has native FUNC ID 33818 and pointer
return type 262, but `emitKoperation` emits an `i64` inline-asm result without
retaining that native return type. The next generic rule is to carry the
actual native KOperation FUNC ID at its LLVM emission origin, recover its
return through libbpf, and propagate it through pointer conversions and field
reads. This experiment does not implement that rule, infer types from
arbitrary scalar debug values, or grant container-of allocation extent.
The diagnostic and proposed interface are in `native-result-handoff.json`.

## Evidence

Source commits: `f0cb9129`, corrected by `c42ba29d`. LLVM **18.1.3**, libbpf C
BTF API, stock Linux **7.1.8** checker, existing verifier limits. Frozen C++ producer revision:
`49127d63d798e80b20d9f3c60858d7f017332190`. Actual matching runtime image:
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`.
The [complete 1,062-row comparison](btf-pointer-reads-20261006.tsv) includes
recorded non-emitted outcomes and separates them from fresh cut compilation.

Raw evidence: `results/v-btf-pointer-reads-20261006.tar.gz`, including candidate
objects, raw stock/composed logs, excluded variants, frozen C++ producers,
control comparisons, exact source-unit hashes and form audits. This commit
explicitly cites the actual `native-runtime/image.bzImage`, its extracted
`native-runtime/btf.raw`, and the focused binary IR
`cited-ir/vruntime-before.bc` / `vruntime-after.bc`. Replaying the cited cut
emits exactly the full-round object. Full-cohort IR and full native ELF stay
out of results. Removed Python product generators are never restored or
called; Python only orchestrates tests and records evidence.

Archive SHA-256:
`1f01fd3f0719fe65071aa9df46188bfbfd47ad68939506f642f39ec99357aec5`.
All **76,961** archived files match their recorded hashes; gzip
integrity passes. Archive size: **348,234,396 bytes**. Expanded results and
this workstream's completed `.build/v-btf-pointer-reads` directory are removed.

**End counts: original last verified 784 / 9 accepted, (a)/(b)/(c) 24/17/734;
frozen matching 791 / 21 accepted, classes 203/46/521;
19 clean composed functions, V gain 0.**
