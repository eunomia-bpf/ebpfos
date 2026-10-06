# Native result type origins, 2026-10-06

The C++ LLVM producer now retains the native FUNC ID on KOperation calls and
native VAR identity on typed helper results replacing source VAR reads.
The libbpf type pass recovers those pointer returns and propagates their
pointee through full-width conversions, constant offsets and native fields.
The stock verifier, its limits and kernel source are unchanged.

`b6c94689` adds the metadata interface, `c03714c4` adds its libbpf consumer,
`56fe285c` attaches it at the LLVM emission origins, and `db39f5fc` excludes
opaque pointees. KOperation aggregate results describe only r0/extractvalue
zero; echoed argument-register outputs have no native return description.
Native VAR descriptions seed only the actual typed pointer result, never a
numeric address helper. Scalar/void returns, narrow values, malformed or
missing IDs, non-FUNC nodes, unsupported tags and incomplete pointees remain
untyped. The descriptions confer no allocation bounds, pointer trust,
lifetime or ownership.

The measured source table selects the stock current-task helper rule rather
than the older current-task KOperation rule. At that LLVM emission origin,
the pointer return now retains the original VAR identity, without new
pointee names or field offsets in the compiler. Both origins are exercised
by the compiler fixtures; this does not establish that the cohort uses them.
The optional pointer-read experiment consumes these origins to type
exact child-pointer dereferences through standard `bpf_rdonly_cast`; it remains
outside the product pipeline and retains original null tests and raw values.

## Host checks

LLVM/libbpf fixtures cover four eligible origins and fourteen exclusions,
with all eighteen raw null tests preserved. The checks include scalar and
packed KOperation returns, constant-offset chains, native VAR pointer results,
scalar/void variables, unsupported tags, unknown IDs and non-r0 outputs.
Repeating type recovery preserves executable bytes; the optional consumer
rewrites four reads and is idempotent. Both actual producer paths are exercised
through the real LLVM lifter: stock helper/VAR and KOperation/FUNC. Existing
source-type/ABI tests and the eight pointer-read cases pass.

Reproduce:

```
tools/componentizer/build-btf-types.sh .build/v-koperation-types
experiments/v-verifier/build-native-pointer-reads.sh .build/v-koperation-types
python3 tools/componentizer/test_koperation_types.py --plugin .build/v-koperation-types/btf-types.so --consumer .build/v-koperation-types/native-pointer-reads.so --lifter .build/v-koperation-types/candidate-lifter.so
```

The lifter is built from the C++ producer with ordinary LLVM flags, as in
`tools/componentizer/plan/test_asm_lifter.py`; no source or IR regex generator
runs in this experiment. Host checks are compiler diagnostics, not KVM claims.

## Paired matching measurement

The frozen comparison uses the **992-function c850dcfc0 cohort** and
its durable `unified-4b8b168e` runtime image, native BTF and recorded C++ symbol
identities. Image SHA-256:
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
The control lifter is committed `522f2d52`; the candidate differs only in the
new origin annotations. Both run the same type pass and optional read consumer.
Other lanes' pending IRQ changes are excluded from this paired recipe.

The shared native build directory advanced during input capture. That was
caught before cohort codegen or loading; its host-only input attempt is
excluded. The durable runtime ELF/image, exact recorded address table and
KOperation IDs freshly resolved from that image supply the corrected recipes.
The exact canonical cohort names match the protected compiler selection.

Both recipes attempt all 992 roots afresh and emit **769**. The other
223 roots stop at codegen (145), entry (65), source extraction (11) or
lowering (2). No recorded non-emitted outcome is reused. Both complete
stock KVM loads accept **22/769**, with rejected classes **193/42/512**.
There are **zero stock-load verdict changes and zero changed raw load
diagnostics**. Non-emitted stages also match; 56 compiler diagnostic strings
vary and remain visible in the paired table.

The full cohort reports **zero eligible KOperation pointer results and zero
native VAR pointer results** for these new origin rules. This is a compiler
capability demonstrated in the fixtures, not an exercised cohort improvement.
The existing optional consumer rewrites **131 reads across 51 cuts in each
arm**, with no additional rewrites. All 769 objects are compared: 766 are
identical in their entirety; three serial8250 objects differ in executable
bytes (`serial8250_default_handle_irq`, `serial8250_handle_irq_locked`,
`serial8250_modem_status`), matching the previously observed variable
emissions. Their verdicts and raw diagnostics are unchanged.

