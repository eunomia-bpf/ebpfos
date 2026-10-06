# L1 component runtime

The unified cohort driver is documented in [UNIFIED.md](UNIFIED.md). It runs
C++ compiler passes and records outcomes; it generates no product code in
Python. Latest completed cohort counts and their matching image are recorded
in [NATIVE-COHORT.md](NATIVE-COHORT.md).

## S runner resource policy

S's runners now use no global build/KVM lock or worker/linker/guest-memory
ceiling. Only the selected cache's `.output.lock` protects its mutable image,
fixture objects and guest files; `S_SLOT_WORK` can select an independent cache.
`S_JOBS`, `S_LD` and `S_GUEST_MEMORY` are unrestricted overrides. Historical
2GiB timing defaults are benchmark choices, not maxima; earlier shared-lock
instructions are superseded.

Three four-vCPU/3-GiB KVM guests pass50 positive stock loads/seven expected
rejections and **75,286,000** exact replacement calls with zero ordinary
fallback/mismatch. Image/provider objects are unchanged. Complete scalar/
aggregate/pointer bridge costs are **28.512/57.136/51.579 ns**,checked-context
slot37.287 ns;memory/host load differ from prior2GiB,so no causal speedup is
claimed. Coverage stays985/1,031 and latest matching BusyBox stays839 built /
26 bound /23 exercised /zero accepted reload-bind failure /zero counted
fallback;this step's gain is0/0/0. No candidate BusyBox run or kernel rebuild
is claimed. The typed-export binding/fault interface below is unchanged.
[Full profile and resource-policy evidence](../experiments/s-composed-perf/README.md#output-scoped-runners-without-resource-ceilings-2026-10-06).

## Native typed-export interface (I / S)

Kernel **`2c61414cb`** lets native typed leases and context-slot scopes reuse
RCU's preemption pin on non-preemptible RCU. PREEMPT_RCU retains explicit
preemption pinning and stock callback migration pinning through retained
steps and final cleanup. Ordinary diagnostic scopes still pin themselves.
The compiler binding/fault recipe below, native C signature, pointer authority,
reference transfer, epochs, exact counts, retirement retry, drain and rollback
are unchanged. Matching-BTF call/scope/role layouts stay **192/128/88 bytes**.

Eleven locked four-vCPU/2-GiB guests pass default/PREEMPT_RCU stock lifecycle
suites,50 positive loads/seven expected rejections,ownership/fault/step checks,
and **216,945,000** exact candidate concurrent replacement calls with zero
ordinary fallback/mismatch. Canonical/default signature models stay
**985/1,031 /18 missing FUNCs /28 unsupported nonstruct pointer returns**;
PREEMPT_RCU's guest has983 because two native FUNCs disappear,canonical985.

Checked-context slot cost falls **40.742 ->35.785 ns**,repeat
**40.371 ->36.527**,with separated p10–p90 ranges. Complete scalar/packed/
pointer compiler bridges move **27.415/55.906/51.864 ->28.342/58.096/51.060 ns**
first and **27.785/56.771/52.089 ->30.622/55.930/51.158** repeat. Results are
mixed;no general bridge speedup is established,and the13–14 ns target remains
unmet. Typed enter/exit shrink813/244 ->797/206 bytes;context text size is mixed.

Latest matching BusyBox remains **839 built /26 admitted-bound /23 clean
exercised /5,296 compiled root calls /zero accepted reload-bind failure /
zero counted fallback /identical stdout** on1,020/e8e943776/C++5bc8fbae/native
recipe5d58047e. This step's gain is **0/0/0**;no candidate BusyBox run is claimed.
The distinct1,012/2d3e88d9f full round remains pending.
[Full stage costs, correctness, image identities and limitations](../experiments/s-composed-perf/README.md#reuse-the-cpu-pin-supplied-by-the-entry-epoch-2026-10-06).

Kernel **`0b5468d5b`** uses the stock fully ordered
`atomic64_dec_and_test()` in paired private invocation exits. x86 avoids the
unused whole-word fetch and emits LOCK DEC; typed exit/raw slot shrink by
**eight bytes each**. Acquisition, public defensive exits, epochs, retirement,
stock callbacks, pointer authority, faults, retained steps, drain and rollback
keep their existing behavior. The real C signature, compiler binding/fault
recipe below and BTF call/scope/role sizes **192/128/88 bytes** are unchanged.

Nine locked four-vCPU/2-GiB KVM guests pass, including **524,288 public /
524,280 private packed-count states**,50 positive stock loads,seven expected
stock rejections and **146,393,000** exact candidate concurrent replacement
calls with zero ordinary fallback/mismatch. Model coverage remains
**985/1,031**, with18 missing native FUNCs and28 unsupported nonstruct pointer
returns. Repeated scalar/packed/pointer bridge costs move
**28.147/52.342/50.037 ->27.699/56.050/52.357 ns**; accounting
**11.141 ->11.384 ns**. Packed calls are slower in both comparisons;
**no speedup is established**, and the13–14 ns target remains unmet.

Latest matching BusyBox is R's **1,020-root/e8e943776/C++5bc8fbae/native
recipe5d58047e** round: **839 built /26 admitted and bound /23 clean exercised /
5,296 compiled calls /zero accepted reload-bind failure /zero counted fallback /
identical stdout**. M2 adopted the same evidence; this S step's gain is
**0/0/0**, with no BusyBox run on the new candidate image claimed.
[Full costs, correctness and raw evidence](../experiments/s-composed-perf/README.md#smaller-fully-ordered-private-exit-2026-10-06).

Kernel **`2d3e88d9f`** binds the checked result channel's immutable kptr
ownership class at publication and copies it into each selected call scope.
Capture and cleanup avoid repeated map-record type reads while retaining
exact pointee/map checks, atomic consumption, stock destructors, retained
steps, faults, reference transfer, epochs, drain and rollback. The new bit
uses existing padding; call/scope/role sizes stay **192/128/88 bytes** and
existing member offsets are unchanged. R/I's compiler entry format and the
binding/fault recipe below need no change.

Seven locked four-vCPU/2-GiB guests pass stock ownership/lifecycle regressions
and **146,594,000** exact concurrent replacement calls with zero ordinary
fallback/mismatch. Coverage remains **985/1,031** models, including 114/142
struct-pointer and nine eligible aggregate returns. Repeated scalar/packed/
pointer medians move **27.668/53.077/51.409 ->27.303/51.729/51.394 ns**;
overlapping ranges establish no speedup. The 13–14 ns target remains unmet.
Latest matching BusyBox stays **825 built /24 admitted and bound /23 exercised /
5,608 compiled calls /zero accepted reload-bind failure /zero counted fallback**;
this step's gain is **0/0/0**. [Full results and limits](../experiments/s-composed-perf/README.md#bind-pointer-result-ownership-at-publication-2026-10-06).

Kernel **`442342d8a`** lets the direct native typed lease and context slot
reuse their existing non-sleepable RCU epoch inside the stock recursion,
run-context and statistics callbacks. The borrowed pair keeps migration
pinning under `CONFIG_PREEMPT_RCU`; fault/step scopes keep their preemption
pin. Epoch selection, retirement retry, exact invocation counts, retained
steps, result ownership, drain and rollback keep their existing behavior.
The entry/fault API, binding recipe below and matching-BTF **192-byte** opaque
storage are unchanged. R/I need the new image, not a new compiler entry format.

Eleven locked four-vCPU/2-GiB guests pass default and PREEMPT_RCU correctness,
including **201,005,000** exact candidate concurrent replacement calls with
zero ordinary fallback/mismatch. Default guest/canonical signature models
stay **985/1,031**. The alternate guest has 983 models because two native
FUNCs disappear; its canonical models remain 985 and unsupported types 28.
Repeated complete scalar/packed/pointer bridge medians move
**28.275/55.770/50.111 ->27.387/53.289/51.295 ns**; overlapping ranges and
inconsistent isolated callback estimates establish no causal speedup.
The historical 13–14 ns target remains unmet.
[Correctness, every stage, raw estimates and limits](../experiments/s-composed-perf/README.md#reuse-the-callers-rcu-epoch-in-stock-callbacks-2026-10-06).

Latest completed M2 BusyBox is now the matching **1,020-root /e8e943776 /
5d58047e028a** round: **825 built /24 admitted, reloaded and bound /23 exercised /
5,608 compiled calls /zero accepted reload-bind failure /zero counted native
fallback /identical stdout**. R's separate completed 1,006-root round remains
824/25/23/7,090/0. This S runtime step's compiled/admitted/running gain is
**0/0/0**; no new BusyBox execution is claimed.

Kernel **`cd8f2498f`** uses binary selection over the already sorted immutable
role bundle, retaining a short first-role path. Typed/context entries and
public RCU leases keep the same prototype, NULL, recursion, fault, epoch,
retirement, drain and rollback checks. R/I's entry format, binding recipe
below and matching-BTF **192-byte** opaque call storage are unchanged.
Four-vCPU/2-GiB KVM passes lifecycle checks, **207,618,820** multi-role calls
and **72,908,000** concurrent compiler-bridge replacement calls, with zero
ordinary fallback/mismatch. In 64-role components, repeated native typed
middle/last medians move **44.819/65.280 ->25.603/31.780 ns**. Single-role cost
**24.071 ->24.477 ns** has overlapping ranges; no gain is established there.
Models remain **985/1,031**; at that landing, completed R BusyBox was **25 bound /
23 exercised /zero accepted load-bind failure /zero counted fallback**.
That S step's compiled/admitted/running gain is **0/0/0**. The next 1,020-root
matching-image round was still pending then. [Full correctness, bridge and stage
measurements](../experiments/s-composed-perf/README.md#bound-role-selection-for-multi-entry-components-2026-10-06)
retain raw estimates and distinguish model coverage from actual execution.

Kernel **`0b29d4b46`** binds the native vmlinux FUNC ID in immutable role metadata
at publication, removing a BTF getter from each typed invocation. The per-call
prototype check and retirement retry remain; role size stays 88 bytes and the
compiler-facing call layout remains byte-identical at **192 bytes**. R/I's
entry format, final `.BTF_ids` argument and binding/fault protocol below are
unchanged. Four-vCPU/2-GiB KVM passes lifecycle/prototype-rejection checks and
**146,717,000** exact concurrent rebind calls with zero ordinary fallback or
mismatch. Coverage stays **985/1,031** models. Repeated scalar/packed/pointer
medians move **28.332/53.229/51.827 -> 28.513/53.388/51.935 ns**; no measured
gain is established. R's newly published matching 1,006-root round has
**824 built /25 admitted and bound /23 exercised /7,090 compiled calls /zero
accepted reload-bind failure /zero counted fallback /identical stdout**;
this S step's gain is **0/0/0**. R's compiler/provider gains are separate.
[Complete evidence and limits](../experiments/s-composed-perf/README.md#bind-the-native-prototype-before-publication-2026-10-06).

Kernel **`fa4d59ef2`** inlines the unchanged accounting acquisition in the
typed lease and native-context slot paths. Epoch/retirement/overflow ordering,
fault/re-entry/result transfer, drain and rollback remain intact. R/I's
binding recipe below and matching-BTF **192-byte** call storage are unchanged.
Four-vCPU/2-GiB KVM passes the lifecycle suite and **136,156,000** concurrent
replacement calls with exact accounting and zero ordinary fallback/mismatch.
Model coverage stays **985/1,031**. Repeated complete scalar/packed/pointer
costs move **28.539/55.852/55.552 -> 27.609/52.675/53.141 ns**; overlapping
ranges limit causal claims. Latest completed R BusyBox stays **792 built /
24 admitted and bound /21 exercised /zero accepted reload-bind failures /
zero counted fallbacks /identical stdout**, with no count gain from this step.
[Both control/candidate runs and stage costs](../experiments/s-composed-perf/README.md#inline-accounting-acquisition-in-direct-entries-2026-10-06)
retain the complete timing/correctness evidence and unchanged binding format.

Kernel **`6705e546f`** rejects native aggregate layouts whose calling convention
depends on explicit alignment absent from BTF. This covers nested record
classification/hidden returns and padding between stack arguments; safe
aligned/compact layouts and independently known MEMORY arguments remain
accepted. The guard runs at model/publication time, with no per-call check or
API/storage change. R/I's binding recipe, native lease/fault path and
matching-BTF **192-byte** storage below are unchanged. Real four-vCPU/2-GiB KVM
retains **985/1,031** models, all stock lifecycle regressions and 68,195,000
replacement calls with zero ordinary fallback/mismatch. Scalar/packed/pointer
estimates are **29.369/56.201/56.566 ns**, with no established speedup. Latest
M2 recipe8e9 retains22 bound /21 exercised /zero accepted load-bind failures /
zero counted fallback; main-metric gain0. [Observed ambiguity and complete
result](../experiments/s-composed-perf/README.md#reject-native-record-alignment-that-btf-cannot-determine-2026-10-06)
include the old model's incorrect acceptance and the remaining exclusions.

The S timing drivers now retain **64 checked sub-batches** per HPET sample
and every raw duration. Three locked four-vCPU/2-GiB guests use the unchanged
published kernel `e8e943776`, native lease/fault API and matching-BTF 192-byte
storage. Final scalar/packed/pointer slopes are **31.974/58.431/55.620 ns**;
their ranges narrow relative to the eight-batch repeat, but negative estimates
and clock-watchdog timeouts remain. This sampling change establishes **no
runtime speedup**. Both bridge guests retain four diagnostic providers, zero
ordinary fallback/mismatch and exact replacement counts; latest BusyBox stays
22 bound /21 exercised /zero accepted load-bind failures /zero counted
fallback. The recipe below is unchanged. [Full stage breakdown, raw ranges
and evidence](../experiments/s-composed-perf/README.md#retain-longer-hpet-samples-and-their-raw-durations-2026-10-06)
distinguish the measurements from the historical 13–14-ns body.

Kernel **`e8e943776`** checks packed invocation limits using the proposed
increment's active-field wrap and carry into retirement. It retains the same
limits, error priority, CAS ordering and exact retirement snapshot. The guard
shrinks 91 -> 77 bytes. Four-vCPU/2-GiB KVM passes 524,288 private boundary cases,
stock lifecycle regressions and 157,961,000 live replacement calls with zero
ordinary fallback/mismatch. Wide HPET tails establish no causal speedup.
R/I's typed entry format, binding recipe and matching-BTF 192-byte storage are
unchanged. Coverage stays 985/1,031 models; latest BusyBox stays 22 bound /21
exercised /zero counted fallbacks. [S's full result](../experiments/s-composed-perf/README.md#check-packed-invocation-limits-through-increment-carries-2026-10-06)
reports both noisy timing runs, boundary checks and unchanged main counts.

Kernel **`431e59a14`** removes the generic lease record duplicated inside a
typed call. The typed path owns and directly pairs its non-sleepable RCU hold,
including faults and retained steps; invocation accounting, retirement, drain
and rollback are preserved. Opaque storage is now **192 bytes** on S's x86-64
image, versus the earlier 224 bytes. R/I should refresh matching runtime BTF
before generating native bridges; the existing C++ pass reads its storage size
from `ebpfos_component_call`. No entry or exit prototype changes. The binding
recipe below applies, and the 224-byte results below describe earlier images.
Four-vCPU/2-GiB KVM passes four LLVM-generated bridges and 67,520,000 concurrent
replacement calls with zero ordinary fallback or mismatch. Complete
scalar/packed/pointer medians are **31.016/58.481/52.723 ns**; overlapping control
ranges establish no causal speedup. Coverage stays 985/1,031 models and the
latest BusyBox result stays 22 bound /21 exercised /zero counted fallbacks.
[S's code and evidence](../experiments/s-composed-perf/README.md#keep-only-the-owned-rcu-hold-in-typed-calls-2026-10-06)
include the stock fault, ownership, NULL, step, drain and rollback checks.

Kernel **`c850dcfc0`** skips empty per-CPU pointer-channel cleanup calls and
exchanges. Nonempty channels still use atomic removal and stock destructor
handling. The binding recipe, compiler entry format, lease/fault/step API and
224-byte opaque storage are unchanged. Four-vCPU, 2-GiB KVM retains
**985/1,031** signature models, balanced owned references and zero ordinary
fallbacks under concurrent replacement. Complete pointer medians are
**61.880/57.456 ns**, versus control **64.118/58.149 ns**; overlapping samples
establish no speedup. No new BusyBox running gain is established.
[S's measurements](../experiments/s-composed-perf/README.md#empty-pointer-channel-cleanup-2026-10-06)
include the raw evidence and remaining 18 void-pointer, nine char-pointer
and one pointer-to-pointer return exclusions.

R / I: kernel **`a40256544`** and the C++ publisher extend the checked
context backend to pointer-free integer aggregate results up to **16 bytes**
on x86-64. The native model classifies the C BTF prototype; the native entry
returns both integer words in RAX/RDX. LLVM folds the native aggregate-returning
body into the checked root, extracts the frontend's two return words and
calls `bpf_ebpfos_component_result_pair(first, second, aux)`. Both remain
verified scalars. The service is denied for scalar and pointer prototypes;
pointer fields/results still require the existing typed-kptr channel. Floating,
unaligned MEMORY, wider aggregates and scalar i128 interfaces remain unsupported.

Rebuild `route_publish.so` from `tools/componentizer/function_route/route_publish.cpp`
and use the unchanged load/seal/bind recipe below. Lease, fault, steps and the
three-argument context-export API are unchanged. Opaque call storage remains
**224 bytes** on S's measured image; continue deriving it from matching runtime
BTF. Return width is bound once at publication, with no per-call BTF walk.
The original C result stays in BTF; no integer public prototype replaces it.
Ordinary tracing/struct_ops trampolines that save only RAX still reject these
two-register returns with **EOPNOTSUPP**; component entries use the direct
marshaller without an attach link or ftrace path.

Pinned model coverage is **985/1,031 (+4)**, including all nine aggregate-return
models. Gains: `current_time`, `inode_set_ctime_current`, `inode_set_ctime_to_ts`
and `timestamp_truncate`; 28 nonstruct pointer returns and 18 missing FUNCs
remain excluded. Four aggregate diagnostics run composed in four-vCPU KVM
with eight accepted component loads, 16,000 exact native comparisons, zero
ordinary fallback or binding failures, stale rollback, drain/resume and rebind.
The complete two-register call costs **46.095 ns** using HPET. This model and
diagnostic gain establishes no new full BusyBox running count.
[S's result](../experiments/s-composed-perf/README.md#two-register-integer-aggregate-results-2026-10-05)
includes the preceding failures, stock regression suite and full pointer bridge.

The earlier step, kernel **`96c0af671`** and its C++ publisher, supports native
pointer-free integer aggregate results that fit one x86-64 return register
(at most eight bytes). Nested records, arrays, integer bitfields and unions
are classified from BTF; no function-name or signature-shape table is used.
The frontend's integer-coerced LLVM result keeps its original C BTF return
type. The publisher selects the checked FENTRY context root and private
helpers; L1's existing native marshaller returns the verified scalar result
bits with that original C ABI. Load, seal and bind using the recipe below;
there is no new lease, fault or result-service ABI. Rebuild `route_publish.so`
from `tools/componentizer/function_route/route_publish.cpp` along with the
kernel; do not replace the native aggregate prototype with an integer one.

That earlier pinned signature model rose **976 -> 981 / 1,031**: `choose_new_asid`,
`fdget`, `fdget_pos`, `fdget_raw` and `ptep_clear_flush`. Four wider aggregate
results, 28 nonstruct-pointer results and 18 missing FUNCs were then excluded.
This is model coverage, not five new BusyBox running functions. Three
compiler-produced aggregate diagnostics run composed in real four-vCPU KVM,
with six stock loads, 12,000 exact native comparisons, zero ordinary fallback,
drain, stale rollback and rebind; complete calls cost **45.6–48.9 ns** using
HPET. Pointer-containing, unaligned MEMORY and floating results remain
unsupported; the existing typed-pointer channel and stock instruction
verification are unchanged. [S's result](../experiments/s-composed-perf/README.md#single-register-integer-aggregate-results-2026-10-05)
records the real failures, final image and remaining limitations.

The agreed interface calls the compiler-emitted export with its actual native
C signature. L1's implementation is `kernel/ebpfos/typed_entry.c`; the
compiler emits the call in `route_binding.cpp`. The focused four-vCPU KVM
check substitutes one canonical function, PELT: **1 compiled / 1 admitted /
1 composed / 1 BusyBox-exercised**, with 60 ordinary BusyBox compiled calls
and zero workload fallbacks. Its 13,100 differential calls include pre-entry
fallback, a synthetic fault before effects, fresh-admission rollback and
drain. Raw output is under `results/i-typed-slot-20261005/native-kvm/`.
This focused check is separate from the matching full unified count recorded
in [NATIVE-COHORT.md](NATIVE-COHORT.md).

LLVM emits `ebpfos_function_entry` with the source argument/result types and
ABI attributes. `ebpfos.route.entry` identifies that export. Private-call
packing preserves this ABI. A separate `ebpfos_program` in
`fentry/<native-function>` presents unknown native arguments to the stock
tracing verifier. Load with the matching native BTF FUNC ID and the component
flag; never attach this admission root. It directly calls the typed export
and returns zero, discarding the native result. Calling this root is not the
native execution interface.

Publication finds the global `ebpfos_function_entry` in verified `func_info`,
checks its prototype against the native target with stock BTF matching, and
selects its stock JIT subprogram. If the object instead exposes a checked
FENTRY context root, publication creates a native C entry using that target's
stock BTF function model and architecture argument marshaller. That entry
calls the actual checked root under the same lease; it never invokes a static
subprogram outside the caller facts that verification checked. No
caller-supplied code address, custom JIT, interpreter or verifier is used.
The old context slot rejects direct typed exports and retains context roots.
This context backend lands in kernel `4a73cdb32`. Its native lease/return,
pointer-channel, fault, drain and rebind tests pass in four-vCPU KVM under
`results/s-leased-btf-entry-20261005/run-c/` (31 positive fixture loads).
I's C++ publisher now emits the checked borrowed-pointer channel from LLVM
types and binary BTF. Its actual emitted object passes stock verification and
4,000 native pointer/NULL differential calls, including rebind and separate
fault status with fresh-admission rollback, in four-vCPU
KVM (`results/i-pointer-entry-20261005/native-kvm/`). Reachable pointer-return
helpers are static in both IR and BTF; only the checked root is entered.
This is one diagnostic fixture, excluded from the BusyBox running count.
The matching full-cohort substitution counts are recorded in
[NATIVE-COHORT.md](NATIVE-COHORT.md); this fixture establishes no cohort gain.
The compiler now selects the same checked-root backend for native signatures
with more than five lowered arguments or a native `byval` struct. L1 still
returns an entry callable with the original C prototype. LLVM decodes the
actual BTF word layout, folds its forwarding wrapper with the ordinary
inliner and leaves private callees eligible for BPF argument packing. Native
`byval` bytes, including padding, are copied to stack storage and the original
definition is folded with that same inliner. Scalar results use the existing
result service; the first fault stays in the invocation scope. No private
packed signature is a native export. A compiler-produced eight-word fixture,
including a struct on the native stack and a following register argument,
passes stock admission and 3,000 native comparisons, rebind, `EIO` and fresh
rollback in four-vCPU KVM (`results/i-wide-entry-20261005/final-native-kvm/`).
This fixture is excluded from the BusyBox running metric.
Packed by-value arguments require both kernel **`39fdd90f8`** and the C++
publisher's full-word context copy. L1 classifies unaligned integer/pointer
members from BTF, marking the argument for native stack passing even when
registers are free. The x86 marshaller preserves following register scalars.
The publisher reads eight-byte context slots before decoding packed bytes
on its local stack; byte reads at unaligned context offsets fail the stock
verifier. A nine-byte packed record between scalars passes stock admission
and 4,000 exact native comparisons, drain/resume, stale rollback and rebind
in four-vCPU KVM. Complete packed bridge cost is **53.021 ns/call**, scalar
bridge **29.987 ns/call**. These diagnostic fixtures are excluded from the
BusyBox count. [S's result](../experiments/s-composed-perf/README.md#packed-by-value-native-arguments-2026-10-05)
records both preceding failures, cost distributions and source identities.
Kernel **`dd9ff6c42`** sizes the checked native context to its BTF argument
words, retaining the stock argument-count/function-IP metadata. Raw-context
entries retain all twelve initialized slots. The packed diagnostic frame is
64 bytes rather than 128; eight unused-slot stores disappear. Native lease,
fault, opaque storage and compiler binding interfaces are unchanged, so R/I
use the same binding recipe below. Four-vCPU KVM passes 50 positive stock
loads, seven expected rejections, zero-argument metadata/bounds, pointer
ownership, steps, drain and rollback. Packed bridge medians are
**55.897 / 53.272 ns**, versus **56.170 / 53.875 ns** in the forward/reverse
controls; overlapping ranges establish no causal speedup. Coverage remains
**976/1,031**. [S's measurements](../experiments/s-composed-perf/README.md#size-checked-native-contexts-from-btf-2026-10-05)
include the complete compiler bridge and isolated stages.

S's pointer-return bridge measurement now checks alternating native object
pointers and NULL results, plus 128 replacements under two concurrent callers.
Two control four-vCPU KVM runs pass **23,333,000 / 18,900,000 pointer calls**
with exact epoch accounting, zero fallbacks, mismatches or active leases.
Complete pointer bridge medians are **64.038 / 67.314 ns**, scalar controls
**33.112 / 31.346 ns**. An empty-channel cleanup candidate measured
**67.181 / 65.423 ns** and was reverted because it established no speedup.
The kernel slot and binding ABI are unchanged; these diagnostic fixtures
establish no cohort gain. [S's result](../experiments/s-composed-perf/README.md#complete-typed-pointer-bridge-cost-and-concurrent-rebind-2026-10-05)
includes stock correctness, the four-run comparison and raw evidence.
The newly completed frozen dd9ff BusyBox round still has 17 fallbacks in
`sigaction_compat_abi`; its `eb543980` compiler snapshot excludes the later
`8975dffb` unused-pointer fix described below. R/I should include that rule
in both BTF pass stages of the next round. The earlier fixed 6dff subset and
the newer frozen full round are separate measurements.

R / I: the remaining 17 NULL-input fallbacks on the frozen `6dffecb30`
BusyBox image come from generated `arg:untrusted` tags on unused pointer
arguments, not a missing native lease service. Rebuild `btf-types.so` from
`tools/componentizer/btf_type_pass.cpp` and use it in both the recipe's
pre-entry and later BTF-recovery steps. The pass keeps the native signature,
avoids imposing a non-null contract on unused parameters, and passes NULL for
unused direct compiled-call operands. Source contracts and observable pointer
uses are preserved. All 19 accepted providers rebuilt through the existing
unified pipeline load and bind on that same image: **17 exercised / 17 clean
running / zero fallbacks**, versus 16 clean / 17 fallbacks. Both BusyBox outputs
match native; publication and post-unbind controls pass. There is no new slot,
fault or entry ABI to integrate. [S's paired result](../experiments/s-composed-perf/README.md#unused-pointer-contracts-on-the-matching-busybox-image-2026-10-05)
includes the rejected tag-only attempt and the stock verifier logs.
Native bridges emitted during normal Clang compilation use:

```c
int ebpfos_component_typed_enter(struct ebpfos_executor_root_slot *slot,
    u64 role, u32 native_func_id, struct ebpfos_component_call *call,
    void **typed_entry);
int ebpfos_component_typed_exit(struct ebpfos_component_call *call);
```

The opaque stack-owned `call` size comes from binary runtime BTF and has
eight-byte alignment. `EBPFOS_ROUTE_RUNTIME_BTF` may provide that bootstrap
runtime layout independently of the canonical source BTF. Both compiler
reports publish the same source `role`. Standard `.BTF_ids` resolution fills
`native_func_id` against the final instrumented kernel image.

Enter returns zero after selecting one published bundle, holding its RCU
epoch, incrementing its invocation count and entering the stock BPF execution
scope. The actual final native FUNC ID must match the program's admission
target. Failure runs no BPF instruction and releases acquired resources. The
compiler calls `typed_entry` using the actual LLVM function type and native
ABI attributes, with no caller-generated argument/result context or tuple.
For a context root, the returned entry marshals its native arguments and
captures its checked result channel under the already-held lease; gate lookup,
epoch acquisition and invocation accounting are not repeated. Native NULL pointer
arguments use the checked export's argument contract. The new compiler bridge
calls `ebpfos_component_typed_enter_args(..., u64 null_args)`, where bit i
marks a NULL pointer in native BTF parameter i. Split aggregate pieces,
byval storage and hidden sret storage do not introduce mask bits. L1 accepts
that bit only when the stock BTF argument decoder permits NULL for the actual
checked entry selected by this epoch. Ordinary unannotated global memory
pointers are nullable; non-null, trusted/context and other contracts can
differ. Invalid bits return `-EINVAL` before executing or counting BPF. Checked
context roots use their stock context-access NULL contract. A matching prototype
alone never lets a replacement inherit another export's NULL permission.
Older runtime BTF without this service retains the compiler's legacy non-null
guard and counted pre-entry fallback.

Exit returns zero for success, a negative fault after releasing all scopes,
or one to retain the same epoch and repeat the same typed call for a bounded
step. The native result remains the typed return value. The ordinary
`void bpf_ebpfos_component_fault(s32 error)` kfunc records the first fault in
the current logical invocation, independently of that value. Nested calls
have distinct scopes. An unrelated interrupted BPF run cannot fault the
interrupted call. Dispatch zero/void results on fault are unwind placeholders,
never successful native results. Replay after earlier effects can duplicate
them; this interface does not establish safe replay of partially effectful
functions.

Kernel `5ed9fab6c` propagates context-entry rejection into the matching active
lease's fault status. A context stub from another program, or a context stub
called under a direct-global-export lease, returns only an unwind placeholder
and makes typed exit report `-EPROTOTYPE`; it preserves any earlier fault.
An unrelated BPF run cannot fault an interrupted lease. Use the address
returned by enter with that same currently active lease. A parent address
becomes usable again after its nested child exits; do not call it under the
child's lease. This fixes the observed zero-result/zero-fault rejection, not
general safe replay after effects. The native binding recipe below is unchanged.
The isolated S image retains 216-byte opaque storage and passes 300 rejection
checks, 200 parent calls and 300 fresh-lease calls in real four-vCPU KVM:
`results/s-entry-fault-propagation-20261005/fault-only/`.

Direct-global-export publication supports the stock x86 subprogram C ABI
with scalar/void results and pointer-free integer aggregates of at most eight
bytes admitted by the native model. The compiler selects checked context roots for these
aggregates. Stock global BPF returns prohibit pointer results;
a matching pointer declaration alone cannot authorize scalar bits as a native
pointer. Pointer and other aggregate returns remain exclusions for that direct-global
form. Checked context roots support borrowed and stock-referenced struct-pointer
results through the typed kptr channel below. Referenced transport lands in
kernel `c58c6a6dc`; it consumes a stock-verified kptr reference, not a scalar
address or a pointer-returning global export. The stock struct_ops R0 return
rule still requires a matching, unmodified **referenced** kptr. Tail-call
hidden registers, arena main-entry setup, exception frames and CFI require
other entry support and are also excluded here. Compiler type preservation
is broader than stock code generation, admission and execution; report each
stage separately. These are admission/execution limits, never reasons to
change or conceal the verifier's rules.

Kernel `d93da09c4` omits unused result/checkpoint scopes for service-free
global exports, using the conservative loaded-call scan at publication.
Checked context roots and opaque calls retain their scopes. CPU pinning,
fault tracking, stock callbacks, epoch leases and accounting remain intact.
The opaque call storage still occupies **216 bytes** on the measured images;
derive it from matching runtime BTF as before. No binding API change is needed.
Four-vCPU HPET ABBA estimates for the native global-export lease fall
**30.44 → 24.76 ns/call**, with reverse repeat **29.54 → 24.65**. Checked
context estimates are **45.9–47.2 ns**, and the tiny linked fixture is
**2.3–3.0 ns** on the new image. Shared-host tails are wide; these C test-owner
batches exclude compiler bridge counters and do not establish a speedup
against the historical 13–14 ns Linux callee. [S's report](../experiments/s-composed-perf/README.md#omit-unused-result-scopes-for-native-global-exports-2026-10-05)
records stage estimates, limits and the 39-load correctness suite, including
fault, pointer ownership, steps, drain and rebind.

Kernel `6566d5b6e` makes the native typed final exit use one fully ordered
atomic decrement for its successfully acquired invocation count, matching
the context entry.
Retained steps keep that count; a final success or fault releases it once.
The public defensive exit retains its unmatched-count check. Four-vCPU
contention checks cover 262,144 calls per typed backend with exact accounting.
HPET ABBA medians on the isolated accounting variant are **24.32–24.36 ns**
for a global export and **45.67–45.69 ns** for a checked context root, versus
**25.25–26.22** and **46.73–50.53** on its prior image. Ranges overlap; the
test owner excludes compiler bridge counters. Binding and fault contracts
are unchanged. [S's report](../experiments/s-composed-perf/README.md#release-the-typed-invocation-count-without-a-cas-retry-2026-10-05)
retains the whole stage breakdown, correctness evidence and coverage limits.
The final S replay with `6b53d9253`'s caller metadata passes the same native
contention, fault, ownership and lifecycle suite; opaque storage is **224
bytes** on that image. Its separate HPET estimates are **24.19 ns** for a
global export and **45.55 ns** for a checked context root. This remains a C
test-owner measurement, separate from R's actual cohort composition.

### Binding a native typed export to a slot

The typed call's non-sleepable lease now pairs its own RCU hold directly.
It does not store a second binding pointer, slot, epoch or generic lease flags
that this path never reads. Publication still owns the immutable bundle,
invocation accounting still rejects retired bindings, and the same RCU grace
period drains the selected entry. Faults and retained steps use that same hold.
The entry functions and exit protocol are unchanged. Compiler bridges must
continue to obtain opaque storage size from the matching runtime BTF; the
storage size is not a fixed ABI constant. See
[S's compact-lease result](../experiments/s-composed-perf/README.md#keep-only-the-owned-rcu-hold-in-typed-calls-2026-10-06).

`null_args` bits name parameters in the native BTF prototype. The C++ binding
pass now maps lowered LLVM arguments back through the native context word
layout: split aggregate pieces, byval storage and hidden sret storage are not
independent native pointer parameters. Rebuild `route_binding.so` for R/I's
matching-cohort run. The kernel API and publication format below are unchanged.
A real four-vCPU KVM check passes 4,000 calls with a nullable pointer after a
split aggregate, including 2,000 NULL inputs, drain and rollback; all four
diagnostic providers have zero ordinary fallbacks. Coverage stays 985/1,031,
and no BusyBox count gain is established. [S's result](../experiments/s-composed-perf/README.md#map-null-permissions-through-the-native-aggregate-abi-2026-10-06)
includes costs and the same-image stock suite.

The entry/binding C++ passes also restrict parameter metadata to the source
function's own debug scope. In the early frontend path, an inlined callee's
argument number must not supply a native parameter's name or nullable contract.
R/I should rebuild both plugins for the new matching cohort; the kernel API,
slot binding sequence and fault protocol below are unchanged. The structured
LLVM regression and rebuilt providers pass; the four-vCPU KVM diagnostics have
three bound/exercised functions and zero ordinary fallbacks. This establishes
no BusyBox running-count gain. [S's result](../experiments/s-composed-perf/README.md#keep-inlined-parameter-contracts-out-of-native-entries-2026-10-06)
records costs, raw evidence and the latest completed cohort counts.

Kernel **`6531fb1b5`** derives checked context roots' native NULL permissions
from the stock BTF context decoder at publication. Rebuild native entries and
bridges with the updated C++ entry/binding passes: they now preserve original
parameter names, flags and annotations, including the native nullable
contract. Kernel-only updates cannot repair metadata already dropped from
native image BTF. There is no change to the lease/fault API, publication ABI
or matching-BTF 224-byte storage below. Four-vCPU, 2-GiB KVM passes NULL and
non-NULL pointer returns, rejection of scalar/nonnullable mask bits, ownership,
faults, drain, rollback and 66,012,000 concurrent-rebind bridge calls with zero
ordinary fallbacks. Complete scalar/pointer bridge medians are **30.344/55.768
ns**; no speedup is established. Coverage remains **985/1,031** models. M2's
latest full 992-function round (before this landing) has **768 built / 22
admitted and bound / 21 exercised / zero counted fallbacks**, with no
main-metric gain claimed for this fix. See
[S's integration evidence](../experiments/s-composed-perf/README.md#retain-the-checked-contexts-null-contract-2026-10-06).

Kernel `b5b467fc5` skips empty ownership reset/transfer in the scalar context
slot loop, matching the typed context entry's existing rule. Pointer channels
retain their cleanup and transfer protocol. The full-native lease/fault API,
224-byte matching-BTF call storage and binding recipe below are unchanged;
R/I can continue the slot-form rebuild with the published interface. Four-vCPU,
2-GiB KVM passes ownership, faults, drain, rebind and rollback. Context-slot
ABBA mean medians are **42.346 -> 38.392 ns/call**; overlapping ranges establish
no causal speedup. Coverage stays **985/1,031**, and the latest BusyBox control
stays **23 bound / 21 exercised / zero counted fallbacks**. See
[S's code and result](../experiments/s-composed-perf/README.md#skip-scalar-ownership-work-in-the-context-slot-2026-10-06).

The complete LLVM-generated bridge now has a focused four-vCPU KVM check:
[`run-bridge-kvm.sh`](../experiments/s-composed-perf/run-bridge-kvm.sh).
It compiles unchanged native definitions through the entry/binding passes
during normal Kbuild, compiles their providers through the same C++ passes,
and binds the slot storage named in the compiler's JSON report. Both the
nullable scalar global export and the borrowed-pointer checked-context export
match their compiler-retained native oracle aliases through drain, resume,
stale-publication rollback and rebind. No attach link or ftrace entry is used.
The driver demonstrates sealing the actual loaded maps, publishing source
roles and release-storing the stable slot pointer; the fixture does not
generate or implement an entry. See [S's measured integration report](../experiments/s-composed-perf/README.md#llvm-native-bridge-through-the-published-slot-2026-10-05).
These two diagnostics are excluded from the BusyBox cohort metric.

Kernel `6dffecb30` reacquires a native typed binding when concurrent
publication retires the initial selection. It keeps the RCU lease and, on
this collision path only, holds the root publication lock through fresh
selection and count acquisition; gate, native BTF and NULL permissions are
checked again. The lock is released before executing the checked program.
This retries only a pre-entry miss, never an executed body. All signatures,
entry/fault/exit services and binding steps below remain unchanged. The
[concurrent KVM regression](../experiments/s-composed-perf/README.md#native-entry-across-concurrent-publication-2026-10-05)
reduces 66 native fallbacks to zero across 128 replacements and 44,470,000
LLVM-generated bridge calls, with exact accounting and the existing full
fault/ownership/step/drain suite passing. Complete bridge cost is 32.142
ns/call, within the baseline distribution; this is not a measured speedup
or a new BusyBox running function.

Kernel `a306306fe` skips empty pointer-result cleanup in scalar scopes.
Entries with a published pointer channel retain all reference cleanup and
transfer rules below. The full-signature API and matching-BTF **224-byte**
opaque storage are unchanged on S's measured image. Forty positive stock
loads, five negative cases, pointer ownership, steps/faults, concurrent typed
calls, drain and rebind pass in four-vCPU KVM. Averaged HPET ABBA context
medians are **54.92/50.15 → 43.20/42.37 ns**, scalar scope **11.37/10.30 →
5.18/5.34**; global entry has no repeatable gain. Initial short samples were
inconsistent and are retained alongside the new method. [S's report](../experiments/s-composed-perf/README.md#skip-empty-pointer-cleanup-in-scalar-scopes-2026-10-05)
records both phases and the current cohort counts. This is a measured entry
optimization, not an additional pointer-return admission or running function.

R uses kernel `de109b8a1` for direct-global exports, or `4a73cdb32` and later
for the checked context backend with the same native lease API. Keep the
compiler's **native typed-export object**, not its diagnostic context/u32
form. Load its single `ebpfos_program` as nonsleepable TRACING/FENTRY with
`BPF_F_EBPFOS_COMPONENT` and the actual target's matching-image BTF FUNC ID.
Do not create an attach link. Seal that program with component domain, use
12, ABI `0x454243414c4c0003`, version 1, program type TRACING and descriptor
context size **96**. This descriptor size is the admission ABI constant,
not the native argument byte count. Lease exactly the maps listed by the
loaded program's `bpf_prog_info.nr_map_ids/map_ids`, not unused ELF maps.

Publish the admission FD with `EBPFOS_IOC_ROOT_PUBLISH`: select the object ID,
expected and target epochs, and the source `role` from the compiler report as
the role type. Publication resolves `ebpfos_function_entry` from verified
global `func_info`, checks its BTF prototype and caches its stock JIT
subprogram in that immutable bundle. For a context root without a direct
typed export, it checks the root's native BTF argument model and result map,
then caches a native marshalling entry instead. The compiler may keep
pointer-returning/internal helpers static in this context form; only the
checked root is callable, and its pointer result must use the exact checked
channel below. A malformed direct typed export is rejected, not silently
reinterpreted as a context root. A rejected publication leaves the old epoch
live. The ordinary context slot rejects a direct-global bundle: its
admission root discards the native result and is not the callable export.

The native binding report names the emitted `ebpfos_slot_<digest>` storage.
After publication, the native owner obtains
`ebpfos_executor_root_lookup(object_id)` and stores that stable pointer with
release ordering into the binding storage. The compiler-generated bridge
loads it with acquire ordering and supplies the report's role plus the final
`resolve_btfids` native FUNC ID to `ebpfos_component_typed_enter`. It uses
eight-byte-aligned opaque call storage sized from the matching runtime BTF's
`ebpfos_component_call` STRUCT. On successful enter, call the returned entry
with the original native prototype, then always call typed exit. Exit status
one repeats that same typed entry under the retained lease; zero completes;
a negative status is a separate fault, even if the C return value is nonzero.
For a referenced pointer result, only exit zero transfers ownership to the
native caller. Discard the returned value on exit one or a negative exit;
L1 releases it, so the caller must neither dereference nor release it. Rebuild
opaque call storage from the matching runtime BTF when changing images; the
referenced-result scope adds storage to `ebpfos_component_call`.
Do not publish a caller-supplied JIT address or call it outside this lease.
Publication-owned marshalling entries retire with their bundles after the
RCU grace period; a native caller still in an old thunk retains that bundle
through typed exit. The entry's native IP metadata names the actual admitted
target, independently of its pre-entry fallback placeholder.

For NULL-aware native binding, use the same five arguments plus a sixth
`u64 null_args` with `ebpfos_component_typed_enter_args`. The variant
`ebpfos_component_typed_enter_caller_args` adds the logical caller as argument
seven. The actual C call, exit protocol, matching-BTF opaque storage and
publication recipe are unchanged. Always derive its size from the current
runtime BTF; older image sizes in the historical results are not ABI constants.
`route_binding.cpp` selects these services
from matching runtime BTF automatically and reports
`null_contract: "published-export"`; `"legacy-nonnull"` identifies the older
bridge. Rebuild the native bridges with the new compiler and runtime BTF;
changing only the runtime cannot remove an old bridge's early NULL guard.
The service matcher compares each binary-BTF parameter with the emitted LLVM
type, including both final 64-bit parameters of the caller variant. The old
position-based width rule misclassified its seventh parameter as 32 bits and
silently selected `legacy-nonnull` for functions containing a source
`returnaddress`. Rebuild their bridges with the corrected compiler; the
kernel API and publication contract are unchanged. S's
[caller/NULL regression](../experiments/s-composed-perf/README.md#match-the-full-caller-entry-service-abi-2026-10-05)
records the failing compiler diagnostic and passing stock KVM caller path.
NULL acceptance is cached in the immutable role and validated under the
lease's epoch, so a non-null replacement and stale rollback retain their own
contract. [S's KVM report](../experiments/s-composed-perf/README.md#stock-nullable-pointer-entry-contracts-2026-10-05)
records the stock nullable/non-null and invalid-mask checks. This targets the
observed `sigaction_compat_abi` fallback; a full rebuilt BusyBox round is still
required to claim its removal from the main metric.

Before clearing/removing native bindings or migrating native-owned state,
close the native owner's gate and drain its callers as well as the root.
`EBPFOS_IOC_ROOT_QUIESCE` closes the component gate and waits for acquired
leases; stale compare-and-publish leaves the current bundle unchanged.
Reopen with root resume after rollback. A pre-entry miss can call the native
body. The current compiler bridge also takes native fallback after a negative
exit; that behavior does **not** establish safe replay after partial effects.
The fault service records status without erasing the native result, and the
runtime's lease tests check release without replaying the faulting body.

S's experiment-only lifecycle fixture now holds a compiled call until an
explicit release. Drain release follows observed gate closure by 200 ms;
rebind checks observe the live retirement snapshot before releasing the call.
The 150-ms drain assertion, exact counts and ownership checks remain.
The native binding, lease and fault interfaces are unchanged; see the
[lifecycle result](../experiments/s-composed-perf/README.md#hold-drain-and-rebind-until-explicit-release-2026-10-06).

## Implemented BTF marshalling interface (S)

Kernel `09ec4fd40` binds a typed-pointer channel's immutable per-CPU storage
anchor at publication. After CPU pinning, native and context entry select
that CPU's value directly; they do not call the map lookup operation each
time or reuse the publication CPU's value. Exact native BTF, channel layout,
reference transfer/fault cleanup and epoch lifetime checks are unchanged.
The role's admitted program and the call's RCU lease retain the map through
rebind and drain. This is private kernel layout: the native lease/fault API,
matching-BTF opaque call storage and binding recipe above remain unchanged.
Legacy-name export recognition now applies only to tracing exports, preserving
an untagged raw context root named `ebpfos_function_entry`; explicitly tagged
exports retain all native checks. Four-vCPU KVM passes 50 positive stock loads,
seven expected verifier rejections, owned/borrowed/NULL results, faults,
drain/rollback, and two pointer rebind runs of 24.73/22.324 million exact calls.
Signature model coverage stays 976/1,031. Complete pointer bridges measure
64.828/71.806 ns; overlapping controls establish no causal speedup.
[S's report](../experiments/s-composed-perf/README.md#bind-per-cpu-pointer-return-storage-at-publication-2026-10-05)
records the initial rejection, final correctness and all timing samples.


Kernel `636e0e8a3` brings the context/direct-C slot's publication retry into
line with native typed leases. A reader that loses count acquisition to
binding retirement retries under the publication lock, rechecking its gate
and native contract; the lock is released before BPF execution. The preceding
single retry produced `-ESHUTDOWN` on raw calls and one counted native fallback
in the full-BTF native entry. Four-vCPU KVM passes 512 replacements with three
callers on each backend, exact entries and zero ordinary fallbacks, plus
drain/resume and stale rollback. Argument layout, native lease/fault API,
pointer ownership and the binding recipe are unchanged. Diagnostic native-slot
costs measure **25.397 ns raw / 39.590 ns checked context**; overlapping controls
establish no causal speedup. [S's result](../experiments/s-composed-perf/README.md#direct-slot-publication-retry-without-native-fallback-2026-10-05)
records failures, stock correctness, timing and unchanged cohort counts.

S's intermediate context-marshalling path uses a stable native-call entry from
`include/linux/ebpfos_entry.h`. S owns the kernel slot and architecture
marshalling; I owns LLVM entry generation and native call-site bindings.
The old Python entry/stub/contract generators are removed and must not be
restored or used. Ftrace redirection is a diagnostic only.

Kernel `14951dce7` rejects native aggregate ABI ambiguity from nested bitfield
containers. BTF omits packing/alignment: identical record layouts can be passed
in registers or memory, or returned in registers versus a hidden result pointer.
The published model skipped bitfields and wrongly selected registers for an
observed native stack argument. Its generic alignment walk now rejects that
ambiguity, retaining compact/aligned bitfields and definitely MEMORY arguments.
The full native lease/fault API, matching-BTF 224-byte storage and
[typed-export binding recipe](#binding-a-native-typed-export-to-a-slot) are
unchanged; R/I need the new native image, not a new entry format. Unsupported
ABI models return `EOPNOTSUPP` before entry, without changing verification or
pointer authority. Four-vCPU KVM passes nine model cases, four bound/exercised
providers, 17,000 ordinary compiled calls and 62,552,000 concurrent-rebind calls,
with zero ordinary fallback/mismatch; drain, rollback and the stock regression
suite pass. Original model coverage stays 985/1,031. Scalar/packed/pointer costs
are 32.252/55.534/58.068 ns, with no causal speedup or BusyBox count gain claimed.
[S's evidence](../experiments/s-composed-perf/README.md#reject-btf-ambiguous-bitfield-call-conventions-2026-10-06)
records the limitation, old failure, identities and results.

The native side calls `ebpfos_component_entry_create(slot, role, btf,
func_id, native_fallback)` once, before installing its call sites. `func_id`
is a real BTF FUNC from the matching kernel BTF. Creation distills its
FUNC_PROTO with stock `btf_distill_func_proto`; the x86 entry uses the stock
trampoline argument marshaller, including stack arguments and by-value
structs. `ebpfos_component_entry_address(entry)` is called with that original
C prototype. The entry caches the stable slot, never the JIT address. Every
invocation loads one published bundle and retains its RCU epoch through
return; publication, drain, retirement counts and rollback remain unchanged.
Creation installs no tracing/ftrace link. Call-site installation and removal
are compiler/native-owner responsibilities. Destroy only after removing and
draining **all native call sites**; root drain alone cannot protect a caller
still in the marshalling prologue. Root drain also does not drain native
fallback bodies. Stateful export requires the native owner's gate, as in the
E3 handoff below; the direct-entry guest checks stateless fallback.

The executable BPF entry on this implemented path has **one context argument**,
representing the full
native BTF prototype. The context is the stock trampoline layout: concatenate
each native argument, rounding its size to eight bytes. A pointer occupies
one word; a 16-byte struct occupies two consecutive words. Argument order is
BTF order, even when a struct is passed on the stack and a following argument
still uses a register. The storage is twelve words, with the unused tail
zeroed. The word immediately before context holds the flattened word count,
as in the stock tracing trampoline; the preceding word holds the native
fallback IP for the stock tracing helpers. The LLVM pass decodes this context and
calls the intact compiled definition using its actual lowered LLVM ABI;
private-call packing must not change the exported context contract.

For typed pointer arguments, load as **BPF_PROG_TYPE_TRACING / FENTRY**, with
`attach_btf_id=func_id`, the component flag and the matching kernel BTF. Do
**not** attach the program. Stock tracing verification checks context loads
against that native FUNC_PROTO and supplies the usual pointer types. Seal
with ABI `0x454243414c4c0003`, version 1, context size 96 and program type
TRACING; publish the admission FD in the selected role. Before entering, L1
requires the bound program's attach BTF and FUNC ID to match the native
entry's contract. A different prototype takes native fallback before any
program instruction executes. No scalar-to-pointer authority conversion or
verifier change is involved. Pointer dereferences, nullability, writes and
native imports still face the stock verifier's existing rules.

Stock FENTRY must return zero. The compiler writes a successful native
**scalar** result through
`void bpf_ebpfos_component_result(u64, struct bpf_prog_aux *)` and returns
zero from the BPF entry. The service stores the complete result in the current
logical invocation; nested invocations have separate scopes. As for the step
services, the compiler passes a null auxiliary argument and declares the
`bpf_prog_aux` STRUCT in BTF; stock verification replaces it with the actual
program owner. The service cannot overwrite another invocation's result. Void results
need no service call. The stock argument checks on this kfunc prohibit
transporting a verifier pointer as a scalar result. Raw-tracepoint/context
providers remain supported with their old ABI; `ebpfos_component_call_slot64`
preserves their full scalar R0, and the old u32 APIs retain compatibility.
Borrowed **struct-pointer** results use a separate stock-checked channel.
The actual entry declares and uses a one-entry PERCPU_ARRAY with an eight-byte
value containing exactly one `kptr_untrusted` field at offset zero, of the
native return pointee's complete BTF STRUCT type. LLVM marks the map's value
type with `BTF_DECL_TAG("ebpfos.component.pointer_result")`, component index
`-1`. Kernel **`dc7d3232d`** selects that declaration when ordinary provider
maps have the same kptr shape. Map names are not part of the contract.
Selection still requires the exact native pointee identity and all existing
map/reference checks; the marker supplies no pointer authority. Multiple
declared channels, a mismatched declaration and ambiguous unmarked channels
fail before publication. A unique unmarked legacy channel remains supported.
The native lease/fault API and its stack layout are unchanged. A four-vCPU
stock KVM check fixes an observed publication EPROTOTYPE with two valid maps;
three negative selection checks leave the old route working for 3,000 calls.
See [S's result](../experiments/s-composed-perf/README.md#declared-typed-pointer-return-channel-2026-10-05).
Retain
the complete STRUCT definition in emitted BTF: a pointer-only FWD is not a
checked result type. The compiler stores the native pointer or NULL in that
field, then calls
`void bpf_ebpfos_component_pointer_result(struct bpf_map *map__map,
struct bpf_prog_aux *)` with the constant map and implicit auxiliary owner.
Stock kptr-store verification checks the pointer type. The service moves it
to the current invocation's result; the channel is cleared before and after
every entry, including step re-entry. The scalar result service is excluded
for pointer-return prototypes, and this pointer service is excluded for
scalar and raw-context providers. No scalar bits become pointer authority.

A pointer-result call must name the publication-selected map, even when
returning NULL. A different valid map records `-EPROTO` on the active native
lease; an earlier fault takes precedence. Typed exit then releases any
reference left in the selected channel and the caller discards the placeholder
return without replay. Channel selection skips NULL and error-valued stock
BTF field records: unrelated scalar maps are not result channels.
The binding recipe and matching-BTF call storage are unchanged. The focused
four-vCPU KVM reproduction and corrected ownership oracle are in
[S's report](../experiments/s-composed-perf/README.md#pointer-result-channel-publication-and-faults-2026-10-05).

Borrowed pointer lifetime remains the native caller/contract's responsibility.
For a **stock-referenced** result, use the same map shape with `kptr` instead
of `kptr_untrusted`. The field must resolve to the native return's exact
kernel BTF STRUCT and its stock registered destructor. Local BPF allocations
and per-CPU kptr objects are excluded. Transfer a proven non-NULL reference
into the field with stock `bpf_kptr_xchg`, releasing any old reference, then
call the same pointer-result service. A NULL result needs no store because
the invocation starts with a cleared channel. Stock verification checks the
reference, zero offset, exact type and reference consumption; no verifier
return or leak rule is changed.

L1 retains the captured reference under the invocation's epoch lease. It
releases an overwritten result, omitted capture, abandoned step result or
faulted result through the map's existing destructor, before ending the
lease. Only fault-free typed exit transfers the final reference to the native
caller. The legacy context-only call API rejects referenced channels because
it cannot commit that separate fault status. Four-vCPU KVM proof-of-execution:
`results/s-owned-pointer-entry-20261005/run-d/`, 39 positive fixture loads,
6,000 logical owned-result calls and held-reference drain/rebind/rollback,
with balanced task `usage` and `rcu_users` counters. This is a bounded check,
not a proof over all interleavings.

The compiler must preserve the native ownership contract as well as the
type. An observed fixture error paired `bpf_task_acquire`'s `rcu_users`
reference with `put_task_struct`'s `usage` release; matching `task_struct`
BTF alone does not equate these domains. The corrected oracle pairs that
stock reference with `put_task_struct_rcu_user`. I's current C++ emitter
produces borrowed channels; referenced-channel generation remains pending.
Non-struct pointers and aggregate results remain explicit exclusions.
This is diagnostic marshalling support callable through the native lease API;
it is not a direct-global pointer export or completed C++ cohort generation.

The KVM model census accepts **976/1,031** signatures, up from 862; its remaining
exclusions are 28 non-struct pointer results, nine aggregate results and 18
missing FUNC records. Model coverage is not admission or composed execution.
The stock model currently limits arguments to twelve flattened words,
by-value structs/unions to 16 bytes, and scalar results to eight bytes.
Variadics, larger aggregates and aggregate returns are stock-model failures.
Native i128 arguments also remain excluded: size alone does not describe their
stack alignment/class, which the stock function model does not encode.
Native aggregate classification supports integer/pointer members, not
SSE/x87 or wide integer members; nesting at depth 32 is rejected with E2BIG
to bound kernel stack use. Model coverage remains **976/1,031** after the
packed-argument repair, confirmed against both complete BTF censuses in KVM.
There is no per-signature list or generated kernel stub. The signature census
must distinguish model acceptance from compiler success and stock admission.
Existing 778 **native-ABI** objects are not executable through this interface
until I emits and checks their context entries in the same compilation round.

Faults after execution starts are not pre-entry errors. In particular, a
native replay after partial effects can duplicate them. The compiler's
`bpf_ebpfos_component_fault(s32)` integration is described above; do not call
it a successful result or automatically replay a faulting program. This entry
change does not establish a new composed cohort count. Current KVM evidence
and limitations are recorded in
[the S experiment](../experiments/s-composed-perf/README.md).

`include/ebpfos_runtime.h` is a userspace control API. Register each stable
object handle with a contract and schema, then replace its 1..N-program package
with `ebpfos_runtime_replace`. The registry mirrors the published epoch for
control and diagnostics; live object calls use the kernel routing table.
`ebpfos_runtime_replace_at` accepts any target epoch greater than the expected
epoch, matching kernel compare-and-publish. `ebpfos_runtime_replace` selects
the next integer epoch for callers that do not need a gap.
Contract ID zero is valid; object handle zero remains reserved by the control
gate's empty-session sentinel.

Replacement runs the package `admit` callback, closes the kernel handle gate,
waits for calls to drain, exports an opaque state chunk, imports it into the
candidate, and invokes `publish` for one compare-and-publish transaction. The
schema hash is an application migration check, not a kernel privilege check.
On an import or publish failure, `abort_import` handles partially imported
state and `resume` reopens the old epoch. Optional `abort_candidate` releases
candidate package resources after any pre-publication failure, including a
partial `admit`, failed quiesce or failed export. The caller owns that cleanup
when the hook is absent. A package that published remains live even if resume
reports an error; its candidate cleanup hook is not called. The control FD
also reopens its gate on close.
The `component-runtime-replace` KVM guest connects these callbacks to the real
admission, gate and publish ioctls. Its verified toy provider imports the state
chunk through its own entrypoint after admission. A faulting V3 import invokes
`abort_import` and `abort_candidate`, leaving V2 live while both caller loops
continue.
The two-role runtime guest seals two independently verified entrypoints in one
`admit` callback and publishes them together through `ebpfos_runtime_replace_at`.
Its companion guest checks the same package through `ebpfosctl publish-at`.
The runtime guest also injects a failed second-role seal after the first role
was sealed. Candidate cleanup closes the first grant; the handle remains at
epoch 0 with no route. It then loads fresh provider programs and publishes
both roles. The already sealed program FD cannot be sealed again after its
grant closes (`EALREADY` in the guest), so retry uses a new load.
If `quiesce` fails, replacement calls `resume` to release any gates it may
have acquired; the callback must also tolerate no gate being held.
If `resume` fails, replacement returns its error. A publication that already
committed stays at its new epoch in the control registry; recover the gate by
retrying resume or closing its control FD before starting another migration.
For a stateless contract, pass a null schema hash at registration and omit all
four state hooks (`export_state`, `import_state`, `abort_import`,
`release_state`); replacement then moves directly from quiesce to publish.
`ebpfos_runtime_call` is only a test and diagnostic entry. A control-plane
client may omit `ops.call`; a diagnostic call then returns `ENOTSUP`.

`ebpfos_runtime_kernel_quiesce` and `ebpfos_runtime_kernel_resume` are ioctl
adapters for `/dev/ebpfos`. `ebpfosctl gate-run <handle> <expected-epoch>
<command> [args...]` holds the gate while the migration command runs. Root
quiesce accepts epoch 0 before the first bundle is published, so the same
control callback can stage an initial publication. The root gate drains root
calls only; it does not drain calls still entering native file operations.
`ebpfosctl publish <handle> <expected-epoch> <role>:<admission-fd>...`
publishes one to 64 admitted roles as the next epoch. Admission FDs must be
inherited by the CLI process. For example, `ebpfosctl publish 42 0 0:7 9:8`
publishes roles 0 and 9 at epoch 1 for handle 42.
`ebpfosctl publish-at <handle> <expected-epoch> <target-epoch>
<role>:<admission-fd>...` selects any greater epoch, for example epoch 7
from an empty epoch 0 handle.
Root publishes an entire role bundle through `EBPFOS_IOC_ROOT_PUBLISH`; each role
names an admitted provider FD. The ioctl copies a bounded request, verifies
root privilege, stages the bundle, then swaps the handle's active pointer.
The target epoch must exceed the expected epoch; the CLI selects the next
integer epoch by default.
Only the first `role_count` entries participate; reserved fields and unused
role slots carry no publication condition. Publish request flags and the
legacy version slot are ignored.
Role and method IDs may be zero; object handles remain nonzero because the
control session uses zero to mean no handle is quiesced.
No BPF publisher program or manifest is involved.

An admitted provider may reference several state maps. Open or create every
map before loading the program, pass each map symbol and FD through
`ebpfos_program_load_opts.maps`, then seal with `map_count` and `map_fds` in
`struct ebpfos_ioc_admission_seal`. `map_fds` points to an array of `int32_t`
FDs that remains valid for the ioctl. The array must name every map the
verified program actually uses, once each; the kernel leases all of them as
one admission. For a provider with one map, `map_count = 0` retains the
existing `map_fd` form. A provider with no maps uses `map_fd = -1`.
The inactive map FD form and seal request flags are ignored.
There is no policy activation step: root seals and publishes directly.
The call-provider descriptor supplies the typed invocation ABI. Compiler
tooling produces package metadata and import bindings; the guest loader uses
the matching kernel BTF. The descriptor carries no package identity or digest
fields.
The 1024-byte descriptor still has reserved wire space at the old metadata
offsets so existing ioctl records keep their layout; admission reads only the
ABI ID, ABI version, context size and program type fields.
The former descriptor flag, code-format and verifier-profile declarations are
also reserved bytes; the actual loaded BPF program type governs dispatch.
Admission status keeps the same ioctl sizes. Former digest and map-rehash
output slots and the synthetic grant ID are reserved and zeroed; program/map
IDs and invocation counters remain available for diagnostics.
An admission FD holder may read those status records without root privilege;
sealing, gate control and publication still require root.

## Kernel dispatch boundary for E3

An object stores its stable handle, not a provider pointer. At the object's
operation boundary, native kernel code fills `struct ebpfos_component_call_frame`
and calls `ebpfos_fops_route_call(handle, role, &frame, &epoch, &provider_id,
&status)` (declared in `include/linux/ebpfos_fops_route.h`). The generic route
looks up the handle's immutable role bundle, acquires an epoch lease, enters
the admitted provider, and releases the lease after the provider returns.
The caller interprets the frame and provider status according to its contract.
E3's pipe file operations use this path; no userspace call is on the live data
path. BPF callers may use `bpf_ebpfos_executor_root_call` for the same root.
Only the `EXPECT_EPOCH` flag bit changes root-call behavior; other bits are
ignored.
This entry runs a sleepable syscall-type provider and its gate may wait. It is
for process/faultable context, not softirq, hard IRQ or NMI. Those contexts
need a separate non-sleepable entry with an IRQ-safe gate and effect surface.
The shared gate now offers `ebpfos_component_gate_try_enter`: it saves IRQ
state and returns immediately when migration has closed the gate. An IRQ
boundary must handle that result as part of its contract, for example by
quiescing the source or retaining an event for replay; silently falling back
to native code could mutate state after export. The generic IRQ call entry
uses this gate; no live object boundary uses it yet.
`ebpfos_executor_root_lease_try_begin` pairs that gate with the per-handle
bundle lookup and holds RCU until `ebpfos_executor_root_lease_end`, keeping a
retired bundle alive through a non-sleepable call. It must be ended in the
same context. A non-sleepable provider uses `BPF_PROG_TYPE_RAW_TRACEPOINT`
with the component flag and a separate 96-byte frame of twelve read-only
`u64` arguments; its `u32` return value is the status. Root can seal and
publish this ABI. A native boundary calls `ebpfos_irq_route_call(handle, role,
&frame, &epoch, &provider_id, &status)` and handles `-EAGAIN` if the gate is
closed. A KVM hrtimer test confirms hard-IRQ entry, `-EAGAIN` during
quiesce, the old epoch working again after resume, and epoch 2 after a
quiesced provider replacement. A V3 candidate import hook returns `-EFAULT`;
resume still routes to V2. A live boundary must preserve events across the
closed gate. The continuous hrtimer oracle queues events on `-EAGAIN` and
drains them after resume: generated and delivered counts match, and both
epochs use their expected provider. This IRQ provider is stateless; the
separate component replacement oracle tests state export/import. A live
object boundary and a context-safe effect set still need testing.

The per-handle gate blocks new leases and drains old calls before export.
Publication atomically swaps just that handle's bundle; abort resumes its old
bundle. Other handles continue independently. For the first Linux-to-component
handoff through a file route, attach the route and quiesce its target FD with
`EBPFOS_FOPS_ROUTE_IOC_QUIESCE` before exporting native state. Publish epoch
0 to 1 while that native gate is closed, switch the route to component with
`EBPFOS_FOPS_ROUTE_IOC_SWITCH`, then resume both gates. On an export, import or
publish fault, resume the native route without switching it. The runtime's
`quiesce` and `resume` callbacks own this two-gate sequence for epoch 0;
`export_state` receives a null old package to identify the native donor.
A real 4-vCPU KVM run exercised this order on live-open `/dev/null`,
`/dev/zero` and `/dev/full` FDs with source-derived providers; each passed
read/write/seek after takeover without new native route entries. A continuous
`/dev/null` writer also survived a failed epoch-0 publication: native entries
resumed after both gates reopened, and stopped increasing after the successful
retry while over 1,000 further writes completed. The run does not observe a
call held inside the native route at the instant quiesce begins.
A separate routed pipe test holds a blocking native read inside the gate
without the wait bridge. In real 4-vCPU KVM, quiesce remained pending while
that read waited, completed after byte A released it, and held a second read
with byte B queued until resume. This is a bounded execution check of drain
and gate closure, not a proof over all scheduling interleavings. The test
also closes the pipe's write route and the epoch-0 root gate, observes one
buffered byte, rejects a first publication with no admitted provider, and
reads that same byte after abort and resume. It tests native state retention
during rollback preparation; no pipe provider is published.

A BTF-derived upstream struct_ops route comparison for mem devices and dummy,
including real KVM feasibility probes and per-call timing, is in
`structops-eval/README.md`.
