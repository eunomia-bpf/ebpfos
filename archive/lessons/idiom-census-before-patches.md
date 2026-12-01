# Per-message fixes did not generalize Linux idioms

Fixing each new rejection with a bespoke pointer or loop rule can accumulate compiler exceptions without a coherent account of the underlying Linux idiom.

The [October22 qualified-reader report/CSV](../experiments/p-asm-files/qualified-reader-objects-20261022/analysis.md) catches a census omission: a standalone 281-function eligibility scan missed a read-only contract revealed by composed callees. Scanning physical and retained source prototypes expands paired relinks from 325 to 983. Eligibility is not gain: the result is one newly admitted body, zero complete closures, and a remaining check_ids field-span refusal; execution controls cover two existing readers, not that blocked closure.

## What happened

[bc7f51ea](https://github.com/eunomia-bpf/ebpfos/commit/bc7f51ea) on 2026-10-01 introduced whole-program coverage; the [native-route idiom archive](../history/m2-busybox-native-route-measurements.md) records candidate detection and disagreements with first verifier failures. [Idiom README](../history/idioms/README.md) describes generic designs and proof scopes. [ce08e6a5](https://github.com/eunomia-bpf/ebpfos/commit/ce08e6a5) on 2026-10-07 then stopped new censuses as the working loop and required fixes to measured WK clusters.

The October 6 measurement defects have separate lessons: [unrelated nested fields](layout-presence-versus-access-path.md), [stored integer tags](stored-integer-tag-census.md), [assembly/global write destinations](assembly-write-destination-census.md), [missing reference families](reference-api-family-census.md), [inlined API effects](inlined-api-effect-census.md), [volatile-load summaries](volatile-load-effect-summary.md) and [value versus control dependence](value-flow-versus-control-dependence.md). Their corrections changed observed sets or fixture expectations while recorded KVM outcomes stayed unchanged.

On 2026-10-06, [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21) replaced own-body/native-effect coverage bundles with full direct-closure idiom unions. Of 5,927 closed direct graphs, 2,670 had no detected idiom; none had an end-state admission proof. `calc_wheel_index` and `fast_mix` had empty candidate sets but older scalar-for-pointer failures; `chacha_permute` had an older store failure. Handling field-write candidates conditionally covered 518 further sets, and the next global-write/loop/per-CPU bundle 1,176; these were design requirements, not predicted admissions. Untyped stores, erased evidence, assembly, linking, entry/context types and recursion remained obligations. The 805 older name-projected load rejections included 339 structurally agreeing, 28 disagreeing and 438 ambiguous/unclassified diagnoses. The 92.4% figure used the 367 classified cases, not all rejections. Evidence: [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md), [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21); raw `results/m2-closure-census-20261006.tar.gz`. This was read-only analysis with no new compilation or KVM run.

The earlier October 6 [whole initial census at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/IDIOMS.md) shows why the association denominator matters. Of the 805 historical load rejections projected by name, 330 agreed, 37 disagreed and 438 lacked a uniquely comparable measured idiom. Its 89.9% figure was 330/367, not a share of all rejections. Stored-tag detection moved agreement to 336/367; parsed assembly/global destinations moved it to 339/367. The remaining twenty-eight disagreements were eight native-call permissions, three pointer-integer cases and seventeen container-offset cases. The older verdicts did not change. The initial greedy model covered 105 observed sets with its first field-write/may-write/per-CPU bundle, assuming unit design cost; the later model reordered bundles as the observed sets changed. Those are conditional analysis rankings, not predictions that 105 programs would admit or execute. Raw: results/m2-idiom-census-20261006.tar.gz, results/m2-idiom-pointer-flows-20261006.tar.gz and results/m2-idiom-memory-outputs-20261006.tar.gz. [whole initial census at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/IDIOMS.md), [whole assembly-destination revision at 8a6a710a](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a8493031db374cd52ed7af18885ccc312/experiments/m2-busybox-set/IDIOMS.md).

The [October 11 field-argument screen/CSV](../../experiments/v-verifier/FIELD-ARGUMENT-SCREEN-20261011.md)
finds zero remaining callers of prepared `is_x86_event`. Moving its first
field load to callers therefore cannot repair its own-body regression. The
candidate failed its host build and was withdrawn before execution. Check
actual post-LTO users before implementing argument promotion; source calls
may already be inlined. No new admission or differential result follows.

## Root cause

Inference: an error-message-shaped patch knew too little about producers, consumers and source semantics; a census corrected coverage but could become another detour if mistaken for compilation.

The first-failure classifier and detector answered different questions. It retained incomplete atomic/store log endpoints and broad scalar/call failures as unclassified, while indexed positive offsets and imported or erased address flows could disagree with local candidate detection. Inference: improving that agreement measures descriptive coverage, not a repaired source obligation. [whole initial census at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/IDIOMS.md), [whole assembly-destination revision at 8a6a710a](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a8493031db374cd52ed7af18885ccc312/experiments/m2-busybox-set/IDIOMS.md).

## Options and trade-offs

Per-case patches are fast locally but violate automatic P2 and risk semantic drift. An idiom census exposes recurring IR shapes and supports a sound generic lowering, with analysis effort and false positives. Measured failure clusters decide where to apply that work; a representative stock/differential control checks validity. Generic rules can improve many functions and preserve performance, but prevalence alone proves neither acceptance nor speed.

Using all 805 failures as comparable would hide missing classifications; dropping the 438 altogether would hide their unresolved obligations. Keeping classified fractions, disagreements and unclassified rows separately costs report space and gives honest priorities. Unit-cost bundles are inexpensive planning aids, but real compiler effort, stock pointer/ABI facts, full Linux callees and execution costs require separate evidence. The final full-closure model fits today's [Design Compilation and Measurement](../../docs/design.md); no stock budget change or runtime speed follows from a better fraction. [whole initial census at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/IDIOMS.md), [whole assembly-destination revision at 8a6a710a](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a8493031db374cd52ed7af18885ccc312/experiments/m2-busybox-set/IDIOMS.md).

## Decision and rule location

[Design P2/P3](../../docs/design.md) keeps generic idiom designs; [implementation](../../docs/implementation.md) makes the whole-image cluster the priority and defers new censuses.

The historical reporter labeled structural agreement and conditional coverage explicitly and retained every mismatch. [Design Measurement](../../docs/design.md) owns actual compilation and closure outcomes; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures. Scoped pilot coverage has its [own lesson](scoped-pilots-versus-family-coverage.md) and does not make a family generally handled. [whole initial census at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/IDIOMS.md), [whole assembly-destination revision at 8a6a710a](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a8493031db374cd52ed7af18885ccc312/experiments/m2-busybox-set/IDIOMS.md).

## Notice it early

Write the producer/consumer contract before patching a message, then compare candidate sites against actual first failures and expected gains. Include empty candidate sets and ambiguous diagnostics in the report; an empty set is an analysis observation, not a successful compile/load. [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md).

Publish the excluded denominator and check whether detector changes altered recorded verdicts at all. Retain the native-call, pointer-integer and container disagreements before interpreting a larger agreement percentage or greedy bundle as compiler progress. [whole initial census at de8da77e](https://github.com/eunomia-bpf/ebpfos/blob/de8da77e66e094747dd23ad4817bcf9ba948a68f/experiments/m2-busybox-set/IDIOMS.md), [whole assembly-destination revision at 8a6a710a](https://github.com/eunomia-bpf/ebpfos/blob/8a6a710a8493031db374cd52ed7af18885ccc312/experiments/m2-busybox-set/IDIOMS.md).

## Related lessons

[failure cause clustering](failure-cause-clustering.md), [typed memory model](typed-memory-model.md), [zero gain probes](zero-gain-probes.md).

The October16 [scheduler CPU-root check/CSVs](../archive/experiments/sch-file-link/cpu-root-constants-20261016/analysis.md)
clears a real relocation refusal for16 originals, but all8 emitted candidates
retain later verifier failures. A proposed selector change has no effect because
the retained units already contain the checked producer. A proposed dead-load
cleanup also changes no original object: a later Linux NULL comparison still
uses the offset load. Follow every SSA use before calling a value dead. Both
proposals are withdrawn; fixture controls and unchanged KVM counts remain
diagnostics, while only the constant-expression relocation repair is published.

The October15 [complete source-forwarding check/CSVs](../../experiments/p-asm-files/native-forwarding-complete-20261015.md) finds that a one-consumer/C-call detector left20 additional scheduler roots behind the same prepared varargs boundary. Prepared attributes also append fixed-formal encodings (`;0:i32;5:i64`), so exact-string matching excluded one of75 image witnesses. The generic inliner now follows the complete prepared-body graph bottom-up, preserves recursive SCCs/interposition, and leaves unknown native imports unresolved. All20 move past the former class,19 compile, and32,768 real-KVM native ABI cases have zero differences. These are source/ABI results, not BPF admission; the remaining function-reference stop stays visible.
