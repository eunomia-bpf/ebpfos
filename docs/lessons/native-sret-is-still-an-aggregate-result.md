# A void LLVM return still carried a native aggregate-result convention

A Linux function can return a record through a leading hidden output pointer while its LLVM return type is void. Treating that void return as a legal BPF result misses the remaining native `sret` convention and its logical source layout.

## What happened

On 2026-10-10 [fce8ab116](https://github.com/eunomia-bpf/ebpfos/commit/fce8ab11660a56b01dbf0fac0f4120ebd45f2535) repaired integer SRet lowering. The [report and CSV](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md) retain `aggregate returns are not supported` for the original `build_open_how` and `rtc_ktime_to_tm`, despite void IR returns. Their caller-owned output objects are 24 and 36 bytes. Making the existing output argument explicit emits both; canonical stock Linux 7.1.8 #10 independently admits `build_open_how` at 27 load instructions, with two global functions. The containing WK delta remains pending at that source.

The actual `build_open_how` comparison runs native Linux #10 separately from eBPF execution on Linux `48cdc9785170` #108, using LLVM 18.1.3/BPF v3. Both initial and wider corpora contain 4,096 pairs with all 24 output bytes equal. The first has five distinct records and zero nonzero modes; the wider corpus has 2,056 records, 1,247 nonzero modes and both flag paths. Raw `results/v-sret-results-20261010.tar.gz` retains both corpora, failed builds, corrected recipes and host controls. RTC execution and whole-image gain are unmeasured. [Same report/CSV](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md).

## Root cause

The leading pointer's `sret` attribute still requests the native aggregate ABI. The source C result, physical output extent and ordinary parameter indices therefore differ. The [C++ rule](../../tools/componentizer/idioms/integer_result_abi.h) keeps the logical result description, checks exact integer source/storage extent and direct matching uses, then removes `sret` from both definition/declaration and calls. It retains all output writes and operands, describes sized private byte-array storage in physical BTF and shifts source parameter debug indices past the output pointer. This establishes no write authority over a kernel object.

## Options and trade-offs

Removing the attribute only on the callee leaves callers' ABI inconsistent. Treating any output pointer as writable record storage would admit pointer/float or escaping cases without the required source contract. Making the already existing private result argument explicit preserves source writes without another per-call copy; it needs exact extent, noncapture/write-only facts, logical/physical linking and consistent debug descriptions. Unsupported cases keep their original ABI. Extra caller storage and result access remain ordinary compiler costs, with no latency measured here. A native result helper would abandon [Design P1/P2/P4](../design.md). The chosen IR/BTF repair preserves Linux results and leaves stock rules and budgets unchanged; representative execution and scoped admission do not replace the next WK result.

## Decision and rule location

[The integer-result idiom](../idioms/unions-bitfields.md) owns the private result-storage rule; [the C++ pass](../../tools/componentizer/idioms/integer_result_abi.h) implements it. Host controls preserve native ABI, repeated lowering, seven excluded forms and separate-unit logical/physical mismatch refusals. Those controls and the source result comparison remain distinct in [the report](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md). No pointer-provenance or kernel-object exception is introduced.

## Notice it early

Inspect leading parameter attributes as well as the IR return type. Compare the logical C result, physical output layout, direct call attributes and debug indices across separately extracted units. Observe every returned byte and branch-selected field, rather than the driver’s constant extent result alone.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [physical void-result BTF](physical-void-result-btf.md), [result parameter facts](return-abi-versus-parameter-type-facts.md), [multi-argument sampling](multivariate-input-sampling.md), [debug tuple indexing](llvm-debug-tuple-iterator-not-random-access.md).

The [fourth early WK selection/CSV](../history/wk-runs/wk-20261010T162136Z-early-gains-4.md) reaches the other compiled result, `rtc_ktime_to_tm`, with real `rtc_time64_to_tm` code, but stops before any named global check. Stock rejects instruction 5 for `invalid access to map value, value_size=16 off=0 size=36`. The selected prepared IR still carries a leading `sret(%struct.rtc_time)` pointer to nine `i32` fields. The whole-image driver is inserted before aggregate ABI lowering on this closed multi-body route; its logical signature has fewer parameters than that physical function, so native BTF/debug parameter matching cannot supply the hidden output extent. Source SRet storage must be sized from its explicit attribute type rather than the logical parameter list. A host baseline rebuild matches the actual frozen driver byte-for-byte before changing it; the selected source description and build/extraction logs remain under `results/wk-20261010T162136Z/early-compiled-gains-162136-4/driver-sizing-control/`. This entry refusal supplies no rejection/admission or execution evidence for RTC itself; no verifier rule or budget is implicated.

The [WK driver-sizing repair/CSV](../history/wk-runs/wk-20261010T162136Z-driver-sret-storage.md) supplies the follow-up: private output storage uses the explicit SRet attribute type and module layout before logical BTF/debug lookup. The old regenerated object matches the parent exactly; increasing only the private result from one to 36 bytes preserves all 1,096 Linux instruction bytes. A real stock KVM load then admits both RTC globals, and selected source closure joins both real bodies. The active full parent keeps its frozen measurement; the next watcher round adopts the repair. The first host build also exposes a type fact: this libbpf API returns `__s64` as `long long`, while `int64_t` is `long`, so `std::max` needs the explicit signed conversion. Its failed source/build log and successful host/KVM controls remain in the same compressed raw directory. Ordinary pointer storage and source function IR stay unchanged in the two-case host control.