Real composed KVM loads/binds 22 and exercises/runs **20 clean functions**:
**1,823 compiled calls, zero fallbacks**, successful BusyBox output equal to
native, QEMU exit zero. The already admitted rewritten `vruntime_eligible`
runs 76 calls and `is_mergeable_anon_vma` five. No new provider is admitted;
**V admission/composed gain 0**. The two unexercised bindings do not count as
running functions. All three complete guests hold the shared KVM lock and
use 2 GiB; compiler workers are capped at four. No kernel build or LTO link
is performed by this lane.

The `do_sys_openat2` focused replay emits exactly the full candidate object.
LLVM API inspection finds no new origin in that cut, and all twelve null
comparisons before/after the optional consumer are identical. Its actual
before/after lifter and consumer bitcode is retained as a diagnostic sample.
Native BTF does contain the eligible pointer signatures: VAR `current_task`
38063 and FUNC `bpf_ebpfos_kop_current_task` 33790 both describe pointer 262
to complete `task_struct` 57259. Those numbers come from the measured image;
the compiler contains no such type IDs.

## Emitted forms and corrected flag lookup

Both emitted-form audits cover **769 objects / 2,553 functions / 769
published exits / 47 KOperation sidecars**. They find zero indirect-call
forms, reserved-register operands or invalid terminals when using the actual
registered native no-return flag. Earlier repairs of the 30 targeted original
forms remain at their LLVM origins; see [the repair report](ABI-TYPE-PROPAGATION.md).

An initial audit without native flags reports the private `__get_user_pages`
terminal. The actual `bpf_ebpfos_effect_fatal_bug` FUNC ID 33737 is registered
with flags **131072 (`KF_NORETURN`)**. Resolved BTF-ID sets sort ID/flag pairs;
the old function-label address instead contains another FUNC ID, 33739, with
flags zero. Reading that stale label position produced the earlier false
invalid-terminal claim. The corrected read-only audit matches actual BTF IDs
inside the set and accepts only the registered no-return terminal. No compiler,
kernel or verifier change is involved in that correction.

Rechecking the prior cited image
`90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897`
finds the same issue: actual FUNC 33769 has `KF_NORETURN`, while the old label
position contains FUNC 33771 with flags zero. The previous flags-zero claims
in [storage reads](BTF-STORAGE-READS.md) and [pointer reads](BTF-POINTER-READS.md)
are corrected. Their acceptance, execution and byte-comparison results remain
unchanged. Initial audit failures and both actual-image flag diagnostics are
retained rather than discarded.

The original **1,031-function f696333e3 cohort is not rerun** here. Its last
verified exact-object reload remains **784 compiled / 9 accepted**, classes
**24/17/734**, as documented in [the prior report](BTF-STORAGE-READS.md).

## Evidence

LLVM **18.1.3**, libbpf C BTF API, stock Linux **7.1.8** checker and existing
verifier limits. [All 992 paired rows](koperation-result-types-20261006.tsv)
retain stages, verdicts, classes, origin/read counts and raw first failures.
The largest remaining load clusters include 258 native-kfunc permissions,
118 typed container offsets and 70 scalar dereferences. The new origin rules
alone do not supply allocation extent, write authority or lifetime for those
boundaries.

Raw evidence: `results/v-koperation-types-20261006.tar.gz`. It retains both
actual object sets, protected compiler assets and source snapshots, source-unit
hashes, stock/composed wire and decoded output, raw failures, corrected form
checks and flag diagnostics. This commit explicitly cites focused binary IR
`focus/before-lifter.bc`, `focus/after-lifter.bc`,
`focus/before-native-pointer-reads.bc`, `focus/after-native-pointer-reads.bc`.
Whole-cohort IR and full native ELF/images stay outside results. The exact
canonical runtime image is referenced by its durable path and hash above.
Removed product Python generators are never restored or called.

Archive SHA-256:
`abd58aa7f2b65551b570ee9f2bfac9da55bd24aeb9a336ebdb8f6d3048424c87`. All **75,371** archived files match their hashes;
gzip integrity passes. Archive size: **447,578,230 bytes**. The completed
`.build/v-koperation-types` directory and expanded results are removed.

**End counts: matching 769 / 22 accepted, (a)/(b)/(c) 193/42/512;
20 clean composed functions; V gain 0. Original last verified 784 / 9
accepted, classes 24/17/734, not rerun.**
