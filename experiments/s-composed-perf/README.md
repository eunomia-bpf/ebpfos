# Lane S: composed execution performance

Repository rules: [AGENTS.md](../../AGENTS.md). Architecture:
[design.md](../../docs/design.md). This experiment measures composed calls,
native/compiled path transitions and BusyBox command time in four-vCPU KVM.

## Current split: entry cost and composed breadth

Coordinator reassignment, 2026-10-04: R owns additional interface shapes;
S owns non-verifier object-load/attach exclusions and native fallbacks.
The main oracle is stock-admitted providers actually executing in place of
native functions, with byte-identical BusyBox output in four-vCPU KVM.
R continues the interface-shape work. S now measures each native-to-compiled
boundary stage and removes generic entry overhead, preserving rollback,
drain and native fallback. The good set must retain zero load/attach failures
and zero ordinary native fallbacks. The earlier obsolete performance build
was deleted; current entry work reuses `.build/kernel-s-entry` and its owned
source snapshot. Images and IR remain outside `results/`.

### Reuse the CPU pin supplied by the entry epoch (2026-10-06)

Kernel **`2c61414cb`** removes the redundant preemption pin around native
lease fault/result scopes and context-slot result scopes when their held
non-sleepable RCU epoch already disables preemption. Under
`CONFIG_PREEMPT_RCU`, entry still explicitly disables preemption; the stock
callback retains its migration pin. Both remain through retained steps and
final cleanup. Scopes without a held epoch keep their ordinary pin pair.
No verifier rule, budget, native BTF contract, argument model, pointer authority,
reference transfer, first-fault protocol, exact counter, publication retry,
drain or rollback changes. R/I's
[binding and fault recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and compiler entry format need no changes.

Default native disassembly confirms that successful typed entry now has one
preemption increment, and final exit one decrement, instead of two pairs.
Typed enter/exit shrink **813/244 ->797/206 bytes**, raw64 slot
**1,118 ->1,078**. Borrowed-context text grows **1,050 ->1,159 bytes** through
compiler layout changes; total size is mixed. PREEMPT_RCU disassembly retains
explicit scope preemption and stock callback migration pinning. Call/scope/role
BTF layouts are byte-identical **192/128/88 bytes** across all three images.
Opaque call storage must still be sized from the matching runtime BTF.

Eleven sequential locked **four-vCPU /2-GiB KVM** guests pass with
Linux7.1.8 /LLVM18.1.3. Default #126 and temporary PREEMPT_RCU #1 each pass
**50 positive stock loads /seven expected stock rejections**, borrowed/owned/
NULL returns, omitted store/capture, recapture, wrong channel, first fault,
retained steps, recursion, enabled statistics, drain and stale rollback.
Owned results balance both native task reference counters, including an
old-epoch result held during replacement. Each stock guest passes the existing
**524,288 public /524,280 private** counter cases and three four-worker
**262,144-call** checks. No new fixture or per-function code is introduced.

Every generated-bridge guest has **four composed/exercised diagnostic providers /
17,000 ordinary compiled calls /zero ordinary fallback /zero load-bind failure /
zero mismatch /8,000 intentional closed-unbound fallbacks /zero attach links**.
Each timed backend has **12,976,128 exact entries**. Default candidate scalar/
pointer replacement calls are **51,305,000 +23,848,000 =75,153,000** first and
**52,424,000 +25,254,000 =77,678,000** repeat. PREEMPT_RCU adds
**43,275,000 +20,839,000 =64,114,000**: **216,945,000 exact candidate calls**
with zero fallback, mismatch or remaining active calls. These are bounded
checks, not a proof of every schedule or general effect rollback.

| Complete compiler bridge, HPET ns/call | Control #125 | Candidate #126 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 27.415 | 28.342 | 27.785 | 30.622 |
| Packed aggregate | 55.906 | 58.096 | 56.771 | 55.930 |
| Struct-pointer return | 51.864 | 51.060 | 52.089 | 51.158 |
| Native scalar oracle | 5.846 | 5.597 | 5.820 | 3.718 |
| Native packed oracle | 12.498 | 12.334 | 13.388 | 12.409 |
| Native pointer oracle | 6.287 | 6.919 | 5.935 | 6.402 |

Complete scalar/packed/pointer movements are **+0.927/+2.190/-0.804 ns**
first and **+2.837/-0.841/-0.931 ns** repeat. Scalar bridge cost increases in
both comparisons; packed cost changes direction; pointer ranges overlap.
**A general compiler-bridge speedup is not established.** Absolute large-batch
compiled medians are **35.046/62.506/57.665 ->35.502/64.159/57.485 ns** first
and **35.021/62.906/57.561 ->35.695/62.796/56.926 ns** repeat. Calls still
exceed the historical **13–14 ns** in-program target. Shared host load differs
between builds/guests; the PREEMPT_RCU variant is a correctness check, not a
matched timing control.

| Isolated operation, HPET ns/call | Control | Candidate | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Gate and lease | 9.439 | 8.444 | 10.190 | 9.534 |
| Public acquire plus private release | 11.299 | 11.432 | 10.954 | 11.456 |
| Indirect/direct stock callbacks | 4.339/4.549 | 4.633/6.429 | 4.587/5.022 | 4.242/4.962 |
| Empty step scope | 4.504 | 5.501 | 4.526 | 5.261 |
| JIT entry/body/return | 4.656 | 4.139 | 4.532 | 4.857 |
| Complete global/context native lease | 23.770/38.169 | 22.832/39.677 | 24.116/38.754 | 23.469/38.841 |
| Global/context lease with argument API | 23.269/39.294 | 22.798/38.873 | 23.493/39.066 | 23.050/38.544 |
| Native raw/checked-context slot | 26.047/40.742 | 25.678/35.785 | 25.131/40.371 | 27.968/36.527 |
| Tiny native/linked diagnostic | 6.879/6.192 | 6.613/6.478 | 7.090/5.342 | 6.633/5.740 |

The checked-context slot improves in both comparisons:
**40.742 ->35.785 ns (-4.957 /-12.2%)**, repeat
**40.371 ->36.527 ns (-3.844 /-9.5%)**. Its p10–p90 ranges are separated:
**39.000–41.755 ->34.714–37.068 ns** first and
**38.096–41.328 ->34.778–37.547** repeat. This is the diagnostic checked-context
slot API; the complete compiler bridges above are measured separately.
Global/context typed leases and raw slots show mixed movements. Isolated
accounting remains about11 ns. Stages are **nonadditive**: they do not sum to
full-call attribution. The unchanged empty-scope wrapper also varies; its row
does not time the new epoch-borrowed scope. Jump, argument marshalling and
return are included in full calls, not individually isolated. Every retained
pair, negative slope, raw sub-batch and clock warning remains archived; HPET
stays selected. There are64 sub-batches, paired131,072/262,144 calls, two
warmups and31 retained pairs; no retained pair is filtered.

Requested legacy canonical/default-guest signature-model coverage stays
**985/1,031 /18 missing native FUNCs /28 unsupported nonstruct pointer returns**
(18 void*, nine char*, one pointer to pointer), including **114/142 struct-pointer
returns and all nine eligible integer aggregate returns**. PREEMPT_RCU's guest
has **983 models /20 missing FUNCs /28 unsupported types** because two native
FUNCs disappear with the configuration; its canonical census remains985.
Model coverage is not a new stock-admission or running-function count.

Latest completed matching BusyBox remains the **1,020-root /e8e943776 /
C++5bc8fbae /native recipe5d58047e** round: **839 built /26 stock-admitted,
reloaded, published and bound /23 clean exercised-running /5,296 compiled root
calls /zero accepted reload-bind failure /zero counted native fallback /
identical stdout /divergence -1**. Matching image SHA-256:
`d7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9`,
under `/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`; raw
`results/r-e8e-5bc8-20261006.tar.gz`. M2's distinct **1,012-root /107,384-event /
2d3e88d9f** full round is pending. This S step adds **0 compiled /0 admitted-bound /
0 running**; no BusyBox run on the candidate image is claimed. Root counters
include background/control; private exports, native imports and workload
compiled-call share remain unmeasured. Bounded stdout equality is not general
equivalence.

Raw **`results/s-epoch-pin-20261006.tar.gz`**: **142 files /8,213,675 payload
bytes /1,740,475 compressed bytes**, fully read back and byte-compared.
SHA-256 **`031ac9a943844406571e651f1d8187bac3c889788ef708e10f95fdd57b521c43`**.
Control #125 image:
`b409d8b52eee2daa19e2d292247001314950427d00bfc3ad9281c691c795c350`;
candidate #126:
`26ddc0d6390d2ce48a2309af2c784990860eb9dc7ab76b3641079356a0674efa`;
PREEMPT_RCU #1:
`0af7565906745bd9ebf3c3c03328c07c83a347e3dd96230e1d708b30ba745456`.
The measured image is the owned **b83ecf9fd snapshot plus only this three-file
L1 patch**; the unrelated shared-tree flags descriptor commit is excluded.
Default config, stock verifier/BTF decoder and four provider ELF/seven frozen
C++ pass/BTF/IR hashes match controls. Full logs, build warnings, source patch,
native disassembly, layouts and validation JSON are retained. The active
source/build is reused; temporary PREEMPT_RCU build/tools, comparison images
and expanded raw are removed after archive readback. Large images/IR stay
outside results; no deleted Python product generator is restored or called.
Reproduction uses the existing stock-image, guest-only bridge and stage commands
below; the PREEMPT_RCU variant changes only PREEMPT_LAZY off /PREEMPT on and
uses locked olddefconfig/prepare before its ordinary four-worker build.

### Initialize the bound result scope once (2026-10-06)

Kernel **`b83ecf9fd`** initializes each checked entry's result scope directly
from its immutable role: checked map, per-CPU anchor and stock kptr ownership
class. The CPU is pinned before resolving that anchor, and the per-CPU active
scope is installed only after its metadata is complete. Typed and context
entries no longer initialize an empty channel, install it and overwrite its
fields. The empty-scope wrapper remains for diagnostics and the isolated
scope timing. The existing publication checks still authorize map identity,
exact native pointee and ownership/destructor; no per-call check, verifier
rule, budget or entry format changes.

Native disassembly confirms the channel's redundant clear-then-overwrite
stores disappear. Total code size is mixed: borrowed raw-context slot
**1,126 ->1,050 bytes**, typed enter **807 ->813**, raw slot **1,113 ->1,118**,
typed exit unchanged **244 bytes**. Call/scope/role layouts are byte-identical
**192/128/88 bytes**, checked against the previous image's layouts. The API,
R/I's [binding, native lease and fault recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
epoch selection, retirement retry, stock callbacks, reference transfer,
fault cleanup, retained steps, drain and rollback are unchanged. The recipe
now removes stale fixed-byte wording from the current NULL/caller instructions:
opaque call storage is always sized from the matching runtime BTF.

Nine sequential locked **four-vCPU /2-GiB KVM** guests complete with
Linux7.1.8 /LLVM18.1.3. Candidate **#125** passes **50 positive stock loads /
seven expected stock rejections**, borrowed/owned/NULL pointer returns,
omitted capture/store, recapture, wrong-channel/first-fault, retained steps,
recursion, enabled statistics, drain and stale rollback. Owned cases balance
both native task reference counters, including a held old-epoch result during
replacement. The existing **524,288 public /524,280 private** packed-counter
cases and three four-worker **262,144-call** checks pass. No new fixture or
per-function implementation is introduced.

Each generated-bridge guest has **four composed/exercised diagnostic providers /
17,000 ordinary compiled calls /zero ordinary fallback /zero load-bind failure /
zero mismatch /8,000 intentional closed-unbound fallbacks /zero attach links**.
Each timed backend has **12,976,128 exact entries**. Drain/resume and stale
rollback pass. With128 replacements and two callers per check, candidate
scalar/pointer concurrent replacement calls total
**50,424,000 +23,185,000 =73,609,000** first and
**50,681,000 +22,967,000 =73,648,000** on repeat:
**147,257,000 exact candidate calls**, zero fallback/mismatch/remaining active.
These are bounded checks, not a proof of every schedule or effect rollback.

| Complete compiler bridge, HPET ns/call | Control #124 | Candidate #125 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 27.926 | 27.654 | 28.872 | 27.370 |
| Packed aggregate | 55.802 | 56.953 | 54.484 | 56.781 |
| Struct-pointer return | 53.300 | 50.660 | 52.062 | 50.536 |
| Native scalar oracle | 5.110 | 5.104 | 4.930 | 4.806 |
| Native packed oracle | 13.593 | 12.449 | 13.157 | 12.520 |
| Native pointer oracle | 6.207 | 5.455 | 6.398 | 5.420 |

First compiled movements are **-0.272/+1.151/-2.640 ns**; repeated movements
**-1.502/+2.297/-1.526 ns**. Pointer cost is lower in both comparisons;
packed aggregate cost is higher in both. Repeated pointer p10–p90 overlaps
**49.361–56.344 ->49.006–51.818 ns**, scalar
**26.814–31.342 ->25.214–29.174**, packed
**51.494–56.993 ->54.690–59.156**. A general speedup is not established.
Absolute large-batch compiled medians are **34.870/62.886/60.321 ->
34.725/62.512/56.784 ns** first and **35.115/60.448/58.654 ->
34.980/62.821/57.372 ns** on repeat. The observed initial raw-slot reduction
also fails to repeat. These calls still exceed the historical **13–14 ns**
in-program target; the tiny linked diagnostic below uses a different body.

| Isolated operation, HPET ns/call | Control | Candidate | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Gate and lease | 9.802 | 9.028 | 8.661 | 9.579 |
| Public acquire plus private release | 11.326 | 11.451 | 10.966 | 11.127 |
| Indirect/direct stock callbacks | 3.890/4.691 | 4.241/5.130 | 5.553/6.157 | 5.551/5.348 |
| Empty step scope | 4.257 | 4.822 | 6.336 | 5.028 |
| JIT entry/body/return | 4.646 | 3.963 | 5.230 | 5.158 |
| Complete global/context native lease | 23.340/39.166 | 23.211/39.642 | 23.267/38.439 | 22.982/40.078 |
| Global/context lease with argument API | 23.388/39.725 | 23.626/39.465 | 23.398/39.230 | 23.116/42.447 |
| Native raw/checked-context slot | 26.220/39.373 | 24.027/39.521 | 24.686/38.755 | 25.524/38.475 |
| Tiny native/linked diagnostic | 6.577/3.569 | 6.176/5.432 | 5.613/6.379 | 6.378/5.989 |

These stages are **nonadditive**, not a sum accounting for a full call.
Accounting includes a public out-of-line acquire. The empty scope row does
not isolate the new bound-channel setup. Jump, argument marshalling and return
are included in complete calls, not separately timed. Every retained pair,
negative slope, raw sub-batch and clock warning remains archived; HPET stays
selected. Samples use64 sub-batches, paired131,072/262,144 calls, two warmups
and31 retained pairs. Invocation accounting remains about11 ns.

Guest and canonical signature-model coverage on the requested legacy cohort
stay **985/1,031**: **18 missing native FUNCs /28 unsupported nonstruct pointer
returns** (18 void*, nine char*, one pointer to pointer). This includes
**114/142 struct-pointer returns and nine eligible integer aggregate returns**.
It is model coverage, not a new admission or running-function count.

Latest completed matching BusyBox remains the **1,020-root /e8e943776 /
C++5bc8fbae /native recipe5d58047e** round: **839 built /26 stock-admitted,
reloaded, published and bound /23 clean exercised-running /5,296 compiled
root calls /zero accepted reload-bind failure /zero counted native fallback /
identical stdout /divergence -1**. Matching image SHA-256 is
`d7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9`,
under `/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`; raw
`results/r-e8e-5bc8-20261006.tar.gz`. M2 has now pinned a distinct
**1,012-root /107,384-event /2d3e88d9f** cohort; its full composed round is
pending. This S step adds **0 compiled /0 admitted-bound /0 running**; no
BusyBox run on the candidate image is claimed. Root counters include
background/control; private exports, native imports and workload compiled-call
share are unmeasured. Bounded stdout equality is not general equivalence.

Raw **`results/s-scope-init-20261006.tar.gz`**: **97 files /4,719,476 payload
bytes /1,093,040 compressed bytes**, fully read back and byte-compared.
SHA-256 **`72af4a015b420c0206d7dc2d14864b99ea9a417ccc93e42c914d16c1aec84142`**.
Control **#124** image:
`2910500b52913084322e1d572a2bb00e79b63098a4889b4c7202d60071343c65`;
candidate **#125**:
`b409d8b52eee2daa19e2d292247001314950427d00bfc3ad9281c691c795c350`.
Only the three L1 source changes were copied into the owned matching snapshot.
Config, verifier/BTF decoder hashes, four provider ELFs and seven C++
pass/BTF/IR hashes match controls. Disassembly, layouts, build warnings, full
logs, patch and validation JSON are retained. The one active source/build is
reused; large images/IR stay outside results. Expanded raw and temporary
comparison images are removed after archive verification. Reproduction uses
the existing stock-image, guest-only bridge and stage commands below; no
removed Python product generator is restored or called.

### Smaller fully ordered private exit (2026-10-06)

Kernel **`0b5468d5b`** shares the paired private invocation release and uses
stock **`atomic64_dec_and_test()`**, whose API guarantees full ordering on
all architectures. The unused Boolean is discarded; x86 emits **LOCK DEC**
instead of loading -1 and issuing LOCK XADD for an unused whole-word result.
Typed exit shrinks **252 ->244 bytes**, the raw slot **1,121 ->1,113 bytes**;
typed entry stays 807 bytes. This is a code-size reduction, **not an established
call-cost improvement**. The unordered nonreturning atomic decrement is not
used. This differs from the earlier rejected nonreturning decrement plus
explicit barrier experiment.

A successful private enter owns one active count through all retained steps.
Other paired exits cannot consume that count. Retirement changes the high
retirement bit; subtracting one at positive active count cannot borrow into
the cumulative entry field. The public API keeps its defensive zero-count
check. The candidate does not change acquisition, count limits, retirement
retry, stock recursion/statistics, RCU epochs, pointer authority, fault cleanup,
drain or rollback. This ordering follows the stock atomic API contract; the
bounded KVM checks below do not prove memory ordering or every schedule.

Nine sequential locked **four-vCPU /2-GiB** KVM guests completed with
Linux7.1.8 /LLVM18.1.3. Candidate **#124** passes **50 positive stock loads /
seven expected stock rejections**, borrowed/owned/NULL pointer results,
omitted capture/store, recapture, wrong-channel/first-fault, retained steps,
recursion, enabled statistics, drain and stale rollback. The fixture checks
**524,288 public accounting states** and, using the actual private helper,
**524,280 positive active-count states** across four entry-sequence boundaries
and both retirement states. Each checks the complete resulting packed word;
no live binding is modified. The new private marker comes from the candidate
kernel, after the assertions succeed. Three four-worker **262,144-call**
checks pass with zero remaining active calls or errors.

Each generated-bridge guest has **four composed/exercised diagnostic providers /
17,000 ordinary compiled calls /zero ordinary fallback /zero load-bind failure /
zero mismatch /8,000 intentional closed-unbound fallbacks /zero attach links**.
Each timed backend has **12,976,128 exact entries**. Drain/resume and stale
rollback pass. Candidate concurrent replacement checks, each with 128
replacements and two callers, total **49,387,000 +21,926,000 =71,313,000**
calls first and **50,953,000 +24,127,000 =75,080,000** on repeat:
**146,393,000 exact candidate calls**, zero fallback/mismatch/remaining active.

| Complete compiler bridge, HPET ns/call | Control #123 | Candidate #124 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 27.854 | 32.032 | 28.147 | 27.699 |
| Packed aggregate | 52.657 | 55.374 | 52.342 | 56.050 |
| Struct-pointer return | 51.100 | 51.922 | 50.037 | 52.357 |
| Native scalar oracle | 5.295 | 2.856 | 5.110 | 5.070 |
| Native packed oracle | 12.196 | 12.171 | 12.784 | 12.466 |
| Native pointer oracle | 4.741 | 6.139 | 5.675 | 6.196 |

First compiled movements are **+4.178/+2.717/+0.822 ns**; repeated movements
**-0.448/+3.708/+2.320 ns**. Packed aggregate is slower in both comparisons;
repeated p10–p90 **50.418–55.551 ->53.406–57.787 ns**. Scalar repeated ranges
are **25.993–33.288 ->26.356–30.072**, pointer **38.303–63.808 ->49.527–55.568**.
Absolute large-batch compiled medians are **34.613/59.751/57.542 ->
36.403/62.661/58.831 ns** first and **35.088/60.036/57.738 ->
34.848/61.919/57.988 ns** on repeat. No speedup is established; these calls
still exceed the historical **13–14 ns** in-program target. The tiny linked
diagnostic below uses a different body and is not a new measurement of that
historical target.

| Isolated operation, HPET ns/call | Control | Candidate | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Gate and lease | 10.155 | 9.796 | 9.410 | 9.758 |
| Public acquire plus private release | 10.627 | 11.870 | 11.141 | 11.384 |
| Indirect/direct stock callbacks | 4.502/5.622 | 4.563/5.246 | 4.442/5.774 | 4.696/4.771 |
| Step scope | 5.354 | 5.085 | 4.855 | 4.519 |
| JIT entry/body/return | 4.379 | 4.391 | 4.999 | 4.945 |
| Complete global/context native lease | 23.854/39.592 | 23.070/39.400 | 23.006/39.596 | 23.230/40.388 |
| Global/context lease with argument API | 23.733/38.941 | 22.460/39.110 | 22.244/38.507 | 23.405/39.368 |
| Native raw/checked-context slot | 28.418/40.940 | 26.794/40.596 | 26.576/39.080 | 26.981/38.099 |
| Tiny native/linked diagnostic | 6.243/5.783 | 6.501/5.375 | 6.332/5.210 | 6.683/6.708 |

These stages are **nonadditive**, not a sum accounting for a full call.
Accounting includes its public out-of-line acquire. Jump, argument marshalling
and return are included in complete calls, not separately timed. All retained
pairs, negative slopes, raw sub-batches and clock warnings remain in the
archive. HPET remains selected; samples use 64 sub-batches, paired
131,072/262,144 calls, two warmups and 31 retained pairs. Repeated accounting
p10–p90 **9.301–12.750 ->8.800–13.206 ns** overlaps; eliminating the unused
fetch result has not removed the cost of the locked memory operation.

R/I's [typed-export binding, lease and fault recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
is unchanged. The compiler emits the real C signature, selects an immutable
bound slot, calls its entry under the matching lease and always completes
exit/re-entry; no ftrace or attach link is on that call path. Call/scope/role
sizes stay **192/128/88 bytes**, with unchanged member offsets. Guest and
canonical model coverage stay **985/1,031**: **18 missing native FUNCs /
28 unsupported nonstruct pointer returns** (18 void*, nine char*, one pointer
to pointer). Coverage includes **114/142 struct-pointer returns and nine
eligible integer aggregate returns**. This is signature-model coverage, not
new admission or end-to-end execution.

Latest matching BusyBox is R's completed **1,020-root /e8e943776 /
C++5bc8fbae /native recipe5d58047e** round: **839 built /26 stock-admitted,
reloaded, published and bound /23 exercised and clean running /5,296 compiled
root calls /zero accepted reload-bind failure /zero counted fallback /
identical stdout /divergence -1**. Matching image SHA-256 is
`d7f5ac6dc266dac18220aa35b6faeb1b498530d456d9532e4c146adb699d2da9`,
under `/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`; raw
`results/r-e8e-5bc8-20261006.tar.gz`. M2 adopted that same evidence in
`b62cfe22`. This S runtime step adds **0 compiled /0 admitted-bound /0 running**;
no BusyBox run on the new S candidate image is claimed. Root counts include
background/control calls; private exports, native imports and workload
compiled-call share are unmeasured. Bounded stdout equality is not a general
semantic-equivalence or effect-rollback proof.

Raw **`results/s-private-exit-20261006.tar.gz`**: **95 files /4,692,618 payload
bytes /1,096,325 compressed bytes**, fully read back and byte-compared.
SHA-256 **`5d544d737437e4886f8132706c4cdf61a6ed39a456ac042cb827ff830287d206`**.
Control **#123** image:
`667ee563c544f0d210bdcee58721b0b549857eef956891f061ded87b7764398a`;
candidate **#124**:
`2910500b52913084322e1d572a2bb00e79b63098a4889b4c7202d60071343c65`.
Only the three L1 source changes and the accounting fixture were copied into
the existing owned source/build. Config, stock verifier/BTF decoder hashes,
four provider ELFs and seven C++ pass/BTF/IR hashes match controls. Native
disassembly, layouts, build warnings, full logs, patches and `validation.json`
are retained. One active build is reused; large images/IR stay outside results.
Expanded results and temporary comparison images are removed after archive
verification. The stock-image, guest-only bridge and stage commands below
reproduce the execution; no deleted Python product generator is restored or
called.

### Bind pointer-result ownership at publication (2026-10-06)

Kernel **`2d3e88d9f`** binds the result channel's immutable stock kptr
ownership class alongside its per-CPU storage anchor. Each selected call
copies that fact into its own result scope. Pointer capture and cleanup no
longer follow `map ->record ->field.type` to rediscover it. Map identity,
exact native pointee type, atomic channel consumption and stock destructor
calls remain mandatory. NULL, discarded, faulted and retained results keep
the same transfer/release behavior. The old scope keeps its own classification
through rebind and drain; publication does not mutate live scopes.

The bit uses previous padding: call/scope/role sizes remain **192/128/88 bytes**,
and existing member offsets are unchanged. R/I's
[binding, lease and fault recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and compiler entry format need no change. The native capture path sheds two
dependent metadata loads and one saved register. Typed entry grows
**803 ->807 bytes**; exit remains **252 bytes**. Verification and pointer
authority are unchanged; the selected binding and its RCU epoch keep the
checked map/type/destructor live.

Seven sequential locked four-vCPU/2-GiB KVM guests completed. The candidate
**#123**, LLVM18.1.3/Linux7.1.8, passes the stock borrowed/owned/
NULL pointer, omitted capture/store, recapture, wrong-channel/first-fault,
retained-step, recursion, enabled statistics, drain, rollback and rejection
suite. Owned cases check both native task reference counters, including
an old held call with a live reference during replacement. **524,288**
accounting boundary cases and three four-worker **262,144-call** checks pass.
Model coverage stays **985/1,031 /18 missing FUNCs /28 unsupported nonstruct
pointer returns**, including **114/142 struct-pointer returns and nine eligible
aggregate returns**. This is model coverage, not newly admitted functions.

Each generated-bridge guest has **four composed/exercised diagnostic providers /
17,000 ordinary compiled calls /zero ordinary fallback /zero load-bind failure /
zero mismatch /8,000 intentional closed-unbound fallbacks /zero attach links**.
Each timed backend has **12,976,128 exact entries**. Drain/resume and stale
rollback pass. Candidate scalar/pointer concurrent replacement tests first
total **51,492,000 +23,701,000 =75,193,000 calls**, with exact counts and zero
fallback/mismatch or remaining active call. The repeat adds
**47,723,000 +23,678,000 =71,401,000**, for **146,594,000** exact candidate
concurrent replacement calls.
These bounded checks do not prove every schedule or general effect rollback.

| Complete compiler bridge, HPET ns | Control #122 | Candidate #123 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 28.644 | 27.679 | 27.668 | 27.303 |
| Packed aggregate | 52.895 | 53.101 | 53.077 | 51.729 |
| Struct-pointer return | 51.502 | 52.193 | 51.409 | 51.394 |

First movements are **-0.965/+0.206/+0.691 ns**. Pointer p10–p90 overlaps:
**49.088–54.692 ->49.668–56.725 ns**. The structural metadata removal is
visible in native disassembly, but no speedup is established. The repeat
moves medians **-0.365/-1.348/-0.015 ns**, with broad overlapping ranges;
pointer p10–p90 **48.482–65.898 ->35.523–71.200**, including one retained
negative pair. Its absolute medians are **34.640/59.696/58.088 ->
35.001/59.394/57.328 ns**. Absolute
large-batch medians move **34.960/59.498/57.875 ->34.881/59.494/57.960 ns**.
Reports retain every raw sub-batch, negative pair and clock warning; HPET
remains selected. Compiler bridges still exceed the historical **13–14 ns**
in-program target. The tiny linked diagnostic below uses a different body.

| Isolated operation, HPET ns | Control | Candidate |
| --- | ---: | ---: |
| Gate and lease | 8.651 | 9.429 |
| Public accounting helper | 10.884 | 11.488 |
| Indirect/direct stock callbacks | 4.637/4.952 | 4.015/5.445 |
| Step scope | 5.038 | 5.572 |
| JIT entry/body/return | 4.007 | 4.709 |
| Complete global/context native lease | 24.139/39.438 | 24.173/38.727 |
| Global/context lease with argument API | 23.415/39.615 | 23.697/40.010 |
| Native raw/checked-context slot | 28.708/40.265 | 27.455/40.455 |
| Tiny native/linked diagnostic | 6.394/3.398 | 6.697/5.660 |

These isolated operations are nonadditive. Accounting includes its public
out-of-line helper; pointer capture is included in its full bridge cost,
not isolated in the scalar JIT row. Jump, argument marshalling and return
are included in whole calls, not separately timed.

Latest matching BusyBox remains M2 **`1636463a`**, **1,020 roots /e8e943776 /
5d58047e028a**: **825 built /24 stock-admitted, reloaded and bound /23 exercised /
5,608 compiled calls /zero accepted reload-bind failure /zero counted native
fallback /identical stdout /divergence -1**. The one uncalled accepted root is
`tracefs_d_revalidate`. Evidence is
`results/m2-unified-e8e-5d580-20261006.tar.gz`, matching inputs under
`/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`.
R's separate completed 1,006-root result remains 824/25/23/7,090/0;
its next matching-image round is pending. This S runtime step's
compiled/admitted/running gain is **0/0/0**; no new BusyBox run is claimed.

Raw **`results/s-pointer-kind-20261006.tar.gz`**: **69 files /3,542,943 payload
bytes /759,456 compressed bytes**, fully read back and byte-compared.
SHA-256 **`8e5588420277564b5da445f3ec475765104af67c02594cdf54c6d5ccda189643`**.
Control **#122** image:
`52a76f9084ef3a78aefa7e11e8ffabe6fc80e56269e8a7dbe36ab42c74518177`;
candidate **#123**:
`667ee563c544f0d210bdcee58721b0b549857eef956891f061ded87b7764398a`.
Only these six L1 source changes were applied to the owned matching source
snapshot. Verifier/BTF decoder hashes, provider ELFs, C++ passes and native
BTF/IR are identical across comparisons. Native disassembly, layouts,
configuration, build warnings, complete logs and `validation.json` are retained.
The active build is reused; large images/IR stay outside results and temporary
image copies/expanded results are removed after verification. Reproduction
uses the same stock-image, guest-only bridge and stage commands below.

### Reuse the caller's RCU epoch in stock callbacks (2026-10-06)

Kernel **`442342d8a`** shares the existing stock recursion, run-context
and statistics callback bodies with an entry/exit pair that borrows its
caller's non-sleepable RCU hold. L1 already holds that epoch from selecting
the immutable binding until its final invocation-count decrement. Native
typed leases and context slots now avoid acquiring a second RCU hold.
On non-preemptible RCU, the outer hold already pins the CPU. On
`CONFIG_PREEMPT_RCU`, the new pair retains the stock `migrate_disable/enable`
pair. Per-CPU fault/step scopes retain their separate preemption pin.
Recursion failure, retirement retry and final exit still pair the same
callbacks, including zero-start cleanup. Retained steps keep their binding
and pin until final exit. No verifier rule, budget, pointer authority,
publication ordering, exact counter, drain or rollback condition changes.

R/I's [binding and fault protocol](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and matching-BTF **192-byte** opaque call storage are unchanged. The default
image's ordinary callbacks remain **129/72 bytes**; the borrowed callbacks
are **122/56 bytes**. Typed entry/exit remain **803/252 bytes**. No ftrace or
attach link enters the runtime path. Provider ELFs and C++ passes are unchanged.

Eleven sequential locked four-vCPU/2-GiB guests completed. The default
candidate **#122**, LLVM18.1.3/Linux7.1.8, passes the stock
ownership, borrowed/NULL pointer, fault, retained-step, recursion, enabled
statistics, drain, rollback and rejection suite, **524,288** accounting
boundary cases and three four-worker **262,144-call** checks. Guest and
canonical model coverage remains **985/1,031 /18 missing FUNCs /28 unsupported
nonstruct pointer returns**, including **114/142 struct-pointer returns and
all nine eligible integer aggregate returns**. Coverage describes signatures,
not verifier admissions or newly running BusyBox functions.

A temporary **PREEMPT_RCU** variant also passes the stock and generated-bridge
suites. Its canonical models remain 985; its guest models are **983 /20 missing
FUNCs /28 unsupported types**, because the configuration changes native FUNC
availability. Its scalar/pointer concurrent replacement tests total
**42,202,000 +18,331,000 =60,533,000 exact calls**, with zero fallback,
mismatch or active count. Migration pinning is present in recorded native
disassembly. This is a configuration correctness check, not a timing control.
The first fresh build failed before generating architecture headers; the raw
log retains that failure and the successful build after `make prepare`.
The temporary build and tool directories were removed after testing.

Every generated-bridge guest has **four composed/exercised diagnostic
providers /17,000 ordinary compiled calls /zero ordinary fallback /zero
load-bind failure /zero mismatch /8,000 intentional closed-unbound fallbacks**.
Each timed backend records **12,976,128 exact entries**. Drain/resume and
stale rollback pass. The first default candidate's scalar/pointer concurrent
replacement tests total **48,185,000 +21,550,000 =69,735,000 calls**.
The repeat adds **46,905,000 +23,832,000 =70,737,000**, for **140,472,000**
default-candidate concurrent calls; including the alternate configuration,
candidate replacement checks total **201,005,000**. Every counter agrees.
These bounded executions do not prove all schedules, layouts or effect replay.

| Complete compiler bridge, HPET ns | Control #121 | Candidate #122 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 29.901 | 27.790 | 28.275 | 27.387 |
| Packed aggregate | 55.171 | 53.309 | 55.770 | 53.289 |
| Struct-pointer return | 51.860 | 51.384 | 50.111 | 51.295 |

The first comparison moves medians **-2.111/-1.862/-0.476 ns**, with overlapping
ranges. The repeat moves **-0.888/-2.481/+1.184 ns**. Candidate repeated
p10–p90 is **24.942–31.317 /50.646–55.476 /46.680–55.899 ns**, versus control
**25.954–30.335 /52.561–58.635 /41.821–54.942**; no causal speedup is established.
The pointer median changes direction. Candidate repeated absolute costs are
**35.122/59.559/58.195**, versus **34.928/61.609/57.906 ns**.
All raw estimates, including negative pairs and long pauses, remain
in the reports. Absolute large-batch medians are **34.944/62.447/58.420 ->
35.027/59.785/58.312 ns**, including clock reads. HPET remains selected; raw
kernel clock-watchdog/TSC warnings are retained. Stage tests measure isolated
operations, not an additive breakdown of one call: ordinary indirect
callbacks retain their own RCU hold, while candidate direct callbacks borrow
the enclosing test batch's hold as production L1 does. The public accounting
diagnostic includes an out-of-line helper; jump, marshalling and return are
included in the whole-call measurement, not separately isolated.

| Isolated/default-image operation, HPET ns | Control | Candidate | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Gate and lease | 9.464 | 9.324 | 9.965 | 9.601 |
| Public accounting helper | 11.117 | 11.474 | 11.563 | 11.365 |
| Indirect stock callbacks, own RCU | 5.111 | 4.676 | 4.495 | 4.799 |
| Direct callbacks, candidate borrows RCU | 4.661 | 4.248 | 4.363 | 6.156 |
| Step scope | 6.092 | 4.468 | 4.451 | 5.376 |
| JIT entry/body/return | 4.593 | 5.518 | 4.287 | 4.490 |
| Complete global native lease | 24.700 | 24.005 | 24.212 | 23.931 |
| Complete checked-context native lease | 42.270 | 50.073 | 39.942 | 38.980 |
| Global lease with argument API | 24.755 | 25.455 | 23.929 | 24.133 |
| Context lease with argument API | 41.408 | 45.514 | 39.825 | 39.085 |
| Native raw-context slot | 26.708 | 31.491 | 29.024 | 27.802 |
| Native checked-context slot | 40.297 | 39.455 | 39.596 | 39.298 |
| Tiny native diagnostic | 6.007 | 7.329 | 6.357 | 6.294 |
| Tiny linked diagnostic | 6.193 | 5.879 | 6.332 | 5.922 |

The first candidate stages have severe noise, including context-lease
p10–p90 **4.752–118.928** and direct-callback **-16.870–11.141 ns**; that prompted
the one repeated comparison. Its direct-callback estimate still overlaps
the control (**0.799–8.600 vs1.792–7.963 ns**). The structural nested-RCU
removal is verified, but its isolated cost reduction is not established.
Complete compiler bridges remain above the historical **13–14 ns** in-program
target. The tiny linked diagnostic uses a different body and is not that target.

The latest completed matching BusyBox round is M2 **`1636463a`**, cohort
**1,020 functions /108,149 events**, image **`e8e943776`**, frozen C++ recipe
**`5d58047e028a`**: **825 built /24 stock-admitted, reloaded, published and
bound /23 exercised /5,608 compiled calls /zero accepted reload-bind failure /
zero counted native fallback /identical stdout /divergence -1**. The one
unexercised accepted function is `tracefs_d_revalidate`. Raw evidence:
`results/m2-unified-e8e-5d580-20261006.tar.gz`, matching inputs under
`/workspaces/canonical/20261006-e8e943776/unified-5d58047e/`.
R's separately completed 1,006-root round remains **824/25/23/7,090/0**;
the cohorts must not be mixed. This S runtime step's BusyBox
compiled/admitted/running gain is **0/0/0**; no new BusyBox round is claimed.

Raw: **`results/s-borrowed-callback-20261006.tar.gz`**, **104 files /
5,959,983 payload bytes /1,297,702 compressed bytes**, fully read back and
compared byte-for-byte before removing expanded results. SHA-256:
**`b43d7a5f18320d231659030392022c96ed201783ccc23b4963818e04be8f7eec`**.
Control **#121** image SHA-256:
`ecaf3ef011b88ce8915b8487fe4cde8a24e1898ca9625b0285c1ec4e91ad93ae`;
candidate **#122**:
`52a76f9084ef3a78aefa7e11e8ffabe6fc80e56269e8a7dbe36ab42c74518177`;
PREEMPT_RCU check **#1**:
`201302136d93e1d9bc1653ca560580a238c16899f2107445e1b8e9f958b8c4ad`.
Control and candidate use the same owned source snapshot, stock verifier and
BTF decoder hashes, unchanged provider ELFs/C++ passes and native BTF/IR;
`validation.json` checks these comparisons and all eleven exit/counter records.
Only the four runtime source changes and the diagnostic callback selection
were applied to the snapshot. Large images and IR remain outside results.

Reproduce on the cached matching image:

```sh
sh experiments/s-composed-perf/run-slot-image-kvm.sh results/<stock-run>
S_BRIDGE_GUEST_ONLY=1 sh experiments/s-composed-perf/run-bridge-kvm.sh .build/s-entry-src .build/kernel-s-entry results/<bridge-run>
sh experiments/s-composed-perf/run-slot-timing.sh results/<stage-run>
```

### Bound role selection for multi-entry components (2026-10-06)

Kernel **`cd8f2498f`** uses the existing publication-time unsigned role sort
for binary lookup in native typed entry, native/context entry and public RCU
leases. The first-role path stays short. A 64-role component's middle/last
entries previously scanned 33/64 roles; they now examine 2/7 including the
first-role check. No new cache, policy, signature, verifier rule or budget is
introduced. Every selected role still receives the same native prototype,
NULL permission, recursion, epoch/count and retirement-retry checks. Drain,
rollback and fault/result transfer remain unchanged.

The opaque compiler-facing call layout stays byte-identical at **192 bytes**,
and immutable roles at **88 bytes**. Typed entry grows **780 ->803 bytes**,
context slot **1,016 ->1,039**, public borrowed lease **176 ->229**; typed exit
stays **252 bytes**. The [R/I binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and `.BTF_ids` protocol are unchanged; no entry-format migration is needed.

**Eight sequential locked four-vCPU/2-GiB KVM guests, LLVM18.1.3/Linux7.1.8:**
the candidate **#121** passes the stock ownership, borrowed/NULL pointer,
fault, retained-step, recursion, statistics, drain, rollback and rejection
suite, 524,288 accounting boundary cases and three four-worker 262,144-call
checks. Guest/canonical coverage remains **985/1,031 models /18 missing FUNCs /
28 unsupported nonstruct pointer returns**, including **114/142 struct-pointer
returns and nine eligible integer aggregate returns**. These are signature
models, not newly admitted or running BusyBox functions.

The new end-to-end fixture publishes **1/2/3/4/8/16/32/64-role bundles** in
reverse key order, with unsigned high keys through `UINT64_MAX`. It invokes
every entry and checks every binding's exact count: identical bodies cannot
hide selecting the wrong role. Missing keys execute no BPF. Replacing 64 roles
with 63 changes the selected bindings, leaves retired counts unchanged and
rejects the removed role. Each guest passes **103,809,410 exact calls /386
entry checks /50 missing-role checks /zero error or remaining active count**.
Two candidate guests total **207,618,820 calls /772 checks /100 missing cases**.
These bounded tests do not prove all possible schedules or layouts.

| Complete native typed lease, HPET ns | Control #120 | Candidate #121 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Single role | 23.911 | 24.047 | 24.071 | 24.477 |
| 64 roles, first | 23.582 | 24.052 | 23.832 | 24.170 |
| 64 roles, middle | 44.928 | 27.814 | 44.819 | 25.603 |
| 64 roles, last | 64.418 | 32.320 | 65.280 | 31.780 |

The repeated comparison moves middle/last medians **-19.216/-33.500 ns**;
candidate p10–p90 **22.946–28.709 /28.199–33.697**, versus control
**33.275–56.769 /54.421–82.213 ns**. Both comparisons reduce the measured
multi-role cost. Single-role movement is **+0.406 ns**, with overlapping
ranges; no single-role gain is established. The corresponding context-slot
middle/last repeated medians move **41.089/63.523 ->23.311/28.477 ns**.

All 64 raw sub-batches per sample, both 131,072/262,144-call batch sizes and
all 31 post-warmup pairs are retained. The report checks raw sums, complete
pairs and exact counts, without filtering negative estimates. HPET stays
selected; clock-watchdog/TSC-skew warnings remain in the completed logs.
The diagnostic invokes the real kernel lease and stock JIT; compiler bridge
counters are measured separately below. Reproduce on the cached matching image:

```sh
S_SLOT_RUN_MODE=--roles sh experiments/s-composed-perf/run-slot-image-kvm.sh results/<run>
```

The unchanged C++ passes and provider ELFs also pass the generated-bridge
guest: **four composed/exercised diagnostic providers /17,000 ordinary
compiled calls /zero ordinary fallback /zero load-bind failure /zero mismatch**,
plus 8,000 intentional closed/unbound fallbacks. Each timed backend has
12,976,128 exact entries. The candidate's two-caller/128-replacement scalar
and pointer checks total **49,952,000 +22,956,000 =72,908,000 calls**, with exact
accounting, zero fallback/mismatch and no active calls afterward. Control has
76,232,000 corresponding calls. Drain/resume and stale rollback pass; no
attach links or ftrace are used on entry.

Complete compiler-generated scalar/packed/pointer bridge medians are
**27.436/53.850/50.435 ns**, versus **28.417/56.531/53.317 ns** on control:
movement **-0.981/-2.681/-2.882 ns**, but broad overlapping ranges and negative
estimates establish no single-role speedup. Candidate absolute large-batch
medians including clock reads are **35.876/60.379/60.116 ns**, versus
**36.978/62.892/58.482 ns**. This separates a measured multi-entry selection
improvement from uncertain whole-bridge changes.

Same-image nonadditive stages: gate/lease **8.980**, public accounting
**11.122**, indirect/direct callbacks **4.529/4.216**, step scope **5.085**,
JIT body **4.093 ns**. Public accounting includes its out-of-line helper,
not isolated inlined acquisition. Native global/context leases are
**25.362/39.356 ns**. Jump, argument marshalling and return are included in
complete calls, not separately isolated. Tiny native/linked controls measure
**6.413/6.487 ns**, using a different body from the historical 13–14-ns control;
the historical boundary target remains unmet.

**R/I handoff:** kernel pushed; native lease/fault APIs, full-signature
marshalling, typed-kptr result authority, matching-BTF storage and the binding
recipe are unchanged. Latest completed [R BusyBox round](../../runtime/STATUS.md)
is still **824 built /25 stock-admitted and bound /23 exercised /7,090 compiled
calls /zero accepted reload-bind failure /zero counted native fallback /
identical stdout**, on 1,006 roots/kernel6531fb1b5, frozen C++625204a4.
This S step moves BusyBox compiled/admitted/running counts by **0/0/0**;
no new S BusyBox execution is claimed. The new 1,020-root/e8e943776 matching
round remains pending and must not inherit these old-image execution counts.

Raw `results/s-role-lookup-20261006.tar.gz`: **67 byte-verified files /
4,324,193 payload bytes /912,831 compressed bytes**, SHA-256
`c3c1dbfc03b3cf44ea797423a572613e8f8bcc11627f57a5c1c881f767154282`.
Candidate image SHA-256
`ecaf3ef011b88ce8915b8487fe4cde8a24e1898ca9625b0285c1ec4e91ad93ae`;
control image
`8d143af26ac645da94d6dfcf8614f205172da855e977105da9574b6d56d38b1a`.
Stock verifier/BTF decoder sources unchanged. One reused kernel source/build
variant, two locked four-worker builds/LTO links. Completed raw files were
read back byte-for-byte before compression cleanup; temporary control images
were deleted. Large images and IR stay outside results.

### Bind the native prototype before publication (2026-10-06)

Kernel **`0b29d4b46`** moves the immutable BTF namespace/FUNC lookup from
every native typed invocation into publication. The role stores the native
FUNC ID only when its verified program belongs to the vmlinux namespace;
zero means this API cannot enter it. Calls still compare the caller's actual
native FUNC ID before acquiring a count or executing BPF. Retirement retries
select the new immutable role and repeat that check. Module numeric IDs cannot
alias vmlinux IDs; the explicit-BTF context-entry API remains separate.

This binds an existing contract check rather than adding a new policy or
weakening proof. The loaded program's attach BTF/ID are set at load and stay
immutable. Disassembly confirms that typed entry no longer calls the BTF
getter or walks program/aux pointers to inspect the native prototype. Its code
shrinks **797 -> 780 bytes**. The new four-byte field uses existing padding:
roles stay **88 bytes**, with every pre-existing field at the same offset;
the opaque native call layout stays byte-identical at **192 bytes**.

**Real four-vCPU/2-GiB locked KVM:** candidate image **#119** passes the stock
ownership, borrowed/NULL pointer, explicit fault, retained-step, recursion,
statistics, drain, rollback and entry-rejection suite. A wrong native target
still executes no BPF instruction and advances no invocation count. The
524,288 accounting boundary cases and three four-worker 262,144-call checks
pass. Guest/canonical censuses remain **985/1,031 models /18 missing FUNCs /
28 unsupported nonstruct pointer returns**, including **114/142 struct-pointer
returns and all nine eligible integer aggregate returns**. These are models,
not newly admitted or executed BusyBox functions. Modules are disabled in this
image; no module execution check is claimed.

The provider ELFs, C++ passes and input ABI hashes are identical across both
images. Each of two candidate bridge guests has **four composed/exercised
providers /17,000 ordinary compiled calls /zero ordinary fallback /zero
load-bind failure /zero mismatch**, and 8,000 intentional closed/unbound
fallbacks. Each timed backend has exactly 12,976,128 entries per guest.
Concurrent rebind checks total **73,996,000 +72,721,000 =146,717,000 calls**
with exact counts, zero fallback/mismatch and zero active calls afterward.
Drain/resume and stale rollback pass; no attach links or ftrace are used.

| Complete compiled call, HPET ns | Control #118 | Candidate #119 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 28.314 | 27.742 | 28.332 | 28.513 |
| Packed aggregate | 53.841 | 55.083 | 53.229 | 53.388 |
| Pointer | 52.621 | 52.701 | 51.827 | 51.935 |

The repeated comparison moves medians **+0.181/+0.159/+0.108 ns**; **no
per-call gain is established**. Candidate repeat p10–p90 ranges are
**26.819–32.687 /49.623–73.909 /50.107–54.996 ns**, versus control repeat
**26.305–31.083 /49.635–57.109 /50.217–54.734 ns**. Absolute large-batch
medians including clock reads are **35.359/60.305/58.581 ns**, versus
**35.420/59.781/59.014 ns**. Matching native-oracle slopes are
**5.773/12.394/6.401 ns**. Both complete comparisons, all raw sub-batches,
negative estimates and clock-watchdog/TSC warnings remain in the archive.
HPET is selected at both ends; no pair is filtered.

Same-image nonadditive stages: gate/lease **9.118**, public accounting helper
**11.339**, indirect/direct callbacks **3.662/4.561**, step scope **4.649**,
JIT body **5.044 ns**. The public accounting diagnostic includes its unchanged
out-of-line helper, rather than isolating typed entry's inlined acquisition.
Native global/context leases are **23.488/38.771 ns**. Jump, native argument
marshalling and return remain included in complete calls, not independently
isolated. Tiny native/linked controls are **5.844/6.778 ns**, with a different
body from the historical 13–14-ns control; the boundary target is not achieved.

**R/I handoff:** kernel pushed; the [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
compiler entry format, native lease/fault services, matching-BTF call storage,
NULL permissions, typed-kptr transfer, epochs, drain and rollback are unchanged.
The bridge still passes its final `.BTF_ids` native FUNC ID; the kernel binds
the corresponding prototype before making the role visible. Latest completed
[R BusyBox round](../../runtime/STATUS.md), frozen C++ **625204a4**, kernel
**6531fb1b5** /1,006 roots, has **824 built /25 stock-admitted and bound /
23 exercised /7,090 compiled calls /zero accepted reload-bind failures /zero
counted native fallbacks /identical stdout**. R published it during this S
step (`53f75d42`, raw `results/r-landed-6531-20261006.tar.gz`): its combined
compiler/provider changes moved **+32 compiled /+1 admitted /+2 exercised**
against its matching control. Those are R's measured gains. This S step's
compiled/admitted/exercised gain is **0/0/0**; no new S BusyBox round is claimed.
M2's new 1,020-function/e8e943776 pin still needs its own matching composed round.

Raw `results/s-bound-prototype-20261006.tar.gz`: **62 byte-verified files /
2,900,958 payload bytes /584,203 compressed bytes**, SHA-256
`047c2445ccd8e702205ba898b0eb17359ca9577fec56265624b42e80e836abfe`.
Candidate image SHA-256
`92c87a4ddf5961a7b5ba3d82b8474c6716f624619893ab4496db764d41b030e2`.
LLVM 18.1.3; stock verifier/BTF decoder sources unchanged. One reused source/
build variant, one locked four-worker kernel/LTO link, six sequential locked
guests at 2 GiB. Completed raw directories were byte-verified and compressed;
the temporary control image was removed. Images and IR stay outside results.

### Inline accounting acquisition in direct entries (2026-10-06)

Kernel **`fa4d59ef2`** removes the out-of-line accounting call from both the
native typed lease and native-context slot entry. A private inline helper
shares the existing packed-state CAS with the public API. These two paths
already selected a non-NULL binding under RCU; the public API retains its
NULL check. The atomic operation, full ordering, overflow/retirement checks,
publication-collision retry, counts, drain and rollback are unchanged.
Disassembly confirms the typed path contains the CAS rather than a call to
the accounting helper. Its code grows **740 -> 797 bytes**; the public helper
stays **77 bytes**. No verifier, signature, storage or publication ABI changes.

**Real four-vCPU/2-GiB locked KVM, same providers and C++ passes:** candidate
image **#118** passes the complete stock lifecycle suite: ownership, borrowed/
NULL pointers, faults, retained steps, recursion, statistics, drain, rollback,
entry rejection, 524,288 accounting boundary cases and three four-worker
262,144-call checks. Guest and original canonical model censuses remain
**985/1,031**, with 18 missing FUNCs and 28 unsupported nonstruct pointer
returns; this includes **114/142 struct-pointer returns and all nine eligible
integer aggregate returns**. These are model counts, not BusyBox admissions.

Both candidate bridge guests retain **four composed/exercised providers /
17,000 ordinary compiled calls each /zero ordinary fallback /zero load-bind
failure /zero mismatch**, plus 8,000 intentional closed/unbound fallbacks each.
Each timed backend has exactly 12,976,128 entries per guest. The two concurrent
rebind checks total **67,476,000 +68,680,000 =136,156,000 calls** with exact
accounting, zero fallback/mismatch and zero remaining active calls. Drain/
resume and stale rollback pass. There are zero attach links and no ftrace on
the path. Seven host timing-log diagnostics also pass.

| Whole compiled call, HPET ns | Control #117 | Candidate #118 | Control repeat | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 29.417 | 28.356 | 28.539 | 27.609 |
| Packed aggregate | 55.091 | 52.900 | 55.852 | 52.675 |
| Pointer | 54.544 | 52.866 | 55.552 | 53.141 |

The final comparison moves these medians **-0.930/-3.177/-2.411 ns**. Candidate
repeat p10–p90 ranges are **25.762–29.074 /50.433–56.225 /51.122–57.639 ns**;
control repeat ranges are **26.487–31.462 /53.273–57.959 /52.893–57.519 ns**.
Absolute 262,144-call batch medians, including clock reads, are
**34.909/59.297/59.981 ns**, versus **35.497/61.920/61.451 ns** on the repeated
control. Matching native-oracle slopes are **6.038/12.279/6.713 ns**. Both
comparisons have lower candidate whole-call medians, but ranges overlap:
this is an observed reduction, not an established causal speedup. All raw
samples, negative estimates and clock-watchdog/TSC warnings are retained;
HPET stays selected at both ends of every timed guest. No pair is filtered.

Same-image nonadditive stages: gate/lease **9.574**, public accounting helper
**11.285**, indirect/direct callbacks **3.937/4.747**, step scope **4.969**, JIT
body **3.963 ns**. The accounting diagnostic still calls the unchanged public
helper; it does not separately measure the newly inlined acquisition.
Native global/context leases measure **23.844/40.147 ns**, versus control
**26.212/42.581 ns**. Jump, argument marshalling and return are included in
complete calls, not separately isolated. Tiny native/linked controls are
**6.246/6.078 ns**, with a different body from the historical 13–14-ns control;
the complete boundary still exceeds that historical target.

**R/I handoff:** kernel pushed; [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
compiler entry format, native lease/fault services, matching-BTF **192-byte**
storage, epochs and typed-kptr result transfer are unchanged. Latest completed
[R BusyBox round](../../runtime/STATUS.md), frozen recipe **db39f5fc** on matching
kernel **6531fb1b5** /1,006 roots, remains **792 built /24 stock-admitted and
bound /21 exercised /6,778 compiled calls /zero accepted reload-bind failures /
zero counted native fallbacks /identical stdout**. This S step moves its
compiled/admitted/exercised counts by **0/0/0**; no new BusyBox run is claimed.
R's next matching round is separate from these four diagnostic providers.

Raw `results/s-inline-accounting-20261006.tar.gz`: **68 byte-verified files /
3,461,783 payload bytes /736,756 compressed bytes**, SHA-256
`5b5963c5c91cfc719a774451fa6b8f07934ee02678d7917294598551c071c338`.
Candidate image SHA-256
`a3374070eb30a4bd0c2b0f8f7ebde6c8e1b6d5bc52c09b46a391902cc8771700`.
LLVM 18.1.3, unchanged stock verifier/BTF decoder sources. One source/build
variant, one locked four-worker kernel/LTO link and seven sequential locked
guests at 2 GiB. Completed raw directories were compressed and byte-checked
before removal; the temporary control image was deleted. Images/IR stay in
the reused build cache, outside `results/`.

### Reject native record alignment that BTF cannot determine (2026-10-06)

Kernel **`6705e546f`** fixes two observed native ABI ambiguities in model
construction. BTF omits explicit record alignment. A packed outer record
containing eight bytes at offset one has identical BTF whether the inner
record has alignment one or eight. The normal LLVM native frontend passes
the first in integer registers and the second in memory; their returns use
registers versus a hidden result pointer. The preceding model accepted both
as integer-register layouts. Separately, a 16-byte aggregate following a
scalar stack argument has identical BTF with alignment eight or sixteen,
but the latter inserts padding that the contiguous-slot marshaller omitted.

The generic guard bounds possible record alignment by the largest power of
two dividing its size. It rejects nested placements whose classification
depends on that absent attribute, unless ordinary unaligned fields already
establish MEMORY independently. It also tracks the native six integer
registers and stack cursor, rejecting stack padding that depends on omitted
alignment. Safe aligned/compact records and definite MEMORY arguments remain
accepted. This is a conservative exclusion: some valid C layouts sharing the
ambiguous BTF are also rejected. There is no per-function rule, per-call check,
verifier analysis/budget change or pointer-to-scalar authority conversion.

**Observed regression and real four-vCPU/2-GiB KVM:** the structured LLVM/
libbpf oracle confirms five pairs of identical BTF layouts with different
native ABIs or stack alignments. Three old-image diagnostic attempts are
retained; the complete control records all twelve new models as accepted
before failing the ambiguity assertion. No unsafe signature is invoked.
Candidate image **#117** rejects the six ambiguous new models with EOPNOTSUPP
and accepts six safe/definite-memory cases. The nine existing bitfield models
and the bounded depth walk also pass. These are model checks, not new compiled
or executing BusyBox functions; the C fixtures are host data, not product stubs.

The stock ownership, borrowed/NULL pointer, fault, retained-step, recursion,
stats, drain, rollback and entry-rejection suite passes, including 524,288
accounting boundary cases and three four-worker 262,144-call checks. Both guest
and original canonical censuses stay **985/1,031 accepted /18 missing FUNCs /
28 unsupported nonstruct pointer returns**. Coverage includes **114/142
struct-pointer returns and all nine eligible integer aggregate returns**;
none of the newly excluded ambiguous layouts occurs in this pinned cohort.

The LLVM bridge guest retains **four bound/exercised providers /17,000 ordinary
compiled calls /zero ordinary fallback /zero load-attach failure /zero mismatch**,
plus 8,000 intentional closed/unbound fallbacks. Each timed backend has exactly
12,976,128 entries. Two callers per scalar/pointer path perform 128 replacements:
**46,328,000 +21,867,000 =68,195,000 calls**, all compiled with exact accounting
and zero fallback/mismatch/active calls. Drain/resume and stale rollback pass;
there are zero attach links and no ftrace on the entry path.

| Complete compiled call, HPET ns | Prior #116, 64 batches | Candidate #117 | Observed movement |
| --- | ---: | ---: | ---: |
| Scalar | 31.974 | 29.369 | -2.605 |
| Packed aggregate | 58.431 | 56.201 | -2.230 |
| Pointer | 55.620 | 56.566 | +0.946 |

Candidate p10–p90 ranges are **25.536–33.348 /28.023–59.348 /53.627–83.039 ns**.
Absolute batch medians, including repeated clock reads, are
**35.936/62.480/62.261 ns**. Matching native-oracle slopes are
**5.742/12.519/6.877 ns**. The distributions overlap the prior samples:
**no speedup is established**, and the guard runs only at model/publication
time. HPET stays selected at both ends; negative control/stage estimates and
clock-watchdog timeouts are retained. No measurement pair is filtered.

Same-image nonadditive stage slopes: gate/lease **9.527**, accounting **11.542**,
indirect/direct callbacks **4.077/4.623**, step scope **4.672**, JIT body
**4.196 ns**. Global/context native lease slopes are **28.391/40.671 ns**.
Call-site jump, native argument marshalling and return remain included in
complete calls but not individually isolated. Tiny native/linked controls are
**6.032/5.028 ns**, with a different body from the historical 13–14-ns control.
The raw archive retains all ranges and absolute estimates.

**R/I handoff:** kernel pushed; [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
compiler typed-entry format, native lease/fault services, matching-BTF 192-byte
storage, epochs/drain/rollback and typed-kptr transfer are unchanged. Current
completed [M2 round](../m2-busybox-set/STATUS.md), recipe **8e9a023f** on the
matching 1,006-root image, has **790 built /22 admitted and bound /21 exercised /
3,378 compiled calls /zero accepted load-bind failures /zero counted fallbacks /
identical stdout**. Main-metric movement is **zero**; no new BusyBox guest or
extra pointer-return admission is claimed for this model fix.

Raw `results/s-record-alignment-20261006.tar.gz`: **48 byte-verified files /
1,778,208 payload bytes /332,975 compressed bytes**, SHA-256
`999d7e3fc6af0713f080ae5b8a56399552ebec8fe472f6ecb3b217667b7ff70b`.
Image SHA-256
`a8c870c92dfa6aa9d51bd3c1de8df3f4c935cb718e917ef50c1b2484bd1aa36e`.
LLVM 18.1.3; the stock verifier/BTF decoder hashes remain those recorded for
the preceding S image. One source/build variant, one locked kernel/LTO link
with four workers, six sequential locked guests at 2 GiB. Completed S results
are compressed; images and IR stay outside `results/`.

### Retain longer HPET samples and their raw durations (2026-10-06)

The diagnostic drivers now collect **64 rather than eight** checked sub-batches
per sample, pairing 131,072/262,144 calls. Each ioctl still holds CPU pinning
for only 2,048/4,096 calls; there is no longer nonpreemptible kernel batch.
All durations are emitted after sampling, packed in one record per sample.
The reporters read both recorded formats, check the raw-duration sums, derive
expected invocation counts from batch sizes, and show absolute cost ranges
and negative slope counts. Seven host tests cover old/new formats, missing or
duplicated raw durations, changed sums and incomplete pairs. Reprocessing the
recorded eight-batch evidence reproduces its medians. Python reads logs only.

**No kernel, compiler entry, provider or verifier change:** all three real
four-vCPU/2-GiB guests use the published **`e8e943776`**, image #116, SHA-256
`87570aa2eecae2ef414a6caea73f7ca61e8e1d3e2caf0b9c003b1ebf4ac65425`.
One preliminary bridge guest used individual raw-duration records; the final
bridge and stage guests use the compact format. Every guest exits zero and
keeps HPET selected at both ends. Each console retains a clock-watchdog remote
read timeout. Two warmups and all 31 measurement pairs stay in the raw logs;
no negative estimate or slow sample is filtered.

| Complete compiled call, paired HPET ns | Recorded eight-batch repeat | Preliminary 64-batch | Final 64-batch |
| --- | ---: | ---: | ---: |
| Scalar bridge | 30.410 | 35.176 | 31.974 |
| Packed aggregate bridge | 131.724 | 59.391 | 58.431 |
| Pointer bridge | 63.375 | 56.489 | 55.620 |

Observed final movements are **+1.564/-73.293/-7.755 ns**. These are sampling
changes on unchanged runtime code, **not speedups**. Final p10–p90 ranges are
**15.006–60.887 /24.661–133.645 /38.579–116.094 ns**, with **2/1/0 negative
pairs**. The corresponding recorded ranges were 12.943–250.435 /
-83.416–330.403 /26.768–252.521 ns: all three ranges narrow, but considerable
noise remains. Final absolute 262,144-call medians, including repeated batch
clock reads, are **38.319/76.474/63.370 ns**, p10–p90
35.663–54.274 /62.576–110.371 /60.642–93.377 ns. Final matching native-oracle
slopes are **5.772/10.803/5.765 ns**. There is no reliable comparison to the
historical 13–14-ns in-program call, whose body differs from these controls.

| Same-image isolated stage | Paired HPET ns | p10–p90 ns |
| --- | ---: | ---: |
| Gate and epoch lease | 10.601 | -16.732–46.235 |
| Invocation accounting | 12.719 | -18.096–50.217 |
| Stock callbacks, indirect /direct | 5.308 /4.112 | -21.580–31.038 /-20.791–13.882 |
| Step scope | 5.873 | 2.642–45.464 |
| JIT body | 4.067 | -19.360–29.455 |

These pairs are nonadditive diagnostics. Call-site jump, native argument
marshalling and return are included in complete calls but remain unisolated.
Global/context native lease slopes are **30.148/40.939 ns**; tiny native/linked
controls are **7.363/4.802 ns**. The accounting range narrows from
-180.785–161.308 to -18.096–50.217 ns; it still has five negative pairs.
The new raw records permit inspecting those pauses without reconstructing
source, IR or a timing estimate from filtered samples.

Both bridge guests retain **four bound and exercised diagnostic providers /
17,000 ordinary compiled calls /zero ordinary fallback /zero load-attach
failure /zero mismatch**, with 8,000 intentional closed/unbound fallbacks.
Each of the three timed backends accounts exactly **12,976,128 entries**.
Two callers per scalar/pointer path perform 128 replacements: preliminary
**45,623,000 +22,098,000**, final **45,383,000 +20,269,000 calls**, all compiled
with exact counts and zero fallback/mismatch/active calls. Drain/resume and
stale rollback pass. The stage guest verifies 12,976,128 entries per native
slot and 25,952,256 per global/context two-API pair, with zero active calls.

**R/I:** the [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
native lease/fault API, stock typed-pointer channel and matching-BTF 192-byte
storage are already published and unchanged. Original-cohort coverage remains
the latest measured **985/1,031 models**, including **114/142 struct-pointer
returns and nine eligible integer aggregate returns**. Eighteen missing FUNCs
and 28 nonstruct pointer returns remain unsupported; model coverage is not
admission or execution. Latest completed [BusyBox round](../m2-busybox-set/STATUS.md)
still has **790 built /22 stock-admitted and bound /21 exercised /4,805 compiled
calls /zero accepted load-bind failures /zero counted fallback /identical
stdout**, on the matching 1,006-root cohort. Main-metric movement is **zero**;
there is no new BusyBox guest in this step or claim about the pending reruns.

Raw `results/s-long-batches-20261006.tar.gz`: **31 byte-verified files /
3,280,330 payload bytes /409,417 compressed bytes**, SHA-256
`3828343f016617e2d71d1d64e37af17b95befe05954871bac9a28543484a3dbc`.
LLVM 18.1.3; actual cached compiler/provider identities are retained.
Three sequential guests hold the KVM lock, with no kernel/LTO build and no
new build variant. All completed S results are compressed; images and IR
remain outside `results/`.

### Check packed invocation limits through increment carries (2026-10-06)

Kernel **`e8e943776`** simplifies the largest measured entry stage's packed
accounting guard. The word contains 16 active bits, 47 cumulative-entry bits
and retirement. After rejecting an already retired word, compute the proposed
increment. Active exhaustion makes its low field zero; entry exhaustion carries
into retirement. Reject either before the same fully ordered CAS. The proposed
sum cannot overflow the full word while its old retirement bit is clear.
Limits, error priority, failed-attempt counts and retirement snapshots stay
identical. The native accounting entry shrinks **91 -> 77 bytes**, removing
the full-width cumulative mask load/comparison; no verifier rule or budget
changes and no per-function product code.

**Real four-vCPU /2-GiB KVM, image #116:** the diagnostic calls the actual L1
counter API on a private unpublished binding. It checks all 65,536 active
values at four entry sequences (zero, one, penultimate and maximum), with both
retirement states: **524,288 cases**, unchanged state on rejected entry, paired
exit counts, NULL error and a maximal retirement snapshot. This is a bounded
boundary test, not an exhaustive proof over all 64-bit words. Live providers'
counts and references are untouched by the synthetic boundary cases. The stock
ownership, pointer/NULL, fault, retained-step, recursion, stats, drain, rollback
and entry-rejection suite also passes, plus three four-worker 262,144-call checks.

Control #115, candidate #116 and its repeat each retain **four diagnostic
providers bound and exercised /17,000 ordinary compiled calls /zero ordinary
fallback /zero load-attach failure /zero mismatch**. Eight thousand deliberate
unbound/closed-gate fallbacks per guest match native output. Each scalar/pointer
path performs 128 replacements: control **46,455,000 +22,894,000 calls**;
candidate **46,745,000 +29,478,000**; repeat **55,964,000 +25,774,000**. Counts are
exact, with zero ordinary fallback/mismatch; drain/resume and stale rollback pass.

| Complete call, HPET ns | Control | Candidate | Repeat |
| --- | ---: | ---: | ---: |
| Scalar | 26.755 | 30.117 | 30.410 |
| Packed aggregate | 52.231 | 57.332 | 131.724 |
| Pointer | 54.616 | 54.475 | 63.375 |

Observed candidate movements are **+3.362/+5.101/-0.141 ns**; repeat movements
**+3.655/+79.493/+8.759 ns**. Candidate p10–p90 ranges are
24.244–205.784 /-128.649–150.744 /-135.045–275.369 ns; repeat ranges
12.943–250.435 /-83.416–330.403 /26.768–252.521. No noisy samples are discarded.
Both ends retain HPET, but the wide raw tails make a speed comparison unreliable:
**no causal speedup or approach to the linked cost is established**. The measured
deterministic change is the smaller guard, with verified boundary behavior.
Accounting retains the same two atomic operations in an enter/exit pair.

Same-image nonadditive stage medians are gate/lease **9.313**, accounting
**12.646**, indirect/direct callbacks **6.188/5.903**, scope **5.325**, JIT
**5.823 ns**. Accounting's p10–p90 is **-180.785–161.308 ns**, so its median
cannot establish a regression or speedup against the prior 10.876-ns image.
Global/context native leases are **24.772/51.399 ns**. Whole calls include the
call-site jump, argument marshalling and return; those pieces are not separately
isolated. Tiny native/linked controls are **3.378/2.272 ns**, with a different
body from the historical 13–14 ns linked benchmark. Negative noisy slopes and
clock-watchdog output remain in the evidence.

**R/I:** API, entry format, publication, epoch/drain/rollback and matching-BTF
**192-byte** storage are unchanged. Use the existing [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).
Guest and original canonical model censuses stay **985/1,031**: 18 missing
FUNCs /28 unsupported nonstruct pointer returns, including **114/142
struct-pointer return models and all nine eligible integer aggregate returns**.
This is model coverage, not admission or execution. Main-metric gain is zero.
Latest completed [M2/R round](../m2-busybox-set/STATUS.md) remains **790 built /
22 stock-admitted and bound /21 exercised /4,805 compiled calls /zero accepted
reload-bind failures /zero counted fallback /identical stdout** on 1,006 roots.
The active rerun is unmeasured; this step claims no additional BusyBox guest.

Raw `results/s-counter-bounds-20261006.tar.gz`: **49 byte-verified files /
1,388,625 payload bytes /155,494 compressed bytes**, SHA-256
`1e3b351354d07ffd07c3a79f2515d581406332c0ce9a4f74c6f8e6b28efc627b`.
Image SHA-256
`87570aa2eecae2ef414a6caea73f7ca61e8e1d3e2caf0b9c003b1ebf4ac65425`.
LLVM 18.1.3, with the unchanged owned stock verifier/BTF decoder identities
from the preceding S image. The snapshot excludes newer shared compiler/import
work. One locked kernel/LTO link uses four jobs/linker workers; all five guests
hold the KVM lock and use at most 2 GiB. One S build variant remains; completed
results are compressed and images/IR stay outside `results/`.

### Keep only the owned RCU hold in typed calls (2026-10-06)

Kernel **`431e59a14`** removes redundant private lease state from the native
typed-call path. Typed enter always owns one non-sleepable RCU read-side hold.
Its generic lease record nevertheless repeated the binding pointer and stored
slot, epoch and flags that only the general-purpose release helper used.
Pre-entry failures and final exit now directly release that owned hold;
retained steps keep it. Immutable binding selection, retirement retry under
the slot lock, exact invocation accounting, stock callbacks, CPU pinning,
fault status, pointer transfer, drain and rollback retain their previous rules.
No verifier analysis or budget changes and no per-function product code.

**R/I handoff:** refresh matching runtime BTF before compiling native bridges
on this kernel. All four C++ binding reports read **192 opaque bytes**, versus
224 on the control image: **32 fewer bytes per active call**. Entry signatures,
compiler entry format, publication roles and the exit protocol are unchanged.
There is no C++ pass change. The native typed enter/exit symbols together shrink
**1,060 -> 992 bytes** on the measured images. The [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
also corrects stale prose about native BTF NULL-mask numbering and the checked
context's stock NULL contract.

**Real four-vCPU /2-GiB KVM, control #113 and compact #115:** four providers
bound and exercised on both, **17,000 ordinary compiled calls per guest /zero
ordinary fallback /zero load-attach failure /zero mismatch**. Eight thousand
intentional closed/unbound-gate fallbacks per guest match native output. Drain,
resume and stale rollback pass, plus 128 replacements per scalar/pointer path:
control **43,654,000 +21,856,000 calls**, compact **45,468,000 +22,052,000**, exact
entry counts and zero ordinary fallback/mismatch. The compact image also passes
the stock ownership, borrowed/NULL pointer, fault, retained-step, recursion,
stats, stale-channel and entry-rejection suite and three four-worker
262,144-call checks. Both guest/original canonical model censuses remain
**985/1,031**, with **18 missing FUNCs /28 unsupported nonstruct pointer returns**.
This includes 114/142 struct-pointer return models and all nine eligible integer
aggregate-return models. Coverage is not verifier admission or execution;
ambiguous nested bitfield ABI exclusions outside the cohort remain explicit.

| Complete call, HPET ns | Control | Compact | Observed movement |
| --- | ---: | ---: | ---: |
| Scalar | 31.299 | 31.016 | -0.283 |
| Packed aggregate | 56.785 | 58.481 | +1.696 |
| Pointer | 61.706 | 52.723 | -8.983 |

Compact p10–p90 ranges are **25.715–43.616 /50.543–65.916 /46.310–61.664 ns**.
Paired overhead medians are 26.486/44.589/46.287 ns versus control
24.304/45.577/55.238. Samples overlap and image code layout changes:
**no causal speedup is established**. The deterministic improvement is reduced
private state and code, without removing required accounting or safety checks.
Same-image native global/context leases measure **25.491/42.003 ns**. Isolated,
nonadditive stages are gate/lease **5.361**, accounting **10.876**,
indirect/direct callbacks **5.535/5.196**, scope **8.416**, JIT **5.441 ns**.
Whole calls include call-site jump, argument marshalling and return; these
pieces are not separately isolated. Tiny native/linked controls are 5.296/3.179
ns; their bodies differ from the historical 13–14 ns linked benchmark. Noisy,
including negative, HPET slopes and clock watchdog output are retained.

**Main-metric movement: zero.** Latest completed [M2/R report](../m2-busybox-set/STATUS.md)
remains **790 built /22 stock-admitted and bound /21 exercised /4,805 compiled
calls /zero accepted reload-bind failures /zero counted fallback /identical
stdout** on the matching 1,006-function cohort. This step cites that production
round; it does not claim another BusyBox run or a new admission. The active
M2 rerun remains unmeasured here.

Raw evidence: `results/s-compact-lease-20261006.tar.gz`: **64 byte-verified files /
1,323,102 payload bytes /167,805 compressed bytes**, SHA-256
`04cbc037428a4e53ba9046b6b56489506647b88de80494fd66275a5fb2ffcd38`.
Image SHA-256 `474cf77dcb45de1274a9e243b03040ee21bd33c10acb439e7a7278f3ea6c97dd`;
LLVM 18.1.3, with the same owned verifier/BTF decoder identities as the preceding
S image. The S snapshot excludes newer shared import/compiler work. Two locked
kernel/LTO links use four jobs/linker workers; four locked KVM guests use at most
2 GiB. One S build variant remains; completed results are compressed and images
and IR remain in `.build/`.

### Reject BTF-ambiguous bitfield call conventions (2026-10-06)

Kernel **`14951dce7`** fixes a publication-time ABI error. The native alignment
walk skipped bitfields. A naturally aligned eight-byte bitfield record nested
at byte one of a packed outer record consequently selected integer registers,
although the native frontend passes that argument in memory. The published
#110 guest reproduces **stock BTF accepted /model success /MEMORY flag absent**;
the new regression exits with failure before executing a substituted call.

The C++ diagnostic reads actual Clang IR and libbpf BTF, without source/IR text
matching. It proves that a natural record and its packed counterpart have
**identical BTF layouts but different native argument and return ABIs**.
BTF lacks their packing/alignment distinction. L1 now tracks possible bitfield
container alignment, bounded by the record size. It rejects an ambiguous
INTEGER/MEMORY choice with `EOPNOTSUPP`, retaining compact/aligned bitfields and
arguments whose ordinary unaligned fields already establish MEMORY. Aggregate
returns use the same classification: the integer-register backend cannot accept
a possible hidden result pointer. This is a generic BTF walk, with no function
names or signature-shape list in product code. Ambiguous nested bitfields are
an additional unsupported type outside the pinned cohort; they are not counted
as safely supported merely because their context fits. Native bitfield-return
ABI divergence is a host observation; the old guest reproducer is the argument
case, not a claimed executed return failure.

**R/I handoff:** rebuild the native image on `14951dce7` or later. The full native
lease/fault API, 224-byte matching-BTF storage, entry format, publication epochs,
drain and rollback are unchanged. The [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
already describes compiler typed exports. No compiler rebuild is required for
this kernel-only product change; earlier NULL-mask/compiler fixes remain needed.
Unsupported ABI classification happens before entering the JIT, never through
ftrace or per-call conversion. No verifier analysis or budget changes, and no
pointer authority is converted to scalar bits.

**Real four-vCPU /2-GiB KVM, rebuilt image #113:** nine native model cases pass,
including four deliberate ambiguity rejections and five positive models.
Four compiled diagnostic entries remain bound/exercised, with **17,000 ordinary
compiled calls /zero ordinary fallback /zero load-attach failure /zero mismatch**.
Eight thousand intentional closed/unbound-gate fallbacks match native output.
Drain/resume, stale rollback and 128 replacements per scalar/pointer path pass:
**41,117,000 +21,435,000 calls**, exact accounting, zero fallback/mismatch.
The same image passes **50 stock positive loads /seven negative verifier cases**,
owned/borrowed pointer results, faults, retained steps and three four-worker
262,144-call checks. Host fixture functions only provide native ABI/BTF data;
they are not kernel hooks, compiled providers or new BusyBox roots.

**HPET complete scalar/packed/pointer ns/call: 32.252/55.534/58.068**;
p10–p90 respectively 24.342–39.637, 49.966–61.641 and 45.426–63.328.
Against the preceding published #110 controls' average medians, movement is
**-0.052/-0.900/-0.194 ns**. Different images and overlapping distributions
establish **no causal speedup**; this fix adds no work on invocation. Same-image
isolated stages are gate/lease **8.106**, accounting **10.688**, indirect/direct
callbacks **5.381/4.505**, scope **6.356**, JIT **4.192** ns. These are nonadditive.
Whole paths include jump/return and marshalling; their separate costs are not
inferred. Global/context native leases measure 32.052/46.775; the context slot
44.474. Tiny native/linked controls are 4.526/5.956; the historical 13–14 ns
linked body differs. HPET is selected at both ends; watchdog and noisy samples
remain enabled/retained.

**Count movement: zero.** Fresh guest and original canonical censuses both
remain **985/1,031**, with 18 absent FUNCs /28 unsupported pointer returns,
including **114/142 struct-pointer models and all nine eligible integer
aggregate-return models**. Model coverage is not admission or execution.
The matching 1,006-function round completed during this step. Latest completed
[M2/R report](../m2-busybox-set/STATUS.md) is **790 built /22 stock-admitted and
bound /21 exercised /4,805 compiled
calls /zero accepted reload-bind failures /zero counted native fallbacks /
identical stdout**. Against the preceding 992-function round, built count rises
768→790 while admission/binding/execution stays 22/22/21. Image/cohort/compiler
changed together; that nominal +22 is not attributed to S. S cites the completed
production evidence and does not claim an additional BusyBox guest.

Raw `results/s-bitfield-native-20261006.tar.gz`: **60 byte-verified files /
1,198,518 payload bytes /166,438 compressed bytes**, SHA-256
`dff4661509ccdcf5cd07b1a187af1cd42c40f09bd44bc75d7cae87318a5065be`.
Image SHA-256 `4320bedf0b8f154bd34d6920724556fee25ad2ef80bf9dc7a8d3f1f4900b9451`;
LLVM 18.1.3; owned verifier/BTF decoder identities remain those below. The S
snapshot excludes newer shared verifier/import work. All kernel/LTO builds
hold the shared lock with four jobs/linker workers; all four guests hold the
KVM lock. One S build variant remains, results are compressed, and images/IR
stay in `.build/`.

### Map NULL permissions through the native aggregate ABI (2026-10-06)

The native bridge numbered NULL-mask bits by LLVM argument position, while
L1's checked context contract numbers native BTF parameters. A split aggregate
before a pointer therefore shifted its bit. A pointer-containing by-value
record could also be mistaken for a native pointer parameter. The old C++
bridge fails the host regression with masks **4 instead of 2** and **3 instead
of 2**, respectively. The corrected bridge uses the canonical BTF prototype
and publication's rounded word layout to associate LLVM arguments with native
pointer parameters. It excludes aggregate pieces, byval storage and hidden
sret storage; no per-signature list or source/IR matching is used.

**R/I handoff:** rebuild `route_binding.so` for the current matching cohort.
The kernel's full-signature slot, typed enter/exit fault API, epoch binding,
drain and rollback are already published. The [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and matching-BTF 224-byte storage are unchanged. Bits in `null_args` name native
BTF parameters, not LLVM arguments or context words. There is no kernel edit
in this step. S's KVM harness now runs the unified pipeline's existing C++
private ABI packing passes; its first wide-provider codegen failure, from
omitting that pass, is retained in the raw results.

**Real four-vCPU, 2-GiB KVM on rebuilt image #110:** four stock-loaded providers
are bound and exercised, with **17,000 ordinary compiled calls /zero ordinary
fallbacks /zero load-attach failures /zero mismatches**. The new fixture with
seven native parameters and eight LLVM arguments executes **4,000 compiled calls**, including
**2,000 NULL inputs** after a split aggregate, through drain, resume, stale
rollback and rebind. Eight thousand intentional unbound/closed-gate fallbacks
match native output. Concurrent replacement passes 128 replacements per path,
**42,940,000 scalar +21,156,000 pointer calls**, exact accounting and zero
fallbacks/mismatches. These are diagnostics, not additional BusyBox roots.
Twelve host binding tests pass, including split, packed/byval and pointer-
containing aggregate cases. The same image passes **50 stock positive loads,
seven negative cases**, pointer ownership/fault/step checks, drain, rollback,
and three four-worker 262,144-call checks.

**HPET ns/call on #110:** complete scalar/packed/pointer bridges are
**31.797/55.064/55.813** (p10–p90 24.090–38.280, 49.117–61.893,
47.599–65.074). Against the preceding #107 medians, observed movement is
**+0.099/+1.788/-3.192 ns**; the image changed, ranges overlap, and no speedup
is established. Same-image tiny native/linked bodies are **6.725/4.896**;
global/context native leases are **28.572/45.652**. The historical 13–14 ns
linked body is different. Isolated stages are **gate/lease 8.956, accounting
10.490, indirect/direct callbacks 5.326/4.242, scope 6.271, JIT 4.193**.
They are nonadditive diagnostics; complete paths include jump and return,
whose separate costs are not inferred. Argument-aware global/context leases
are 28.307/44.079, and the context slot is 38.868. Timing uses HPET with the
watchdog enabled; raw noisy samples are retained.

**Coverage/count movement:** fresh guest and original canonical censuses both
remain **985/1,031**, with **18 absent FUNCs /28 unsupported pointer returns**.
Typed pointer models remain **114/142** (18 `void *`, nine `char *`, one pointer-
to-pointer excluded); all nine eligible integer aggregate models remain covered.
No pointer is scalarized or verifier semantics/budgets changed. Latest completed
[R snapshot replay](../../runtime/NATIVE-COHORT.md#runtime-input-snapshot-control-2026-10-06)
is **768 built /22 admitted and bound /21 exercised /4,996 compiled calls /
zero accepted reload-bind failures /zero counted native fallbacks /identical
stdout**. The new matching 1,006-function composition is in progress.
**No attributable BusyBox count gain** is established. The new diagnostic adds
one exercised shape; the previous host mask failures now execute compiled.

Raw `results/s-aggregate-null-mask-20261006.tar.gz`: **77 byte-verified files /
1,133,576 payload bytes /150,631 compressed bytes**, SHA-256
`93eb64a1e6380232120c15f5e0ac2a3eb27f5c4927d327f44d85c7b517ed08c9`.
Image SHA-256 `98ae42666515f60c64a01752cd0f7b7c8515cd9364208b04969f4b54caca92ae`;
LLVM 18.1.3, owned stock verifier/BTF decoder identities remain those below.
The reused S snapshot excludes the concurrently newer shared verifier/import
changes. Every kernel/LTO build holds `kernel-build.lock`, with four jobs and
four linker workers; every guest holds `kvm.lock`. One S kernel variant is
retained, finished results are compressed, and images/IR stay in `.build/`.

### Keep inlined parameter contracts out of native entries (2026-10-06)

The C++ entry/binding metadata helper used argument numbers without checking
their debug scope when the frontend had not finalized retained variables.
A structured LLVM regression reproduces three incorrect copies of an inlined
callee's `callee__nullable` name: the source's nonnullable parameter, its
nullable parameter, and an optimized-out parameter. The helper now selects
only variables in the original `DISubprogram`. Names, flags and annotations
come from that variable; unavailable metadata retains the existing `argN`
fallback. The regression uses valid LLVM modules and no source/IR matching.

**R/I handoff:** rebuild `route_entry.so` and `route_binding.so` before the
new matching-cohort build. Kernel `6531fb1b5`, the full native lease/fault API,
publication format and the [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
are already published and unchanged. No new kernel commit is required.

**Verification:** eleven host binding tests pass, including three early
metadata cases and binary-BTF parameter names; seven entry tests pass and
four optional integrations skip. Rebuilt LLVM providers pass real four-vCPU,
2-GiB KVM on the unchanged published #107 image: **three diagnostic functions
bound and exercised /13,000 ordinary compiled calls /zero ordinary native
fallbacks /zero load-attach failures /zero mismatches**. The 6,000 intentional
unbound/closed-gate fallbacks match native output. Drain, resume, stale rollback
and 128 concurrent replacements per path pass, with **44,385,000 scalar +
21,842,000 pointer calls**, exact accounting and zero fallbacks/mismatches.
Native bridges in this image are reused; newly emitted bridges are verified
on the host. These fixtures are excluded from the BusyBox running count.

**HPET paired ns/call:** scalar **31.698**, packed **53.276**, pointer
**59.005**; p10–p90 respectively 24.471–40.428, 48.944–60.127 and
51.103–72.123. Prior #107 medians were 30.344/54.297/55.768: observed
movement **+1.354/-1.021/+3.237 ns**, with overlapping distributions and
**no demonstrated speedup**. Metadata selection does not alter the call body.
The same image's previously measured isolated stages remain gate/lease 8.915,
accounting 11.042, indirect/direct callbacks 2.937/3.515, result scope 4.787,
JIT 4.095 ns; these are nonadditive diagnostics, not a sum for this bridge.
The historical 13–14 ns linked body differs from these tiny controls.

**Coverage/count movement:** latest original-cohort model coverage remains
**985/1,031**, including **114/142 pointer** and all **nine eligible aggregate**
returns. Eighteen native FUNCs are absent; 28 returns lack the stock typed
struct-pointer channel (18 `void *`, nine `char *`, one pointer-to-pointer).
No pointer is scalarized and no verifier rule/budget changes. Latest completed
[R BusyBox replay](../../runtime/NATIVE-COHORT.md#matching-c850-completed-build-replay-2026-10-06):
**768 built /22 stock admitted and bound /20 exercised /1,871 compiled calls /
zero accepted reload-bind failures /zero counted native fallbacks /identical
stdout**. M2 has now published a 1,006-function matching cohort; its matching
composition is pending. **No BusyBox count gain is established by this fix.**

Raw `results/s-parameter-scope-20261006.tar.gz`: **28 byte-verified files /
171,774 payload bytes /19,047 compressed bytes**, SHA-256
`7430ee8eb0a530f99b7761d41dd213e4a7a58dc8922a0ea61a19dab772f45d08`.
Image SHA-256 `0c8ef0520d1e9a62a2a71731524101c985391fcd288c47fdc65a24135f7e9eba`,
LLVM 18.1.3; owned stock verifier/BTF decoder identities remain those below.
Only providers and host plugins were rebuilt; no kernel/LTO build was needed.
KVM holds the shared lock. One S kernel variant is retained, completed results
are compressed, and images/IR remain outside `results/`.

### Retain the checked context's NULL contract (2026-10-06)

Kernel **`6531fb1b5`** fixes a publication bug: checked context roots left
their native NULL-permission bitmap empty. A valid nullable native pointer
therefore missed the direct entry with `EINVAL`. Publication now asks the
stock `btf_ctx_access()` decoder for each native pointer argument's permission,
using the existing function model to advance past aggregate context words.
Scalar words permit zero without gaining pointer authority; typed pointers
require the decoder's `PTR_MAYBE_NULL`. No verifier analysis or budget changes.

The reproducer also exposed a compiler defect: entry and binding passes
replaced original parameter names with `argN`, dropping BTF's nullable name
contract. The shared C++ `route_debug.h` copies parameter names, flags and
annotations from structured LLVM metadata into both generated functions.
It covers source argument indices, including aggregates, rather than inventing
a signature-shape list. There is no source/IR text rewriting or Python generator.

**R/I handoff:** rebuild native entries and bridges with the updated
`route_entry.so` and `route_binding.so`, and use kernel `6531fb1b5` or later.
The [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
224-byte matching-BTF storage, typed enter/exit fault API and publication
ABI remain unchanged. NULL masks are checked against the selected epoch's
immutable contract. Native arguments enter the published marshaller directly;
no attach link or ftrace handler is on the path.

**Real four-vCPU, 2-GiB KVM:** control #105 rejects the first valid NULL
lease with errno 22. The kernel-only candidate #106 also fails because of the
compiler's lost parameter name. Final #107 passes 50 stock positive loads,
seven negative verifier cases, 1,000 pointer-result calls with 500 NULL inputs,
1,000 scalar-bit and 1,000 non-null-pointer mask rejections, ownership/fault/
step checks, three four-worker 262,144-call checks, drain and stale rollback.
The compiler bridge guest passes three composed/exercised fixtures, 13,000
ordinary compiled calls and zero ordinary fallbacks. The formerly fallback-only
1,000-call NULL diagnostic now executes compiled; the 6,000 intentional
unbound/closed-gate fallbacks retain identical native results. Concurrent
replacement passes 128 replacements per path, **45,673,000 scalar +
20,339,000 pointer calls**, exact counts, zero fallbacks and mismatches.
Four aggregate-return fixtures pass 16,000 ordinary compiled calls, zero
ordinary fallbacks, drain and rollback. These fixtures are not BusyBox roots.

**Coverage stays 985/1,031** on both guest and original canonical BTF:
18 absent FUNCs and 28 unsupported return models. The pointer-return subset
remains **114/142**, with 18 `void *`, nine `char *` and one pointer-to-pointer
return excluded by the stock typed struct-pointer channel; no pointer is
scalarized. All nine eligible integer aggregate-return models remain covered.
Model coverage is not stock program admission or a running-function count.

**HPET ns/call, same #107 image:** 31 retained paired samples, eight checked
sub-batches, alternating order, 16,384/32,768 calls. Complete bridge medians
are scalar **30.344** (p10–p90 24.131–39.701), packed aggregate **54.297**
(46.130–63.146), and pointer **55.768** (48.369–68.018). The prior recorded
scalar/pointer medians were 30.317/59.203; distributions overlap and these
publication/metadata fixes establish no speedup. Tiny-body controls are
native **7.233**, linked **6.265**, global native lease **25.120**, context
native lease **45.341**, and context slot **38.983**. The historic 13–14 ns
linked body is a different benchmark. Isolated stages are **gate/lease 8.915,
accounting 11.042, indirect/direct callbacks 2.937/3.515, result scope 4.787,
JIT 4.095**; these diagnostics are not additive attribution of the full path.
Argument-aware global/context lease medians are 25.747/46.146. Whole-path
measurements include entry and return; no separate jump/return cost is inferred.
HPET remains selected and its watchdog stays enabled; noisy negative control
slopes are retained, not interpreted as negative execution cost.

**Main metric movement: no gain demonstrated.** M2 completed the fresh
[matching 992-function round](../m2-busybox-set/STATUS.md) during this S run:
**768 built / 22 stock admitted, reloaded and bound / 21 clean exercised /
4,973 compiled calls / zero counted native fallbacks / zero accepted
reload-bind failures / identical stdout**. One uncalled binding is excluded
from running. Actual native image SHA-256
`45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`,
compiler `4b8b168ea50b`; it predates this S landing. The prior 981-function
control was 755/23/21; these different cohorts/images establish no S gain or
regression. I's 735-case snapshot is partial. This NULL fix requires rebuilt
native bridges and another same-image round before an attributable main-metric
claim. The final diagnostic NULL calls move **1,000 fallback -> 1,000 compiled**.

Raw `results/s-context-null-contract-20261006.tar.gz` retains control and
kernel-only failures, the first bridge run's obsolete fallback expectation,
and passing final runs: **59 byte-verified files / 2,668,956 payload bytes /
341,936 compressed bytes**, archive SHA-256
`925daaa419c1d7adaa508bd327a8b95cf657ac972d7a4c04266212fcffa32a3f`.
Final image SHA-256
`0c8ef0520d1e9a62a2a71731524101c985391fcd288c47fdc65a24135f7e9eba`;
LLVM 18.1.3, owned stock verifier SHA-256
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`,
stock BTF decoder
`db9c592319fb81eb2d3cce8401db165c5fdaa4ba45e0b3f7bc5b1edb7d06fce0`.
The owned image reuses the prior S snapshot plus this fix; it does not include
U's concurrently landed import-registration update or the shared checkout's
newer verifier identity. Host diagnostics pass seven entry tests (four
optional integrations skipped), ten binding tests including emitted binary
BTF names, and five slot tests. The additional indirect-dispatch host case
cannot run without its optional plugin; its raw failure is retained. Every
kernel/LTO build and guest holds the respective shared lock, with four jobs
and at most 2 GiB guest memory. One S kernel variant is retained; completed
results are compressed, and images/IR stay in `.build/`.

### Skip scalar ownership work in the context slot (2026-10-06)

Kernel **`b5b467fc5`** applies the typed context entry's existing scalar
cleanup rule to the context-slot loop. Without a publication-selected pointer
channel, each step clears only `has_result`, and final completion omits an
empty ownership transfer. Pointer scopes retain reset, atomic capture,
transfer and destruction. Native argument marshalling, epochs, exact invocation
accounting, fault status, drain and rollback are unchanged. The stock verifier
and its budgets are unchanged; there is no signature list or ftrace entry.

**R/I handoff:** the generalized native lease/fault API is already published.
The [typed-export binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and matching-BTF 224-byte call storage are unchanged. This optimization
affects the context-slot loop, not the compiler bridge's typed enter/exit loop;
R's slot-form rebuild does not depend on it.

**HPET ABBA, context-slot ns/call:**

| Guest | Median | p10–p90 |
| --- | ---: | ---: |
| Control A, #103 | 41.339 | 33.578–48.582 |
| Candidate A, #104 | 37.487 | 31.290–45.316 |
| Candidate B, #104 | 39.296 | 30.734–46.151 |
| Control B, #103 | 43.353 | 30.326–53.584 |

Mean medians **42.346 -> 38.392 ns**, observed **-3.955 ns (-9.34%)**.
Distributions overlap, so these samples do not establish a causal speedup.
Unchanged tiny global/context typed leases average **28.430/47.590 ns** on
the candidate, versus **28.372/45.271** on the control. Raw slots average
**28.331 vs 29.515 ns**. All raw samples, including negative scheduling
slopes, remain. Each guest retains 31 pairs after two warmups, alternating
16,384/32,768 calls in eight checked sub-batches; HPET is checked throughout.

Candidate B's **isolated diagnostics**, ns/call: gate/epoch lease **8.441**;
invocation accounting **11.553**; stock callbacks indirect/direct
**4.086/3.949**; step scope **4.388**; held JIT **3.684**. These are not
additive stage attribution. Call-site transfer, native argument marshalling
and return are not individually isolated. Tiny native/linked controls average
**6.786/5.205 ns**, using a different body from the historical 13–14 ns target.
The complete compiler-produced scalar, packed and pointer bridges measure
**30.317/57.846/59.203 ns**; pointer p10–p90 is **52.617–67.149 ns**.
Those unchanged paths establish no speedup from this context-slot change.

**Correctness:** all seven four-vCPU, 2-GiB KVM guests pass. The stock suite
loads 50 positive fixtures, retains seven expected verifier rejections and
passes three concurrent 262,144-call checks with exact accounting, zero errors
and zero active leases. Borrowed/owned/NULL results, missing capture, wrong-map
faults, first-fault preservation, resumable results and reference balance pass.
Native/context drains span **212.024–295.782 ms**, owned drain **284.009 ms**;
live retirement snapshots and stale rollback pass. Generated bridges pass
262 loads, three composed/exercised diagnostics, 12,000 ordinary comparisons
and zero ordinary fallback or accepted load/bind failure. Two concurrent
128-replacement checks pass **42,236,000 scalar and 21,727,000 pointer calls**
with exact accounting and no mismatch, fallback or active lease. Four aggregate
diagnostics pass eight component loads and 16,000 ordinary comparisons with
zero ordinary fallback or accepted load/bind failure. Intentional unbound/closed
native controls and ordinary FEXIT attach rejection remain separate.

**Coverage remains 985/1,031 (+0)** in both guest and original canonical BTF:
114/142 struct-pointer return models and all nine integer aggregate returns.
Excluded pointer returns remain 18 void pointers, nine char pointers and one
pointer-to-pointer; the stock struct-kptr channel cannot carry them. Eighteen
missing native FUNCs are separate. Model coverage is not admission or execution.

**Latest main oracle:** R's [fresh same-image control](../../runtime/NATIVE-COHORT.md#guest-deadline-control-2026-10-06)
reports **755 built / 23 admitted, reloaded and bound / 21 exercised and clean
running / 6,270 compiled calls / zero accepted reload/bind failures / zero
counted native fallbacks / identical BusyBox stdout**. This step claims
**+0 compiled, admitted or running BusyBox functions**. The S fixtures are not
BusyBox roots or D_L. R's raw control is `results/r-guest-deadline-20261006.tar.gz`.

The candidate is Linux 7.1.8 / LLVM 18.1.3 / Os / full LTO, image #104, SHA
`dc6deb8a2da615126c26d36c52cac9ce88cdf159f3ba646281ed89cf43e9384f`.
The measured stock instruction-checker hash remains
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
this retained variant excludes other lanes' later checker changes. Identities
and that difference are archived. One owned source/build directory is reused;
builds/LTO hold the shared lock with four jobs/linker threads, and each guest
holds the KVM lock with 2 GiB. Completed results are compressed and byte-verified;
images and IR stay in `.build/`. No removed Python generator was used.

Raw: `results/s-scalar-context-reset-20261006.tar.gz`, **66 files / 1,646,992
payload bytes**, seven passing guest transcripts, all timing samples, commands,
config, patch, disassembly, compiler identities and the latest R result; SHA
`b0d2b51297cbb58b4b71a37ffe4db6cc60cc5e9261a34e07e8b28bddd251ea61`.

### Hold drain and rebind until explicit release (2026-10-06)

The lifecycle fixture now arms each held call and releases it explicitly.
A third guest CPU observes the existing root gate closing, waits 200 ms,
then releases the drain fixture. Rebind and stale-publication checks inspect
the live retirement snapshot before release. The hold has a bounded five-second
diagnostic timeout; joined calls must report explicit release, not timeout.
The **150-ms drain assertion**, exact entry counts, old/new results, closed
gate behavior and reference balance checks remain. These ioctl additions
belong only to the private test device, not the production slot API.

This fixes an observed test window: three candidate guests failed respectively
at hold observation, owned retirement observation and the 150-ms drain check
(141.360 ms). The unchanged control image also failed owned hold observation.
All four failures remain in the raw archive. They do not establish a production
entry regression. The corrected fixture passes on both the candidate and the
restored production runtime; the stricter release-completion check passes on
the latter twice.

**Retained code:** the fixture and its result documentation only. A generic
borrowed-kptr capture optimization was tested and fully reverted:

| Complete pointer bridge, HPET ns/call | Median | p10–p90 |
| --- | ---: | ---: |
| Control A, image #99 | 62.751 | 44.554–166.830 |
| Candidate A, image #102 | 64.847 | 58.591–74.203 |
| Candidate B, image #102 | 63.574 | 50.058–68.591 |
| Control B, image #99 | 58.687 | 50.686–66.637 |
| Restored runtime and corrected fixture, #103 | 61.559 | 53.336–113.931 |

Control mean of medians **60.719 -> candidate 64.210 ns**, observed
**+3.491 ns (+5.75%)**. Overlapping distributions establish no causal gain;
the original atomic capture remains. The earlier #101 candidate's 106.484-ns
median and negative scheduling slopes are also retained. Each bridge retains
31 paired slopes after two warmups, alternating native/compiled order,
16,384/32,768 calls and eight checked sub-batches. No negative slope or tail
was removed. Compiler-produced bridge counters are included in these costs.

**Restored-image isolated stages, ns/call:**

| Diagnostic | Median |
| --- | ---: |
| Gate and epoch lease | 9.634 |
| Invocation accounting | 10.712 |
| Callbacks, indirect / direct | 4.540 / 6.816 |
| Step scope | 6.773 |
| Held JIT entry | 5.259 |
| Complete tiny global / context lease | 27.803 / 44.929 |
| Direct raw / context slot | 27.716 / 43.537 |

These loops are **not additive stage attribution**. Call-site transfer, native
argument marshalling and return are not separately isolated. Tiny native/linked
controls cost **6.002/3.973 ns** and use a different body from the historical
13–14 ns in-program target. The target has not been reached.

Both restored-runtime regression guests pass **50 positive stock loads /
seven expected verifier rejections / three parallel 262,144-call checks /
zero errors or active leases**. Borrowed/owned/NULL results, omitted capture,
wrong-map faults, first-fault preservation, resumable results and destructor
balance pass. Native/context drains span **212.009–303.795 ms**; owned drains
are **291.764/279.749 ms**. The restored generated-bridge guest passes **262
loads / three composed and exercised diagnostics / 12,000 ordinary compiled
comparisons / zero ordinary fallback or accepted load/binding failure**.
Its two-caller pointer stress passes 128 replacements and 22,418,000 calls
with exact accounting, zero mismatch, fallback or active lease.
Four aggregate diagnostics pass eight component loads and 16,000 ordinary
comparisons, with zero ordinary fallback or accepted load/binding failure.
Intentional unbound/closed native controls and the expected ordinary FEXIT
attach rejection remain separate. These fixtures do not count as BusyBox
functions or D_L.

**Coverage remains 985/1,031 (+0)** in both guest and original canonical BTF.
All nine integer aggregate-return models and 114/142 struct-pointer return
models remain covered. Remaining pointer returns are **18 void pointers,
nine char pointers and one pointer-to-pointer**; the stock struct-kptr channel
cannot carry them. Eighteen missing native FUNCs remain separate exclusions.
Models are not admissions or running functions. R/I's generalized slot and
native lease/fault interface are already published; the
[typed-export binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
is unchanged, with 224-byte opaque storage on this variant.

**Latest completed main oracle:** R's source-context round on its matching
981-root image reports **755 built / 23 admitted, reloaded and bound / 21
exercised and clean running / 5,323 compiled calls / zero accepted reload or
binding failures / zero counted native fallbacks / identical BusyBox stdout**.
Two uncalled bindings are excluded from running. This S change establishes
**+0 compiled, admitted or running BusyBox gain**, and no per-call improvement.
[R's result](../../runtime/NATIVE-COHORT.md#latest-completed-round-source-context-2026-10-06),
raw `results/r-unified-9ac-source-context-20261006.tar.gz`, image SHA
`5eddfcaf493bb3f28857db619b6c917a7dd5fbf4ce995790c3d42ffe1fca3f16`.

The restored S image is Linux 7.1.8 / LLVM 18.1.3 / Os / full LTO, **#103**,
four-vCPU **2-GiB KVM**, SHA
`de1dc52b907f44d34fe5f095fc55bc2c63a10e0093b24ac7827ed55aba10a31d`.
Its actual instruction-checker hash is
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
the BTF decoder remains
`db9c592319fb81eb2d3cce8401db165c5fdaa4ba45e0b3f7bc5b1edb7d06fce0`.
This retained variant excludes other lanes' later checker changes; the source
identities and difference are recorded. No verifier semantics or budget changed
in this step. The kernel working tree is clean: no production change or gitlink
is committed. All builds/LTO links hold the kernel-build flock with at most
four jobs/linker threads; every guest holds the KVM flock with 2 GiB.
One owned source/build directory is reused. No removed Python generator was
restored or called; images and IR remain outside results.

Raw evidence: `results/s-borrowed-pointer-capture-20261006.tar.gz`, including
all **22 guest attempts**, four preceding failures, corrected fixtures,
commands, identities, disassembly, stage slopes and the latest R summary.
The archive contains **192 files / 5,972,435 payload bytes**, SHA-256
`53d269dce5a5abe08115db0184873d6467002bfeb0c423b9326fa4468897db7c`.
Every archived file was byte-verified before removing its expanded copy.

### Empty pointer-channel cleanup (2026-10-06)

Kernel **`c850dcfc0`** removes cleanup calls and locked exchanges when the
leased per-CPU pointer-result channel is already NULL. A caller-side
`READ_ONCE` check keeps the empty path inline; nonempty observations still
reach atomic take-and-clear and the stock kptr destructor. Capture, native
type matching, reference transfer, fault status, epochs and invocation
accounting are unchanged. Publication permits one program writer for these
maps; the existing stock recursion guard and CPU hold cover the invocation.
This is a generic cleanup rule, with no signature or function-name list.

R/I use the published [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
unchanged. The earlier generalized slot, lease/fault API and two-register
results are already in **`a40256544` / `4fb54da9`**; this optimization is not
a prerequisite for rebuilding in slot form. Opaque storage remains 224 bytes
on the measured S variant. The compiler publisher and provider objects are
unchanged in this comparison.

**Coverage:** the final four-vCPU KVM guest again accepts **985/1,031** native
signature models from both guest and canonical BTF (**+0 this step**).
All nine integer aggregate-return models remain covered. Of the original
142 pointer-return models, 114 struct-pointer models are supported. Binary
BTF analysis of the remaining 28 identifies **18 void pointers, nine char
pointers and one pointer-to-pointer**. The stock struct-kptr channel cannot
carry these; neither pointer-to-scalar conversion nor a fabricated struct
type is used. Eighteen missing native FUNCs remain separate exclusions.
Model coverage is not program admission or execution.

**Complete pointer bridge, HPET ns/call:**

| Phase / guest | Median | p10–p90 |
| --- | ---: | ---: |
| Control, 2 GiB A | 64.118 | 58.162–73.109 |
| Control, 2 GiB B | 58.149 | 50.110–63.734 |
| Exchange-only refinement A | 63.197 | 55.917–67.458 |
| Exchange-only refinement B | 56.537 | 46.650–66.804 |
| Final, caller-side check A | 61.880 | 50.810–68.907 |
| Final, caller-side check B | 57.456 | 47.037–66.907 |

The mean of the two control medians is **61.133 ns**, versus **59.668 ns**
for the final image: observed **-1.465 ns (-2.4%)**. Distributions overlap;
this establishes **no causal speedup**. The gap to the historical 13–14 ns
in-program call remains. Every guest retains 31 paired slopes after two
warmups, alternating native/compiled order and 16,384/32,768 calls, with
eight checked sub-batches and HPET confirmed before and after. No negative
slopes or scheduling tails are deleted. The first two controls used the
earlier 3-GiB recipe before the new memory instruction arrived; they remain
raw evidence but are excluded from this 2-GiB comparison.

Each final generated-bridge guest passes **262 stock loads / three bound,
composed and exercised diagnostics / 12,000 ordinary compiled comparisons /
zero ordinary fallback / zero accepted load or binding failure / zero attach
links**. Unbound/closed controls account for 7,000 intentional native calls.
Drain, stale ESTALE rollback, rebind and exact old/new entry counts pass.
Each of the scalar/packed/pointer timing providers has exactly 1,622,016
entries. With two callers during 128 replacements per guest, final pointer
calls are **20,107,000 / 20,631,000**, with exact entry counts and zero
mismatch, fallback or active lease. Diagnostic fixtures are excluded from
the full BusyBox count.

The final stock suite passes **50 positive loads / seven expected verifier
rejections**, borrowed/owned/NULL pointer identity, omitted capture/store,
wrong-map faults, first-fault preservation, recapture and resumable results.
All reference counts balance. Owned held-call drain is **204.282 ms**;
native/context drains are **191.992 / 192.093 / 196.159 ms**, with the
150-ms assertion unchanged. Three parallel 262,144-call checks have zero
errors or active leases. Four aggregate diagnostics also remain composed
and exercised, with eight component loads, 16,000 ordinary comparisons and
zero ordinary fallback or accepted load/bind failure. Their two-register
bridge costs **48.817 ns**; the expected ordinary FEXIT attach rejection
remains EOPNOTSUPP, separate from accepted component bindings.

**Same-image isolated stages, ns:** gate/epoch **8.423**, accounting
**11.566**, callbacks indirect/direct **6.302/4.885**, step scope **5.645**,
held JIT **6.279**. These separate loops are **not additive attribution**;
call-site transfer, native argument marshalling and return are not separately
isolated. Complete tiny global/context leases cost **28.118/43.495 ns**;
direct raw/context slots **30.897/42.242 ns**. Tiny native/linked controls
**4.462/5.472 ns** use a different body from the historical 13–14 ns target.

**Main result, latest completed full round cited:** R still reports
**764 built / 23 admitted and bound / 21 exercised and clean running**,
5,242 compiled calls, zero accepted reload/binding failures, zero counted
fallbacks and identical BusyBox stdout on the frozen 990-function image.
This S change establishes **+0 measured BusyBox gain**. M2 has published a
new 1,017-function a402 pin; its composition is pending and is not substituted
for that completed oracle. [Full result](../../runtime/NATIVE-COHORT.md#latest-completed-round-provider-hints-2026-10-05),
raw `results/r-unified-636e-providers-20261005.tar.gz`.

The final image is S's retained Linux 7.1.8 / LLVM 18.1.3 / Os / full-LTO
variant, **#99**, four vCPUs and **2 GiB KVM**, SHA-256
`4a90a7508df04908cae9ef42dd594f94733212b7278fb96fc7dde3f5a81d883e`.
The actual instruction-checker hash remains
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
BTF decoder hash remains
`db9c592319fb81eb2d3cce8401db165c5fdaa4ba45e0b3f7bc5b1edb7d06fce0`.
This variant excludes other lanes' later shared changes; the actual source
hashes and difference from the shared checker are retained. No verifier
semantics or budget changed. Intermediate #98 and all control logs remain
available. The initial unlocked build was interrupted before a new image
appeared; later builds hold the shared kernel-build lock, use four make jobs
and four linker threads. All subsequent guests hold the shared KVM lock with
2 GiB. The four active S guest harnesses now enforce these limits, and the
bridge harness also serializes its kernel builds. Host BTF-report failures
and corrected reports are retained as diagnostics, not execution proof.

Raw evidence: **`results/s-empty-pointer-channel-20261006.tar.gz`**. One S
source/build variant is reused; completed results are compressed, and images
and IR remain outside results.
The archive contains **132 files / 3,666,483 payload bytes**, SHA-256
`ef402b29d639c61c3679499c49aaa45a410403bc97f25c0ac7133e229bfb62e0`.
Every archived file was byte-verified before its expanded copy was removed.

### Two-register integer aggregate results (2026-10-05)

Kernel **`a40256544`** extends the same x86-64 native model to aligned,
pointer-free integer records/unions of up to **16 bytes**. The existing
architecture emitter carries two checked scalar words in **RAX/RDX**.
Publication binds return width once; invocation does not traverse BTF.
The C++ publisher preserves the native C prototype, folds its two-register
returning body into the checked root and calls the generic
`bpf_ebpfos_component_result_pair(first, second, aux)` service. Stock BPF
subprograms still return only R0; no such helper is called as a two-register
native export. There is no function-name rule, custom JIT or verifier analysis.
Pointer-containing results do not enter this scalar channel. Opaque storage
remains **224 bytes**, and lease/fault/step/context-export APIs are unchanged.
R/I rebuild the kernel and C++ publisher together and use the same
[binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).

**Pinned model coverage in real four-vCPU KVM:** guest and canonical BTF both
move **981 -> 985 / 1,031 (+4)**. Gains: `current_time`,
`inode_set_ctime_current`, `inode_set_ctime_to_ts`, `timestamp_truncate`.
All nine aggregate-return models on this pin are now covered. The remaining
**28 nonstruct pointer returns / 18 missing FUNCs** stay explicit. This is
native model coverage, separate from stock program admission and BusyBox
execution. Floating/SSE, unaligned MEMORY, aggregates over 16 bytes, scalar
i128 interfaces and other unsupported architecture modes remain exclusions.

**Real four-vCPU KVM, final image #97:** eight compiler-produced component
loads bind four native diagnostics. **4 composed / 4 exercised / 16,000
ordinary compiled calls / zero ordinary fallback / zero accepted load or
binding failures / zero attach links**, with exact native output comparisons.
The added 16-byte result has two varying 64-bit fields; both words are checked.
Unbound/closed controls add 8,000 intentional native calls. Drain/resume,
stale **ESTALE**, rebind, exact old/new entries and zero active leases pass.
Each timing provider additionally accounts for **1,622,016** entries, with
native/compiled batch checksums equal. These fixtures are excluded from the
full BusyBox running metric.

The existing full suite passes **50 positive stock loads / seven expected
verifier rejections**, including borrowed/owned/NULL pointer authority,
destructor balance, faults, resumable steps, stale rollback and three parallel
**262,144-call** checks with zero errors or active leases. Held-call drains
are **192.093–200.200 ms**; owned-result drain **204.083 ms**, with the 150 ms
assertion unchanged. New negative component probes reject pointer-containing
native results with **EINVAL** and the pair service on scalar and pointer
prototypes with **EACCES**. Three non-executable diagnostic BTF model queries
reject packed, SSE and 24-byte results; they are not program admissions.

**Ordinary tracing safety:** its existing saved return has only RAX. Model
support must not let an fexit trampoline clobber RDX, or make a stock
struct_ops program manufacture a two-register return. That unsupported saved
return path remains rejected. A separate ordinary FEXIT program loads on the
16-byte prototype but its attach correctly fails **EOPNOTSUPP (-95)**. This
is one expected diagnostic attach rejection, not a failed component binding.
The component roots are admitted but never attached; direct entry carries
both words without ftrace. The tracing/struct_ops saved-return path is not
extended or claimed to execute wide results.

**Preceding failures retained:** the first pair-service negative fixture used
an incomplete `bpf_prog_aux` FWD, so libbpf rejected its declaration before
verification. The fixture now uses the same empty STRUCT declaration as the
existing diagnostic service probes, reaching the actual EACCES verdict.
The first full regression guest on #96 also exposed an API mistake: a new
fourth context-export parameter broke an existing three-argument diagnostic
caller and caused a NULL write. The original API was restored; publication
now derives width from the already-checked immutable BTF result. Diagnostic
consumers were rebuilt against the current private headers before #97.
Both failed guests remain raw evidence. An extra host-only aggregate audit
on a VOID-returning service exited 139; that old utility expects a nonvoid
aggregate and is not part of compilation, verification or execution.

**Complete HPET bridge medians, ns/call:**

| Result | Native oracle | Compiled bridge | Bridge p10–p90 |
| --- | ---: | ---: | ---: |
| Nested array / bitfields, 8 bytes | 4.207 | **49.142** | 42.145–56.295 |
| Integer union, 8 bytes | 5.684 | **46.382** | 38.915–52.236 |
| Integer bitfields, 4 bytes | 5.370 | **44.800** | 40.158–53.851 |
| Two-register record, 16 bytes | 4.348 | **46.095** | 40.169–50.855 |

The newly executing two-register path had no earlier valid timing baseline;
this is a coverage gain, not a demonstrated speedup. Against the preceding
single-run #93 samples, the three old bridges move **+0.250 / +0.791 / -0.798
ns**; their distributions overlap and establish no causal cost change. The
first passing #96 sample has severe scheduling tails (retained), including
wide-result p90 **282.985 ns**. Final medians do not delete those samples.
Every timing guest uses HPET before/after, eight checked sub-batches, paired
16,384/32,768 calls, alternating order and 31 retained pairs after two warmups.

**Same-image entry stages:** gate/epoch **8.589 ns**, accounting **11.604 ns**,
stock callbacks indirect/direct **4.117/4.573 ns**, step/result scope **4.524
ns**, held JIT **4.034 ns**. Separate loops are **not additive attribution**;
call-site transfer, argument marshalling and return are not individually
isolated. Complete tiny native global/context leases measure **25.991/45.598
ns**, with argument checks **27.921/46.539 ns**; direct raw/context slots
**24.724/44.472 ns**. Tiny native/linked controls **7.451/5.581 ns** use a
different body from the historical 13–14 ns linked call. The boundary cost
gap remains; this change claims no performance convergence.

The unchanged compiler-produced scalar, packed-argument and pointer bridges
also pass on #97: **262 stock loads**, three bound/exercised diagnostics,
12,000 ordinary compiled comparisons, zero ordinary fallback or load/binding
failures, 7,000 intentional fallbacks, drain and stale rollback. Under 128
replacements with two callers, scalar **43,345,000** and pointer **19,586,000**
calls have exact entry counts and zero mismatch, fallback or active leases.
Complete scalar/packed/pointer costs are **32.941/59.731/61.210 ns**; native
pointer oracle **4.601 ns**. These are same-image regression/performance
checks, not additional BusyBox providers or a paired optimization claim.

**Latest full BusyBox result, cited:** R's provider-hints round reports
**764 built / 23 admitted and bound / 21 exercised and clean running**,
zero accepted reload/binding failures, zero ordinary fallback, identical
stdout, on its frozen **990-function** image, with 5,242 compiled calls.
That round moves clean running **18 -> 21 (+3)** with changed cohort, image
and compiler recipe; this S step contributes **+0 measured BusyBox gain**.
[Full result](../../runtime/NATIVE-COHORT.md#latest-completed-round-provider-hints-2026-10-05),
raw `results/r-unified-636e-providers-20261005.tar.gz`; the four model gains await a
full round with the new kernel/publisher. Do not mix its denominator with
the pinned signature census or add diagnostic counts to the main metric.

Linux **7.1.8**, LLVM/LLD **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO,
four vCPUs / 3 GiB / KVM. Actual final #97 image SHA-256:
`f1a72968419ee49def5fb5b152bd1ebd127bc6e3fabafbb34b33845a0e201a54`.
Stock instruction-checker hash remains
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
BTF decoder hash is
`db9c592319fb81eb2d3cce8401db165c5fdaa4ba45e0b3f7bc5b1edb7d06fce0`.
The retained S variant excludes other lanes' later shared changes; actual
source hashes and the executed patch identify these checks. Instruction
verification and budgets are unchanged. Raw evidence, failed guests,
commands, compiler reports, configuration and identities are in
**`results/s-two-register-return-20261005.tar.gz`**. One S source/build variant
is reused; obsolete comparisons are removed, results compressed, and no
large image or IR is placed in results.
The archive retains 101 files / 2,951,003 bytes, SHA-256
`78b0f25c8406de9daee648b930eeeffe653b0aeaf398404dfdc4f0a892e4e1aa`; every file was byte-verified before its expanded copy was removed.

### Single-register integer aggregate results (2026-10-05)

Kernel **`96c0af671`** extends the stock native function model on x86-64 for
pointer-free integer records/unions of at most eight bytes. Recursive BTF
classification includes nested records, arrays and integer bitfields and
rejects floating, pointer-containing, unaligned MEMORY and wider results.
The existing architecture entry and RAX return need no new marshaller or
hidden result pointer. The C++ publisher keeps the native C BTF result,
selects the checked context root and makes reachable helpers private. There
is no per-function rule, new verifier analysis, changed budget, ftrace path,
interpreter or project JIT. Epoch, lease, first-fault and typed-pointer APIs
are unchanged. R/I use the [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and rebuild the kernel and `route_publish.so` together.

**Pinned model coverage, actual four-vCPU KVM:** guest and canonical BTF both
move **976 -> 981 / 1,031 (+5)**. Gains: `choose_new_asid`, `fdget`,
`fdget_pos`, `fdget_raw`, `ptep_clear_flush`. Four 16-byte `timespec64`
returns, 28 nonstruct pointer returns and 18 missing FUNCs remain excluded.
Model coverage is separate from stock program admission and composed count.
No pointer is transported as an integer return.

**Correctness:** six compiler-produced provider loads bind three diagnostic
native functions (nested array/bitfields, integer union, four-byte bitfields).
All three run composed and are exercised: **12,000 compiled differential
calls / zero ordinary fallback / zero load or binding failures / no attach
links**, with every returned byte compared to native (union bits compared
as a whole). Unbound/closed-gate controls add 6,000 intentional native calls.
Drain/resume, stale publication **ESTALE**, valid rebind, exact old/new program
entries and zero active leases pass. Each timed provider additionally counts
**1,622,016 entries**; native and compiled batch checksums match throughout.

The unchanged instruction checker also passes the existing complete suite:
**50 positive stock loads / seven expected verifier rejections**, borrowed,
owned and NULL pointer results, destructor balance, faults, steps, rollback
and three parallel **262,144-call** checks with zero errors/active leases.
Held-call drains are **188.281–196.360 ms**, owned-result drain **203.944 ms**;
the existing 150 ms assertion is unchanged. New pointer-containing and wide
native-result probes reject at load with **EINVAL**. Additional diagnostic
BTF models reject packed unaligned and SSE result layouts in the real guest;
those two queries are model checks, not program loads or executions.

**Actual preceding failures, retained:** #92 lost unused negative-oracle
functions under LTO. Retaining their addresses in #93 restored the wide
result FUNC, but LLVM/pahole still omitted the packed hidden-result-pointer
FUNC despite its native symbol. Its original load therefore fails **ESRCH**,
not an aggregate-verifier rejection. The diagnostic uses a non-executable
BTF model query for that unsupported ABI and for floating results. A later
run found a driver error querying runtime counters on an admission fd instead
of the control fd; this was corrected, not bypassed. The initial provider
codegen omitted the existing `p-x86-lower` pass and hit unsupported native
instructions; adding that normal pipeline pass produced all three ELFs.
An initial negative-fixture license symbol conflicted with its section name;
it was renamed. These two host failures were observed in terminal output;
complete stack traces were not saved and are not claimed as archived evidence.

**HPET complete-call paired medians, ns/call:**

| Native result | Native C oracle | Complete LLVM bridge | Bridge p10–p90 |
| --- | ---: | ---: | ---: |
| Nested array / bitfields, 8 bytes | 3.795 | **48.892** | 38.338–55.395 |
| Integer union, 8 bytes | 7.089 | **45.591** | 38.333–53.253 |
| Integer bitfields, 4 bytes | 4.961 | **45.598** | 38.088–51.866 |

Eight checked sub-batches, paired 16,384/32,768 calls, alternating path/batch
order, two warmups and 31 retained pairs; clocksource HPET before/after.
Scheduling noise produces some negative native slopes; all samples remain.
These newly supported entries had no previous executing aggregate baseline,
so this step establishes cost rather than a causal speedup.

**Same-image isolated stage medians:** gate/epoch **8.823 ns**, accounting
**10.054 ns**, stock callbacks indirect/direct **5.064/3.734 ns**, step/result
scope **5.851 ns**, held JIT **4.565 ns**. These separate loops are **not
additive attribution**; call-site transfer, argument marshalling and return
are not individually isolated. Complete tiny native global/context leases
are **28.515/39.678 ns** (with argument checks **27.747/45.213 ns**), direct
native-slot raw/context paths **25.876/47.240 ns**. Tiny native/linked controls
are **6.846/4.582 ns**, a different body from the historical 13–14 ns linked
call. The boundary gap remains; this change does not claim to close it.

**Latest full BusyBox result, cited:** R's completed array-metadata round
has **791 built / 21 admitted and bound / 18 exercised and clean running**,
**zero accepted reload/binding failures / zero ordinary fallbacks** and
identical output, on its frozen 1,062-function image. This step moves that
measured running count by **+0**; R's next full rebuild can test the five
newly supported older-cohort models. [Full result](../../runtime/NATIVE-COHORT.md#latest-completed-round-array-metadata-2026-10-05),
raw `results/r-unified-array-20261005.tar.gz`. Do not mix its denominator with
the pinned 1,031-signature model census or the three diagnostic functions.

Linux **7.1.8**, LLVM/LLD **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO,
four vCPUs / 3 GiB / real KVM. Executed image #93 SHA-256:
`7947d91e6241ffed5f0846428195c582892a8d8e40a6614c38d1d61a45ea7949`.
The retained S instruction checker hash is
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
its BTF decoder hash is
`eadbe9a4bf0b2e7d5bde5c83e9a5747e419ea2902eb783497f4653bb012f565c`.
The S source/build snapshot differs from shared HEAD in other lanes' ongoing
work; actual identities and executed patches, not shared HEAD, identify the
experiment. Raw logs, failed guests, commands, config, compiler reports and
object identities are in **`results/s-integer-aggregate-return-20261005.tar.gz`**.
One S source/build variant is retained; obsolete diagnostic outputs are
removed and completed results compressed. Images and IR stay outside results.
The archive retains 92 files / 2,315,942 bytes, SHA-256
`816e53487b5e0aaa162c446625ae6f03666beb67e4480959234bb1a7ac4a720e`; every file was byte-verified before its expanded copy was removed.

### Bind per-CPU pointer return storage at publication (2026-10-05)

Kernel **`09ec4fd40`** binds the selected result channel's immutable per-CPU
array anchor into the published role. Entry selects the current CPU's value
with `this_cpu_ptr`, after the existing scope pins that CPU, instead of an
indirect `map_lookup_elem` call with key zero on every invocation. Publication
already checks the one-entry PERCPU_ARRAY, exact native BTF pointee, field
layout and ownership metadata. The admitted program and RCU epoch retain the
map and its storage. This is a data binding; no code cache, verifier change,
new admission check or compiler-generated signature case is introduced.
Pointer capture, reference destruction/transfer, first faults, steps,
publication retry, drain and rollback are unchanged.

The complete suite initially exposed a separate entry-selection regression:
the shared tagged-export selector treated an untagged RAW_TRACEPOINT context
root named `ebpfos_function_entry` as a native typed export, rejecting its
publication with **EPROTOTYPE**. S's preceding retained variant did not have
that selector. Legacy-name recognition now applies to TRACING exports;
explicitly tagged exports still face every existing contract check. The
failed #89 guest is retained; corrected **#90** passes the entire suite.

**Correctness, real four-vCPU KVM:** 50 positive stock loads and seven expected
verifier rejections; exact borrowed/owned/NULL pointer results, stale-channel
cleanup, wrong-map faults, ownership, continuations and stale rollback pass.
Three parallel checks each execute **262,144** calls with zero errors or
active leases. Held-call drains are **179.279–200.067 ms**, plus owned-result
drain **201.809 ms**, with the existing 150 ms assertion unchanged. Guest and
canonical signature models both remain **976/1,031 (+0)**: 28 non-struct
pointer returns, nine aggregate returns and 18 missing FUNCs. A model pass
is not stock program admission or a BusyBox running function.

Each complete-bridge guest has **262 stock loads**, three diagnostic functions
bound and exercised, **12,000 ordinary compiled / zero ordinary fallback**
calls, 7,000 intentional pre-entry fallbacks, byte-identical native results,
zero active leases and **no attach links**. Each timing provider accounts
for 1,622,016 exact entries. The two candidate guests also pass 128 scalar and
128 pointer replacements with two concurrent callers; pointer totals are
**24,730,000 / 22,324,000**, scalar **55,114,000 / 46,479,000**, each with exact
provider entries and zero mismatches, ordinary fallback or active calls.

**HPET paired medians, ns/call:**

| Complete LLVM bridge | Control #87 | Control repeat | Candidate #90 | Candidate repeat | Control afterward |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scalar | 31.597 | 30.774 | 33.134 | 31.025 | 36.595 |
| Packed by-value arguments | 57.873 | 57.079 | 51.662 | 51.568 | 54.050 |
| Native pointer oracle | 3.409 | 3.745 | 4.047 | 4.300 | 4.302 |
| Pointer return | **68.080** | **63.772** | **71.806** | **64.828** | **65.849** |

The pointer run-median summary moves **65.849 -> 68.317 ns (+2.468 ns)**.
Ranges overlap substantially and some paired tails include host scheduling
outliers; **no causal speedup or regression is established**. The change
removes the indirect lookup structurally but does not demonstrate lower
complete-call cost. The packed control also moves despite not using a
pointer channel. All samples are retained: eight checked sub-batches,
paired 16,384/32,768 calls, two warmups and 31 retained pairs per path; HPET
is checked before and after, with no TSC timing.

On that same #90 image, isolated stage medians are gate/epoch **8.861 ns**,
invocation accounting **10.983 ns**, stock callbacks indirect/direct
**3.559/3.841 ns**, step/result scope **4.218 ns**, and held JIT **5.082 ns**.
These are separate loops, **not additive attribution**. Argument marshalling,
call-site transfer and return are not individually isolated. Complete tiny
native-slot paths measure **25.024 ns raw / 44.473 ns checked context**;
typed global/context leases **28.727/45.716 ns**. Native and in-program tiny
linked controls are **6.423/4.598 ns**; this is a different body from the
historical 13–14 ns in-program call. The boundary still costs materially more.

**R / I:** the [native typed-export binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
lease/fault API, opaque call storage and exact typed-pointer channel are
unchanged. The new anchor is private kernel layout, bound before publication
and retained through old epochs; do not bind the publication CPU's value.
Rebuild private-layout diagnostic consumers with matching kernel headers.

**Latest end-to-end BusyBox result, cited:** R's frozen dd9ff full round has
**761 built / 18 admitted and bound / 17 exercised / 16 clean**, zero accepted
reload/bind failures and **17 native fallbacks**, with identical output. The
earlier S 6dff subset rebuilt with `8975dffb` has **19 bound / 17 exercised and
clean / zero failures and fallbacks**. This L1 step changes those counts by
**+0**; it restores one rejected diagnostic raw-root publication. Include the
unused-pointer compiler rule in R's next full build rather than treating
these frozen fallbacks as a new kernel capability requirement.

Linux **7.1.8**, LLVM/LLD **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO,
four vCPUs / 3 GiB / KVM. Stock verifier/BTF decoder and compiler/provider
identities are retained in **`results/s-pointer-channel-binding-20261005.tar.gz`**,
with all raw logs, the initial rejection, configuration, executed patch and
native entry disassembly. Candidate image SHA-256:
`08ded2a0484e4f7fe5953040dc391c88acdb3d2a7630e5a879dbcb9172122a78`.
One S source/build variant is reused; completed results are compressed,
comparison images are deleted, and images/IR remain outside results.
The archive has 74 files / 349,099 bytes, SHA-256
`b52973564367f3c11febf434a3dd2174a7a6cebdfa6b6eb95c1fcdc8af73e80f`;
every archived file was byte-verified before removing its uncompressed copy.

### Direct-slot publication retry without native fallback (2026-10-05)

Kernel **`636e0e8a3`** fixes the publication race in the older context/direct-C
slot, using the slow-path scheme already deployed for native typed leases.
Previously a reader could select a binding, lose its count-acquisition race
to publication, retry once, and lose again to another replacement. A raw
direct call then returned `-ESHUTDOWN`; a native full-BTF marshalling entry
silently called its native fallback. The argument model and output could
both be correct while the function was not running compiled.

**Real four-vCPU KVM reproductions on the unchanged #85 image:** two raw
stress runs fail during replacement; the diagnostic rerun records
`cpu=0 mode=2 error=-108`. The full-BTF native entry runs 6,144 calls in its
fourth round but counts only 6,143 compiled entries: **one native fallback**.
These failures are retained. No gate closure or explicit fallback is involved.

On retirement-before-entry only, the direct slot now takes the publication
lock and repeats selection, gate, role and native BTF checks under the same
RCU hold. The lock is released before entering compiled code and on every
rejection. The ordinary path acquires no new lock. A closed gate, an absent
role or a mismatched native contract still rejects before BPF execution;
stale publication still leaves the current route intact. No verifier rule,
argument/result contract, reference transfer or native lease ABI changes.

**Candidate #87 correctness:**

| Entry backend | Replacements / callers | Exact compiled calls | Ordinary fallback / active |
| --- | ---: | ---: | ---: |
| Raw direct, borrowed-RCU and full-BTF native entry | 512 / 3 | **33,792** | **0 / 0** |
| Checked-context full-BTF native entry | 512 / 3 | **41,984** | **0 / 0** |

Each test preloads 64 stock-verified replacements per round, then publishes
them rapidly while callers run on three other vCPUs. Eight rounds check
every provider's exact cumulative entries and zero active calls. Each backend
also passes stale rollback, current-epoch drain/resume, and **1,000 intentional
closed-gate native fallbacks** that advance no compiled count. This is bounded
execution evidence, not a proof over every interleaving. One candidate test
initially passed zero instead of the current epoch to drain; L1 correctly
returned ESTALE. The test is corrected and rerun; that transcript is retained.

The separate complete suite passes **50 positive stock loads / seven expected
verifier rejections**, borrowed/referenced/NULL pointer results, ownership,
first faults, steps, stale rollback and three four-CPU checks of 262,144 calls
each. Held-call drains are **188.172–200.171 ms**, plus the owned-reference
drain **204.026 ms**, with the existing 150 ms assertion unchanged. Both guest
and canonical model censuses remain **976/1,031 (+0)**: 28 non-struct pointer
results, nine aggregate results and 18 missing FUNCs. Model acceptance is not
program admission or BusyBox execution.

**HPET paired medians, ns/call, on the respective images:**

| Complete diagnostic path | Before #85 | After #87 |
| --- | ---: | ---: |
| Native oracle | 5.803 | 8.030 |
| In-program linked call | 6.176 | 5.763 |
| Full-BTF native slot, raw provider | **28.851** | **25.397** |
| Full-BTF native slot, checked-context provider | **45.242** | **39.590** |
| Native typed lease, direct global export | 27.832 | 38.825 |
| Native typed lease, checked-context export | 44.395 | 52.209 |

The measured native-slot movements are **-3.454 / -5.652 ns**, but their ranges
overlap and the unchanged typed-lease controls vary in the other direction.
**No causal speedup is established.** The demonstrated improvement is removal
of publication-induced errors/fallbacks. Each new slot timing accounts for
**1,622,016 exact entries**, zero active leases or fallback, with eight checked
sub-batches, paired 16,384/32,768 calls, two warmups and 31 retained pairs.
Raw/checked slot p10–p90 after the fix are **19.313–33.699 / 33.986–46.682 ns**.
The same-image tiny linked control differs from the historical 13–14 ns body.

After-image isolated stage medians: gate/epoch **9.470 ns**, invocation
accounting **10.761 ns**, stock indirect/direct callbacks **3.972 / 4.417 ns**,
step/result scope **4.647 ns**, held JIT **5.325 ns**. These loops are not
additive attribution; patch/jump, argument packing and return are not
individually isolated. Negative paired tails in raw logs reflect measurement
noise, not physical negative stage costs. Complete compiler-emitted
pointer-bridge costs remain the preceding **64.038 / 67.314 ns** controls;
this run does not remeasure that different fixture.

**R / I:** no integration or entry-format change is required. The published
[binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot),
typed lease/fault API, checked pointer channel and opaque call layout remain
unchanged. Use `636e0e8a3` for callers of the context/direct-C slot; typed leases
already had the publication-locked retry. This does not fix the frozen dd9ff
BusyBox round's separate unused-pointer fallback cause: include the compiler
rule from `8975dffb` in both BTF stages of R's next round.

**Latest main metric, cited rather than rerun:** frozen R dd9ff round has
**761 built / 18 admitted and bound / 17 exercised / 16 clean**, zero accepted
load/bind failures and **17 native fallbacks**, with identical BusyBox output.
The earlier fixed S 6dff subset has **19 bound / 17 exercised and clean /
zero failures and fallbacks**. This kernel step changes cohort running and
admission counts by **+0**; diagnostic replacement fallback moves **1 -> 0**.

Linux **7.1.8**, LLVM/LLD **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO,
four vCPUs / 3 GiB / KVM; HPET throughout. The retained S variant uses the
same frozen verifier/BTF decoder as the preceding report, with only this
L1 retry change from the control image. Candidate image SHA-256
`82ea677afbf90bf7dd4e33ab4ce14ffc76c662de8d75065c07564bd2d37e8a78`.
Raw failures, corrected test, stock logs, timing, configuration, commands and
identities are in **`results/s-context-rebind-20261005.tar.gz`**. A first timing
launcher invocation lacked `sh` for its non-executable script and was retried;
no guest ran in that failed invocation. One S source/build variant is reused,
completed results are compressed, and images/IR stay out of results.

### Complete typed-pointer bridge cost and concurrent rebind (2026-10-05)

The full-signature slot and native lease/fault services are published; R/I
continue using the [same binding interface](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).
This step adds the missing complete **pointer-return** timing path to the
native-bridge fixture and extends its concurrent publication test to pointer
providers. The existing C++ compiler emits the native bridge and checked
provider. Alternating calls return the original object pointer or NULL; every
timing batch checks the full-width pointed-to value. No pointer bits travel
through a scalar result. The reporter requires exact timing entries and both
scalar and pointer concurrent-rebind checks.

**Four-vCPU KVM / HPET, ABBA paired medians, ns/call:**

| Path | Control A (#85) | Candidate A (#86) | Candidate B (#86) | Control B (#85) |
| --- | ---: | ---: | ---: | ---: |
| Native scalar | 5.649 | 8.036 | 7.101 | 5.926 |
| Complete scalar bridge | 33.112 | 40.336 | 32.957 | 31.346 |
| Native packed | 16.062 | 16.414 | 15.140 | 17.675 |
| Complete packed bridge | 58.779 | 56.320 | 54.490 | 52.182 |
| Native pointer | 5.869 | 4.348 | 5.113 | 5.080 |
| Complete pointer bridge | **64.038** | **67.181** | **65.423** | **67.314** |

The candidate skips atomic exchanges when the typed-pointer cleanup channel
is empty; non-empty reference drains still detach the current value atomically.
It passes correctness but establishes **no speedup**: pointer cost moves
**+3.143 ns forward / -1.891 ns reverse**, and distributions overlap. The
candidate is **reverted**, including the owned source snapshot and cached
guest image. The committed change adds measurement and rebind coverage; the
kernel implementation, ownership, epochs, drain, rollback and fallback remain
unchanged. Costs include compiler invocation counters. These different paths
and bodies do not isolate the return stage, and subtracting their medians
would not establish its cost. The historical 13–14 ns linked call remains a
different fixture, not a pointer-bridge control.

Each of the four guests stock-loads **262 providers**, binds/exercises
**three diagnostic fixtures**, and passes **12,000 ordinary compiled calls**
with zero ordinary fallbacks, mismatches, active leases or attach links.
The **7,000 intentional misses** are recorded separately. Each timed provider
has **1,622,016 exact entries**; eight checked sub-batches, paired 16,384/32,768
calls, alternating size/path order, two warmups and 31 retained pairs.
Pointer p10–p90 ranges are control A **51.384–281.190**, candidate A
**59.391–74.406**, candidate B **59.405–83.441**, control B **58.121–74.323 ns**.

Each guest also replaces both scalar and pointer providers **128 times**
while two callers run on separate vCPUs. Calls equal compiled entries, with
zero fallback/mismatch/active leases and exact retired-epoch accounting:

| Concurrent calls | Control A | Candidate A | Candidate B | Control B |
| --- | ---: | ---: | ---: | ---: |
| Scalar | 43,074,000 | 45,635,000 | 43,972,000 | 43,813,000 |
| Pointer/NULL | **23,333,000** | **17,617,000** | **17,600,000** | **18,900,000** |

The candidate's full stock suite additionally passes **50 positive loads /
seven expected verifier rejections**, owned/borrowed/NULL pointer transfer,
wrong-channel/first-fault handling, bounded steps, stale rollback and three
four-CPU checks of 262,144 exact calls each. Held-call drains remain above the
unchanged 150 ms assertion. Both guest and canonical BTF model censuses stay
**976/1,031 (+0)**: 28 non-struct pointer returns and nine aggregate returns
are rejected; 18 FUNCs are missing. Model acceptance does not establish stock
program admission or BusyBox execution.

**Main metric, unchanged by this measurement:** R's newly completed frozen
`dd9ff6c42` round has **761 built, 18 admitted/bound, 17 exercised, 16 clean
running, zero accepted-set load/bind failures and 17 native fallbacks**,
all in `sigaction_compat_abi`. Its compiler snapshot `eb543980` excludes the
subsequent unused-pointer fix. Raw evidence is
`results/r-unified-dd9ff-20261005.tar.gz`, with identities and limits in
[R's report](../../runtime/NATIVE-COHORT.md#latest-completed-round-dd9ff6c42-2026-10-05).
The earlier S matching `6dff` accepted-set rerun below has **19 admitted/bound,
17 exercised, 17 clean, zero load/bind failures and zero fallbacks**. Both
BusyBox outputs equal native; those two images/cohorts are separate results.
No BusyBox guest is rerun in this step. **R/I: include `8975dffb`'s unused
pointer rule in both BTF pass stages of the next round**; the slot/native
lease services need no change for that known fallback cause. This step moves
running/admission counts by **+0** and establishes no per-call improvement.
Prior isolated stage loops remain gate/epoch
13.616 ns, accounting 11.313 ns, scope 5.178 ns and held JIT 5.737 ns on #84;
they are not additive attribution, and patch/jump, packing and return have
not been individually isolated by this measurement.

Linux **7.1.8**, LLVM/LLD **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO,
four vCPUs / 3 GiB / KVM, HPET throughout. The reused S kernel variant includes
the published L1 changes through **`dd9ff6c42`**; its frozen verifier source
SHA-256 is `575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`
and BTF decoder SHA-256 is
`66f175e2b5149d6e1aa4c2c3c7ebd6110091f9358003fed7e585126225c22d6a`.
It excludes subsequent shared compiler/authority work and is separate from
R's BusyBox image. Control image SHA-256
`9f90c826b8b567298e72598a503712fa4cb5e9d0986334de4c2052f815cb195a`;
candidate image `848d6f9d08e502b3d60295c55630152f0437c0e7f1c61576fc60032d0da1e033`.
Raw logs, build commands, configuration, provider/plugin identities,
disassembly and the reverted patch are in
**`results/s-pointer-clear-20261005.tar.gz`**. No images or IR are in results.
S retains one source/build variant; completed results and the preceding
unused-contract provider outputs are archived, and the latter build is removed.

### Unused pointer contracts on the matching BusyBox image (2026-10-05)

The full-signature slot, native lease and fault path are already published;
R/I retain the [existing binding interface](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).
This step fixes the **17 remaining native fallbacks** in the latest completed
R set with one C++ LLVM rule, without changing the kernel or native image.
The compiler unnecessarily gave unused pointer arguments the stock
`arg:untrusted` contract, which excludes NULL. The native bridge correctly
supplied the NULL bitmap, and L1 correctly rejected those calls against the
checked global export. Removing the tag alone failed stock verification:
its generic memory-argument check tried to read the whole unused struct,
including a pointer member. That rejected attempt is retained in the raw logs.

The compiler now follows argument uses through direct calls to defined
callees. An unused pointer keeps its complete native BTF/C signature, receives
no generated non-null tag, and direct compiled calls pass NULL for that unused
operand. Dereferences, comparisons, unknown/indirect calls and other uses
retain their ordinary contracts. Explicit source argument tags, LLVM
non-null/dereferenceable requirements and by-value copies remain intact.
Stock verification checks the actual resulting program; no scalar-pointer
conversion, verifier change, hand-written replacement or signature list is
introduced. The diagnosed function is the original source-derived weak
`sigaction_compat_abi` definition, not a separately written body.

**Paired four-vCPU KVM, identical retained R image and loader:**

| Accepted provider set | Baseline | New compiler rule |
| --- | ---: | ---: |
| Built / stock admitted / reloaded / bound | 19 / 19 / 19 / 19 | 19 / 19 / 19 / 19 |
| Exercised / clean running | 17 / **16** | 17 / **17** |
| Accepted-set load / bind failures | 0 / 0 | 0 / 0 |
| Native fallbacks | **17** | **0** |
| `sigaction_compat_abi` compiled calls | 2 | **19** |
| Total compiled calls | 1,802 | 4,666 |
| BusyBox output equals native / first divergence | yes / -1 | yes / -1 |

All 19 providers are rebuilt from their original cut units with the existing
unified `build_one` pipeline; the only compiler change relative to R's frozen
recipe is the BTF pass above. The candidate set is stock-loaded in a separate
guest before all accepted objects are reloaded, bound and exercised together.
The final compiler rebuild reproduces all 19 executed ELFs byte for byte.
Executable sections change only in the two providers with unused native
pointers: the affected signal function and the disabled rseq syscall stub;
the latter retains its native `-ENOSYS` result.
Both composed guests exit zero, and native before/after-unbind controls match
with zero bindings left. Total calls vary with background kernel activity;
only the **2 -> 19** calls in the affected function and **17 -> 0** fallback
movement are attributed to this fix. `kernfs_active` and
`tracefs_d_revalidate` remain bound but unexercised.

R's preceding full **994-root / 106,494-event** matching-image round built
**751**, admitted/bound **19**, exercised **17**, and ran **16** without fallback
(`results/r-unified-6dff-20261005.tar.gz`). This accepted-set rerun moves clean
running **16 -> 17 (+1)**, admission **19 -> 19 (+0)**. It does not recompile
the other 975 roots or claim new full-cohort admissions. The latest pinned
1,031-signature slot census remains **976 accepted models (+0)**, with
28 non-struct pointer returns, nine aggregate returns and 18 missing FUNCs;
model coverage is not verifier admission or execution.

No timing is performed in this compiler-correctness run. The latest valid S
HPET complete-bridge measurements remain **31.199 ns scalar / 53.272 ns packed**
on the separate S #84 image, with overlapping control ranges and no established
speedup. Its [isolated stage measurements](#size-checked-native-contexts-from-btf-2026-10-05)
remain gate/epoch **13.616 ns**, accounting **11.313 ns**, scope **5.178 ns**,
held JIT **5.737 ns**; these loops are not additive attribution. Those costs
are still above the historical 13–14 ns in-program reference. This step's
measured improvement is composed breadth and elimination of fallback.

**R / I:** rebuild the BTF pass and replace it in both `pre_entry_steps` and
the later `ebpfos-btf-types` step. The current NULL-aware native bridge and
slot API already work on this image; no native-image rebuild or new entry
format is required for this fix. Full-round codegen/admission changes remain
for R's next unified round. Four host suites pass: type recovery, imports,
source-record matching and globals. The import regression checks unused and
forwarded arguments, mixed used/unused arguments, preserved explicit and
LLVM non-null contracts, and repeat-pass idempotence.

Linux **7.1.8**, kernel **`6dffecb3079054ffbb5fdc1e00c6edbb8cd602f0`**,
frozen compiler **`cabdff8f5a6e2baf015c43435986b1376e27e805`** plus this rule,
LLVM **18.1.3**, four vCPUs / 3 GiB / KVM. Image SHA-256
`fe1c96e094658c523ae17f3883a434447fa567cd4a10b4c72145873c7e09fbd1`;
executed verifier source SHA-256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Raw stock and composed transcripts, object hashes/disassembly/BTF, compiler
reports/configuration, the rejected tag-only attempt and a repaired subset
report invocation are in **`results/s-unused-pointer-contract-20261005.tar.gz`**.
The initial baseline guest completed correctly; its reporter was supplied
the full prior load table for a 19-row subset, then replayed with the matching
filtered table without rerunning the guest. No image or IR is in the archive.
One S kernel variant is retained, completed results are compressed, and the
small provider build was removed after its completed evidence was archived.

### Size checked native contexts from BTF (2026-10-05)

Kernel **`dd9ff6c42`** removes unused argument-slot work from the full-BTF
native context entry. Stock tracing verification exposes only the native
prototype's flattened argument words. The architecture marshaller now
allocates that range, preserving `ctx[-1/-2]` count/IP metadata and its
separate result slot. The raw-context route still allocates and initializes
all twelve slots. This is one generic layout choice at publication, with
no signature list, new pointer authority, ftrace or per-call accessors.
The packed diagnostic frame shrinks **128 -> 64 bytes** and removes **eight
unused-slot stores**; zero arguments use 32 bytes. Direct global exports,
native lease/fault APIs, opaque layout, epochs, drain and rollback are
unchanged. R/I continue using the [same binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).

**Correctness on real four-vCPU KVM:** Linux **7.1.8 #84**, LLVM/LLD
**18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO, four vCPUs / 3 GiB, HPET.
The full suite passes **50 positive stock loads / seven expected verifier
rejections**. Stock verification rejects an undeclared typed-context word;
the raw native entry demonstrably retains initialized word 11. A zero-argument
native entry passes **1,000 exact calls**, including function IP, argument
count and an out-of-range `get_func_arg` helper result. All previous scalar,
wide/packed by-value, borrowed/referenced/NULL pointer, first-fault, bounded
step, ownership, stale rollback and rebind checks pass. Three four-CPU
checks each account for **262,144 calls**, zero errors/active leases.
Held-call drains are **188.174–200.419 ms**, with the existing 150 ms assertion
unchanged. Model censuses on both complete guest and canonical BTF remain
**976/1,031 (+0)**: **28 non-struct pointer returns / nine aggregate returns /
18 missing FUNCs**. These fixtures are separate from cohort running functions.

**ABBA complete compiler-bridge timing**, same ELF providers/driver:

| HPET paired median, ns/call | Old A (#83) | New A (#84) | New B (#84) | Old B (#83) |
| --- | ---: | ---: | ---: | ---: |
| Native scalar oracle | 4.886 | 5.006 | 4.049 | 4.843 |
| Scalar compiler bridge | 30.743 | 30.953 | 31.199 | 33.842 |
| Native packed oracle | 16.579 | 16.656 | 16.734 | 17.701 |
| Packed compiler bridge | **56.170** | **55.897** | **53.272** | **53.875** |

Each guest stock-loads **134 providers**, composes/exercises **three fixtures**,
and checks **12,000 ordinary compiled calls**, zero ordinary fallbacks,
mismatches, active leases or attach links. The **7,000 intentional misses**
remain separate. All 128-rebind/two-caller checks have exact compiled counts:
old A **44,402,000**, new A **42,007,000**, new B **44,763,000**, old B
**46,209,000**; zero fallbacks/mismatches/active leases. Each timing provider
has **1,622,016 exact entries**. Eight checked sub-batches, alternating path
and size order, two warmups and 31 retained pairs; compiler counters are
included. The native diagnostic fixture also adds the zero-argument test.
Packed source/bridge definitions and the bound provider bodies do not change.

Observed packed median movement is **-0.273 ns forward / -0.602 ns reverse**.
New A/B p10–p90 are **48.477–62.729 / 41.496–61.028 ns**, overlapping both
controls. The unchanged scalar control varies more, so **no causal speedup is
established**. The structural reduction is the smaller frame and fewer stores.
Costs remain above the historical **13–14 ns** in-program call, which is a
different fixture.

**Same-image isolated-stage diagnostics**, paired HPET median in ns/call:
gate/epoch **13.616**, invocation accounting **11.313**, stock callbacks
indirect/direct **5.016 / 7.328**, step/result scope **5.178**, JIT body in a
held batch scope **5.737**. Complete diagnostic leases are **27.536 ns global /
47.110 ns context**; the argument-aware API measures **28.448 / 43.058 ns**.
Its tiny native/linked controls are **5.772 / 6.738 ns**. These are separate
loops, not additive attribution of the full compiler bridge; patch/jump,
argument packing and return are not individually isolated here. The wide
ranges include negative paired slopes from noise and must not be interpreted
as physical negative stage costs. Both gate/epoch and accounting remain
substantial costs.

**At this preceding step, matching BusyBox was the c775 round:** **747 built /
19 admitted, reloaded and bound / 17 exercised / 16 clean running**, **3,881
compiled calls / 17 old-image native fallbacks**, identical stdout and **zero
accepted-set reload/bind failures**. This S change moves the main count **+0**.
Its **20 ABI load failures** split into **13 imported variadic calls / seven
aggregate-return calls**; the diagnostics identify `_printk`, `logfc`,
`kasprintf` and struct-returning imports/targets. Stock `btf_distill_func_proto`
rejects those prototypes. Its **26 non-struct pointer entry failures** remain:
stock kptr fields require STRUCT pointees and stock struct_ops pointer returns
require the exact referenced BTF pointee. This patch changes neither rule.
These are type/ABI exclusions, not a new slot shape list or scalar-pointer
transport. R's next matching full round must establish any cohort gain.

Image SHA-256:
`bfc88d2f715eafa2512135ec7361659756d87afd04eb692ccc56ee7457bcdb49`.
The frozen S variant retains the executed verifier SHA-256
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`
and BTF decoder
`66f175e2b5149d6e1aa4c2c3c7ebd6110091f9358003fed7e585126225c22d6a`;
later shared authority/export-tag changes are outside this variant. The tested
marshaller patch matches the committed kernel. Raw guests, failed helper-script
invocations, exact sources/configurations, latest cohort summary and commands
are compressed in **`results/s-typed-frame-20261005.tar.gz`**. One S kernel
build is reused; the obsolete S bpftool build is removed. Images and IR stay
under `.build`. The cached-image regression runner is now executable.

### Declared typed-pointer return channel (2026-10-05)

Kernel **`dc7d3232d`** and the C++ publisher fix a generic non-verifier
publication exclusion. A stock-admitted pointer-return provider used both
its return map and an ordinary state map with the same eight-byte native
kptr type. L1 selected by shape alone and rejected publication with
**EPROTOTYPE (errno 91)**. The baseline guest records the successful stock
load and failed publication; no running result is claimed from that run.

LLVM now declares its result value type with the standard BTF declaration
tag **`ebpfos.component.pointer_result`**, index `-1`. L1 selects that map at
publication. The tag supplies **no pointer authority**: stock verification
still checks each kptr store, and publication still requires the native
prototype's exact BTF pointee, PERCPU_ARRAY shape and owned-reference
destructor. A marked wrong type, two marked channels and two ambiguous
unmarked channels reject before publication. One unmarked matching channel
remains compatible. This is an ABI role declaration needed by an observed
ambiguity, not a program identity/provenance check. Native entry, epochs,
drain, rollback, fault status and opaque lease layout do not change.

**Real four-vCPU KVM:** Linux **7.1.8 #83**, LLVM/LLD **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO, four vCPUs / 3 GiB, HPET. The two-map provider now binds
and returns the exact native pointer or NULL. Three independently
stock-admitted negative providers reject publication with EPROTOTYPE and
**zero entries**, while the prior binding serves another **3,000 native-equal
calls**, zero ordinary fallbacks/active leases. The complete existing suite
passes **49 positive stock loads / six expected verifier rejections**,
balanced borrowed/referenced pointer results, faults, steps, held-call
drain, stale rollback and rebind. Three parallel checks each account for
**262,144 calls**. Both complete guest/canonical model censuses remain
**976/1,031**; exclusions are **28 non-struct pointer returns / nine aggregate
returns / 18 missing FUNC records**. Model coverage and these diagnostic
fixtures do not establish a new cohort running function.

One preliminary final-image run failed the existing held-call/drain assertion,
which includes a **150 ms** minimum, before reaching the pointer test. That
run did not print its individual conditions, so the failed condition is not
established. Its raw failure is retained. The assertion is unchanged; the
retry passes, with held calls about 200 ms
and observed drains **161.721–199.977 ms**. Added raw duration output makes
future failures diagnosable. No verifier limit or test threshold is relaxed.
Referenced-result lifecycle/ownership checks also pass.

The actual LLVM providers were regenerated on this **same image**, including
the new result declaration. Their bridge guest passes all **134 stock loads**,
**three composed/exercised fixtures**, **12,000 ordinary compiled comparisons**,
zero ordinary fallbacks/mismatches and **7,000 intentional** unbound/closed/NULL
misses. Its 128-publication/two-caller check accounts for **41,707,000 calls**,
all compiled, zero fallbacks/mismatches/active leases; each timing provider
accounts for **1,622,016 exact entries**. No attach links enter native calls.

| Complete path | HPET paired median, ns/call | p10–p90 |
| --- | ---: | ---: |
| Scalar native oracle | 5.493 | 3.047–10.273 |
| Scalar compiler bridge | 31.401 | 24.603–48.353 |
| Packed native oracle | 16.299 | 11.807–21.934 |
| Packed compiler bridge | 53.646 | 44.630–64.923 |

Paired bridge-minus-oracle medians are **25.522 ns scalar / 39.332 ns packed**.
Eight checked sub-batches, alternating path/size order, two warmups and 31
retained pairs. Compiler counters are included. Previous same-harness
medians were **29.987 / 53.021 ns**; distributions overlap. This publication
change adds no per-call work and establishes **no speedup or causal slowdown**.
The historical **13–14 ns** in-program call is a different fixture. Observed
movement: **stock-loaded two-map provider rejected → bound, native-equal
execution**, while bad/ambiguous declarations still reject.

**Latest completed BusyBox is now R's `c775e673d` round (`cabdff8f`):** **1,009
roots / 747 emitted / 19 admitted, reloaded and bound / 17 exercised / 16 clean
running**, **3,881 compiled calls / 17 native fallbacks**, identical stdout,
**zero accepted-set reload/bind failures**. All 17 fallbacks remain in its
old-image `sigaction_compat_abi` entry. That cohort, compiler, image and cut
policy differ from the earlier 260 round; this S diagnostic changes its main
metric by **+0**, not 18→16. The raw completed R summary is copied into S's
archive. R/I should rebuild the compiler and kernel together using the
[binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot);
ordinary maps no longer exclude a declared compatible return channel.

Image SHA-256:
`7983fcac2fa7db0a94dd39e7c2bbc2740f01852e6edc04e6fdfaae3ae87b20ff`.
The frozen S variant excludes later shared authority/export tags; the new
result-selector code is identical to the committed kernel. Stock verifier
and BTF decoder hashes remain unchanged. All **12 publisher host regressions**
pass, including binary-BTF declaration checks. Raw failed/passing guests,
source identities and configurations are compressed in
**`results/s-pointer-channel-20261005.tar.gz`**. The image and large IR stay in
`.build`; one active S kernel build is reused. Five completed S tool-output
directories were deleted before building; no other lane's outputs were touched.

### Packed by-value native arguments (2026-10-05)

Kernel **`39fdd90f8`** and the C++ `route_publish.cpp` change repair two
observed failures in the full-signature entry. A diagnostic native function
takes a scalar, a packed nine-byte record containing a byte and an unaligned
u64, then another scalar. Its body and retained oracle are ordinary Clang
output; LLVM emits both its actual native bridge and checked program root.
No product signature case or handwritten replacement is added.

The first four-vCPU KVM run failed stock admission: LLVM's aggregate memcpy
became byte loads at context offsets 9–15, which the tracing verifier rejects
as nonmultiples of eight. The compiler now reads complete volatile context
words into aligned local storage before decoding by-value bytes. LLVM can
optimize the local copy without narrowing the context access. With that
compiler change alone, stock admission succeeded, but **1,000/1,000 compiled
calls returned incorrect results**. The x86 marshaller inferred registers
from aggregate size; SysV instead passes this packed record on the stack,
leaving the following scalar in a register.

L1 now walks the argument's binary BTF member layout, through records,
unions, arrays and modifiers. An unaligned native integer/pointer member
marks the argument MEMORY. The existing architecture save/restore code honors
that flag without consuming argument registers. Stack padding cleanup uses
the actual stack argument's size. SSE/x87 and wide integer aggregate members
remain unsupported. The walk rejects nesting at depth 32 to protect kernel
stack: a guest check shows that stock BTF validation accepts both 31- and
32-record chains, while L1 accepts the former and rejects the latter with
E2BIG. No verifier code, analysis, budget, pointer authority or native lease
layout changes. There is no ftrace or attach link on the entry path.

**Final real KVM:** Linux **7.1.8 #82**, LLVM/LLD **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO, four vCPUs / 3 GiB, HPET. All **134 program loads** pass
stock verification. **Three diagnostic fixtures compose and execute**, with
**12,000 ordinary compiled comparisons, zero ordinary native fallbacks or
mismatches**, and **7,000 intentional** unbound/closed/NULL-contract fallbacks.
The packed fixture contributes **4,000** correct bound comparisons, including
drain/resume, stale rollback and atomic rebind. The scalar two-caller stress
performs 128 fresh publications and **45,566,000 compiled calls**, with exact
entries, zero fallbacks, zero mismatches and zero active leases. Timing adds
**1,622,016 exact entries per scalar/packed provider**.

The existing full L1 suite passes on the **same image**: **46 positive stock
loads / six expected verifier rejections**, fault and step channels, pointer
results with balanced ownership, rollback/drain and three **262,144-call**
parallel checks. Referenced-result drain is **204.065 ms**. Both complete
guest and canonical BTF censuses remain **976/1,031**, with **28 non-struct
pointer returns / nine aggregate returns / 18 absent FUNC records**. This is
signature transport coverage, not a claim that 976 functions run composed.

| Complete path | HPET paired median, ns/call | p10–p90 | Full 32,768-call median |
| --- | ---: | ---: | ---: |
| Scalar native oracle | 4.454 | 0.753–8.859 | 8.879 |
| Scalar compiler bridge | 29.987 | 23.491–38.938 | 36.981 |
| Packed native oracle | 13.851 | 8.051–18.998 | 19.301 |
| Packed compiler bridge | 53.021 | 48.203–60.383 | 60.395 |

Paired bridge-minus-oracle medians are **26.399 ns scalar / 40.612 ns packed**.
Eight checksum-checked sub-batches, alternating paths and sizes, two warmups,
31 retained pairs; HPET remains selected. Compiler counters are included.
The previous scalar bridge measured **32.142 ns**; its distribution overlaps
this run, so no speedup is established. The historical **13–14 ns** in-program
call uses a different fixture and is not an additive stage measurement.
The observed movement is **stock rejection, then 1,000 wrong results →
stock admission and 4,000 correct packed calls**. An intermediate passing
image measured **31.390 / 51.805 ns scalar/packed**; its logs are retained too.

**Latest composed BusyBox remains R's completed `26081f95a` round:** **143
emitted / 22 admitted, loaded and bound / 19 exercised / 18 clean running**,
**6,629 compiled calls / 17 native fallbacks**, identical stdout, **zero
accepted-set reload/bind failures**. Those old-image NULL-guard fallbacks
require R's matching rebuild; this diagnostic claims **+0** main-count gain.
R/I should pair the kernel fix with the compiler's full-word byval copy;
the existing [native binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and epoch/fault API are unchanged.

Image SHA-256:
`0bfef06cfecd64a8dc47d86dde80301f082aff0bdf3c6e36508f54f56bb0759d`.
This frozen S variant excludes later shared authority/export-tag changes;
the marshaller and component-model source match the committed kernel files.
Stock verifier/BTF decoder hashes remain the recorded prior identities.
Raw failures, passing guests, source snapshots, hashes, census rows and host
tests: **`results/s-packed-entry-20261005.tar.gz`**. All 12 publisher host
regressions pass. Images/IR stay in `.build`; one active S source/build pair
is reused, completed results are compressed, disk **78–80%** during this run.

### Native entry across concurrent publication (2026-10-05)

Kernel **`6dffecb30`** fixes an observed native-entry fallback during rebind.
The RCU reader can select the old immutable bundle before publication, then
find that publication retired its binding before invocation acquisition.
The typed entry immediately returned ESHUTDOWN, even though a valid new
bundle was already active. The compiler then fell back to native without
executing BPF. A four-vCPU KVM regression using the actual LLVM native bridge
reproduced **66 fallbacks in 45,858,000 calls**, across 128 replacements and
two concurrent callers pinned to different CPUs. Native output still matched;
exact entries equaled compiled calls, and all active counts returned to zero.

A single optimistic retry was insufficient: it left **one fallback in
45,053,000 calls**. The final implementation retains the same RCU hold and,
only after a retirement collision, takes the root publication lock through
fresh bundle selection and invocation-count acquisition. It repeats the gate,
native BTF and NULL-contract checks. Publication cannot retire that selection
before its count is acquired; the lock is released **before any BPF instruction
runs**. The ordinary path takes no lock. Failure releases the stock callback,
lock and lease; no executed BPF body is retried or replayed. The API, matching
runtime BTF layout and full native C signature are unchanged. R/I can rebuild
with this kernel using the existing
[binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).

**Final stock KVM:** Linux **7.1.8 #77**, LLVM/LLD **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO, four vCPUs / 3 GiB, HPET. **44,470,000 / 44,470,000**
concurrent bridge calls compile and execute, across 128 fresh publications;
**zero ordinary fallbacks, mismatches or active leases**, exact entry counts,
and correct retirement epochs. All 132 provider loads in this guest pass
stock verification (two original scalar/pointer objects, two initial
replacements, 128 further scalar replacements); there are no attach links
or load/bind failures. The initial **8,000** scalar/pointer comparisons,
**5,000 intentional** unbound/closed/NULL-contract fallbacks, gate drain,
resume, stale rollback and rebind still pass. The timing phase accounts for
another **1,622,016** exact entries, with zero active leases.

The existing full L1 suite also passes on this same image: **46 positive stock
loads / six expected verifier rejections**, first faults and wrong entries,
borrowed/referenced pointer results, retained steps, native caller metadata,
NULL permissions, stock statistics, held-call drain and rebind. Three
**262,144-call** parallel checks cover the context slot and both native
backends with exact accounting. Referenced-result drain is **204.027 ms**,
closed EAGAIN, stale ESTALE, reference counts balanced. These bounded checks
do not establish safe native replay after earlier effects.

**Complete compiler bridge cost:** median paired HPET slope **32.142 ns/call**,
p10–p90 **25.722–37.349 ns**; native oracle **5.012 ns**, range
**2.748–7.712 ns**. Full 32,768-call batch medians are **38.071 / 8.992 ns**.
The unchanged baseline's timing phase passed before its rebind failure and
measured bridge **29.610 ns**, range **24.086–37.059 ns**. Distributions
overlap; no speedup or causal regression is established. The observable
movement is **66 -> 0 rebind fallbacks**. Eight checked sub-batches per sample,
alternating paths/sizes, two warmups and 31 retained pairs; HPET stays selected.
The bridge includes compiler counters. The historical **13–14 ns** linked
Linux-callee cost is a different fixture; it is not a same-image control here.

**Signature models:** the complete archived canonical census still accepts
**976/1,031 (+0)**: 28 non-struct pointer results, nine aggregate returns and
18 absent BTF FUNCs remain excluded under stock kptr/model constraints. This
is model coverage, not admission or running. Some guest-BTF model rows were
interleaved with device discovery messages; the complete canonical rows and
original serial stream remain in the raw archive.

**Latest composed BusyBox:** R's completed `26081f95a` round remains **143
emitted / 22 admitted and bound / 19 exercised / 18 clean running**, **6,629
compiled calls / 17 fallbacks**, identical stdout, zero accepted-set
reload/bind failures. Its old-image `sigaction_compat_abi` fallbacks are a
different cause; this rebind fix does not claim to remove them without a
matching rebuilt round. Main compiled/admitted/bound/running gain: **+0**.
Confirmed from `results/r-unified-260-20261005.tar.gz`,
`composed/composition-load-summary.json`.

Final image SHA-256:
`7085d475eb76fde0ac0425057ed0c072c5985209c55d2e0aebae2f82efa253be`.
This frozen S variant retains the prior NULL-aware runtime and excludes later
shared authority/export-tag changes; the core entry function includes the
exact committed retry. Stock verifier and BTF decoder hashes are unchanged.
Raw failed baseline, failed single retry, passing final run, full-suite run,
compiler reports, source snapshots and hashes:
**`results/s-rebind-entry-20261005.tar.gz`**. Images/IR stay in `.build`; the
same single S kernel build directory is reused. No obsolete S build directory
remains; completed results are compressed. Shared disk stayed at **79–80%**
during this run.

### LLVM native bridge through the published slot (2026-10-05)

The full-signature slot, native lease/fault API and typed struct-pointer
result channel are already pushed (kernel `de109b8a1`, `4a73cdb32`,
`034ca9998`, `c58c6a6dc`, NULL-aware entry `983303c45`). This step closes the
remaining focused-test gap between host-mocked native bridges and the real
L1 entry: **the actual LLVM-generated bridge now executes in KVM**.
No new kernel entry, verifier rule, signature adapter or product generator
is added. R/I retain the
[binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot);
rebuild native bridges with the matching runtime BTF and corrected compiler.

`run-bridge-kvm.sh` uses the existing S source/build pair and compiler cache
prepared by `run-slot-kvm.sh`. It compiles two unchanged diagnostic native
definitions from `slot-bench.c` in normal Kbuild with the actual C++ entry and
binding plugins, then builds their BPF providers from the untouched original
Kbuild bitcode. The test owner calls the compiler-named bridge and retained
native oracle alias with the original C prototype. Python reads compiler
JSON for fixture symbol options and roles and reports logs; it produces no
code, BTF or IR. Source roles are frozen at bootstrap; normal `resolve_btfids`
and libbpf resolve native FUNC IDs against the final executing image.
Both binding reports select `null_contract: "published-export"` and derive
**224-byte** lease storage from runtime BTF. Scalar returns use the checked
global export; borrowed struct-pointer returns use the stock-verified context
root and exact typed kptr channel. Returning pointers as scalar bits remains
forbidden.

Reproduce on the prepared S variant (the script reuses that build directory):

```sh
sh experiments/s-composed-perf/run-bridge-kvm.sh \
  .build/s-entry-src .build/kernel-s-entry results/s-generated-bridge-repeat
```

`S_BRIDGE_GUEST_ONLY=1` reuses the image/providers while rebuilding only the
userspace test driver; `build-mode.txt` distinguishes that diagnostic retry.

**Correctness:** Linux **7.1.8 #75**, four-vCPU / 3 GiB KVM, LLVM/LLD
**18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO, HPET. Two providers load, publish and execute; two fresh
replacement objects also pass stock admission. Scalar/global JIT is **112
bytes**, pointer/context JIT **215 bytes**. Across **8,000 ordinary compiled
calls**, native scalar values (including high bits) and pointer/NULL result
identities match exactly, with **zero ordinary fallbacks**, zero load/bind
failures and zero attach links. Another **5,000 intentional native fallbacks**
cover unbound storage, closed gates and a NULL input to the conservative
non-null checked-context contract. Drain/resume, stale ESTALE rollback and
atomic rebind pass, with exact **3,000 retired / 1,000 new** entries per role
and zero active leases. Timing adds **1,622,016 exact scalar entries**. This
test does not inject a fault after effects or establish safe native replay;
the previously published first-fault/ownership/step tests remain the evidence
for those unchanged L1 mechanisms.

The first guest exposed a diagnostic loader bug: its maps-only program-info
query retained nonzero JIT output lengths with NULL output pointers, causing
EFAULT before publication. The driver now uses a fresh maps-only query, as
R's owner already does. That failed log is preserved rather than counted as
a successful composition. The retry reused the identical image and providers;
the final run rebuilds the cleaned-up fixture and both providers.

**Timing:** the final rebuilt image gives the complete scalar bridge,
including the compiler's compiled-call counter, **29.797 ns/call** median
paired slope, p10–p90 **23.533–37.000 ns**; the 32,768-call batch median is
**36.243 ns/call**. Native oracle slope is **4.955 ns**, range
**0.700–8.527 ns** (full-batch median **8.924 ns**). Paired bridge overhead is
**26.564 ns**, range **15.847–33.114 ns**. The first successful image measured
bridge **32.882 ns**, range **26.512–40.729 ns**, native slope **1.482 ns**
with a noisy **-4.628–8.075 ns** range. The overlap does not establish a
speedup from diagnostic cleanup. Each sample aggregates eight checked
2,048/4,096-call sub-batches; paths and sizes alternate, with two warmups and
31 retained pairs. HPET stays selected throughout. These are
the full compiler bridge and its native control, not just a C test owner's
direct L1 lease. They are different fixtures from the historical **13–14 ns**
in-program call; no causal speedup or per-stage attribution is claimed.

**Coverage and main metric:** the archived 1,031-function model remains
**976 supported (+0)**; exclusions are 28 non-struct pointer results, nine
aggregate returns and 18 absent BTF FUNCs. Stock kptr transport requires a
STRUCT pointee, and stock architecture function-model construction rejects
struct/union returns. This is model coverage, not stock admission or running.
The latest completed R round (`26081f95a`, 991-function cohort) reports
**143 emitted / 22 admitted and bound / 19 exercised / 18 clean running**,
**6,629 compiled calls / 17 native fallbacks**, identical BusyBox stdout.
Accepted-set reload/bind failures are **zero**. The counts are confirmed by
`composed/composition-load-summary.json` in
`results/r-unified-260-20261005.tar.gz`; the 17 fallbacks remain in
`sigaction_compat_abi` on that older compiler recipe. This diagnostic adds
**zero** to BusyBox compiled/admitted/composed/running counts, and does not
claim to remove those fallbacks without a rebuilt matching cohort run.

Final image SHA-256:
`3c14ddacd5c7f76794fed12c6dbb914e6e4d3e3500bc767ff8639bc9f8fe78ea`.
Stock verifier source SHA-256:
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
stock BTF decoder matches the preceding NULL-aware image. This frozen S
variant excludes later shared effect-authority and linked-export-tag changes;
it is not the current R BusyBox image.

Raw first failure, retry, final rebuilt run, compiler reports, stock verifier
logs and hashes are archived under `results/s-generated-bridge-20261005.tar.gz`.
Images, bootstrap BTF and bitcode remain in `.build`, using one S kernel build
directory. No obsolete S build directory remains; completed results are
compressed; the shared volume was 79% before this build and 80% afterward.

### Match the full caller entry service ABI (2026-10-05)

`route_binding.cpp` assigned service integer widths by parameter position:
positions two and six were 64 bits, all others 32. Consequently it rejected
the valid **seventh, 64-bit logical caller** of
`ebpfos_component_typed_enter_caller_args`. Native functions containing LLVM
`returnaddress` silently kept the legacy blanket NULL guard even when the
matching kernel exposed the NULL-aware caller API. The new regression fails
with `legacy-nonnull` before the fix. The compiler now compares every
binary-BTF parameter against the corresponding **emitted LLVM parameter
type**, preserving argument count, pointer kind and integer width checks.
All **nine host binding tests** pass, including a nullable pointer call that
uses the seven-argument service, passes the bitmap and logical caller, and
records **two compiled / zero fallback** calls. Host mocks remain compiler
diagnostics, not KVM execution evidence. No kernel or verifier change is needed.

**R / I handoff:** use the unchanged
[native binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and rebuild compiler plugins and native bridges. Caller-capturing functions
should now report `null_contract: "published-export"` with matching new
runtime BTF. Ordinary six-argument bindings were already selected correctly;
this fix does not claim to remove `sigaction_compat_abi`'s 17 fallbacks from
an old, unrecompiled image. The full native signature, separate fault/result,
epoch, drain and rollback interfaces remain unchanged.

**Stock KVM:** Linux **7.1.8 #73**, LLVM **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO, four vCPUs / 3 GiB, HPET. All **46 positive fixture loads
/ six expected verifier rejections** pass. The new native C diagnostic uses
the real seven-argument L1 API and a stock-checked global export that queries
the caller. It executes **2,000 native-equal calls** with mixed NULL/non-null
pointer arguments and a full-width caller value; it checks **1,000 ENODATA
first faults** without caller metadata and **1,000 EPROTO faults** when only
the caller's upper bits differ. Stale non-null publication preserves the
nullable caller contract. Exact **4,000 entries**, zero active leases and no
fault replay. This KVM fixture calls L1 directly; the compiler-generated
native caller bridge itself is exercised by the host test, not this guest.
Prior pointer ownership, retained steps, recursion, statistics, both
**262,144-call** native backends, drain and rebind checks pass. Referenced
result drain is **203.810 ms**, closed EAGAIN, stale ESTALE, ownership balanced.

Image SHA-256:
`21954d3c365469e741daa68f8427d889041afc72d84a168162e25f19d2a135bd`.
The frozen S L1 runtime and stock verifier/BTF decoder match the preceding
NULL-aware entry image; only diagnostic fixtures change. This snapshot still
excludes the later shared effect-authority and linked-export-tag changes.
No removed Python generator is restored or called; Python only runs tests
and reports logs. Raw compiler failure/success, KVM logs, sources and timing
are archived in `results/s-caller-entry-20261005.tar.gz`. One active S kernel
source/build pair is reused; images and IR remain outside results.

**Timing on the same image**, median paired slopes in ns/call:

| Path or isolated stage | Cost |
| --- | ---: |
| Native tiny body | 6.908 |
| In-program linked tiny body | 5.217 |
| Legacy global / context lease | 29.115 / 45.643 |
| NULL-aware global / context lease | **27.922 / 46.652** |
| Gate / epoch | 9.736 |
| Invocation accounting | 11.985 |
| Stock callbacks, direct / indirect | 6.182 / 6.033 |
| Result / step scope | 6.506 |
| JIT body | 6.707 |

Eight checked 2,048/4,096-call sub-batches per sample, alternating API order,
two warmups and 31 retained pairs. HPET stays selected and each backend has
**3,244,032 exact entries / zero active leases**, zero timing failures,
fallbacks and entry attach links. Paired NULL-aware minus legacy medians are
**-1.383 ns global / +1.170 ns context**, with p10–p90 ranges
**-12.225–9.342 / -10.637–10.715 ns**. No measurable six-argument API regression
or speedup is established. The compiler matcher fix does not change this
kernel path; the seven-argument caller variant is not separately timed.
Accounting remains the largest isolated stage. Stages are not additive
attribution; compiler bridge counters, pointer bitmap construction, native
call-site patch/jump and return-only cost are not separately measured. The
historical **13–14 ns** Linux-callee control is a different workload.

Both guest and archived canonical models remain **976/1,031 (+0)**, with
28 non-struct pointer results, nine aggregate returns and 18 absent FUNCs.
Stock `btf_find_kptr` accepts STRUCT pointees only; stock
`btf_distill_func_proto` rejects struct/union returns. The stock struct_ops
return rule also requires an unmodified referenced pointer with the exact
return BTF type. None permits returning scalar addresses as pointers.
The latest completed R round remains **758 emitted / 17 admitted and bound /
15 exercised / 14 clean running**, **989 compiled calls / 17 fallbacks**,
identical BusyBox output on the **1,020-function a306** cohort. All accepted
objects reload/bind, so accepted-set load/attach failures are **zero**.
Source/guest: `results/r-unified-a306-20261005.tar.gz`; report:
[`runtime/NATIVE-COHORT.md`](../../runtime/NATIVE-COHORT.md#latest-completed-round-a306306fe-2026-10-05).
This compiler correction fixes the observed host entry exclusion; main
**compiled/admitted/composed/running counts move +0** until a rebuilt round
exercises it. Per-call timing movement is within noise, with no causal gain
claimed.

### Same-image timing of the NULL-aware entry (2026-10-05)

The generalized slot and native lease/fault interface are already pushed;
kernel **`983303c45`** / compiler **`06e56048`** provide the latest NULL-aware
binding. This step adds a diagnostic sampling mode for
`ebpfos_component_typed_enter_args(..., 0)` and compares it with the legacy
entry against the **same published program and epoch**. It alternates API
order and 2,048/4,096-call batch order, sums eight checked sub-batches, drops
two warmup pairs and retains 31 pairs. Neither verifier budgets nor loop
bounds change. The log reporter accepts both the archived ten-path format
and this twelve-path format, rejects incomplete path/sample sets, and reports
paired API differences. It reproduces the previous archived report.

**Four-vCPU / 3 GiB KVM, HPET throughout**, Linux **7.1.8 #72**, LLVM
**18.1.3**, Os/full LTO and INIT_STACK_ALL_ZERO. The active frozen S runtime
is unchanged from the preceding NULL-contract correctness run; only its
diagnostic ioctl fixture changes. As before, this variant excludes the later
shared effect-authority and linked-export-tag changes. Image SHA-256:
`6d3d1c9a2f328f441868f875ecac6ca983306dc19518bd5ea7d61e62ea1ab648`.
Stock verifier and shared BTF decoder hashes match the preceding report.
No TSC-derived elapsed time is used; the normal clock watchdog remains on.

Median paired slopes, **ns/call**, from two completed guests:

| Path or isolated stage | First guest | Repeat |
| --- | ---: | ---: |
| Native tiny diagnostic body | 6.401 | 5.765 |
| In-program linked tiny body | 5.338 | 4.865 |
| Legacy native lease, global export | 27.069 | 25.203 |
| NULL-aware native lease, global export | **26.237** | **27.359** |
| Legacy native lease, marshalled context | 44.432 | 49.178 |
| NULL-aware native lease, marshalled context | **46.143** | **46.311** |
| Gate / epoch lease | 8.454 | 10.555 |
| Invocation accounting | 11.743 | 11.215 |
| Stock callbacks, indirect | 4.476 | 4.710 |
| Stock callbacks, direct | 3.823 | 4.099 |
| Result / step scope | 4.689 | 5.634 |
| Program entry / JIT body | 5.110 | 5.720 |

The NULL-aware minus legacy **paired API** differences are global
**-1.613 / +0.836 ns** and context **+1.636 / -0.493 ns**. Their p10–p90
ranges span zero in both guests; no measurable entry regression or speedup
is established. Global NULL-aware slopes have p10–p90 **21.856–35.356 /
18.668–33.456 ns**, context **36.656–54.293 / 36.149–60.317 ns**. Individual
negative slopes reflect shared-host scheduling/clock noise, not negative
execution time. Accounting is the largest isolated stage in both guests.
These isolated costs are **not additive attribution** of the complete path.
The complete lease includes its native C call, epoch/gate, callbacks, selected
scope, JIT entry and return. Native call-site patch/jump, compiler bridge
counters, pointer NULL-bitmap construction and return-only cost are not
separately measured here. The bitmap in this scalar diagnostic is zero.
The historical **13–14 ns** linked Linux callee is a different workload from
the tiny body above; these numbers do not establish a paired ratio to it.

**Correctness on this image:** all **45 positive fixture loads / six
expected stock-verifier rejections** pass, including NULL/non-null epoch
replacement, stale rollback, first faults, pointer ownership, retained steps,
recursion and both **262,144-call** native backends. Referenced-result drain
is **203.951 ms**, closed gate EAGAIN, stale publication ESTALE, active zero.
Each timing guest checks **3,244,032 exact entries per backend**, half through
each API, with zero active leases, timing failures, workload fallbacks or
entry attach links. Raw results and measured sources are archived in
`results/s-nullable-cost-20261005.tar.gz` (`correctness/`, `timing/`,
`repeat/`, `evidence/`). Large images and IR stay in the reused `.build`
cache. S retains only its active source/kernel build pair; completed results
are compressed in place.

**R / I:** the [runtime binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
remains the agreed interface. Rebuild native bridges with matching runtime
BTF to use the NULL-aware API; replacing the kernel alone preserves an old
bridge's blanket guard. Epoch, drain, rollback and separate fault/result
handling remain unchanged. No removed generator is restored or invoked.

**Coverage and main metric:** both guest and pinned canonical model censuses
remain **976/1,031 (+0)**: 28 non-struct pointer results, nine aggregate returns
and 18 missing FUNC records remain excluded. This is argument/entry model
coverage, not verifier admission or running coverage. The latest completed
matching-source R round has now advanced collectively to **758 emitted /
17 admitted and substituted / 15 exercised / 14 clean running** on its
**1,020-function a306** cohort, with **989 compiled calls / 17 native
fallbacks**, identical BusyBox stdout and first divergence -1. All 17 admitted
objects reload and bind, so accepted-set load/attach failures remain **zero**;
the 17 fallbacks are in `sigaction_compat_abi`, excluded from clean running.
Source/guest: `results/r-unified-a306-20261005/`; completed report:
[`runtime/NATIVE-COHORT.md`](../../runtime/NATIVE-COHORT.md#latest-completed-round-a306306fe-2026-10-05),
commit **`5b079ce4`**. That image predates the NULL-aware binding. This timing
step moves **compiled/admitted/composed/running +0** and establishes the new
API's measured cost, with no demonstrated change against the legacy API.

### Stock nullable pointer entry contracts (2026-10-05)

The native LLVM bridge previously rejected every NULL pointer before entering
L1. R's latest completed round shows **17 native fallbacks** in
`sigaction_compat_abi`; its extracted LLVM body is empty. The original guard's
claim that unannotated global pointers require non-null inputs is incorrect:
stock `btf_prepare_func_args` models ordinary global memory pointers as
`PTR_MAYBE_NULL`. Blindly removing the guard would let a later non-null export
receive invalid arguments, so NULL admissibility must come from the bound
program, under the same epoch as its call.

Kernel **`983303c45`** caches nullable argument bits at publication using the **same stock
BTF argument decoder** used during global verification. The decoder's logic
and verifier caller are preserved; only its argument-model routine is shared,
with no verifier analysis rerun at publication. New native services are:

```c
int ebpfos_component_typed_enter_args(slot, role, native_func_id,
                                    call, typed_entry, u64 null_args);
int ebpfos_component_typed_enter_caller_args(slot, role, native_func_id,
                                    call, typed_entry, u64 null_args,
                                    unsigned long caller);
```

Bit i denotes a NULL pointer in the actual native LLVM argument i. L1 rejects
bits outside the checked global export's nullable mask with EINVAL **before
program entry or accounting**. Its root/entry, mask and authority remain in
one immutable epoch bundle. Context roots retain a conservative zero mask;
this does not extend stock native-context pointer facts. The old APIs remain
available. LLVM detects the new services in matching runtime BTF, passes the
bitmap and lets L1 validate it; absent services keep the previous native guard.
No handwritten product entry, signature-shape list, pointer-to-scalar result,
ftrace path or deleted Python generator is introduced.

**R / I handoff:** rebuild the native bridges with this compiler and matching
runtime BTF. The [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
now describes the six-argument service and seven-argument caller variant.
The publisher, ordinary C entry call, separate exit/fault status and opaque
matching-BTF storage are unchanged. The compiler report names
`null_contract: "published-export"` for the new path. Replacing only a kernel
image leaves an old native bridge's blanket guard intact.

**Correctness:** `results/s-nullable-entry-20261005/after/`, Linux **7.1.8
#71**, LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO, four-vCPU / 3 GiB
KVM, HPET. All **45 positive fixture loads** and **six expected stock
rejections** pass. The NULL-aware entry executes 1,000 nullable calls; the
non-null replacement executes 1,000 non-null calls and rejects 1,000 NULL
calls before entry. It rejects 1,000 scalar-bit masks, preserves the non-null
contract after stale publication, and leaves exact entry counts and zero
active leases. The stock verifier rejects an unannotated nullable global that
dereferences its pointer without a NULL check. Prior first-fault, pointer
ownership, retained-step, recursion, statistics, both **262,144-call** parallel
backends and held-epoch drain/rebind/rollback tests pass. Referenced-result
drain is **203.757 ms**, closed gate EAGAIN, stale publication ESTALE. Opaque
call storage remains **224 bytes**. Ordinary fixture load/attach failures and
workload fallbacks are zero; intentional pre-entry misses are counted apart.

Image SHA-256:
`52b03e654886c0c9af15f45945e8a35e8666fdd0600e8f6418cf0a414ea537ac`.
Stock verifier source SHA-256 remains
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`.
The shared BTF decoder source changes by the extraction above; its measured
SHA-256 is `66f175e2b5149d6e1aa4c2c3c7ebd6110091f9358003fed7e585126225c22d6a`.
`evidence/` retains the tested runtime, stock sources and layout. This frozen
S variant is the prior measured runtime plus this entry/decoder change; it
excludes later unrelated live effect-authority and linked-export tag changes.

All **eight host compiler-binding tests** pass, including legacy runtime
compatibility and NULL acceptance/rejection as the mock export changes.
These are compiler diagnostics, not KVM proof of the rebuilt cohort bridge.
`host/binding.log` retains the result. Two fixture setup failures are retained
in `failed.tar.gz`: an optimized-away admission call correctly fell back to a
zero-nullability context contract; the next run passed NULL/non-null checks
but lacked the newly added negative object. The final run includes that
object and passes the whole suite. No failed experiment is claimed as success.

**Timing:** correctness and publication are the critical path, so the new
six-argument entry is not separately timed in this run. The latest completed
HPET measurement (`results/s-result-channel-fault-20261005.tar.gz`, `timing/`)
is **29.565 ns global / 45.715 ns context**, versus **5.635 ns** for its tiny
linked diagnostic body. The historical Linux-callee linked control is
**13–14 ns**, a different workload. No per-call gain or regression is claimed
for the new argument check. Isolated prior stages remain gate/epoch **9.858**,
accounting **10.657**, callbacks **4.890–4.927**, scope **5.907** and JIT **4.235
ns**; these are not additive attribution.

**Disk:** only S's active `.build/s-entry-src` and `.build/kernel-s-entry`
source/build pair is retained. Two unused diagnostic build directories and
five inactive cached control images were removed before rerunning. Completed
S results are compressed in place; large images and IR remain outside
`results/`. The active source/build pair is reused, with no new kernel variant.
Completed raw data is archived as `results/s-nullable-entry-20261005.tar.gz`.

The archived signature-model census remains **976/1,031 (+0)**, with 28
non-struct pointer results, nine aggregate returns and 18 missing FUNC records
excluded. Stock kptr fields accept only struct pointers. The stock struct_ops
R0 rule requires an unmodified referenced pointer matching the return BTF
exactly; neither mechanism authorizes scalar addresses or arbitrary C pointer
returns. This round moves **no compiled/admitted/running BusyBox count** yet.
The latest completed matching-image R result is **730 emitted / 12 admitted /
12 substituted / 12 exercised / 11 running without fallback**, 1,241 compiled
calls, 17 fallbacks, identical stdout and first divergence -1, on its 993-root
5ed cohort. Accepted-set load/attach failures are zero. Raw source/guest:
`results/r-unified-5ed-20261005.tar.gz`; normalized end-to-end report:
`results/m2-repin-a306-20261005.tar.gz`. The current 1,020-root a306 cohort has
no completed full composed round. Removing the observed blanket guard is
expected to address that one workload exclusion, but **+0** is the measured
main-metric delta until R completes the rebuilt native round.

### Pointer-result channel publication and faults (2026-10-05)

Kernel **`4bce8dbbb`** skips error-valued stock map field records when selecting the native
pointer-result channel. A scalar map with an eight-byte value can legitimately
have `ERR_PTR(-EINVAL)` as its record. The previous scan checked only NULL;
adding an unrelated scalar map to a stock-admitted pointer entry crashed
publication. After that fix, the same fixture published but a call to the
pointer-result service with that scalar map silently returned a successful
native NULL placeholder. The service now records **EPROTO** through the
existing active-run-context, first-fault recorder. Typed exit releases the
unconsumed selected-channel reference. An earlier EIO remains EIO; no faulting
body is replayed by the oracle. Stock pointer-store and reference verification,
entry ABI, epochs, gate, drain and rollback are unchanged.

**R / I:** continue using the [published typed export binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).
No entry-format change is needed. The pointer service must receive the exact
publication-selected channel, including for NULL results. Extra scalar maps
are allowed and ignored by channel selection. The LLVM emitter still owns
code generation; no deleted generator is restored or called.

Raw four-vCPU KVM results are under
`results/s-result-channel-fault-20261005/`: `before/` records the publication
crash, and `publication-only/` records the false success
`expected=-71 error=0 actual=NULL`. The final `after/` run and `evidence/`
record the corrected runtime, compiler, image and stock verifier identity.
**Correctness:** Linux **7.1.8 #69**, LLVM **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO, four-vCPU / 3 GiB KVM, HPET. All **42 positive fixture
loads** and five expected stock rejections pass. The two new wrong-channel
providers pass **1,000 calls each**, including NULL/non-NULL results, balanced
`usage` and `rcu_users`, first-fault preservation, exact entry counts and zero
active leases. Both native typed backends pass **262,144 concurrent calls**
each; prior pointer, aggregate/scalar argument, checkpoint, recursion, fault,
statistics and lifecycle checks still pass. Referenced-result drain is
**203.886 ms**, closed gate EAGAIN, stale publication ESTALE. No ordinary
fixture load/attach failure or native fallback occurs. Opaque call storage is
still **224 bytes**, derived from matching runtime BTF.

Image SHA-256:
`c19235851430776b8b72cfd9f9e91b3c68ce1f06ed40d2e596e208fbb79bed09`.
The stock verifier source SHA-256 is unchanged:
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`.
Images/IR stay under `.build`, reusing one source/build pair. Completed raw
results may be compressed in place as `s-result-channel-fault-20261005.tar.gz`.

**Per-call timing on this image:** `timing/`, HPET confirmed before and after
each group, paired 16,384/32,768 calls in eight independently checked
2,048/4,096-call sub-batches, two warmups and 31 retained pairs. Median slopes
are shown below. Isolated stages are **not additive path attribution**.

| Path / isolated stage | Median ns/call | p10–p90 |
| --- | ---: | ---: |
| Native diagnostic body | 7.221 | 5.111–10.239 |
| Linked compiled diagnostic body | 5.635 | 1.140–7.321 |
| Native lease, checked global export | 29.565 | 20.212–41.129 |
| Native lease, checked context root | 45.715 | 38.781–56.665 |
| Gate / epoch lease | 9.858 | 4.443–13.602 |
| Stock callbacks, indirect | 4.927 | -3.563–7.966 |
| Stock callbacks, direct | 4.890 | 0.906–9.915 |
| Invocation accounting | 10.657 | 4.565–15.092 |
| Step scope | 5.907 | 3.243–9.064 |
| Stock JIT entry | 4.235 | 0.535–11.760 |

Scheduling noise can make individual paired slopes negative. The tiny linked
body differs from the historical Linux-callee **13–14 ns** control; this is
not an equal-work replacement of that measurement. Call-site patch/jump,
argument staging and return are included in full-path timings, not separately
isolated here. This correctness change moves an observed publication crash
and exit-zero protocol failure to successful publication and explicit
EPROTO; it claims **no performance improvement**. The previous averaged
context medians were 43.195 and 42.374 ns on another image/run; this unpaired
45.715 ns sample does not establish a regression or gain.

Archived **976/1,031** signature models remain accepted (**+0**); 28 non-struct
pointer results, nine aggregate returns and 18 missing BTF FUNC records remain
excluded. Model acceptance is not verification or composed execution. The
latest completed matching-image R round is **730 emitted / 12 admitted /
12 substituted / 12 BusyBox-exercised**, 1,241 compiled calls, 17 native
fallbacks in `sigaction_compat_abi`, byte-identical output and first divergence
-1. Its main running metric excludes that fallback function: **11/993**.
The raw completed-round report is in
`results/m2-repin-a306-20261005.tar.gz`, member
`m2-repin-a306-20261005/r-5ed-composed/report/summary.json`, and the guest in
`results/r-unified-5ed-20261005.tar.gz`. All twelve accepted providers loaded
and bound; accepted-set load/attach failures are zero. This L1 correction adds
**+0** running BusyBox functions. The current **1,020-function a306** cohort
has no completed full composed round. Its 12 d93 cross-image reload admissions
include known KOperation-ID drift and are not a safe running count.

### Skip empty pointer cleanup in scalar scopes (2026-10-05)

Kernel **`a306306fe`** removes empty pointer cleanup/transfer calls from
scalar invocation scopes. Enter initializes ownership fields to NULL. Only
the publication-selected, exact-BTF result map can populate those fields;
the pointer-result service requires that matching channel. With no channel,
context entry resets only `has_result`, and final scope exit restores its
parent without calling reference cleanup. Entries with a pointer channel
retain reset, capture, transfer and fault/step/exit cleanup. No signature
list, native function rewrite or verifier change is introduced.

**R / I interface:** the full-native-C enter/call/exit API, fault status,
result channels and [binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
are unchanged. Opaque storage remains **224 bytes** on this measured variant,
sized from matching runtime BTF. The previously requested native lease and
fault path are published; context roots use stock BTF/arch marshalling and
global exports use their checked JIT subprogram, with no ftrace or attach
link on execution. Pointer-return transport retains exact native pointee BTF.

**Correctness:** `results/s-scalar-result-cleanup-20261005/correctness/`,
Linux **7.1.8 #66**, LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO,
four-vCPU / 3 GiB KVM, HPET. All **40 positive fixture loads** and five stock
negative cases pass. Both typed backends each pass **262,144** concurrent
calls with exact counts and zero active leases. The suite also passes scalar,
aggregate and pointer arguments, borrowed/owned/NULL pointer returns, 6,000
logical ownership calls, recapture/omitted-capture cleanup, retained steps,
300 entry rejections with first-fault/parent recovery, recursion, statistics,
held-epoch rebind, stale rollback and drain. Referenced-pointer drain is
**204 ms**, closed gate EAGAIN, stale publication ESTALE. Ordinary fixture
load/attach failures and native fallbacks remain zero; intentional rejection
and pre-entry fallback cases are reported separately. Faulting bodies are
not replayed by this oracle; general post-effect native replay remains unsafe.

Image SHA-256:
`297380fa2036afac501ad5ccbc0fe2d4e64ca1d2b2476bbf022aa2473aff30ab`.
The unchanged stock verifier source SHA-256 is
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`.
`evidence/` records the tested runtime, patch, layout and native disassembly.
The existing source/build pair is reused, with images and IR under `.build`.
This frozen S variant does not include later unrelated live authority changes.

**Timing method and all outcomes:** the original short ABBA samples are
retained in `{old-a,new-a,new-b,old-b}/`. Their context medians are
**52.139, 45.693, 62.197, 45.889 ns**; the reverse comparison contradicts
the forward one, so no speedup is claimed from that phase. Instead of
changing a verifier bound or extending a kernel loop, the driver now sums
**eight independently checked 2,048/4,096 sub-batches per record**. Each pair
therefore contains 16,384/32,768 actual calls, with eight clock pairs on both
sides; the slope cancels the same constant sub-batch cost. Two warmups and
31 retained pairs remain, with HPET checked before/after each group,
per-sub-batch result/error checks and exact counts. Each native backend makes
**1,622,016** calls per replay. The five
timer programs and their stock bounds are unchanged. The log-only parser
checks aggregate/base counts and continues to read earlier one-batch records.

Averaged HPET ABBA: `results/s-scalar-result-cleanup-20261005/averaged-*/`.
All timer loads, checksums, counts and clock checks pass, with zero ordinary
failures, fallbacks and active leases.

| Diagnostic | Old A ns/call | New A | New B | Old B |
| --- | ---: | ---: | ---: | ---: |
| Native tiny body | 6.686 | 5.781 | 7.589 | 6.080 |
| Linked tiny subprogram | 7.078 | 7.488 | 4.757 | 5.071 |
| Native global-export lease | 28.434 | 29.855 | 27.520 | 28.458 |
| Native checked-context lease | **54.922** | **43.195** | **42.374** | **50.153** |
| Isolated gate/epoch pair | 8.655 | 10.161 | 7.957 | 7.953 |
| Isolated stock callbacks, indirect | 4.097 | 5.360 | 3.208 | 3.924 |
| Isolated stock callbacks, direct | 4.796 | 4.156 | 4.425 | 4.713 |
| Isolated invocation accounting | 10.582 | 11.469 | 11.134 | 10.750 |
| Isolated scalar step/result scope | **11.370** | **5.178** | **5.340** | **10.297** |
| JIT body inside a held batch scope | 5.172 | 5.798 | 5.626 | 5.444 |

The averaged context medians decrease **11.727 ns (21.4%)** and **7.779 ns
(15.5%)**; scalar scope decreases **6.192** and **4.957 ns**. Global entry
has no repeatable gain; its pure export already omits the scope. Context
new-A p10–p90 is **35.959–49.474 ns**, new-B **33.802–51.974**; control
ranges overlap. These are observed medians, not a precise speedup guarantee.
The short/averaged methods also differ in how they aggregate interruptions.
Keep their tables separate. Isolated stages are not additive attribution,
and the context body includes metadata checks/result-service work. This C
owner excludes compiler bridge counters and argument guards. The historical
**13–14 ns** linked Linux callee is a different body, not remeasured here.

**Counts:** archived slot-model coverage remains **976/1,031 (+0)**, with
28 non-struct pointer returns, nine aggregate returns and 18 missing FUNC
records excluded by current stock model/return support. This is model
coverage, not 976 verifier admissions. The latest I extension of R's frozen
c58 execution round (`893822ab`) reports **766 emitted / ten admitted / ten
composed / ten exercised**, **637 compiled calls**, zero ordinary native
fallbacks and identical BusyBox output. All ten accepted objects reload and
bind successfully. Raw `results/i-native-identity-20261005/composed/guest.log`
contains the complete composed result, exit zero and guest end. Those calls
include control/background activity; no composed trace denominator exists.
I's compiler identity fix adds 23 objects and zero running functions; S's
cleanup likewise claims **+0 composed functions**.

M2's current **993-function 5ed** cohort is still uncomposed. The retained
d93 batch reloads unchanged at **147 emitted / 12 admitted**, with canonical
projection **142 emitted / 12 admitted**, six pending build roots, zero
object-open failures, 47 BTF-resolution failures and 83 verifier rejections:
`results/m2-repin-5ed-20261005/projection/report/`. That compatibility load
does not establish running on the new cohort or image. The 1,031, 1,016
and 993 denominators are kept separate.

### Release the typed invocation count without a CAS retry (2026-10-05)

Kernel **`6566d5b6e`** makes the native typed exit use the same single, fully
ordered atomic decrement as the existing context entry. A successful enter
owns one active count through
all retained steps; final exit releases it exactly once. Retirement changes
only bit 63, and other paired exits cannot consume this call's count, so the
decrement cannot borrow into the cumulative entry sequence. Enter's retirement
and overflow checks, stock callbacks/statistics/recursion, gate, epoch lease,
fault status and pointer cleanup remain in place. The public defensive exit
API still checks for an unmatched count. There is no binding API change.

**Four-vCPU correctness:**
`results/s-native-exit-accounting-20261005/correctness/`, Linux **7.1.8 #64**,
LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO, HPET. All **40 positive
fixture loads** and five stock negative cases pass. The driver now also tests
each native typed backend under four-CPU contention: **262,144 calls** for
the global export and **262,144** for the checked-context root, in addition
to the existing context-slot contention test. Every differential agrees and
counts are exact, with zero active leases. The suite retains the 300 entry
rejections, first-fault/parent recovery, 6,000 logical referenced-pointer
calls, scalar/pointer/aggregate arguments, steps, recursion, statistics,
stale rollback, held-epoch rebind and drain. Referenced-pointer drain is
**204 ms**; closed gate EAGAIN, stale publication ESTALE. Ordinary fixture
load/attach failures and native fallbacks remain zero; deliberately tested
pre-entry native fallbacks are separate.

Image #64 SHA-256:
`fd680048c06648aef81f626148b98890341526eb921cd877b3c2a44ebe393172`.
This isolated image adds only the accounting change over the prior S runtime,
before the concurrent caller-metadata API. The stock verifier source remains
SHA-256 `575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`.
`evidence/` retains the exact tested source, patch and native exit disassembly
(one locked xadd, with no exit CAS loop). Source/build directories are reused;
images and IR stay under `.build`, outside results.

**Replay with the published caller API:**
`results/s-native-exit-accounting-20261005/current-correctness/`, Linux
**7.1.8 #65**, repeats the same passing suite with `6b53d9253`'s caller
metadata in the typed runtime. Both native contention tests, exact counts,
fault cleanup, ownership, drain and rebind pass. Opaque storage is **224
bytes**, derived from this image's BTF. This checks coexistence with the
caller metadata; its source-caller behavior has its own lane's oracle.
Image #65 SHA-256:
`99aae094e9d6c98ad6c33c5baa9f493e1d23c826a278ab786ce4be5558d7bca7`.
The kernel commit contains only S's eight-line accounting patch over that
published caller API. `evidence/current/` identifies the merged tested
source, header, call layout, disassembly and commit. Both replays freeze the
existing S runtime variant, not later unrelated live authority-table changes.

**HPET ABBA timing**, two warmups and 31 retained 2,048/4,096 pairs per run:
`results/s-native-exit-accounting-20261005/{old-a,new-a,new-b,old-b}/`.
All five timer programs stock-load, both native backends have **202,752**
exact entries per run, and ordinary failures/fallbacks/active calls are zero.

| Diagnostic | Old A ns/call | New A | New B | Old B |
| --- | ---: | ---: | ---: | ---: |
| Native tiny body | 3.276 | 3.315 | 3.340 | 3.418 |
| Linked tiny subprogram | 2.388 | 2.114 | 2.783 | 3.086 |
| Native global-export lease | **25.249** | **24.355** | **24.316** | **26.221** |
| Native checked-context lease | **46.733** | **45.693** | **45.669** | **50.527** |
| Isolated gate/epoch pair | 7.871 | 7.896 | 7.744 | 6.836 |
| Isolated stock callbacks, indirect | 6.235 | 6.738 | 6.753 | 5.693 |
| Isolated stock callbacks, direct | 7.378 | 7.461 | 7.241 | 6.699 |
| Isolated invocation accounting | 11.929 | 10.767 | 10.068 | 13.496 |
| Isolated step/result scope | 12.725 | 10.635 | 10.337 | 12.969 |
| JIT body inside a held batch scope | 10.903 | 9.956 | 10.215 | 6.108 |

Global medians decrease **0.894 ns (3.5%)** and **1.905 ns (7.3%)** in the
forward/reverse comparisons. Context medians decrease **1.040** and **4.858
ns**. Shared-host ranges overlap: global new-A p10–p90 **20.352–41.904 ns**,
new-B **20.815–34.170**. This is a modest observed reduction, not a precise
speedup guarantee. Isolated stages are not additive path attribution; their
loops differ. In particular, the accounting diagnostic already used the fast
decrement on both images, so its variation is not this patch's stage gain.
The C test owner excludes compiler bridge counters and argument guards. The
tiny linked fixture also differs from the historical Linux callee's **13–14
ns**, which these numbers do not remeasure.

The final image's separate `current-timing/` replay (including caller metadata)
passes the same five-load, exact-count and HPET checks. It measures native
**3.315 ns**, linked **2.476 ns**, native global lease **24.194 ns**
(p10–p90 **20.308–34.814**), and checked-context lease **45.547 ns**
(**28.862–67.388**). Isolated gate **7.949**, callbacks indirect/direct
**6.724/7.065**, accounting **10.518**, scope **10.078** and batched JIT
**7.510 ns**. This confirms timing on the final replay image; the isolated
ABBA pair above remains the controlled accounting comparison.

**Coverage and main metric:** archived slot-model coverage remains **976 /
1,031 (+0)**: 28 non-struct pointer returns, nine aggregate returns and 18
missing native BTF functions remain excluded. S makes no compiler/admission
or composed-function gain claim. The latest full matching-source M2 round,
`33cb32e2`, is **147 emitted / 12 stock admitted / 1,028 roots**, zero open
failures, 49 BTF-resolution failures and 86 verifier rejections:
`results/m2-fresh-d93-bf607-20261005/`. Those 12 entries are pending
substitution; full-cohort composed/exercised counts and ordinary native
fallbacks remain unmeasured. Its d93 image predates this change and the
entry-fault fix. R / I should use the unchanged
[native binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
and storage sized from the matching runtime BTF.

During this run R also pushed **`2182814c`** with a completed, separately
frozen **c58 / 1,016-function** native-binding round: **743 emitted / ten
stock admitted / ten composed / ten exercised**, **977 compiled calls**,
**zero native fallbacks** and identical BusyBox output. All ten exact accepted
objects reload and bind successfully in four-vCPU KVM. Raw
`results/r-unified-c58-20261005/composed/guest.log` records
`COMPOSED_RESULT substituted=10 exercised=10 compiled_calls=977 fallbacks=0
first_divergence=-1`, guest exit zero and guest end. Counters include control
and background calls; no composed trace denominator was collected. This is
R's execution result on its own image, not a gain from S's accounting patch
or the newer d93 cohort's running count. The 1,028-function batch's twelve
admissions still await substitution.

### Context entry rejection reaches the native lease fault (2026-10-05)

Kernel **`5ed9fab6c`** fixes a reproduced native-entry fault-path bug. A
context marshaller correctly rejected another active program, but its zero
unwind placeholder was followed by typed exit reporting success. The baseline
four-vCPU KVM run records **`error=0 result=0`**, while the retained parent
still returns **1684185300**:
`results/s-entry-fault-propagation-20261005/before/console.log`.

The callback now records **EPROTOTYPE** in the matching active run context
when its program or selected backend differs. The first fault survives.
An unrelated interrupted BPF run remains unable to fault its parent. The
lease records whether publication selected a checked context root, so a
direct-global lease cannot execute its discarded-result admission root or
read an uninitialized result scope through a context stub. Rejection executes
no checked root. The native return register remains an unwind placeholder,
with failure available through the independent typed-exit status. No native
function replay is added, and this does not make replay after effects safe.

**R / I handoff:** the full-signature enter/native-C-call/exit interface and
[binding recipe](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
are unchanged. Call the selected entry under the same currently active lease.
A parent entry can be used again after its nested child exits, not while that
child owns the active run context. Opaque call storage remains **216 bytes**
on the isolated tested image; its backend flag consumes existing padding.
Always derive storage from matching runtime BTF. I's **`6e39f1eb`** also now
emits wide/byval checked roots through this same interface, with 3,000 actual
native comparisons, rebind, fault and rollback in its separate four-vCPU KVM
fixture. Neither lane needs a context/u32 native call form or an attach link.

**Passing isolated KVM:**
`results/s-entry-fault-propagation-20261005/fault-only/`, Linux **7.1.8 #63**,
LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO, four vCPUs/3 GiB, HPET.
All **40 positive fixture loads** pass (39 → 40), alongside five stock
negative cases. New checks cover **100** mismatched-program rejections,
**100** first-fault-preservation cases and **100** wrong-backend rejections,
with **200** valid parent calls and **300** fresh-lease recovery calls.
Child/parent invocation counts are exact, active leases finish at zero,
and no rejection is replayed. Earlier scalar and aggregate/pointer arguments,
borrowed/referenced pointer returns, 6,000 logical ownership calls, steps,
recursion, four-CPU stress, statistics, gate, rollback and drain checks pass.
Held-reference drain is **204 ms**, closed gate EAGAIN, stale rollback ESTALE.
Ordinary fixture load/attach failures and native fallbacks remain zero.

The first fixed replay (`after/`, **#62**) also passes, but included another
lane's concurrent, uncommitted logical-caller metadata. It is retained as
combined-variant evidence, with its **224-byte** layout/source identified.
The final replay freezes only this fault patch over the prior S runtime,
retaining the existing source/build pair. The kernel commit stages only that
verified patch; concurrent caller source/header edits remain untouched. This
step neither commits nor claims verification of that caller API. Images and
IR stay in the existing `.build` cache, outside results.

Image #63 SHA-256:
`d7b2d3f5feee2812bdf8a88fd1f211a99d1475aba7848609690de8d51b95866b`.
The frozen variant uses the unchanged f696 verifier source SHA-256
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`;
later live import/field authority changes are not covered. `evidence/` stores
the tested source, patch, config, call layout and identities.

**Per-call HPET slope estimates on this isolated image:**
`results/s-entry-fault-propagation-20261005/timing/`, using the paired-batch
method below, two warmups and 31 retained pairs. All five timer fixtures
stock-load; each native backend records 202,752 exact calls, zero failures,
zero fallbacks and zero active leases. Clock watchdog behavior is unchanged.

| Diagnostic | Median ns/call | p10–p90 |
| --- | ---: | ---: |
| Native tiny body | 3.354 | -2.793–4.551 |
| Linked tiny subprogram | 2.402 | 1.602–2.852 |
| Native global-export lease | **25.322** | 17.788–33.008 |
| Native checked-context lease | **47.168** | 40.967–57.798 |
| Isolated gate/epoch pair | 7.988 | 1.299–11.680 |
| Isolated stock callbacks, indirect | 7.114 | 2.280–13.755 |
| Isolated stock callbacks, direct | 7.583 | -0.879–14.321 |
| Isolated invocation accounting | 10.332 | 4.683–17.549 |
| Isolated step-scope pair | 10.571 | 4.692–17.290 |
| JIT root under one batch-wide stock scope | 10.000 | 4.839–13.228 |

Stage rows are not additive attribution; neither patch/jump nor return-only
cost is isolated. Shared-host variation prevents assigning the global
**24.65–24.76 → 25.32 ns** difference to this safety fix. Context **47.17 ns**
lies within the previous **45.92–47.22 ns** repeat range. No performance gain,
historical 13–14 ns Linux-callee equivalence, cross-component caller timing
or BusyBox command-time gain is claimed. The measured change is rejection
status **success → EPROTOTYPE**, with the first EIO fault and parent retained.

**Counts:** archived model coverage remains **976/1,031 (+0)**; exclusions
are 28 non-struct pointer results, nine aggregate returns and 18 absent FUNCs.
Latest main-set handoff is M2 **`4d6d9f1e`**, pin `d93da09c4`, **1,028 traced
functions**: prior R-cut projection **146 emitted / ten admitted**, 30 roots
pending that build. The full prior R batch is 150 emitted, ten admitted,
48 resolution failures, 83 verifier rejections and nine open failures;
the unchanged P control is 780 emitted / seven admitted (+0/+0 versus 6506).
These different compiler/cut recipes are not an isolated gain from S's patch.
Raw: `results/m2-repin-d93-20261005/{r-c58/,p/}`; see
[REPIN.md](../m2-busybox-set/REPIN.md). Full unified composed remains zero,
with exercised calls and native fallbacks unmeasured pending R's native
rebuild. I's separate PELT oracle remains one composed / one exercised,
60 ordinary BusyBox compiled calls, zero workload fallbacks, identical output.
This fault fix claims **+0 compiled / +0 admissions / +0 BusyBox running**.

### Omit unused result scopes for native global exports (2026-10-05)

Kernel **`d93da09c4`** applies the existing conservative loaded-call scan to
direct global exports. A publication with no helper, kfunc, tail call or
unknown BPF subprogram can omit result/checkpoint initialization and cleanup.
Checked context roots always retain that scope; opaque calls retain it even
when their bodies appear simple. Native lease enter/exit still hold the CPU
pin, stock recursion/run context and statistics, fault tracking, exact
invocation accounting and RCU epoch. No verification, argument conversion,
return-type rule or budget changes. The selection lives in each immutable
published role, not a signature or function list.

**R / I:** the enter/native-C-call/exit binding interface is unchanged. Its
opaque call storage remains **216 bytes** on both measured images; the new
internal flag consumes existing padding. Continue to derive storage from the
matching runtime BTF. Pointer/step/fault service users retain the full scope.
The full-signature marshalling and native lease/fault handoff were already
pushed in `4a73cdb32` / `de109b8a1`; this step introduces no new compiler API.
See [runtime binding instructions](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).

**Correctness:** real four-vCPU/3-GiB KVM
`results/s-pure-export-scope-20261005/run-a/` passes all **39 positive fixture
loads**, five stock negative cases, pointer/NULL and reference cleanup, fault
without replay, resumable subprogram steps, recursion guards, four-CPU
stress, exact statistics, drain, fresh-admission rebind and stale rollback.
The new scope assertions pass: pure global **0**, opaque global **1**, checked
context **1**. Both borrowed and referenced pointer channels remain covered;
all 6,000 logical referenced-result calls balance their ownership counters.
Held-reference drain is **204 ms**, with closed gate EAGAIN and stale rollback
ESTALE. The native-global replacement test runs the old opaque export and the
new service-free export across drain/rebind. Ordinary fixture load/attach
failures and native fallbacks remain **zero**; intentional failure cases
continue to check native fallback.

**HPET ABBA timing:** `old-a/`, `new-a/`, `new-b/`, `old-b/` under that result
directory. Same diagnostic ELF fixtures, host compiler and four-vCPU KVM
recipe on both images; stock statistics-only timer logs, unchanged verifier
budgets. Each backend has 202,752 exact calls per guest and zero active leases
at exit. Every batch checks HPET before and after sampling. Two warmups and
31 retained 2,048/4,096 pairs use the reporting method below.

| Diagnostic median slope, ns/call | Old-a | New-a | New-b | Old-b |
| --- | ---: | ---: | ---: | ---: |
| Native tiny body | 3.296 | 3.267 | 3.345 | 3.374 |
| Linked tiny BPF subprogram | 3.086 | 2.334 | 2.983 | 3.130 |
| Native lease, global export | **30.444** | **24.756** | **24.653** | **29.541** |
| Native lease, checked context | 50.776 | 45.918 | 47.222 | 51.484 |
| Isolated gate/epoch lease | 7.642 | 7.905 | 8.140 | 8.027 |
| Isolated stock callbacks, indirect | 6.670 | 6.885 | 6.548 | 6.729 |
| Isolated stock callbacks, direct | 7.168 | 7.139 | 7.031 | 7.207 |
| Isolated invocation accounting | 9.907 | 11.680 | 10.474 | 8.706 |
| Isolated step scope | 8.955 | 7.896 | 12.144 | 10.513 |
| JIT root under one stock scope per batch | 15.190 | 13.379 | 9.307 | 13.062 |

The global-export median falls **5.688 ns / 18.68%** in the first comparison,
and **4.888 ns / 16.55%** in reverse order. It remains far above its own linked
baseline. Shared-host tails remain wide: new-a global p10/p90
**21.104/44.932 ns**, new-b **14.316/48.169 ns**. Context roots retain their
scope, so their differing medians are not evidence of omitted-scope savings.
Isolated stages are not additive path attribution; patch/jump, marshalling
and return are not separately timed. Neither a BusyBox command-time speedup
nor a cross-component compiled caller is measured here. The historical
13–14 ns Linux-callee baseline has a different body/instrumentation.

New Linux **7.1.8 #60** image SHA-256:
`83488a3bbe605f29f412032dbf1a16f53865b15858d28d4f80e9fba91edeb712`.
Old **#59** SHA-256:
`4f4fa1185cb9e29c67a90b277817a7be9bae076d0011af5d8648003c6a487c52`.
LLVM **18.1.3**, Os/full LTO and INIT_STACK_ALL_ZERO remain enabled. Both
images use the frozen canonical f696 verifier, whose source SHA-256 remains
`575bb02afa1f519473af57342c48cd1b00021b5a01998f03f2df03642b7f5f18`.
`evidence/` retains the source/patch/config/identities and call layouts.
The variant excludes later live import/field-authority changes; it is not a
test of the entire current kernel pin. The same source/build pair is reused,
and images/IR remain outside results. The older image is retained only for
these recorded comparisons in the existing S cache.

**Count movement:** archived matching model coverage stays **976/1,031
(+0)**, with 28 non-struct pointer results, nine aggregate returns and 18
absent FUNCs excluded. This is not 976 admitted or composed functions.
Current canonical pin is now `6506dee40`, **990 traced functions**. M2's
**`9a47f9f9`** reports completed compatibility reloads and prior-recipe
projection **757 emitted / seven admitted**, four roots pending a build;
see [REPIN.md](../m2-busybox-set/REPIN.md), raw
`results/m2-repin-6506-20261005/`. The unchanged 779-object R control retains
seven admissions, 350 BTF resolution failures, 421 verifier failures and one
link failure (+0/+0 versus c58). P's 780-object snapshot has seven admissions
and 422 verifier failures. These are prior-image objects, not a new matching
990-function build. This S step claims no cohort compiled/admitted gain or
missing-fault failure. R has
diagnosed its native pre-init fault as lost compiler target attributes and
landed `6928c24a`; the rebuilt guest verdict is pending. Its last attempted
unified composed count remains **zero**, with exercised calls/fallbacks
unmeasured. I's separate PELT oracle remains **one composed / one exercised**,
60 BusyBox compiled calls, zero workload fallbacks and identical output.

### Native lease timing on the verified full-signature image (2026-10-05)

The kernel integration R needs is already pushed: native lease/fault API
`de109b8a1`, stock BTF argument marshalling under that lease `4a73cdb32`, and
stock referenced-pointer transport `c58c6a6dc`. The agreed compiler interface
and exact publication/binding sequence are in
[runtime/README.md](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).
This step adds a diagnostic C timing mode and log-only Python reporting,
without restoring a product generator or changing kernel code.

Passing raw runs: **`results/s-hpet-entry-timing-20261005/run-e/` and
`run-f/`**. Both use real four-vCPU/3-GiB KVM, Linux **7.1.8 #59**, LLVM
**18.1.3**, the same image SHA-256
`4f4fa1185cb9e29c67a90b277817a7be9bae076d0011af5d8648003c6a487c52`,
and the frozen runtime/verifier variant documented below. HPET is selected
explicitly and checked before and after every batch; the clock watchdog stays
enabled. Two warmups precede 31 retained pairs of 2,048 and 4,096 calls, with
batch order reversed each round. Reported slopes are
`(time4096 - time2048) / 2048`, removing constant clock-read overhead.
Negative tail estimates expose noise rather than being clamped to zero.

| Same-image diagnostic | Median slope ns/call, run-e | Run-f | Run-f p10–p90 |
| --- | ---: | ---: | ---: |
| Native tiny scalar body | 3.252 | 3.501 | 0.352–11.240 |
| Linked BPF subprogram, same tiny body | 2.607 | 2.456 | -6.099–3.638 |
| Native lease, verified global export | **29.521** | **31.299** | 16.191–49.912 |
| Native lease, checked context entry | **49.463** | **55.044** | 21.245–119.702 |
| Isolated gate and epoch lease pair | 8.794 | 8.125 | -3.867–12.012 |
| Isolated stock callbacks, indirect | 6.558 | 6.943 | -9.272–15.947 |
| Isolated stock callbacks, direct | 7.090 | 7.739 | 2.896–14.570 |
| Isolated invocation accounting pair | 9.761 | 9.961 | -1.128–18.511 |
| Isolated step-scope pair | 9.062 | 11.567 | 1.699–24.414 |
| JIT root call under one batch-wide stock scope | 8.950 | 11.987 | 3.252–17.544 |

These isolated stages are **not an additive attribution** of the native lease.
Their loops, call topology and stock scopes differ. The context body also
checks native IP and argument count and calls the result service; its gap from
the global export cannot be assigned solely to argument marshalling. Native
lease measurements use the C test owner’s enter/call/exit sequence, excluding
the compiler bridge’s diagnostic counters and pre-entry argument guards.
Neither call-site patch/jump cost nor return-only cost is isolated here.
The linked timer's stock raw-tracepoint attachment is only its measurement
trigger, outside the timed region; no attach link or ftrace enters either
native lease backend. This is a synthetic scalar fixture, not a linked
Linux package or BusyBox command-time measurement. The historical **13–14 ns**
Linux-callee control used a different body and instrumentation; no reduction
from historical 141–149 ns or attainment of that target is established here.
Wide shared-host tails prevent ranking the isolated stages confidently.

Each timing guest loads all **five** fixtures with stock verification and
executes **202,752** calls through each native lease backend, with exact entry
counts, zero call errors, zero native fallbacks and zero active leases at
completion. The two longer linked loops retain their ordinary stock checks:
34,847 and 69,663 processed instructions against the unchanged 1,000,000
limit. `run-a/` and `run-b/` retain failures from verbose verifier log overflow;
the fix is stock statistics-only logging (level 4) for the diagnostic timers,
not a budget or verification change. `run-c/` passed in the guest but a kernel
printk split a serial sample, so its report failed. `run-d/` passed with 15
retained pairs; the final two runs use 31. Console printk is suppressed during
sampling and the complete kernel log is emitted afterward.

**Correctness replay:** `results/s-hpet-entry-timing-20261005/regression/`
boots the same image with the updated C driver in its default mode. All prior
**39 positive loads**, five negative verification cases, full-signature
arguments, borrowed/referenced results, fault, step, rollback and drain checks
pass. The archived matching census remains **976/1,031 accepted (+0)**:
28 non-struct pointer results, nine aggregate returns and 18 absent FUNCs
remain excluded. This is BTF model coverage, not stock admission or execution
of 976 functions. No ordinary fixture load/attach failure or native fallback
was added; intentional gate/type failure tests still exercise native fallback.

**Measured movement:** formerly deferred lease costs now have HPET estimates;
this harness changes runtime performance and model coverage by **+0**.
Latest main-set handoff is M2's current `c58c6a6dc` pin in
[REPIN.md](../m2-busybox-set/REPIN.md): **1,016** traced functions, prior-recipe
projection **763 emitted / seven admitted**, 21 roots missing that build.
The unchanged 779-object compatibility batch still has seven admissions,
350 resolution failures, 421 verifier failures and one link failure (+0/+0).
Raw: `results/m2-repin-c58c-20261005/`. No missing fault-service failure remains.
R's **`61146890`** generic native image exits before init, so its attempted
unified composed count is **zero**, with exercised calls/fallbacks unmeasured;
see [NATIVE-COHORT.md](../../runtime/NATIVE-COHORT.md). The separate I PELT
oracle remains **one composed / one exercised**, 60 BusyBox compiled calls,
zero workload fallbacks and identical output. This timing step adds no
BusyBox running-count gain.

Reproduce after the correctness harness has populated the existing S cache:

```
sh experiments/s-composed-perf/run-slot-timing.sh results/s-hpet-entry-timing-new
```

The optional second argument selects that verified image. The script reuses
`.build/tools/s-direct-slot`, compiles only diagnostic C fixtures and the C
driver, and restores the correctness init script on exit. No kernel rebuild
is needed; one source/build pair is retained. Images, BPF objects and IR stay
outside results; raw logs, summaries, disassembly and source snapshots are
retained under this run's results.

### Stock-referenced results under the native lease (2026-10-05)

Kernel **`c58c6a6dc`** extends the checked result channel to stock referenced
kptrs. Publication requires the native prototype's exact kernel BTF STRUCT
and the destructor already recorded by stock kptr metadata. The program
transfers a proven reference with `bpf_kptr_xchg`; the same result service
moves it into the logical invocation. L1 releases omitted captures,
overwritten captures, abandoned step results and faulted results while their
program/map epoch lease is still held. Only exit zero transfers the final
reference to the native caller. The old context-only API rejects this owned
channel because it lacks the separate fault status. No verifier analysis,
return rule, budgets or bytecode are changed; no pointer becomes a BPF scalar.

**R / I handoff:** the full-signature native lease and fault path were already
pushed in `de109b8a1` / `4a73cdb32`. Use the same enter/native-C-call/exit
sequence for this channel. Exit one or a negative exit abandons its pointer:
never dereference or release that returned value. Generate opaque call
storage from the **matching runtime BTF**, since the owned-result scope adds
storage. [Runtime binding details](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
give the load, seal, publication and binding recipe. I's **`6d95cf35` /
`428600c3`** C++ publisher now emits borrowed-pointer context roots and keeps
their reachable pointer-returning helpers static. Its emitted fixture passes
stock verification and 4,000 native pointer/NULL calls with rebind and
separate fault status with fresh-admission rollback in KVM
(`results/i-pointer-entry-20261005/native-kvm/`). Referenced-channel emission
is still pending; this kernel step does not claim that compiler work.

**Four-vCPU/3-GiB KVM:** passing **`results/s-owned-pointer-entry-20261005/run-d/`**,
Linux **7.1.8 #59**, LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO.
**39 positive fixture loads** (31 → 39), zero ordinary load/attach failures
or native fallbacks. The new checks cover **6,000 logical calls** across
pointer/NULL success, omitted capture, EIO fault without replay, repeated
capture and two-entry continuation. Both task `usage` and `rcu_users` counters
balance after every call. Three additional calls check a held reference:
drain **203 ms**, closed gate EAGAIN, stale rollback ESTALE, epoch **7**,
exactly two old entries and one active old call at publication, then zero
active leases. All earlier scalar, by-value argument, borrowed pointer,
context/native lease, step, drain/rebind and seven-call statistics checks pass.
Stock rejection of a borrowed pointer in a referenced channel and an
unreleased reference also passes, alongside the three earlier negative cases.

Image SHA-256:
`4f4fa1185cb9e29c67a90b277817a7be9bae076d0011af5d8648003c6a487c52`.
`evidence/` holds the verified source snapshots, identities and kernel patch;
the variant's verifier matches canonical f696. Later live import/field
authority changes are not covered by this variant. One source/build pair,
`.build/s-entry-src` / `.build/kernel-s-entry`, was reused; images and IR
remain outside results. **Per-call cost is deferred because of TSC skew**;
these samples establish correctness, not a cost improvement over 13–14 ns.
No clock watchdog override was used.

Failed runs remain intact: `run-a/` rejected a borrowed tracing argument to
the RCU/trusted acquire service; `run-b/` rejected a possibly-NULL reference
passed to `bpf_kptr_xchg`; `run-c/` caught my oracle's wrong release domain.
`bpf_task_acquire` owns `rcu_users`, while `get_task_struct` owns `usage`.
The corrected oracle uses the stock acquire/release domain. Matching pointer
BTF types alone does not establish identical native ownership semantics.
Compiler lowering must preserve that contract; no special function list was
added to L1.

**Measured movement:** referenced-result native leases become supported;
diagnostic loads rise by eight. The archived matching **1,031-signature**
census remains **976 accepted (+0)**; exclusions remain 28 non-struct pointer
results, nine aggregate returns and 18 missing FUNCs. This is model coverage,
not a cohort admission or composed count. Latest main-set result is M2's
**`aa8713b0`**: current pin `4a73cdb32`, **992 functions**, prior-recipe
intersection **756 emitted / seven admitted**, six roots pending a fresh
build. The unchanged 784-object control remains seven admissions; the full
779-object R batch has seven admissions, 350 resolution failures, 421 verifier
failures and one link failure. Raw:
`results/m2-repin-4a73-20261005/{r-de109/load/,projection-r-de109/report/}`.
Those are compatibility loads of prior-image objects, not a matching-image
compiled BusyBox round. Unified **composed / exercised / native fallbacks
remain unmeasured**, with no new running-count gain claimed here. The focused
I PELT result remains **one composed / one exercised**, 60 ordinary BusyBox
compiled calls, zero workload fallbacks and identical output.

### Checked context roots through the native lease (2026-10-05)

Kernel **`4a73cdb32`** removes the native lease's EPROTOTYPE exclusion for
stock-admitted FENTRY context roots. Publication creates their native entry
from the real FUNC's stock BTF model and architecture argument marshaller.
The compiler's unchanged native C enter/call/exit sequence now works for
either a direct verified global export or the checked context root. The
marshaller uses the already-held lease: it does not repeat the gate, epoch
lookup or invocation count. The native image belongs to the immutable bundle
and retires after its RCU grace period. No ftrace link, private verifier,
BPF-code translation or signature list is added.

**Compiler handoff:** I can emit a checked FENTRY context root when stock
global-function rules cannot express the result. Its internal helpers may
remain static, but L1 executes only the checked main root. A pointer result
uses the matching `kptr_untrusted` channel from the section below; it never
becomes a BPF scalar. The native binding still calls the returned entry with
the real native C prototype under `ebpfos_component_typed_enter/exit`.
Malformed direct exports remain rejected, rather than reinterpreted as
context roots. [Runtime binding details](../../runtime/README.md#binding-a-native-typed-export-to-a-slot)
describe both backends. This lands kernel transport, not the missing C++
pointer-channel emitter or a pointer-returning global export.

Stock `struct_ops` pointer returns require an unmodified, matching
**referenced** kptr (`check_reference_leak` / `check_return_code`); borrowed
native pointers do not meet that rule. Stock global functions still prohibit
pointer returns (`btf_prepare_func_args` and the global-return check).
No return rule is changed. Borrowed pointer transport is supported here;
owned/reference transfer and the nine aggregate returns remain outstanding.

**Four-vCPU/3-GiB KVM:** build `results/s-leased-btf-entry-20261005/run-a/`,
passing replay **`run-c/`**, Linux **7.1.8 #55**, Clang/LLVM **18.1.3**,
Os/full LTO, INIT_STACK_ALL_ZERO. **31 positive fixture loads**, zero ordinary
load/attach failures or native fallbacks. New native-lease checks compare
**1,000 mixed register/stack aggregate calls, 1,000 pointer-argument calls,
1,000 pointer/NULL-result calls and 1,000 scalar context calls** with native.
The pointer root and exact used-map contract now bind through the native
lease where the prior API returned EPROTOTYPE. Function-IP metadata equals
the real native target; it is independent of the invalid-lease placeholder.

Both direct-global and marshalled entries pass held-call drain, publication
with an active old call, old/new result identity, stale rollback and exact
seven-call stock statistics. The marshalled rebind reaches epoch **24**;
the 200-ms held call drains in 188 ms, with exactly two old entries and zero
active old leases afterward. Its first fault remains EIO separately from
the native result, with no replay. All existing context/pointer-channel,
step and three negative stock-verifier tests also pass. These are diagnostic
functions; no new composed Linux function is claimed.

Image SHA-256:
`64b6bd82a431b53c594a2632239cf73dc01df900867e814a78559af0ee8f4edd`.
`evidence/` records source/fixture/image identities and the kernel patch.
The reused build pair is `.build/s-entry-src` / `.build/kernel-s-entry`;
large image/IR stay outside results. The owned variant's verifier remains
canonical f696; later live field/import authority changes are not tested.
**Per-call cost remains unmeasured** because of TSC skew; no cost delta is
claimed and the watchdog stays enabled.

Both canonical and guest BTF give **976/1,031 accepted models (+0 this
step)**, with 28 non-struct pointer results, nine aggregate results and
18 missing FUNC records. `run-b/` retains the first captured failure:
M2 repinned the mutable cohort to 1,015 during the build. The census now
uses the archived 1,031-function table matching its BTF, and a two-second
pre-reboot delay retains serial verdicts that `run-a/` lost. No assertion
was relaxed. Inputs and both unsuccessful logs are retained.

The current main cohort has since changed to **1,015 functions** at
`de109b8a1`. Latest M2 compatibility reload: **784 unchanged objects,
seven stock loads overall, six among 773 old-object roots in the new
cohort**; 242 new-cohort roots have no fresh-build result. All 546
missing-fault failures disappear on the new image, but the image and
component load flags both changed. Raw:
`results/m2-repin-de109-20261005/{reload/,report/}`. Unified composed/exercised
counts remain unmeasured; this step claims no running-count gain. I's
separate focused PELT check is **one composed / one exercised**, with
60 ordinary BusyBox compiled calls, zero workload fallbacks and identical
output, `results/i-typed-slot-20261005/native-kvm/`.

### Native typed-export lease: critical-path correctness (2026-10-05)

The compiler's native typed-export interface is now implemented and pushed
in kernel **`de109b8a1`**. Its enter/exit API selects the verified global
`ebpfos_function_entry` and calls its stock JIT subprogram using the native
C ABI. The admission root is never attached or called for execution.
The role's typed entry belongs to the immutable published bundle; RCU epochs,
exact invocation accounting, stock recursion/run scope, continuation scope,
drain and rollback cover the call. Fault status is separate from the C result.
R's concrete load, seal, publish and native slot-binding sequence is in
[runtime/README.md](../../runtime/README.md#binding-a-native-typed-export-to-a-slot).
Use native typed-export objects for this API, not a context/u32 rebuild.

S checks the pushed implementation independently in
**`results/s-typed-lease-20261005/run-a/`**, real four-vCPU/3-GiB KVM,
Linux **7.1.8 #54**, Clang/LLVM **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO. **27 positive fixture loads**, including four typed
exports, **zero ordinary load/attach failures or native fallbacks**. The
typed API returns native-equal results for **1,000 calls**. A wrong native
FUNC ID and calling the typed admission root through the context slot both
return EPROTOTYPE before executing a program. Two deliberate fault-service
calls preserve the first error (EIO) separately from the nonzero native
result; exit releases every scope with no replay and zero active leases.

The same API passes a held call across gate close and drain (200-ms call,
192-ms drain), stale compare-and-publish rollback, publication while an old
call remains active, and a new call returning the new result at epoch 20.
Retirement observes exactly two old entries and one active call; afterward
the old lease count is zero. Stock statistics count seven calls exactly.
The context-marshalling scalar/aggregate-argument/pointer/step tests still
pass, as do 4,000 pointer-channel calls and three expected unsafe-pointer
verifier rejections. Native typed-export fixtures here are diagnostics;
I's compiler-generated Linux bridge and R's unified BusyBox run remain
separate execution evidence. These tests do not add a composed Linux row.

Image SHA-256:
`0a319ee39f626c9fb68ae2c7cca156cd7e5ccd61caea58062083a78992b7e90d`.
The five API source/header snapshots exactly match pushed `de109b8a1`;
`evidence/identities.sha256` records actual source and image identities.
The reused build pair remains `.build/s-entry-src` / `.build/kernel-s-entry`;
large image/IR stay outside results. The verifier remains canonical f696;
this owned variant does not test later field/import authority changes.
**Timing remains deferred: no usable per-call cost or cost delta.**
The BTF marshalling model coverage remains **976/1,031 (+0 this step)**;
native typed-export publication still excludes pointer/aggregate results
under stock global-function return rules. The latest unified checkpoint is
**784 compiled / six stock loaded**, all six pending substitution, raw
`results/m2-unified-typed-load-20261005/report/`. End-to-end composed and
exercised counts remain unmeasured; no running-count gain is claimed.

### Borrowed struct-pointer result channel (2026-10-05)

Kernel **`034ca9998`** extends the verified BTF-native marshalling slot with
a borrowed pointer result, transported through a stock-checked
`kptr_untrusted` field. It does not cast a verifier pointer to a scalar.
Publication selects a unique, one-entry PERCPU_ARRAY used by the program,
whose sole value field is an unreferenced kptr of exactly the native return
pointee's BTF type. Map names are irrelevant. The compiler stores its result
there and calls `bpf_ebpfos_component_pointer_result(map, implicit_aux)`;
the invocation captures and clears the pointer. It clears the channel before
and after every entry, including step re-entry and omitted captures/stores.
The borrowed object's lifetime remains the native contract's responsibility;
owned/refcounted pointer transfer is not implemented.

The canonical and live guest BTF census both move **862 → 976 accepted
models out of 1,031 (+114)**. Remaining exclusions are **28 non-struct
pointer returns, nine aggregate returns and 18 missing FUNC records**.
This counts signature transport, not compiled, admitted or running functions.
The C++ compiler still needs to emit this channel in its actual checked root;
it is distinct from I's native typed-export lease, whose global BPF return
rules still exclude pointer returns. The slot imposes no per-function list.

**Final correctness:** `results/s-pointer-result-20261005/final-a/`, real
four-vCPU/3-GiB KVM, Linux **7.1.8 #53**, Clang/LLVM **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO. **23 positive fixture loads, zero ordinary load/attach
failures and zero native fallbacks.** The guest compares 2,000 pointer/NULL
calls and 2,000 calls with omitted stores/captures against native output.
A wrong-pointee publication returns EPROTOTYPE and leaves the old route live.
Three separate negative stock-verifier checks reject pointer-to-scalar
transport, a BPF-stack pointer store and a forged-address store. The existing
full-width scalar, stack/register aggregate arguments, held-call drain,
rebind, stale rollback, nested steps and intact Kbuild-definition checks pass.
These pointer fixtures are diagnostic C functions, not new Linux cohort rows.

Image SHA-256:
`9ad4617f437a0e41a71b844010cceffad39bbc0f4caba01e15db34e0b4ea9ce5`.
`evidence/` records verified source, fixture, image and patch identities.
The build reuses `.build/s-entry-src` / `.build/kernel-s-entry`; image/IR
remain outside results. The variant retains the canonical f696 verifier and
does not test the live tree's later field/import authority changes. Kernel
staging used the passing source snapshots, preserving I's concurrent lease
edits. Preliminary failures are retained: pointer-only debug references
emitted an incomplete FWD rather than STRUCT, and the loaded map name was
empty. Retaining the complete BTF type and selecting by checked shape fixes
those observed failures without changing verifier semantics.

**Per-call cost: unmeasured in this round.** `S_SLOT_TIMING=0` defers timing
as instructed because TSC skew invalidated earlier samples; watchdog and
all call/result checks remain enabled. No cost improvement is claimed.
The latest unified checkpoint remains **784 compiled objects / six stock
loads**, all six pending substitution, raw
`results/m2-unified-typed-load-20261005/report/`. Running/exercised counts are
unmeasured there; this step claims no composed-count gain. The retired
diagnostic BusyBox result remains 31 composed / 29 exercised / zero fallbacks.
R's critical path is now the native typed-export lease and fault service,
documented separately in [runtime/README.md](../../runtime/README.md).

### BTF-native slot: correctness landing (2026-10-05)

Kernel **`96a4d35fd` + `f69c1b897`** generalizes the slot's native entry using the actual
BTF FUNC prototype and stock `btf_distill_func_proto` / `btf_func_model`.
The x86 entry reuses stock trampoline argument save/restore, accounting for
an ordinary call's stack frame. It calls the stable bound slot directly;
there is no ftrace handler, tracing registration or attach link on this path.
The slot retains its immutable bundle, RCU epoch, exact invocation count,
stock run scope, drain and rollback. Full scalar results travel separately
from pre-entry errors. The old context/u32 API remains compatible.

| Pinned 1,031-function BTF census in real KVM | Functions |
| --- | ---: |
| Entry model accepted | **862** |
| Pointer result needs a checked result contract | 142 |
| Stock model rejects aggregate result | 9 |
| Missing BTF FUNC | 18 |

Both the pinned canonical BTF, loaded into the guest, and the guest's live
BTF give **862 / 142 / 9 / 18**. This is signature transport coverage,
**not** compiler success, verifier admission or composed execution. It cannot
be compared numerically with R's 60 emitted narrow-slot objects. There is no
per-shape list. The stock model limits arguments to twelve flattened words,
struct arguments to 16 bytes and scalar results to eight bytes. Native i128
stack alignment, unions and variadics remain unsupported; none adds a new
exclusion class in this census. Pointer returns remain explicitly excluded
until they have checked pointer transport, rather than scalar bit casting.

The executed interface is documented in [runtime/README.md](../../runtime/README.md):
create a stable native entry with its BTF FUNC, call its address using that
native C prototype, and bind a stock-verified context entry to its role.
Typed pointer providers load as nonsleepable TRACING/FENTRY components with
the actual native BTF ID; they are never attached. L1 rejects a prototype
mismatch before executing any program instruction. Stock FENTRY requires a
zero program return, so `bpf_ebpfos_component_result(u64, implicit_aux)` stores
the full scalar result in the logical invocation. Stock verification rejects
pointer arguments to that scalar service. An observed EACCES load failure was
fixed generically: RAW_TRACEPOINT and TRACING share a kfunc hook, so the
KOperation filter must return neutral for IDs outside its own registered sets.

**Correctness evidence:** `results/s-native-btf-entry-20261005/final-d/`
contains the final build; `final-e/` through `final-l/` replay its unchanged
image/initramfs. All complete correctness checks pass in four-vCPU/3-GiB KVM,
Linux **7.1.8 #49**, Clang/LLVM **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO. **20 positive fixture loads, zero ordinary load/attach
failures or native fallbacks.** Checks include 135,168 ordinary calls,
262,144 calls across four CPUs, full-width results, pointer dereferences,
a by-value struct on the stack with a following argument still in R9,
1,000 compiler-adapted calls from an intact Kbuild definition, context IP and
argument-count helpers, nested step re-entry, held-call drain, stale rollback
and old/new epoch results through the native thunk. Deliberate gate/prototype
fallbacks and the expected pointer-to-scalar verifier rejection are reported
separately. Caller removal/drain of native call sites is required before
freeing an entry; root drain alone does not cover the entry prologue or native
fallback bodies. Stateful substitution still requires the native owner's gate.

Image SHA-256 is
`a171d13ed60fdb40cc69362cb8475fb7775941435bd23ed81204dbf0d61044af`.
`f69c1b897` removes an unfinished typed-lease include/guard that entered the
shared-file staging of `96a4d35fd`. The corrected `component_entry.c` exactly
matches the passing guest source, SHA-256
`554ab451a5e5429736b751eae6ad400a31b8e178dd593171c3b1f536830cbbea`.
Raw source/image/fixture identities and the kernel patch are in `evidence/`.
The reused build pair remains `.build/s-entry-src` / `.build/kernel-s-entry`;
image and IR stay outside results. This owned variant uses the canonical
f696 verifier, P's step service and S's runtime files; it does not test the
live tree's newer field-access API or generated import authority. The C++
fixture build records `P_X86_LOWER changed=0 unmapped=1` for retained native
BTF-ID metadata; its actual object passes stock load and execution.

**Timing is deferred by coordinator instruction.** Replays repeatedly detect
inter-CPU TSC skew; HPET timings are unusable for the previous comparison.
The watchdog remains enabled. No final-image per-call improvement is claimed.
The last pre-metadata-fix TSC result (`final-c/`, image #48) was 23.232 ns for
native-to-raw and 28.380 ns for native-to-BTF-typed entry; those are recorded
history, not final-image performance evidence or attainment of the 13–14 ns
reference. Isolated stage pairs there were gate 8.281, callbacks 6.738,
accounting 10.586, step scope 5.859 and JIT/return 4.951 ns, non-additive.

**R/I handoff:** the marshalling interface is now committed. I's separate
native typed-export/lease implementation is in progress and was not executed
in this guest; its fault integration and the unified cohort remain unmeasured.
The latest set checkpoint is **13 candidates / 6 stock loads**, with all six
pending substitution ([M2 status](../m2-busybox-set/STATUS.md)); S claims no
change to those counts. The historical diagnostic BusyBox count remains
**31 composed / 29 exercised / 792 calls / zero fallbacks**, identical output,
`results/r-native-object-route-20261005.tar.gz`. This landing establishes
**862 model-compatible signatures and no composed-count gain yet**.

### Select continuation support at publication (2026-10-05)

Kernel **`10b4ce6ca` + `7ac5293e5`** selects a role's continuation support before
publishing its immutable bundle. L1 inspects the loaded BPF instructions and
JITed subprograms. Programs without native calls skip checkpoint setup and the
pending loop. **Opaque helpers/kfuncs, tail calls and unavailable subprogram
bodies retain the scope:** a native import can itself wrap a checkpoint service.
There is no compiler-supplied exclusion hint, native-body inspection or code
rewriting. The selection and entry remain in the same atomically rebound bundle.
Gate checks, stock callbacks, exact invocation accounting, drain and rollback
are unchanged; no verifier or JIT behavior changes.

**Complete four-vCPU/3-GiB KVM:**
`results/s-select-step-scope-20261005/{final-b/,final-d/}`. Linux **7.1.8 #43**,
Clang/LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO. The source/output pair is
still `.build/s-entry-src` / `.build/kernel-s-entry`. This is the existing
f696/61d native variant with P's step service and S's final runtime files;
the verifier/header remain canonical f696 plus the stock callback declarations.
It does not include the live tree's newer field-access API or generated native
import authority. Source hashes, full runtime diff, configuration, build logs,
object disassemblies and entry disassembly are retained with the run.
Image SHA-256
`9326bffde436e8dbe13652083b94e1cbad21a2f5f8a2339f890fa4a19e6ccaf7`
is outside results at `.build/tools/s-direct-slot/bzImage`.
The same image contains **unchanged 71f4446a9 C entry**, renamed by compiler
flags, as its control. Both ends of both runs select TSC with the watchdog
enabled. `final-d/` replays the unchanged image/initramfs; build evidence is in
`final-b/`.

| Same-image path, 31 samples after two warmups | First median ns | Repeat median ns | First p10 | First p90 |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.764 | 2.773 | 2.744 | 2.803 |
| Unchanged entry, always installs a scope | 20.146 | 20.117 | 19.581 | 26.377 |
| **New owned entry** | **18.058** | **18.047** | 18.027 | 18.517 |
| New caller-held entry | 17.734 | 17.491 | 17.441 | 17.861 |
| Compiled parent → typed bridge → bound child | 31.124 | 31.407 | 31.065 | 33.761 |
| Matching in-program BPF call | 3.438 | 3.125 | 3.438 | 3.750 |

Owned entry improves **2.089 ns / 10.37%** against the unchanged same-image
control; the repeat improves **2.070 ns / 10.29%**. The historical **13–14 ns**
Linux-function measurement uses another body; this result still exceeds that
reference and does not establish a matching comparison to it. The caller-held/
linked gap is **14.296 ns**, repeat **14.366 ns**.
The component row includes the fixed scalar import bridge and context creation.
Arguments for the C timer are prepared outside the timed batch; this experiment
does not measure native text patching or a compiler-generated Linux ABI bridge.

| Isolated paired stage, median ns | First | Repeat |
| --- | ---: | ---: |
| Gate/role lease lookup and release | 8.545 | 8.545 |
| Indirect stock callbacks | 6.465 | 6.465 |
| Direct calls to those stock callbacks | 6.406 | 6.416 |
| Exact invocation acquisition/release | 10.576 | 10.576 |
| Continuation scope setup/test/release | 4.287 | 4.288 |
| Bound JIT body and return | 4.902 | 4.932 |

These are **non-additive diagnostics**, including loop, dispatch and clock
overhead, not timestamp differences between successive production instructions.
The continuation pair is still measured independently; the ordinary production
path now omits that pair, retaining its selection branch. Accounting remains
the largest pair. There are no argument accessors or staged native returns in
this L1 path. Path/stage order reverses on alternate rounds.

All **12 fixture objects** load with the stock verifier/JIT and their actual
used-map leases: **zero load/attach failures and zero ordinary errors/fallbacks**.
The guest passes 135,168 ordinary child calls, 1,056 parent calls / 33,792 child
imports, **262,144 four-CPU calls**, closed-gate fallback equality, held-call
drain, exact retirement observations, stale rollback and seven-for-seven stock
statistics. A running importer observes one old / 31 new child calls at epoch 7.
The stock recursion guard still rejects seven deliberate self-imports and counts
seven misses, separately from the ordinary-path result.

P's actual C++-lowered loop completes **38 logical calls / 114 JIT entries**.
The new regression puts checkpoint calls in a BPF subprogram **behind native
wrappers**, so their addresses are not the two direct service addresses. It
completes **38 logical calls / 76 JIT entries**, including 32 child imports,
with the full 64-bit seed restored, all entries on CPU 1 and zero active leases.
The ordinary provider omits its scope; the opaque importer and both continuation
providers retain theirs. The implicit owner argument is still supplied by the
stock verifier, never selected by the BPF caller.

Raw unsuccessful/preliminary runs remain: `run-a/` missed the new regression
object in the initramfs; `run-b/` had its incomplete kfunc declaration; `run-c/`
used a libbpf-incompatible FWD instead of STRUCT BTF for the implicit owner.
Neither incomplete guest supplies accepted timing evidence. `run-d/`, `run-e/`
and `final-a/` exercised earlier selection variants. `final-c/` passes execution
but uses HPET; its timing is excluded. The earlier accounting retry candidate
was **reverted**: its TSC-valid same-image entry changed 20.147 to 20.177 ns
(+0.15%), with no accounting-pair gain. Its raw diagnostics are
`results/s-trycmpxchg-20261005/`; no part of that candidate is in the product.

**R/LK handoff and main metric:** L1 still takes the verifier-checked C context
and `u32` program result; native signatures are adapted by R/I's C++ compiler
passes, not kernel per-shape stubs. Ftrace is diagnostic only. The unified
cohort has not run in this guest. Latest BusyBox evidence remains **31 composed /
29 exercised / 792 compiled calls / zero ordinary fallbacks or native imports /
identical stdout**, `results/r-native-object-route-20261005.tar.gz`
(`final/console.log`): **31 → 31**, no new cohort execution claim.
The current runner never restores or calls the removed Python generators;
historical reproduction commands below belong to retired experiments.
Obsolete S entry build outputs were removed; the active build pair and small
raw logs remain, with images/IR outside results.

Reproduce this variant from the repository root using the retained whole-file
runtime, header and C++ pass snapshots:

```sh
S_SLOT_RUNTIME_DIR=.build/tools/s-direct-slot/runtime-candidate \
S_SLOT_PLANNER_DIR=.build/tools/s-direct-slot/planner-snapshot \
S_SLOT_BPF_HEADER=.build/tools/s-direct-slot/bpf-variant.h \
sh experiments/s-composed-perf/run-slot-kvm.sh \
  .build/s-entry-src .build/kernel-s-entry results/s-slot-new
```

### Direct calls to the selected stock callbacks (2026-10-05)

Kernel **`71f4446a9`** makes the existing non-sleepable recursion-aware stock
BPF enter/exit callbacks link-visible, alongside the existing sleepable ones.
Their bodies are **unchanged**. Executor-root publication only supplies a direct
entry for JITed, non-sleepable component raw-tracepoint programs. Stock callback
selection always chooses this pair for that type, so L1 calls the pair directly
instead of dispatching through the binding's function pointers. Unsupported
roles still have no direct entry. Other routes keep their callback selection.
This changes neither verifier/JIT behavior nor recursion, run-context,
migration, statistics or epoch accounting. Disassembly shows direct C calls
to the stock callbacks and an indirect call only for the publication-bound JIT.

**Two complete four-vCPU/3-GiB KVM runs on one image:**
`results/s-stock-entry-callbacks-20261005/{run-c/,run-d/}`. Linux **7.1.8 #39**,
Clang/LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO. This reuses the same
f696/61d native runtime variant with P's step service and S's current entry;
its verifier and BPF header remain the canonical **f696333e3** version, plus
the four new callback declarations. It does not incorporate V's newer
field-access API. Image SHA-256
`15e37dd4453d9c7d3dceda95c007cf1ac138231c9e39afb87ccd65b56db903c5`
is outside results at `.build/tools/s-direct-slot/bzImage`. `run-d/` replays
the unchanged image/initramfs; build/object evidence is in `run-c/`.
The control compiles **unchanged 48cdc9785 entry**, renamed by C compiler flags,
on the same image. Both runs finish with TSC selected and the watchdog enabled.

| Same-image median, ns/call | First run | Repeat |
| --- | ---: | ---: |
| Native | 3.369 | 3.369 |
| Unchanged owned entry | 20.430 | 20.450 |
| New owned entry | **20.146** | **20.147** |
| New caller-held entry | 19.316 | **19.269** |
| Actual compiled parent → typed bridge → child | 32.042 | 32.052 |
| Matching in-program BPF call | 3.125 | 3.125 |

Owned entry improves **0.283 ns / 1.39%** in the first run and
**0.303 ns / 1.48%** in the repeat. This is a modest measured improvement.
Caller-held entry is 0.879 ns below the new owned entry in the repeat; the
control row owns RCU, so that difference includes borrowing the outer hold.
The historical **13–14 ns** Linux-body cost uses another body. This change
does not reach that target or provide a matching comparison to it. Its own
caller-held/linked gap remains **16.144 ns**. The component row includes the
fixed typed scalar bridge, context construction and parent entry amortization;
it is not a new measurement of a Linux component package or native site patch.

| Isolated paired stage, repeat median ns | Cost |
| --- | ---: |
| Gate/role lease lookup and release | 8.252 |
| Indirect stock callbacks | 6.475 |
| **Direct calls to the same stock callbacks** | **6.133** |
| Exact invocation acquisition/release | 10.576 |
| Step metadata scope and pending test | 4.297 |
| Bound JIT body and return | 4.912 |

Each path/stage retains 31 samples after two warmups, with alternating order.
The stage pairs include loop, dispatch and clock overhead and are **not
additive**, as explained below. Direct callback dispatch saves 0.342 ns in both
runs. Exact invocation accounting remains the largest measured pair; its
retirement linearization and overflow protection stay intact. This comparison
does not time an argument accessor or a native text-patching operation.

All **11 fixture objects** load with the stock verifier/JIT and their used-map
leases. Both guests pass with **zero load/attach failures** and zero ordinary
errors/fallbacks: 135,168 ordinary child calls, 1,056 parent calls / 33,792 child
imports, **262,144 four-CPU calls**, held-call drain, closed-gate fallback,
stale rollback, replacement and seven-for-seven stock statistics. A running
importer observes one old / 31 new child calls at epoch 7 without reload.
The C++-lowered continuation still completes **38 logical calls / 114 JIT
entries**, including 32 imports from a compiled parent.

The new recursion regression publishes a self-importing scalar fixture through
the same slot path. **Seven outer calls** each finish with the expected inner
`EBUSY` result; stock information reports **seven recursion misses**, while
binding accounting records exactly seven outer entries and zero active calls.
The rejected inner call acquires no invocation count and its cleanup restores
the parent run context/recursion guard. Subsequent drain, replacement and
continuation checks pass. These seven intentional diagnostic rejections are
separate from ordinary-path errors and fallbacks.

`run-a/` retains the build failure from copying the current shared header's
newer field-access API into the older native verifier variant. `run-b/` retains
the same failure after selecting the wrong historical header (61d). The final
header comes from canonical f696 and differs by only the four callback
declarations; the verifier is unchanged. For this variant, use
`S_SLOT_BPF_HEADER=.build/tools/s-direct-slot/bpf-variant.h` alongside the
existing runtime snapshot override. `S_SLOT_PLANNER_DIR` can select a whole
tree of committed C++ pass/test sources while P edits the live versions; this
run used `.build/tools/s-direct-slot/planner-snapshot/`. Python remains reports
and orchestration only; normal LLVM emits all code. One source/output directory
is reused, with images and IR outside results.

**R/LK handoff and main metric:** the kernel entry still uses the verifier-checked
C context/`u32` status contract; arbitrary native argument/return lowering and
native call-site/unified-cohort integration remain C++ compiler work. Ftrace is
diagnostic only. Latest BusyBox execution remains **31 composed / 29 exercised /
792 compiled calls / zero ordinary native fallbacks or imports / identical
stdout**, raw `results/r-native-object-route-20261005/final/`. This change moves
the measured composed count **31 → 31**. R's newer 369-object compiler round is
not a direct-entry admission or execution result; that cohort remains unmeasured.

### Avoid unused checkpoint clearing; stage measurements (2026-10-05)

Kernel **`48cdc9785`** keeps P's resumable-step scope but removes redundant
automatic clearing of its unused checkpoint storage at every direct entry.
The scope is 88 bytes. `ebpfos_step_enter` initializes all metadata before
publishing its per-CPU pointer. The read service requires the same owner, a
valid checkpoint and exactly the saved length; only `step_save` sets validity,
after copying that many initialized bytes. Thus neither an ordinary call nor
a resumed call exposes the unused bytes. The private scope uses
`__uninitialized`; the BPF run context and other locals keep their usual
initialization. No global hardening setting, verifier rule or JIT is changed.
Disassembly retains both ordered invocation operations and the stock callbacks;
the 22-word `REP STOSL` remains only in the unchanged control.

The earlier candidate inlined invocation acquisition without changing its CAS.
On valid TSC `run-c/`, its isolated accounting pair improved 10.703 to 10.420 ns,
but the full entry regressed **32.013 to 32.228 ns (+0.67%)**. That compiler
layout change and its shared helper were reverted; neither is in this commit.

**Accepted four-vCPU/3-GiB KVM:**
`results/s-inline-acquire-20261005/final-b/`, image/build logs in `final-a/`.
Linux **7.1.8 #38**, Clang/LLVM **18.1.3**, Os/full LTO,
INIT_STACK_ALL_ZERO and the same f696/61d native variant as the previous S
step, now including P's `e31e4a38a` step service and diagnostic extraction.
Image SHA-256
`30989621caa5cbf3ce9782dbc232d4df8811025c0a614d6870a233c6efb2ea2b`
is kept in `.build/tools/s-direct-slot/bzImage`, outside results. The control
is **unchanged e31e4a38a C entry**, renamed by ordinary compiler flags and
linked into this same image. Each path retains 31 samples after two warmups,
alternating path order. Both ends select TSC; the watchdog is enabled.

| Same-image path | Median ns/call | p10 | p90 |
| --- | ---: | ---: | ---: |
| Native | 2.764 | 2.744 | 2.783 |
| Unchanged step-enabled entry | 31.827 | 31.769 | 32.061 |
| New owned entry | **20.449** | 19.845 | 20.518 |
| New caller-held entry | **20.138** | 20.128 | 20.166 |
| Actual compiled parent → bridge → bound child | 33.242 | 33.204 | 37.823 |
| Matching in-program BPF call | 3.125 | 3.125 | 3.438 |

Owned entry improves **11.378 ns / 35.75%** against its unchanged same-image
control. Caller-held entry improves **11.689 ns / 36.73%** against that control.
The historical **13–14 ns** Linux-body reference uses another body and is not
a matching baseline. The caller-held path remains **17.013 ns** above its own
linked baseline. The preceding S image omitted P's scopes; its 18.058 ns is
not the baseline for this change. The real component row includes the fixed
scalar measurement bridge and context construction, as in the preceding step;
it is not a measured linked Linux package or native-call-site takeover.

| Isolated paired stage, same accepted image | Median ns | p10 | p90 |
| --- | ---: | ---: | ---: |
| Gate/role lease lookup and release | 7.949 | 7.900 | 8.682 |
| Stock program enter/exit callbacks | 6.768 | 6.729 | 6.797 |
| Exact invocation acquisition/release | **10.557** | 10.537 | 10.605 |
| Step metadata scope enter/exit and pending test | 4.307 | 4.287 | 5.078 |
| Bound JIT body and return | 5.488 | 5.469 | 6.378 |

These are batches of 1,024 operations, with shared RCU held outside the timed
region and 31 retained samples per row. They include loop, dispatch and clock
overhead and **must not be added** to reconstruct a complete call. Lease lookup
also copies its public snapshot and calls lease-end; the production entry does
not do that copy. JIT-only keeps the stock callbacks around its whole batch.
The step pair initializes its metadata; its stack storage is outside the
operation loop, so it does not measure the removed per-call automatic clearing.
That clearing's cost is established by the full same-image entry comparison.
Exact invocation accounting is the largest remaining measured pair; its
retirement linearization and overflow protection are retained. No patching or
argument-accessor cost is claimed: this native timer calls the C context/status
API directly; the typed component bridge constructs its context explicitly.

All **ten** fixture objects load with the stock verifier/JIT and their used-map
leases, with **zero load/attach failures**, zero ordinary errors/fallbacks and
correct output. The guest repeats 135,168 ordinary child calls, 1,056 parent
calls / 33,792 child imports, and **262,144 calls across four pinned CPUs** with
exact counts. Both entry forms pass held-call drain, closed-gate fallback,
stale rollback, replacement and seven-for-seven stock statistics. A running
importer again completes one old / 31 new calls at epoch 7 without reload.

The C++ `p-loop-steps` pass compiles P's fixed child fixture for an additional
checkpoint regression. **38 logical calls / 114 JIT entries** complete with
the exact 129-iteration sum, one prelude/postlude per logical call, zero active
leases and correct CPU pinning. These cover owned entry, caller-held entry,
and **32 child calls from an actual compiled parent**. This is an executed
checkpoint check, not a new compiler rule or BusyBox function substitution.

`run-a/` retains the duplicate step-symbol build failure from the old diagnostic
snapshot. `run-b/` passes functionally but the watchdog switches to HPET, so
its timings are rejected. `run-c/` retains the rejected inlining candidate.
`final-a/` builds the accepted image, but its first guest omitted the step
fixture's map lease and fails admission seal with `EXDEV`; the loader now lists
all used maps without weakening admission. `final-b/` reruns that unchanged
image with the corrected driver/initramfs and passes completely. The report
parser now rejects a guest that has timing rows but never completes its checks.

**R/LK/P handoff:** this keeps the publication-bound C context/status entry,
stock callbacks and P's complete step loop. Arbitrary native prototype lowering
and verifier-checked pointer/aggregate transport remain C++ compiler work;
native call-site and unified-cohort integration are still unmeasured. The
measurement script copies the extracted step service and diagnostic route as
whole files. For a native variant snapshot, `S_SLOT_KBUILD_FILE` can select its
whole Kbuild file; the tested runtime directory is
`.build/tools/s-direct-slot/runtime-candidate/`, including that variant's
Makefile. Reproduce with:

```sh
S_SLOT_RUNTIME_DIR=/workspaces/repository/.build/tools/s-direct-slot/runtime-candidate \
  sh experiments/s-composed-perf/run-slot-kvm.sh \
  .build/s-entry-src .build/kernel-s-entry results/s-checkpoint-entry-rerun
```

One source snapshot and one kernel output directory are reused; IR and images
stay under `.build/`.

Latest completed BusyBox diagnostic remains **31 composed / 29 exercised /
792 compiled calls / zero ordinary native fallbacks or imports / identical
stdout**, raw `results/r-native-object-route-20261005/final/`. This change moves
the measured composed count **31 → 31**. No direct-entry unified cohort has
completed; accepted/loaded/running counts for that pipeline remain unmeasured.

### Paired release and a real nested component call (2026-10-05)

Kernel **`23612aaa5`** adds `ebpfos_component_call_slot_rcu()` for a caller
whose component epoch already holds RCU through the import's return. Both entry
forms retain the gate check, current-bundle lookup, retirement retry and stock
program callbacks. Removing only the nested RCU hold did **not** improve total
cost: the first valid image measured 19.249 ns owned / 19.541 ns borrowed.

The private entry now releases its successful invocation with
`atomic64_dec_return`, a **fully ordered** RMW, instead of the public exit's
CAS retry loop. This call owns one low-word active count until that release;
other correctly paired exits cannot consume it, and retirement only sets bit
63. Subtraction therefore leaves the entry sequence and retirement flag
unchanged. All error paths before successful acquisition leave without a
release. The public exit and its defensive zero-count check remain unchanged.
Disassembly confirms stock **LOCK XADD** at the two new releases versus
**LOCK CMPXCHG** in the control. No verifier or JIT rule is changed.

**R/LK/P split:** use the caller-held form inside a running component's typed
native import bridge. This remains the C context/status ABI documented below;
native prototype lowering, authority and pointer/aggregate transport remain
compiler work. P was concurrently adding resumable scopes to the same source
file. S tested and staged only its own runtime changes from a frozen copy;
P's source/loop additions were preserved, excluded from this commit and not
measured here. P's complete step loop must precede this single owned release.
The parent gitlink also contains P's subsequent pushed `e31e4a38a`; the timings
below apply to the isolated S source, not that combined follow-up.

Same-image four-vCPU/3-GiB KVM, Linux **7.1.8 #36**, Clang/LLVM **18.1.3**,
the reused f696/61d native variant plus S's current source/header and the fixed
measurement fixture. Image SHA-256
`5bcde98d859e1406b24c547ccd54ef3154ca104e8512128c5888d9eaf5eb0a56`
is outside results at `.build/tools/s-direct-slot/bzImage`.
Raw: **`results/s-borrowed-component-entry-20261005/fast-b/`**.

The control compiles the **unchanged f41fba479 entry** on this same image,
renamed by the normal C compiler. No source/IR text instrumentation is used.
Each round reverses path order. The seed now exercises nonzero high 64-bit
input bits; all paths use the same xorshift body. There are 31 retained samples
per path after two warmups. Times include loops and clock-read overhead.

| Same-image path | Median ns/call | p10 | p90 |
| --- | ---: | ---: | ---: |
| Native | 2.754 | 2.744 | 2.783 |
| Unchanged publication-bound C entry | 19.258 | 19.210 | 19.532 |
| New owned entry | **18.633** | 18.380 | 18.682 |
| New caller-held entry | **18.058** | 18.028 | 18.165 |
| Actual component → typed bridge → bound child | **32.003** | 31.935 | 35.410 |
| In-program BPF call | 3.438 | 3.438 | 3.750 |

Owned entry improves **0.625 ns / 3.25%** against the unchanged same-image
control. Caller-held entry improves **1.200 ns / 6.23%** against that control.
The historical Linux-body **13–14 ns** target remains unmatched: this smaller
fixture's linked cost is **3.438 ns**, leaving a **14.620 ns** caller-held
boundary gap. The component-path cost includes its scalar measurement bridge,
context construction, import call and parent loop/entry amortized over 32 child
calls. It is an actual verified BPF caller using a typed standard kfunc bridge
into another published program, rather than a native carrier imitation. The
bridge is fixed experiment code, **not** a production per-signature generator.
Its 32.003 ns is not a new measurement of a linked Linux component package.

Execution checks all pass, with **zero object-load/attach failures** and zero
ordinary call errors/fallbacks:

- **135,168** ordinary child invocations have correct results and exact entry
  counts. This includes **1,056** parent invocations / **33,792** child imports.
- **262,144** further calls from four pinned vCPUs, alternating owned and
  caller-held entry, leave exactly that entry delta and zero active calls.
- Owned and caller-held calls held by the private delay kfunc both drain:
  holds **200.004 / 200.005 ms**, quiesce waits **196.165 / 192.103 ms**.
  Gate closure returns `EAGAIN`; the native fallback equals the compiled result.
- Both forms preserve stale-publication rollback, finish the old held call
  after replacement, record exactly one active / two entered at publication,
  and count **seven** stock statistics entries for **seven** calls.
- A running compiled parent survives a child rebind at epoch **7** with
  **one old call / 31 new calls**, correct combined output, zero active calls
  after return, zero errors and **zero importer reloads**. It caches the stable
  slot, never the old JIT address. Each import observes the current binding.

Raw `run-a/` retains a watchdog switch to HPET and invalid timing; `run-b/`
retains unfinished `tsc-early` calibration. The script now waits for normal
calibration before sampling; it does not disable the watchdog. `run-c/` is the
valid borrowed-only experiment with the regression stated above. `fast-a/`
retains the build failure caused by P's concurrent missing snapshot dependency;
`fast-b/` tests S's isolated source. Both ends select TSC in the accepted run.

For an owned snapshot while other lanes edit runtime files, set
`S_SLOT_RUNTIME_DIR` to a directory containing the whole `executor_root.c`,
`executor_root.h` and `component_entry.c` files to test, then use the existing
`run-slot-kvm.sh` command. The tested isolated source is
`.build/tools/s-direct-slot/runtime-candidate/`. The build continues to reuse
one kernel output directory; large images and IR remain outside results.

**BusyBox composed result:** latest completed R diagnostic remains **31
composed / 29 exercised / 792 compiled calls / zero ordinary native fallbacks
or native imports / identical stdout**, raw
`results/r-native-object-route-20261005/final/`. This change moves that measured
count **31 → 31**. The unified compiler-to-native-call-site cohort is still
unmeasured; this fixture does not add BusyBox-executed source functions.

### Publication-bound C entry, without redirection (2026-10-05)

Kernel **`f41fba479`** adds `ebpfos_component_call_slot(slot, role, context,
&status)` in `include/linux/ebpfos_entry.h`. Root preparation selects the
loaded stock JIT address; the existing single RCU bundle publication atomically
publishes that address with its binding and epoch. The caller caches the stable
root slot, never a program address. Every call reads its current bundle, checks
the gate, retains the stock recursion/run-context/migration/statistics callbacks
and exact invocation accounting, and calls the bound address with the stock
**C context/status ABI**. Retirement races retry the new bundle once. RCU holds
the old binding through return; quiesce drains that complete call. No ftrace
route is enabled, and no function scope, token, argument accessor, staged return,
per-signature kernel stub, verifier change or additional JIT is used here.

**R/LK handoff:** S owns this L1 entry and lifetime mechanism. R's LLVM passes
own native signature lowering and the verifier-checked context/return contract;
LK owns in-program links and outside exports. The API takes a trusted kernel
context matching the loaded program's checked contract and returns its `u32`
program status. It is **not an arbitrary native-prototype BPF entry**: this step
does not add pointer/aggregate return transport, pointer authority, writable
views, or a generic untyped BPF kfunc that could manufacture those privileges.
Compiler-generated native call sites or typed component import bridges can
use it; those bridges and the unified cohort remain R/LK integration work.
Currently the publication-bound entry supports JITed, non-sleepable component
raw-tracepoint programs; other published roles return `EOPNOTSUPP` through this
API and retain their existing execution mechanisms. The legacy redirection
route remains diagnostic. The unfinished S C emitter/native ABI adapter has
been removed from the product tree and archived under
`.build/tools/s-unified-entry/aborted-src/`; it is not a new pipeline dependency.

**Four-vCPU KVM evidence:** `results/s-direct-slot-20261005/run-c/`, Linux
7.1.8 **#34**, Clang/LLVM **18.1.3**, Os/full LTO, INIT_STACK_ALL_ZERO, no
jump-label support. This reuses `.build/s-entry-src` / `.build/kernel-s-entry`:
canonical `f696333e3` native sources, L1 through `61d54132f` plus the three new
S runtime sources/header and Kbuild entry. It does not include R/V's later
field-authority work. Image SHA-256
`88c58f81e440b161a6fdca22542df6d9ff14c3a3db31a3a5a17685eb5423e475`
is kept at `.build/tools/s-direct-slot/bzImage`, outside results. All four
fixture objects load with the stock verifier/JIT. The linked timer uses the
stock `sys_enter` raw tracepoint only as a measurement trigger; the direct
providers require no tracing attachment. There are **zero load/attach failures**.

The workload is the same small scalar xorshift body for every path, rather
than a Linux function replacement. The timer native call, legacy IRQ slot
call and new direct slot call each run 1,024 times per batch, alternating path
order each round. The linked BPF timer makes 32 direct calls to the same
compiled subprogram; its map lookup and trigger are outside the timed region.
The estimates include loop and clock-read overhead; they are not isolated
instruction latencies. Two warmups are discarded, leaving 31 samples/path.

| Same-image path | Median ns/call | p10 | p90 |
| --- | ---: | ---: | ---: |
| Native | 2.783 | 2.500 | 2.803 |
| Legacy IRQ slot dispatch | 26.427 | 26.191 | 31.534 |
| New publication-bound direct slot | **19.336** | 19.103 | 23.302 |
| Linked BPF-to-BPF, tiny fixture body | 3.125 | 2.812 | 4.375 |

The new entry reduces the matching legacy slot median by **7.091 ns / 26.83%**.
It remains **16.211 ns above its own linked baseline**. The prior **13–14 ns**
linked Linux-callee measurements used a different body and instrumentation;
this result does **not** establish a matching-body 55/141–149-to-19 ns reduction
or attainment of the historical target. Stock callbacks and exact retirement
accounting remain on each boundary. No BPF cross-component import timing is
claimed by this native timer.

All **67,584** ordinary compiled invocations have correct checksums, exact entry
counts and zero call errors, with no native fallback. Lifecycle checks pass:

- A private native delay kfunc holds an admitted call for **200.003 ms**; it
  completes before a
  quiesce begun later returns (**192.150 ms**). The delay helper is fixture
  code, not a verified Linux function or a production KOperation. The closed gate returns
  `EAGAIN` without executing; the native fallback produces the same result.
- Stale publication returns `ESTALE` and leaves the active old call intact.
  Replacement at epoch 3 observes exactly **one active / two entered** old
  calls. The old call finishes the old body; the next caller executes the new
  body. The old binding subsequently has zero active / two total entries.
- With stock BPF run statistics enabled, **seven calls count exactly seven**.
  The new path uses the callbacks' statistics accounting once.

Raw `run-a/` retains the unsuccessful syscall-test-run timer (the minimal
image lacks networking's test-run implementation). Its full direct median was
18.945 ns; an early commentary incorrectly quoted its last 58.479 ns outlier.
Raw `run-b/` retains successful lifecycle checks but **invalid comparable
nanosecond timings**: the stock watchdog marked TSC unstable and selected HPET.
`run-c/` uses the **same image** as `run-b/`, with TSC selected at both ends;
no watchdog is disabled. The summary refuses non-TSC runs. Earlier fixture
macro and stale profiling-symbol build failures are also retained.

Reproduce with an owned source snapshot containing this entry in Kbuild and
its existing output directory:

```sh
sh experiments/s-composed-perf/run-slot-kvm.sh \
  .build/s-entry-src .build/kernel-s-entry results/s-direct-slot-next
```

The script copies whole runtime files only when changed, reuses one build,
compiles fixed experiment C/BPF fixtures normally, and retains images/objects
outside results. No Python source/IR/ELF code generation or rewriting is used.
Obsolete S token/generator objects, images and IR were removed (**34.5 MB**).

**Composed count:** R's latest completed diagnostic BusyBox result remains
**31 composed / 29 exercised / 792 compiled calls / zero native fallbacks or
native imports / identical stdout**, raw
`results/r-native-object-route-20261005/final/`. This step moves that measured
count **31 → 31**; the new direct-slot fixture is not a BusyBox provider-count
increase. No complete unified direct-entry BusyBox round, source-cohort
load/attach count, or BusyBox speedup is claimed.

### Inline the shared root acquisition; correct probe overhead (2026-10-05)

Kernel `61d54132f` moves the private root layout and the **unchanged** lookup
and non-sleepable lease bodies into `executor_root.h`. Typed entries inline
the caller-held acquisition instead of calling its exported wrapper. Public
APIs, gate/epoch ordering, ownership, provider checks, stock callbacks,
retirement retry and exact invocation accounting remain. The compiler can
fold unused lease/snapshot outputs without changing the interface. A separate
**host diagnostic**, `production-entry.s` in the raw run, shows no lease or
role-snapshot allocation in the uninstrumented entry. The profile/control
image retains some of these stores; bare production cost is **not timed**.
No verifier, budget, JIT, compiled body or native provider body changed.

**R/LK split:** S owns the shared entry/root plumbing; R owns new providers,
interfaces and resumable bodies. This image includes R/P's committed
`322fa3491` single-lease step dispatch and the frozen **28-provider** R
address-entry set (`runtime/composed-address-entry.md`). It excludes later
concurrent field-declaration/pointer-tag changes. LK reaches the same entry;
this timer is still a native carrier, **not a measured BPF importer**. The
native CALL is unchanged; the stock patcher installs the callee entry-slot
jump to the BTF-generated stub.

The fixture now uses stock inline static calls for ordered-TSC and scope-drain
probes. Guest text observations show **all 56 stage and scope sites patched
to `0f1f440000` NOPs** when disabled. `__preserve_most` reduces caller register
spills; enabled probes use the same adjacent-call calibration. Patch-update
time is excluded from profiled batch elapsed time. Lean instrumentation is
the default; obsolete restoration controls require `--legacy-controls` and
a pre-inline root snapshot. Ordinary samples do not enable the probes.
Argument setup, NOPs, layout and the single private comparison control still
remain. The previous **66.608 ns** included disabled-key conditions and
historical controls: the lower new baseline is a **measurement correction**,
not a demonstrated production-runtime reduction of that size.

Image `.build/tools/s-inline-root/bzImage`, SHA-256
`a76adae55a8388a72ed411373ca541b32e5f9dc4515a588c3c45a264185c5e50`,
uses the canonical `f696333e3` native snapshot, Clang/LLVM 18.1.3, Os/full LTO,
INIT_STACK_ALL_ZERO and R's 144 generated BTF stubs. The existing
`.build/s-entry-src` / `.build/kernel-s-entry` directories are reused.
Private `s_outline_root=1` uses the exported acquisition; `=0` inlines it.
Both modes share the inlined role lookup. Raw same-image four-vCPU, 3-GiB KVM:
`results/s-inline-root-entry-20261005/{outline-a,inline-a,inline-b,outline-b}/`.

| Stage, calibrated estimate ns | Exported A | Inline A | Inline B | Exported B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.270 | 1.406 | 1.318 | 1.270 |
| Route gate and epoch lease | 3.984 | 4.219 | 1.680 | 2.940 |
| Argument frame and scope staging | 8.330 | 9.414 | 7.598 | 7.588 |
| Program entry and invocation acquisition | 7.578 | 7.666 | 6.299 | 6.436 |
| Compiled body including result kfunc | 8.985 | 8.184 | 7.783 | 8.047 |
| Return including invocation and scope release | 9.238 | 8.555 | 6.631 | 9.112 |

| Ordinary per-call median ns | Exported A | Inline A | Inline B | Exported B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.764 | 2.773 | 2.745 | 2.744 |
| Linked | 13.438 | 14.375 | 14.062 | 14.062 |
| Native-to-compiled entry | 57.188 | 54.991 | 55.772 | 57.589 |
| BusyBox native command, ms | 4.950 | 5.238 | 3.320 | 3.062 |
| BusyBox composed command, ms | 5.977 | 3.657 | 5.127 | 8.304 |

Mean medians: **57.389 → 55.382 ns (-3.5%)**, improving in both orders.
Inline stage means: jump **1.362**, gate/epoch **2.950**, staging **8.506**,
program entry **6.983**, body/result **7.984**, return **7.593** ns.
Estimates are **nonadditive**, with serialization/calibration/layout effects;
the grouped epoch estimate includes release. Pointer accessors and native
writeback are unmeasured on this scalar timer. Staging is now the largest
estimated group; the locked scope-token increment and remaining argument /
result plumbing are the next entry targets. The **55.382 vs 14.219 ns** gap
remains. BusyBox timings on the shared host do not establish a speedup.

Every timed phase reports TSC. All four guests retain watchdog remote-read
timeouts and late TSC-instability warnings in their raw output; no watchdog
or clock checks were bypassed. Call-plus-profile fallback totals are
**0/4/2/0**. Every ordinary BusyBox window has **zero** fallbacks and identical
full 32-byte stdout. Native calls use 1,024-call batches (31 samples after two
warmups); linked calls use 32 because the larger timer exceeded the unchanged
stock verifier budget. Commands use 21 samples after two warmups, on the same
image. Inputs remain `1 128 64`, all full scalar results **189**.

`breadth/`: **28 composed / 25 exercised / 1,089 compiled calls /
0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**, identical BusyBox output. The **27 → 28**
provider gain belongs to R's address-only transport rule, not this S change.
S changes compiled/admitted/provider counts by **+0/+0/+0**. The latest
separate audited M2 source-preferred cut reports **892 compiled / 222 actual
admissions** (115 source-bearing / 107 probe-only;
[latest M2 STATUS](../m2-busybox-set/STATUS.md)); this run reloads the 28-provider set,
not that census. Source retention after specialization is not a proof for
all native inputs; arena isolation is not verification.

Correctness-only runs use `acpi_pm` and are separate from timing:

- `drain-replace/`: borrowed root lease ends while its caller keeps RCU;
  **200.019 ms held / 196.008 ms drain**, with drain starting after hold began,
  closed-root fallback and close/resume PASS. Complete typed scope holds after
  IRQ dispatch, before commit: **200.026 / 242.742 ms**, native-after-disable,
  re-enable and full result PASS. Epochs 2/3 publish; stale epoch 4 rejects
  with ESTALE. Four CPU groups preserve result 189. Replacement/parallel
  window: **147,239 compiled / 8 transition fallbacks**; ordinary kernel and
  BusyBox windows have zero fallbacks. Forced-fallback and post-drain stdout
  pass.
- `owned-drain/`: unchanged standalone owned lease holds **200.020 ms**;
  root drain **200.228 ms**, closed fallback and close/resume PASS.
- `resumable/`: stock-admitted private counter fixture completes **147
  provider steps / 49 logical calls**, final progress **128**, epoch 1.
  Native fallback count stays **37 before and after publication**. This
  tests the shared R step path, not an additional composed Linux provider.
- `incomplete/`: missing full return and incomplete writeback intentionally
  fall back **122 / 183** times, with zero compiled successes for those
  diagnostic providers and identical stdout.
- `lazy-root/`: **42 compiled / 46 intentional pre-publication native
  fallbacks**, late publication and guest exit 0 PASS.
- `native-drain/`: pipe `first=A second=B entries=2 waited=1`; rollback
  `buffered=1 restored=B gates=3`, guest exit 0 PASS.

Rejected optional-snapshot API experiment:
`results/s-optional-snapshot-entry-20261005/`. The initial lean image suggested
**58.679 → 57.687 ns**, but the final probe convention gave **57.101 →
57.394 ns (+0.51%)**, not an improvement in both orders. No optional-output
API or code is adopted. A boot that timed out before TSC measurements is
retained and excluded. Its images and the temporary host IR were deleted;
raw source, assembly, failures and summaries remain. No large image or IR
was added to results. The intermediate pre-step inline image was built but
not executed; only the final step-capable image above is claimed.

### Borrow the complete-scope RCU hold for root dispatch (2026-10-05)

Kernel `38d069e71` adds a non-sleepable root-lease acquisition that borrows
its caller's RCU hold. The typed function scope already holds RCU from route
admission through native output commit. Its IRQ dispatch therefore keeps the
same gate test, epoch/binding lookup, provider checks, stock callbacks,
retirement retry and exact invocation accounting while omitting the nested
RCU acquisition and release call. The common acquisition body serves owned
and borrowed variants. The lease records ownership so generic lease-end never
releases the caller's hold. Standalone IRQ callers retain an owned nested
lease; sleepable callers retain their reference/count ownership. No verifier,
JIT, compiled body, native function body or argument/result contract changes.

**R/LK split:** R owns provider/interface and resumable-body work; S owns
common entry/root overhead. The shared checkout contains R's uncommitted
step/owner edits. S stages only its own root API and dispatch changes;
those step edits remain uncommitted. The working step wrapper is adapted to
borrow the complete function scope too, keeping one epoch across all steps;
this run does not claim a verified resumable provider or measured LK importer.
The committed non-step typed entry and all 27 frozen R providers are tested.
LK's import bridge uses this same entry path. Native timing still calls the
original native address and enters through the stock-patched callee fentry
slot; the native CALL instruction is unchanged.

Image `.build/tools/s-borrowed-root/bzImage`, SHA-256
`6ef6ba9de7d74d5a52ef0b376a30ed6ade5ca2fb661ba03159bb4bc203aeb0cf`,
uses the canonical `f696333e3` native snapshot, Clang/LLVM 18.1.3, Os/full LTO,
INIT_STACK_ALL_ZERO, R's generated 144-route stubs and S's committed L1 path.
It excludes R's in-progress resumable changes and concurrent kernel HEAD
changes. The same owned source/build directories are reused. All 27 objects
are frozen from R's `f208a7bc` selection, including `fault_in_kernel_space`.
No large image or IR is in `results/`.

Private same-image `s_nested_root=1` restores the owned nested lease;
`=0` borrows the complete scope. Other timing controls are zero. Raw ABBA:
`results/s-borrowed-root-entry-20261005/{nested-a-retry1,borrowed-a,borrowed-b,nested-b}/`.

| Stage, calibrated estimate ns | Nested A | Borrowed A | Borrowed B | Nested B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.826 | 1.904 | 1.875 | 1.836 |
| Route gate and epoch lease | 7.432 | 6.709 | 6.885 | 7.373 |
| Argument frame and scope staging | 9.141 | 9.151 | 9.453 | 9.180 |
| Program entry and invocation acquisition | 7.715 | 7.959 | 8.057 | 7.744 |
| Compiled body including result kfunc | 8.604 | 8.926 | 8.887 | 7.901 |
| Return including invocation and scope release | 10.127 | 10.772 | 10.840 | 10.635 |

| Ordinary per-call median ns | Nested A | Borrowed A | Borrowed B | Nested B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.755 | 2.754 | 2.754 | 2.754 |
| Linked | 14.062 | 13.438 | 13.438 | 13.438 |
| Native-to-compiled entry | 69.649 | 66.788 | 66.428 | 70.148 |
| BusyBox native command, ms | 3.323 | 2.977 | 4.663 | 2.829 |
| BusyBox composed command, ms | 2.807 | 4.566 | 3.292 | 4.484 |

Mean medians: **69.899 → 66.608 ns (-4.7%)**, improving in both orders.
Stage means: jump **1.890**, gate/epoch **6.797**, staging **9.302**, program
entry **8.008**, body/result **8.907**, return **10.806** ns. Estimates remain
**nonadditive**; the grouped epoch estimate includes lease release, and
serialization/calibration/layout shifts prevent assigning the full 3.291 ns
gain to one probe interval. Return remains the largest estimated group.
Pointer accessors/native writeback are unmeasured by this scalar timer.
No BusyBox speedup is established on the shared host.

**Measurement correction:** canonical `CONFIG_JUMP_LABEL=n` compiles disabled
profiling keys to native load/branch conditions, not NOPs. Disassembly confirms
that ordinary entry timings include those disabled-probe conditions and the
private restoration controls. These numbers are actual calls in this image,
not bare production-entry costs. Earlier same-config profiled-image timings
have the same qualification; the old instrumentation docstring's NOP wording
was incorrect. The same-image relative comparison remains useful. Linked
BPF timer intervals exclude the native probe/control overhead. The next
measurement improvement is to remove disabled-probe conditions from ordinary
entry samples using the stock native patching facilities, preserving profiling.

All measured phases report TSC. Nested A/B and Borrowed A retain watchdog
remote-read timeouts; Nested A/B and Borrowed B retain late TSC-instability
warnings. No clock/watchdog checks were bypassed. `nested-a` is excluded:
it timed out waiting for TSC before any measurements. Call-plus-profile
fallback totals are **2/0/4/2**; every ordinary BusyBox window has zero
fallbacks and byte-identical full stdout.

`breadth/`: **27 composed / 24 exercised / 1,183 compiled calls /
0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**. The **26 → 27** provider gain is R's
boot-alternative/volatile-MOV work, not this L1 change. S moves compiler,
admission and provider counts by **+0/+0/+0**. Exercise and call-count changes
are observations, not additional providers. The latest separate audited M2
cut is **892 compiled / 115 source-bearing / 106 probe-only admissions**;
221 actual admitted programs, excluding the earlier empty loader success.
Source attribution after specialization is not proof for every native argument
([R report](../../runtime/composed-section-entry.md),
[M2 STATUS](../m2-busybox-set/STATUS.md)).

`borrowed-drain-replace/` uses `acpi_pm` for correctness only. The native
lease probe ends a real borrowed lease, then retains its caller's outer RCU
hold: **200.023 ms held / 204.197 ms root drain**, closed-root fallback and
control-close resume pass. Complete-scope drain after IRQ dispatch and before
native commit holds **200.030 ms**, waits **240.240 ms**, then native-after-
disable, re-enable and full result 189 pass. Epochs 2/3, stale epoch-4 ESTALE,
simultaneous full-result calls on CPUs 0–3, forced fallback and post-drain
stdout pass. Ordinary BusyBox fallbacks are zero; concurrent replacement
has **10 transition fallbacks**, separate from the good-set oracle.

`owned-drain/` checks the original standalone owned lease on this same image:
**200.018 ms held / 200.042 ms drain**, closed-root fallback, close/resume
and identical stdout pass. `incomplete/` passes missing full-result / word-
output fallback: **121 / 187 native calls**, zero compiled commits and
identical stdout. `lazy-root/` passes enable-before-publication/drain:
**58 compiled / 44 intentional native calls**. `native-drain/` reruns blocked
pipe drain/state rollback: `first=A second=B entries=2 waited=1`,
`buffered=1 restored=B gates=3`, guest exit 0. Gate-abort's unchanged latest
check remains the root-RCU step below. No RCU stall, sleep-in-atomic or
lockdep warning was observed. These bounded tests are not general proofs.

The preceding release-inline trial was rejected and never staged in product:
control **67.540/67.824** ns versus inline **90.559/67.687** ns, with no
repeated gain (`results/s-inline-root-release-entry-20261004/`). Its first
control timed out waiting for TSC and is excluded. The initial build failed
on the private root-slot layout; no guest was run with that failed build.
Raw logs and rejected source are retained; its image/build outputs are removed.

### Initialize output controls only for active contracts (2026-10-04)

The common typed entry now initializes word-output and field-output metadata
only when their contract size is nonzero. Both size gates, the argument
pointer, route identity, global nonce and full-result completion flag remain
initialized on every invocation. Word accessors already reject size zero
before reading their mask/index; field accessors and native commit already
require field size. Positive word/field contracts retain initialization and
complete-output validation. No verifier, generated provider body, argument
frame contents, BTF contract, root lease, stock callbacks or fallback rule
changes. This is one generic L1 rule, not a per-function executor.

**R/LK split:** R owns provider/interface breadth; S owns this common typed
entry and IRQ/root path. LK import bridges use it too, but this carrier is a
native call through the stock-patched callee entry slot, not a measured BPF
importer. The native CALL itself remains unchanged. The previous IRQ-dispatch
step is parent `c3d122d0`, kernel `2df0b3b54`.

Same-image private `s_all_scope_fields=1` restores unconditional metadata
initialization, `=0` uses size-gated initialization; all other controls zero.
The four-vCPU KVM image is `.build/tools/s-gated-scope/bzImage`, SHA-256
`f684ddb0258e023dc376f3af6772cff93bb29c12b652afaed52400bae6ed24e8`.
It reuses canonical `f696333e3` native code, Clang/LLVM 18.1.3, Os/full LTO,
INIT_STACK_ALL_ZERO, the owned build directory and R's generated 144-route
stubs. All 26 real-argument provider objects are frozen from R's matching
wide-arithmetic selection, including `vruntime_eligible`. This is not a build
of every concurrent kernel HEAD change. No large image or IR is in `results/`.

Raw `results/s-gated-scope-entry-20261004/` ABBA completed directories:
`full-a`, `gated-a3`, `gated-b`, `full-b-retry1`.

| Stage, calibrated estimate ns | Full A | Gated A | Gated B | Full B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.953 | 2.188 | 2.168 | 1.895 |
| Route gate and epoch lease | 7.334 | 7.764 | 9.375 | 9.776 |
| Argument frame and scope staging | 9.629 | 9.619 | 9.707 | 9.551 |
| Program entry and invocation acquisition | 8.106 | 8.399 | 8.340 | 8.477 |
| Compiled body including result kfunc | 8.184 | 8.779 | 8.613 | 7.979 |
| Return including invocation and scope release | 10.781 | 11.270 | 10.987 | 11.465 |

| Ordinary per-call median ns | Full A | Gated A | Gated B | Full B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 3.076 | 2.773 | 2.745 |
| Linked | 13.750 | 14.062 | 13.438 | 13.438 |
| Native-to-compiled entry | 69.680 | 69.112 | 68.146 | 68.722 |
| BusyBox native command, ms | 3.263 | 2.766 | 2.806 | 2.849 |
| BusyBox composed command, ms | 2.915 | 2.925 | 3.197 | 3.069 |

Mean medians: **69.201 → 68.629 ns (-0.83%)**, improving **0.568 / 0.576 ns**
in both orders. This is a small gain, not an approach to the linked-call
cost yet. Optimized stage means: jump **2.178**, gate/epoch **8.570**, staging
**9.663**, program entry **8.370**, body/result **8.696**, return **11.129**
ns. The **nonadditive** serialized/calibrated probes do not resolve this
sub-nanosecond gain: same-image control staging is 9.590 ns. The preceding
image's 11.383 ns staging is not a causal comparison. Return is now the
largest estimated group. Pointer accessors/writeback are unmeasured by the
scalar timer; positive field and word outputs execute in the live set.

All measured phases report TSC. All completed guests retain remote-watchdog
read timeouts; Gated A/B and Full B also retain late TSC-instability warnings.
No clock/watchdog checks were bypassed. `gated-a` is excluded because reboot
printk split a drained sample's result field; the checksum check rejected the
partial line. `gated-a2` and `full-b` timed out waiting for TSC before any
measurements and are also excluded. Call-plus-profile fallback totals are
**0/0/4/2**; every ordinary BusyBox window has zero fallbacks and identical
full stdout. No BusyBox speedup is established on the shared host.

`breadth/`: **26 composed / 23 exercised / 464 compiled calls /
0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**. Provider count grew **25 → 26** because
of R's `398e936e` wide-arithmetic route, not this L1 change. This change moves
compiler/admission/provider counts by **+0/+0/+0**. Exercise-count variation
from M2's latest 24 exercised / 500 calls is an observation, not a lost
provider. The separate audited cut remains **891 compiled / 115 source-bearing
admissions / 106 probe-only admissions**; its count gap to 26 composed is 89,
with 12 names overlapping and 103 source-bearing cut names still uncomposed.
Its 222 legacy loader successes include one empty object, excluded from 221
actual program admissions. Source-attributed ranges after specialization are
not proof of a complete body for all arguments ([M2 STATUS](../m2-busybox-set/STATUS.md)).

`drain-replace/` uses `acpi_pm` for correctness only. Root drain holds
**200.017 ms**, waits **199.978 ms**, and passes closed-root native fallback
and control-close resume. Complete-scope drain holds **200.025 ms** after
nested root lease release and before result commit; disable waits
**452.253 ms**, then native-after-disable and re-enable/full-result 189 pass.
Epochs 2/3, stale epoch-4 ESTALE, simultaneous full-result calls on CPUs 0–3,
forced fallback and post-drain BusyBox stdout pass. Ordinary BusyBox has
zero fallbacks; the concurrent replacement window has **6 transition
fallbacks**, reported separately.

`incomplete/` passes missing full-result / missing word-output fallback:
**120 / 185 native calls**, zero compiled commits and identical stdout.
`lazy-root/` passes enable-before-publication and drain: **34 compiled /
39 intentional native calls**. `native-drain/` reruns the unchanged blocked
pipe drain/state rollback: `first=A second=B entries=2 waited=1`,
`buffered=1 restored=B gates=3`, guest exit 0. Gate-abort's latest unchanged
check remains the root-RCU step below. No RCU stall, sleep-in-atomic or
lockdep warning was observed. These bounded tests are not general proofs.

The subsequent per-CPU nonce-range trial was rejected: on the matching R
26-provider image, global-counter ABBA medians 69.356/68.723 ns versus
range-allocation 69.904/69.903 ns regressed **69.040 → 69.904 ns (+1.25%)**,
with a regression in both pairs. Raw evidence:
`results/s-token-pool-entry-20261004/{global-a2,pool-a,pool-b,global-b}/`.
The first mixed-object `global-a` guest failed on a missing shared-pointer
accessor and is excluded. The candidate and its unexecuted nonce fixture
were discarded; the product retains the global counter.

### Inline the shared IRQ dispatcher into typed entries (2026-10-04)

The IRQ dispatcher now has one internal inline implementation in
`kernel/ebpfos/irq_route_dispatch.h`. The exported slot API retains its
wrapper; the four generic typed route shapes call the shared implementation
in their own C frame. This folds their known frame/output addresses and
removes the additional dispatcher frame. Provider validation, stock runtime
callbacks, binding admission/retirement, retry after retirement, epoch/root
lease release, complete-scope RCU drain, result/writeback checks and native
fallback retain the same implementation. No verifier, JIT, provider body,
compiler rule or BTF contract changes. There is no per-function executor.

**R/LK split:** R retains ABI/provider breadth. S owns the common typed entry
and IRQ/root cost. LK's generated import bridges enter through these typed
stubs, so they use the same implementation; this run times a native carrier,
not an actual cross-component BPF import. It makes no measured importer-cost
claim. The native carrier still calls the original native function, whose
callee fentry slot contains the stock-patched JMP to the BTF stub; the native
CALL instruction itself is unchanged.

Private same-image `s_outline_irq=1` calls the exported dispatcher;
`=0` inlines the same body in the typed route. All other private controls are
zero. The extra control exists only in the owned instrumented snapshot.
Four-vCPU KVM image SHA-256:
`d06896789a3887891c845a0d440af75d8c440696d25c8f148b45f8542f4a30d7`.
The canonical `f696333e3` native snapshot plus R/S L1 changes is reused; the
image is not a build of every concurrent kernel HEAD change. Compiler remains
Clang/LLVM 18.1.3, canonical Os/full LTO and INIT_STACK_ALL_ZERO configuration;
source bodies and BPF objects are unchanged. Raw ABBA:
`results/s-inline-irq-entry-20261004/{outline-a,inline-a,inline-b,outline-b}/`.

| Stage, calibrated estimate ns | Outline A | Inline A | Inline B | Outline B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 2.373 | 1.934 | 1.914 | 2.188 |
| Route gate and epoch lease | 10.850 | 7.158 | 7.510 | 10.537 |
| Argument frame and scope staging | 12.041 | 11.407 | 11.358 | 11.836 |
| Program entry and invocation acquisition | 8.047 | 7.520 | 7.627 | 8.223 |
| Compiled body including result kfunc | 8.487 | 9.278 | 8.145 | 8.340 |
| Return including invocation and scope release | 12.471 | 10.371 | 10.283 | 11.280 |

| Ordinary per-call median ns | Outline A | Inline A | Inline B | Outline B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.773 | 2.988 | 2.754 | 2.773 |
| Linked | 14.062 | 14.062 | 13.438 | 13.438 |
| Native-to-compiled entry | 71.827 | 68.878 | 68.116 | 71.711 |
| BusyBox native command, ms | 3.876 | 3.812 | 3.342 | 3.622 |
| BusyBox composed command, ms | 4.226 | 3.291 | 3.705 | 3.665 |

Mean medians: **71.769 → 68.497 ns (-4.6%)**, with an improvement in both
orders. Inline stage means: jump **1.924**, gate/epoch **7.334**, staging
**11.383**, program entry **7.574**, body/result **8.712**, return **10.327**
ns. Stage estimates remain **nonadditive**: serialization, calibration,
layout and inlining's movement of dispatcher frame preparation change the
probe intervals. Pointer accessors/native writeback are unmeasured on this
scalar timer. Staging is now the largest estimated group. The preceding
separate-image result is 69.899 ns; the causal comparison for this change is
the same-image 71.769 → 68.497 pair. Entry remains far above linked 13–14 ns.
No BusyBox speedup is established on the shared host. All four guests report
TSC at every measured phase and retain remote watchdog-read timeouts;
Outline A/Inline A also retain late TSC-instability warnings. No watchdog
checks are disabled. Call-plus-profile fallbacks are **0/0/0/4**; every
ordinary BusyBox window has zero fallbacks and byte-identical full stdout.

`breadth/`: **25 composed / 23 exercised / 511 compiled calls /
0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**. Provider-count movement is **+0**;
the extra exercised provider versus the preceding 22 is an observation of
this run, not an added provider. This L1 change moves compiler/admission
counts by **+0/+0**. The separate pinned selected-891 census now reports
**891 compiled / 115 source-bearing admissions / 106 probe-only admissions**,
with a source-bearing-to-composed count gap of **90**. Its legacy 222 loader
successes include one empty object, excluded from the 221 actual program
admissions. Source-bearing means reachable source-attributed DWARF ranges
after diagnostic-argument specialization, not proof of the full body for all
native arguments. That census is not this route image or a claim that every
admitted function runs composed ([M2 STATUS](../m2-busybox-set/STATUS.md)).

`drain-replace/` passes real-root drain (held **200.021 ms**, waited
**200.183 ms**), complete-scope drain after the nested root lease ends and
before native result commit (held **200.032 ms**, waited **232.755 ms**),
closed-root native fallback, control-close resume, native calls after disable,
re-enable, epochs 2/3, stale epoch-4 ESTALE, simultaneous full-result calls on
CPUs 0–3, forced fallback and full BusyBox stdout after drain. Scalar full
result remains 189. Ordinary BusyBox fallback count is zero; the concurrent
replacement window has **17 native fallbacks**, separate from that oracle.
The correctness guest uses `acpi_pm` and is excluded from the TSC comparison.

`incomplete/` retains missing full-result and missing word-output fallback:
**119 / 186** native calls, zero compiled commits and identical stdout.
`lazy-root/` passes enable-before-publication and drain: **51 compiled /
47 intentional native calls**. `native-drain/` reruns the unchanged blocked
pipe drain/state rollback oracle: `first=A second=B entries=2 waited=1`,
`buffered=1 restored=B gates=3`, guest exit 0. These bounded tests are not
proofs of equivalence for arbitrary inputs or executions. Gate-abort remains
unchanged and its latest check is the root-RCU step below. No RCU stall,
sleep-in-atomic or lockdep warning was observed in these raw guests.

Two preceding release trials were rejected and reverted. Subtraction alone:
CAS **71.925/71.456** versus subtraction **71.056/71.662** ns, only **0.46%**
aggregate and no repeated improvement (`results/s-binding-release-entry-20261004/`).
Inlining that subtraction had a noisy control median **100.383** ns versus
inline **70.704**, then inline **70.227** versus control **70.510**; it did not
establish a reliable gain (`results/s-inline-release-entry-20261004/`).
Its `inline-b` and repeat `cas-c` guests timed out waiting for TSC before
measurement; they are retained and excluded. Rejected patches/raw logs are
retained; neither release change is in product code, and their frozen images
were deleted. The same owned source/build directory is reused; images and
large IR remain outside results.

### Drain the complete typed entry scope through RCU (2026-10-04)

Kernel `895d0693f` removes the function route's shared counted gate.
Every typed entry now starts RCU before acquiring `enabled` and retains it
through argument staging, nested IRQ/root execution, scope restoration,
completion checks, native writeback, result and counter commit. Every failure
unlocks before entering the native implementation. Enable publishes route
configuration with a release store. Disable clears that flag, waits for a
grace period, then unregisters the ftrace patch. Its control mutex prevents
reuse of the route configuration until that drain completes. Sleeping native
fallback does not retain the scope lease. Root leasing, exact binding
retirement, stock runtime callbacks and result/rollback guards are unchanged.

**R/LK split:** R retains provider/ABI work. LK's generated typed import
bridge calls the existing generated stub, so it traverses this same scope;
its callers are covered by the scope grace period even without a native
ftrace call. S owns this scope and the common IRQ/root entry cost. The bare
IRQ API retains its existing root lease. The measured carrier remains a
native call through a callee fentry-slot JMP, not an actual BPF importer;
no cross-component timing gain is claimed as measured here.

Same-image private `s_front_count=1` adds back the shared gate acquire/release
pair; `=0` omits it. **Both modes retain the new outer RCU lifetime and grace
period**, so the control isolates the counter pair rather than reproducing
the former counted-only drain. The gate field/init exist only in the owned
instrumented snapshot, not in the product route. All other private controls
are zero. Four-vCPU KVM image SHA-256:
`56d4aefbf36296409794d0f979fae30782b67595bbd303bdfc806b8d1e0a4c2a`.
The canonical `f696333e3` native snapshot, compiler/configuration, BPF objects
and native/source bodies remain unchanged. Raw ABBA:
`results/s-scope-rcu-entry-20261004/{count-a,rcu-a,rcu-b,count-b}/`.

| Stage, calibrated estimate ns | Count A | RCU A | RCU B | Count B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.856 | 1.846 | 1.865 | 1.875 |
| Route gate and epoch lease | 11.680 | 7.715 | 7.725 | 11.397 |
| Argument frame and scope staging | 9.258 | 9.375 | 8.828 | 8.750 |
| Program entry and invocation acquisition | 7.481 | 7.490 | 7.520 | 7.617 |
| Compiled body including result kfunc | 9.102 | 9.131 | 9.180 | 8.428 |
| Return including invocation and scope release | 14.287 | 11.182 | 10.567 | 13.907 |

| Ordinary per-call median ns | Count A | RCU A | RCU B | Count B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.754 | 2.754 | 2.744 |
| Linked | 13.438 | 13.750 | 13.438 | 13.438 |
| Native-to-compiled entry | 72.696 | 69.659 | 70.138 | 73.312 |
| BusyBox composed command, ms | 3.094 | 2.857 | 3.126 | 3.218 |

Mean medians: **73.004 → 69.899 ns (-4.3%)**. Gate/lease estimate:
**11.539 → 7.720 ns**; return: **14.097 → 10.875 ns**, still the largest
group. Probe-corrected stages remain **nonadditive** estimates, not an exact
partition of the ordinary cost. Pointer accessors/writeback are unmeasured
on the scalar timing target. The preceding separate-image entry result was
71.721 ns; that is a historical reference, not a same-image causal comparison
with 69.899 ns. Linked remains 13–14 ns, substantially below L1 entry.
No BusyBox speedup is established on the shared host. All ordinary BusyBox
windows have identical full stdout and zero fallbacks. Call-plus-profile
windows retain 0/0/2/4 stock-recursion fallbacks. All phase observations are
TSC. All four retain remote watchdog-read timeouts; Count A/RCU A/RCU B
also retain late TSC-instability warnings. No watchdog checks were disabled.

`breadth/`: **25 composed / 22 exercised / 552 compiled calls /
0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**. Reboot printk splits the DONE marker;
its raw fragments are retained. Composed movement is **+0**. This runtime
step changes no compiler or verifier admission counts; the separate
selected-221 reference remains 888 compiled / 221 stock admitted as cited
below, and its unchanged provider set is used here.

The new `scope-drain.c` / `scope-probe.h` fixture holds an **actual source
call's typed scope after its nested root lease ends but before result
completion/commit**. It is native lifetime instrumentation, not a new
provider body. The target name/prototype come from benchmark BTF generation;
the compiled source function is unchanged. Disable must return after the
hold timestamp, the worker's full result must match, disabled native calls
must commit no compiled entries, and re-enable must restore compiled entry.
`scope-root-drain/` passes: scope held **200.018 ms**, disable waited
**232.259 ms**; root held **200.023 ms**, root quiesce waited **200.308 ms**.
Closed-root fallback and control-close resume also pass. These bounded
observations are not a general lifetime proof.

`drain-replace/` repeats scope drain (held **200.016 ms**, waited
**328.310 ms**) then passes epochs 2/3, stale epoch-4 ESTALE, simultaneous
full-result calls on CPUs 0–3, forced fallback, native execution and full
BusyBox stdout after drain. Ordinary BusyBox fallbacks are zero; concurrent
replacement retains **six fallbacks**. Both correctness guests use `acpi_pm`
and are excluded from the TSC comparison. `incomplete/` passes missing-result
and missing-word-output fallback: 119 and 190 native calls, zero compiled
commits, identical stdout. `lazy-root/` passes enable-before-publication and
drain: 51 compiled and 44 intentional native calls.
The prior blocked-pipe rollback and gate-abort tests remain the latest
checks of those unchanged mechanisms.

The frozen fixture build retains its original missing-prototype warning in
`fixture-build-initial.log`; an explicit declaration fixes that warning and
the host object recompiles cleanly (`fixture-build.log`). The hold logic is
unchanged; the measured image predates that declaration-only correction.
One owned source/build directory is reused. Images and large IR remain
outside results; no additional kernel variant directory was created.

### Select stock runtime callbacks at binding admission (2026-10-04)

Kernel `ccfc2c001` resolves `bpf_trampoline_enter()` and
`bpf_trampoline_exit()` once when constructing an admitted immutable binding.
The non-sleepable L1 dispatch invokes those selected **stock** callbacks;
it no longer repeats their program-type selection before entry and return.
Both ordinary and failure paths retain stock recursion detection, saved run
context, dynamic BPF statistics, and the exact binding invocation/retirement
word. There is no generated executor, JIT modification or executable cache.
The binding's loaded program/type/sleepability are immutable; publication
supplies a new binding with its own selected callbacks. The supported types
remain the admission-checked RAW_TRACEPOINT/non-sleepable and
SYSCALL/sleepable types. The sleepable dispatch is unchanged.

**R/LK split:** R owns interface shapes and additional matching providers.
S owns the shared non-sleepable IRQ entry and its native carrier measurement.
LK's cross-component callers use this same IRQ dispatch; every invocation
still leases the current root bundle/role. Only stock callback selection is
moved to admission, with no separately cached root program or epoch. This
carrier experiment does not measure an actual BPF cross-component caller.

Same-image private control `s_runtime_select=1` restores per-call stock
selection, `=0` uses the binding callbacks; all other controls are zero.
Four-vCPU KVM image SHA-256:
`e3c1ec3c073b82fd71f0e15f0a944643d0ad3a33344d454956a497a2ae9194cc`.
Source is the same owned canonical `f696333e3` native snapshot plus the R/S L1
changes, using the canonical compiler/configuration and unchanged native/BPF
bodies. Raw ABBA:
`results/s-bound-callback-entry-20261004/{runtime-tsc-a2,bound-tsc-a,bound-tsc-b,runtime-tsc-b}/`.

| Stage, calibrated estimate ns | Runtime A | Bound A | Bound B | Runtime B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.826 | 1.875 | 2.041 | 1.836 |
| Route gate and epoch lease | 11.260 | 11.201 | 12.666 | 11.270 |
| Argument frame and scope staging | 8.799 | 8.946 | 9.112 | 8.819 |
| Program entry and invocation acquisition | 8.321 | 7.334 | 7.842 | 8.389 |
| Compiled body including result kfunc | 9.717 | 8.028 | 9.561 | 9.092 |
| Return including invocation and route-gate release | 15.010 | 14.434 | 14.912 | 14.932 |

| Ordinary per-call median ns | Runtime A | Bound A | Bound B | Runtime B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.754 | 2.744 | 2.754 |
| Linked | 13.438 | 13.438 | 13.438 | 13.438 |
| Native-to-compiled entry | 78.400 | 71.477 | 71.965 | 77.824 |
| BusyBox composed command, ms | 9.565 | 3.392 | 5.598 | 4.506 |

Mean medians: **78.112 → 71.721 ns (-8.2%)**, with both pairs improving.
Entry estimate **8.355 → 7.588 ns**, return **14.971 → 14.673 ns**;
return remains the largest estimated group. Probe-adjusted intervals are
**nonadditive** estimates, not an exact partition of the ordinary timer or
an explanation of its full improvement. Pointer accessors/writeback are
unmeasured on the scalar timed target. All measured phase observations are
TSC. All four retain late TSC-instability warnings; Runtime A/B also retain
remote watchdog-read timeouts. BusyBox elapsed differences on this shared
host establish no command speedup. All four ordinary BusyBox windows have
zero native fallbacks and identical full stdout. The call-plus-profile
windows separately retain 4/4/6/2 stock-recursion fallbacks.

`breadth/`: **25 composed / 22 exercised / 2,446 compiled calls /
0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**. Composed count remains **+0**; call
counts include scheduling activity and do not establish a coverage gain.
The newest M2 selected-221 census is separately **888 compiled / 221 stock
admitted**; this runtime step changes neither count (+0/+0). M2's separate
selected-221 composed oracle remains 25 substituted / 22 exercised / 817
calls / zero fallbacks. Its 25 enabled object bytes match the prior set
(`results/m2-composed-selected221-20261004/oracle/`); route-image admission
is separate from the pinned-image census.

`drain-replace/` holds a real non-sleepable root lease for **200.018 ms**,
waits **208.101 ms** in quiesce, rejects a second quiesce, verifies closed-root
native fallback and control-close resume, then passes epochs 2/3, stale
candidate epoch-4 ESTALE and full-result checks on CPUs 0–3. Forced fallback,
native execution after drain and full BusyBox stdout all pass. Ordinary
BusyBox fallbacks are zero; the concurrent replacement window retains
**24 fallbacks**, with intentional closed-root calls outside that window.
This correctness run uses `acpi_pm`, not the comparison clock.
`incomplete/` passes missing-result and missing-word-output fallback: 119
and 183 native calls, zero compiled commits, identical stdout. `lazy-root/`
passes enable-before-publish and drain (43 compiled / 38 intentional native
calls). The previous blocked-pipe state rollback and
gate-abort tests remain the latest evidence for those unchanged mechanisms.

The first `runtime-a/` boot used HPET and `bound-a/` changed clocks;
they are clock diagnostics, excluded from the TSC comparison. A coordinator
continuation interrupted the host harness after `runtime-tsc-a/` completed
guest markers but before recording its transport exit; its retained samples
are excluded as well. The complete replacement ABBA starts at
`runtime-tsc-a2/`. No watchdog or verifier checks were disabled. One owned
source/build directory is reused, with images and large IR outside results.

### Specialize the generic scope entry shapes (2026-10-04)

Kernel `b00c2f03a` forces `ebpfos_function_route_call_inner()` inline into
its four existing public wrappers: scalar result, word writeback, copy-in/out
and field writeback. The former nine-argument C call kept unused interface
fields dynamic. Ordinary compiler constant folding now removes those fields'
branches and argument passing in each wrapper. Scope completion, copy-in
comparison, result commit, root leasing, binding retirement, rollback and
fallback conditions are unchanged. This is one generic compiler annotation,
with no function-specific implementation or verifier change. The canonical
size optimization, full LTO and stack initialization configuration remain.

R's provider contracts and generated stubs are unchanged. LK uses the common
root/IRQ entry whose RCU lease optimization is described below; this second
step improves callers of the generic scope wrappers. Neither experiment
measures an actual BPF caller crossing a component boundary. Native caller
CALL instructions still enter a callee fentry-slot JMP to the generated stub.

Private `s_outline_scope=1` restores a direct noinline nine-argument wrapper
around the exact same logic; `=0` selects the specialized wrappers. All other
private controls are zero in both modes. The control is experiment-only and
introduces no kernel product parameter. Both modes use one four-vCPU KVM
image, SHA-256
`a0d5066fbc947953eb154a19dd68b4826a6febbd55961c0a53f9fd7e15253ee3`.
The source snapshot and native/BPF bodies match the preceding RCU experiment.
Raw ABBA: `results/s-inline-scope-entry-20261004/{outline-a,inline-a,inline-b,outline-b}/`.

| Stage, calibrated estimate ns | Outline A | Inline A | Inline B | Outline B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.865 | 1.680 | 1.826 | 1.836 |
| Route gate and epoch lease | 14.375 | 13.350 | 13.448 | 14.063 |
| Argument frame and scope staging | 11.319 | 8.711 | 8.662 | 11.690 |
| Program entry and invocation acquisition | 8.281 | 7.832 | 7.783 | 8.242 |
| Compiled body including result kfunc | 9.424 | 8.135 | 8.145 | 8.164 |
| Return including invocation and route-gate release | 15.762 | 14.756 | 14.785 | 16.153 |

| Ordinary per-call median ns | Outline A | Inline A | Inline B | Outline B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.754 | 2.754 | 2.754 |
| Linked | 13.438 | 13.438 | 14.062 | 13.750 |
| Native-to-compiled entry | 84.835 | 77.805 | 77.844 | 84.504 |
| BusyBox composed command, ms | 7.218 | 2.927 | 3.053 | 4.574 |

Mean guest medians: **84.670 → 77.825 ns (-8.1%)**. Argument staging estimate:
**11.505 → 8.687 ns**; return: **15.958 → 14.771 ns**. Return remains the
largest estimated group, closely followed by gate/lease. Ordered-TSC probes
serialize execution and alter layout; subtracting their adjacent calibration
makes these estimates **nonadditive**, not an exact partition of 77.825 ns.
Pointer accessors/writeback remain unmeasured on this scalar timed target.
Entry remains substantially above the linked 13–14 ns control. All phase
clock observations are TSC; Inline A and Outline B retain late TSC instability
warnings, and Outline A/Inline A/Inline B retain remote watchdog-read timeouts.
No BusyBox speedup is established on this shared host. All four ordinary
BusyBox windows have zero native fallbacks and identical full stdout. The
separate call-plus-profile windows retain 0/2/2/4 stock-recursion fallbacks.

The good `breadth/` guest reports **25 composed / 22 exercised / 508 compiled
calls / 0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1 / guest exit 0**. Reboot printk splits the summary; the
raw fragments are retained. Composed count changes by **+0**; exercised
counts vary with the observed path (the preceding run observed 23). The
latest selected cut remains 869 compiled / 204 stock admitted, unchanged
by this runtime annotation (+0/+0). R's selected-204 result cited below is
still the matching broader-set reference; no newly admitted function is
claimed here.

`drain-replace/` combines a real root lease held on CPU 1 for **200.020 ms**,
CPU 0 quiesce waiting **199.989 ms**, second-quiesce EBUSY, closed-root native
fallback without compiled commit, and control-close resume. It then passes
independently loaded epochs 2/3, stale candidate epoch-4 ESTALE, simultaneous
full-result call checks on CPUs 0–3, forced fallback, and native calls and
full BusyBox stdout after drain. Its ordinary BusyBox window has zero
fallbacks. The concurrent replacement window retains **14 fallbacks**;
intentional closed-root calls are outside that window. This correctness run
uses `acpi_pm` and is not mixed into the TSC cost comparison.
`incomplete/` reruns the stock-verified missing-result and missing-word-output
negative providers: 119 and 190 native fallbacks respectively, zero compiled
commits, identical output. These intentional fallbacks are separate from the good-set
oracle. The preceding gate-abort, blocked-pipe rollback and lazy-root checks
remain the latest evidence for those unchanged mechanisms.

A separate forced-inline root-lease experiment was discarded: outlined
82.403/83.195 ns versus inlined 103.596/79.650 ns did not establish an
improvement. Raw `results/s-inline-lease-entry-20261004/` retains that result;
no causal explanation or production gain is claimed. This step reuses the
same owned source and kernel build directories. About 96 MiB of obsolete S
diagnostic objects and intermediate IR were deleted; active matching provider
inputs and objects remain. Images and large IR stay outside results.

### Drain non-sleepable root leases through RCU (2026-10-04)

Kernel `73956b48b`: the non-sleepable executor-root lease already holds RCU through provider
execution and release. It now reads the root gate's closed bit under that
critical section without incrementing/decrementing a shared gate counter.
Root quiesce closes admission, drains counted sleepable leases, then waits
for `synchronize_rcu()` before inspecting the current epoch again. The owning
control session serializes quiesce/resume and cannot reopen a pending drain.
Binding retirement still linearizes with its exact invocation/entry word;
program recursion, admission, result completion and native fallback guards
are unchanged. This changes no verifier, BPF body or native source body.

The generic counted gate also uses `waitqueue_active()` after its successful
fully ordered compare-and-exchange. That update supplies the ordering needed
between count release and wait-queue inspection; the former second barrier
is redundant. The final-reader wakeup still covers an aborted pending drain.
Sleepable leases retain their count and binding reference.

**R/LK split:** R retains interface-shape/provider work. S owns the common
non-sleepable lease/IRQ entry and measured native carrier. LK should resolve a
stable slot, then acquire the current root bundle/role on every component
entry; neither a program nor an epoch is cached. The lease improvement is
shared with that L1 component entry. The timed carrier below is a native
call into the generated function stub; it is not a measured BPF caller
crossing a component boundary. In-program linked calls remain a separate
13–14 ns control. The implementation patches the native **fentry slot** to
jump to the generated stub; native caller CALL instructions remain unchanged.

The same-image controls are private instrumentation, not kernel product
parameters: `s_root_count=1 s_gate_mb=1` restores counted non-sleepable leases
and the additional waitq barrier; `=0 =0` uses RCU drain and the existing RMW's
ordering. Both borrow bindings and resolve slots. The counted control takes
RCU immediately before its count rather than immediately after it. Both
controls use the new quiesce grace period. Image SHA-256:
`44b213d5747393d91abd1cef13d9ecbc40c74cb1cfcbe62621a4846ce42c56fd`.
The source remains the owned canonical `f696333e3` snapshot plus the R/S L1
changes described here; it is not a rebuild of every concurrent kernel HEAD.
ABBA raw: `results/s-root-rcu-entry-20261004/{count-a,rcu-a,rcu-b,count-b}/`.

| Stage, calibrated estimate ns | Count A | RCU A | RCU B | Count B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 2.236 | 1.777 | 1.836 | 2.022 |
| Route gate and epoch lease | 25.567 | 14.463 | 13.780 | 24.288 |
| Argument frame and scope staging | 10.293 | 10.078 | 9.434 | 9.512 |
| Program entry and invocation acquisition | 8.301 | 8.330 | 7.949 | 8.213 |
| Compiled body including result kfunc | 9.209 | 8.291 | 9.092 | 8.721 |
| Return including invocation and route-gate release | 21.416 | 16.504 | 15.157 | 21.749 |

| Ordinary per-call median ns | Count A | RCU A | RCU B | Count B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.754 | 2.754 | 2.754 |
| Linked | 14.062 | 13.438 | 13.438 | 13.781 |
| Native-to-compiled entry | 85.422 | 84.641 | 81.164 | 85.695 |
| BusyBox composed command, ms | 4.515 | 3.942 | 3.225 | 2.949 |

Mean guest medians: **85.559 → 82.903 ns (-3.1%)**. Gate/lease estimate:
**24.928 → 14.122 ns**; return: **21.583 → 15.831 ns**. The probe-adjusted
estimates are not additive uninstrumented costs; the ordinary-call gain is
much smaller than their change. Return is now the largest estimated group.
Pointer accessors/writeback cost zero on the timed scalar target and remain
unmeasured for pointer providers. No BusyBox command speedup is established
on the shared host. All four ordinary BusyBox windows have zero fallbacks
and byte-identical output. Count B has four call-plus-profile-window
fallbacks; the other three have zero. Count A/RCU B/Count B retain late TSC
instability warnings; Count A/RCU B also retain watchdog remote-read timeouts.

The good `breadth/` guest reports **25 composed / 23 exercised / 515 compiled
calls / 0 load-attach failures / 0 native fallbacks / 0 native imports /
first_divergence=-1**, with explicit guest exit 0. Reboot printk splits the
summary line; its raw fragments are retained. Count is unchanged (+0).
R's newest selected-204 run separately reports 25 composed / 22 exercised /
504 calls / zero fallbacks (`results/r-selected204-route-20261004/final/`).
The latest selected cut is 869 compiled / 204 stock admitted; this runtime
step changes compiled/admitted counts by +0/+0.

`root-drain/` holds a **real non-sleepable root lease** on CPU 1 for
200.018 ms while CPU 0 quiesces it; drain waits 196.230 ms after the holder
was observed. It rejects a second quiesce with EBUSY, proves that a closed
root enters native fallback without committing a compiled call, and verifies
that closing the owning control resumes compiled calls with the same full
result. This probe is a lease-lifetime diagnostic, not a new provider body
or an admission/execution gain. Its intentional fallback is separate from
the good set. `native-drain/` reuses the unchanged blocked-pipe drain and
state-rollback oracle: A completes before drain, B stays buffered after a
failed publication, and all three gates resume before B executes. Reboot
replaces the unavailable ISA debug-exit transport on the pinned config;
both original PASS conditions and an explicit guest status 0 are required.

`gate/` passes 16 normal and 16 aborted pending drains and 64 four-reader
concurrent drains with zero mixed epochs. It links the fixture into the same
reused kernel variant; its fixture image is separate from the measured image
saved outside results. `lazy-root/` passes enable-before-publish and drain.
`incomplete/` preserves missing-result and missing-writeback fallback:
119 and 189 native calls, zero compiled commits for those negative routes,
identical full stdout. `live-replace/` passes epochs 2/3, admitted stale
candidate epoch-4 rejection with ESTALE, four-CPU full-result checks, forced
fallback and native execution after drain. It retains two transition-window
fallbacks and zero ordinary BusyBox fallbacks. Stable `acpi_pm` correctness
measurements are not mixed into the TSC call-cost comparison. The older
sleepable fixture failure documented below remains unresolved, not a new
passing claim.

Two earlier candidates were not landed separately. Atomic add/subtract gate
loops produced 86.329 ns (CAS) versus 86.690/87.004 ns (add/subtract), despite
better instrumented intervals; they were discarded. Removing only the extra
barrier gave 84.493 → 83.625 ns in its first pair, not a material gain alone.
Raw `results/s-gate-entry-20261004/` retains those diagnostics, the candidate
sources and failed TSC-ready boots (`cas-b/`, `ordered-b/`). Images remain in
`.build/tools/s-gate-entry/`, and no unexecuted comparison is claimed.

Reproduction refreshes the owned source, runs `instrument-stages.py`, and
reuses `build-bench-kernel.sh` as below. For the root-drain oracle, use
`S_ROOT_DRAIN=1` with the ordinary good-set runner and `clocksource=acpi_pm`;
`root-drain.c` and `lease-probe.h` use the actual lease API. For generic gate
regression link the existing benchmark object alongside the gate fixture via
`S_KERNEL_LINK_OBJECTS`, which provides the experiment-only control symbols.
One kernel build directory is reused for every variant.

### Initialize observable scope/lease state (2026-10-04)

Kernel `6d3ca3c74` removes blanket clearing of private result scopes,
copy-in snapshots and IRQ leases. The canonical
`CONFIG_INIT_STACK_ALL_ZERO=y` configuration remains enabled. These private
locals use the kernel's standard `__uninitialized` annotation; every control
field is assigned before exposure, and existing completion guards prevent
reading an unwritten payload. The BPF-visible 12-word argument frame remains
fully initialized. No verifier, BPF source body, budget or native function
body changes. R's provider/entry interfaces are unchanged.

| Data | Existing condition before its read |
| --- | --- |
| Full-width result value | `written`, set only after the helper stores the value |
| Single-field payload | `field_written`, set only after the helper stores the value |
| Writeback bytes | Complete required word mask; each helper stores a full word before setting its bit |
| Copy-in snapshot | Native bytes copied before any comparison, using the same bounded size |
| Lease binding/epoch/RCU state | Successful acquisition fills every field; `slot` is its validity/ownership sentinel |

The three scope completion fields start false/zero on every call. Ending a
lease sets its slot to NULL, preserving idempotent release without clearing
unused metadata. Sleepable lease acquisition retains its full initialization
and reference. Gates, invocation retirement, output commit and fallback
checks remain intact.

The same-image control `s_zero_scope=1` restores the old clearing operations;
`=0` initializes only observable state. Both resolve slots and borrow under
RCU. Image SHA-256:
`66fb97b05eb5f3b62daf30803060dc36ff6414464a42f7b52d2ce954245ea9eb`.
Raw ABBA: `results/s-scope-entry-20261004/{zero-a-1,flags-a-1,flags-b-1,zero-b-1}/`.

| Stage, calibrated estimate ns | Zero A | Flags A | Flags B | Zero B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.826 | 1.738 | 1.611 | 1.816 |
| Route gate and epoch lease | 27.383 | 24.297 | 23.643 | 27.061 |
| Argument frame and scope staging | 25.333 | 9.317 | 9.112 | 25.176 |
| Program entry and invocation acquisition | 8.281 | 7.920 | 7.461 | 8.037 |
| Compiled body including result kfunc | 8.926 | 7.842 | 7.891 | 7.901 |
| Return, including invocation and route-gate release | 21.124 | 20.899 | 19.903 | 21.358 |

| Ordinary per-call median ns | Zero A | Flags A | Flags B | Zero B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.754 | 2.754 | 2.745 |
| Linked | 13.438 | 14.062 | 20.625 | 13.438 |
| Native-to-compiled entry | 98.099 | 82.961 | 83.255 | 99.035 |
| BusyBox composed command, ms | 3.183 | 2.933 | 2.888 | 3.049 |

Mean guest medians: **98.567 → 83.108 ns (-15.7%)**; frame/scope staging
estimate **25.255 → 9.215 ns**. The linked Flags B observation is slower
and remains in the report. The instrumented estimates are probe-adjusted,
not additive uninstrumented costs. Pointer accessors and native writeback
costs are zero on this scalar target; pointer-provider stage costs remain
unmeasured. Gates/leases (about 24 ns) and return (about 20 ns) are now the
largest groups. Entry remains substantially above linked execution.

The good composed guest in `breadth/` reports **25 composed / 22 exercised /
1,064 compiled calls / 0 load-attach failures / 0 native fallbacks / 0 native
imports / first_divergence=-1**. Composed count is unchanged; exercised
counts fluctuate with scheduling. All ordinary BusyBox timing windows have
identical stdout and zero fallbacks. R's latest report independently retains
25 composed / 22 exercised from the committed **869 compiled / 203 admitted**
cut (`results/r-selected203-route-20261004/final/console.log`); the earlier
867/167 census below is historical. This S step adds no admissions.

`check-scope-flags.sh` loads two generic, deliberately incomplete probes
through the stock verifier. They do not implement or receive execution credit
for the native function: a missing full-width result produces **119 native
fallbacks**, and a supplied result with no required writeback words produces
**184 native fallbacks**, with zero successful compiled commits for those
routes and unchanged full stdout. These negative diagnostics are separate
from the good set's zero-fallback oracle. Raw: `incomplete/`.

`lazy-root/` passes enable-before-publication and drain. The four-CPU
`live-replace-reject/` passes epochs 2/3, admitted stale epoch-4 rejection
with ESTALE, unchanged full checksums, forced fallback and native execution
after drain; it retains **two transition-window fallbacks**. It uses
`acpi_pm`, and its timings are not included in the TSC comparison.

The older `tests/component-runtime-replace` sleepable fixture fails with
`runtime replace errno=5` both with this initialization and with the
same-image `s_zero_scope=1` control restoring the former clearing. Its ISA
debug exit is unavailable (`errno=38`) on the canonical configuration and
the guest then times out. Raw `sleepable-{replace,control}/` logs are kept;
this fixture is **not a passing regression claim**. The composed replacement
oracle above passes. Zero A/Flags B/Zero B retain late TSC instability
warnings; Flags A does not. Call-plus-profile windows record 0/2/2/2
fallbacks, with zero in ordinary BusyBox windows. No clock warning, legacy
fixture failure or intentional fallback is suppressed.

The discarded unannotated private build made no execution claim: canonical
automatic stack initialization would still clear the payloads. Reproduction
uses the same source refresh/instrument/build procedure below, with
`s_binding_refs=0 s_root_lookup=0 s_zero_scope=0` (or `=1` for the control).
One kernel build directory is reused and raw logs remain untracked.

### Resolve the root slot outside the boundary (2026-10-04)

Kernel `ac310b83a` resolves a stable executor-root slot when enabling a
function route. If a route is enabled before its root exists, it falls back
normally and resolves the slot lazily after publication. The retained
pointer names **only the root slot**: each invocation still acquires the
gate and an RCU lease, loads the current bundle, selects its role/binding,
and performs the normal invocation retirement checks. No provider, program
entry, epoch, generated code or state is cached. The handle-based IRQ API
continues to work. R's providers and BTF contracts require no changes.

The same-image experiment control `s_root_lookup=1` repeats the XArray
lookup on every invocation; `=0` uses the resolved slot. Both borrow under
RCU (`s_binding_refs=0`). Image SHA-256:
`aeb5ab63b5192ea3f878b8a32832a7adfa8277d8c17464f738783e99170a9bda`.
Raw ABBA: `results/s-root-entry-20261004/{lookup-a,slot-a-2,slot-b-2,lookup-b-3}/`.

| Stage, calibrated estimate ns | Lookup A | Slot A | Slot B | Lookup B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.816 | 1.875 | 1.934 | 1.807 |
| Route gate and epoch lease | 65.783 | 28.008 | 31.075 | 65.500 |
| Argument frame and scope staging | 25.333 | 25.743 | 32.559 | 25.157 |
| Program entry and invocation acquisition | 8.399 | 8.848 | 9.287 | 8.145 |
| Compiled body including result kfunc | 8.252 | 9.834 | 14.727 | 9.121 |
| Return, including invocation and route-gate release | 20.850 | 21.524 | 22.090 | 20.245 |

| Ordinary per-call median ns | Lookup A | Slot A | Slot B | Lookup B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.783 | 3.389 | 2.754 |
| Linked | 14.062 | 13.438 | 14.062 | 13.438 |
| Native-to-compiled entry | 130.032 | 95.988 | 96.721 | 129.896 |
| BusyBox composed command, ms | 3.095 | 3.660 | 3.089 | 3.274 |

Mean guest medians: **129.964 → 96.355 ns (-25.9%)**. The gate/lease
estimate moves **65.642 → 29.542 ns**. The separate ordinary-loop and
instrumented-stage limitations below still apply. Slot B has more variable
native/profiling observations; those values are retained. These are
same-image control comparisons; the previous image's approximately 138 ns
result is not substituted for this image's control. The native frame/scopes
and lease remain much more expensive than the linked call; no BusyBox
speedup is established. Pointer accessor/writeback costs are still zero on
the timed scalar target, and are not measured for pointer providers here.

The composed oracle in `breadth/` reports **25 composed / 23 exercised /
499 compiled calls / 0 selected load-attach failures / 0 native fallbacks /
0 native imports / first_divergence=-1**. Its summary is split by a kernel
printk; both raw fragments and the zero guest-exit marker are retained.
All four ordinary BusyBox timing windows also have zero fallbacks and
identical output. The composed count remains 25 (+0).

`check-root-locator.sh` runs the existing function-route regression on this
direct-entry image with the matching syscall-probe libbpf: `lazy-root-fixed/`
observes **36 native fallbacks before publication, then 47 compiled calls**,
epoch 1/provider 3, and successful drain. `live-replace-reject/` exercises
epochs 2/3, an admitted stale epoch-4 publication rejected with ESTALE,
four CPU groups finishing at epoch 3/provider 59 with identical checksums,
forced fallback and native execution after drain. The stress retains **ten
transition-window fallbacks**, with zero ordinary BusyBox fallbacks; it uses
`acpi_pm` and its timings are not the TSC comparison.

Failures are retained: `slot-a/` and `lookup-b-2/` rejected unavailable TSC
before measurement; `lazy-root/` lacked the fixture's sysfs mount, so libbpf
could not read vmlinux BTF. The committed fixture mounts sysfs/proc and the
corrected test passes. Lookup A/Slot A warn of late TSC instability; Slot B/
Lookup B retain remote-CPU watchdog timeouts without an unstable warning.
The ordinary call-plus-profile windows record 0/0/6/2 fallbacks; they are
not reported as universally fallback-free. The good composed set remains
free of load/attach exclusions and native fallbacks. One build directory
is reused; no large images or IR are put under `results/`.

### Stage profile and RCU lease reference removal (2026-10-04)

Kernel `fbf31f3d9` removes the extra binding reference increment/decrement
from non-sleepable executor leases. Those leases already hold RCU from
bundle selection until after program exit and binding invocation release.
The immutable bundle owns a reference to every binding, and releases those
references in retirement work scheduled **after the RCU grace period**.
Sleepable leases still pin their binding because they release RCU before
execution. Route/root gates, retirement rejection, invocation accounting,
retry, fallback, output commit and drain are unchanged. R needs no provider
or BTF-entry change to use this generic L1 optimization.

The private experiment adds ordered-TSC probes at 14 boundary points, using
`instrument-stages.py`; it modifies only the owned build snapshot. The
static key is disabled during ordinary cost samples. Profiling runs are
separate, pinned to guest CPU 1, and calibrate adjacent timestamps. A
read-only experiment boot parameter, `s_binding_refs=1`, restores the
removed reference pair. `=0` borrows under RCU. Both controls use **exactly
the same image**, SHA-256
`d1e4629b422baf331a3a80edb4030e15ff97b09c864b15354a481e84d440e0dc`.
This parameter and the probes are experiment instrumentation, not new
production publication APIs or a weakened lifetime protocol.

| Stage, calibrated estimate ns | Reference pair A | Borrow A | Borrow B | Reference pair B |
| --- | ---: | ---: | ---: | ---: |
| Native call / entry-slot jump / stub prologue | 1.895 | 1.826 | 1.856 | 1.787 |
| Route gate and epoch lease | 73.703 | 61.593 | 61.818 | 73.215 |
| Argument frame and scope staging | 25.411 | 25.010 | 24.903 | 25.088 |
| Program entry and invocation acquisition | 8.145 | 8.106 | 8.086 | 8.233 |
| Compiled root body including result kfunc | 7.959 | 7.979 | 7.910 | 8.487 |
| Return, including invocation and route-gate release | 21.602 | 21.163 | 20.704 | 21.534 |

The scalar target has **zero pointer argument accessors and zero native
writeback staging**; those costs are not measured for pointer providers by
this trial. Return includes the route gate release; the lease group includes
its own release. These groups sum disjoint measured intervals. The full 13
intervals and raw timestamp deltas are retained in each `stages.md`/console.
The adjacent ordered-TSC calibration is about 20.9 ns per interval. Probes
serialize execution and alter code layout; the corrected estimates are
**not additive uninstrumented costs** and are not a timing proof. Native
caller instructions remain unpatched: the measured jump is the callee's
entry-slot patch. Its small estimate argues against spending the next step
on that jump before removing the remaining runtime overhead.

| Ordinary per-call median ns | Reference pair A | Borrow A | Borrow B | Reference pair B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.754 | 2.744 | 2.764 | 2.754 |
| Linked compiled-to-compiled | 13.438 | 13.750 | 13.750 | 13.750 |
| Native-to-compiled entry | 141.653 | 138.011 | 138.910 | 143.606 |
| BusyBox composed command, ms | 2.755 | 3.022 | 2.986 | 2.990 |

The mean of guest medians moves **142.630 → 138.461 ns (-2.9%)**. The
gate/lease estimate moves **73.459 → 61.706 ns** and remains the largest
stage. Entry is still far from the linked cost. No BusyBox speedup is
established on this shared host. Timers use the unchanged source function
`__accumulate_pelt_segments(1,128,64)`, return 189 on all paths, 1,024
native/entry calls per batch and 32 stock-admitted linked calls per batch,
31 samples after two warmups. Raw ABBA runs:
`results/s-stage-entry-20261004/{refs-a,borrow-a,borrow-b2,refs-b}/`.

All four ordinary BusyBox windows have zero native fallbacks and identical
32-byte stdout; the exercised count varies 21–22 with scheduling. The
separate composed cohort oracle reports **25 selected / 25 composed / 23
exercised / 481 compiled calls / 0 load-attach failures / 0 fallbacks / 0
native imports / first_divergence=-1** in `breadth/`. Composed count is
unchanged; the extra exercised function versus R's last 22 is an observed
scheduling difference, not a newly admitted shape. The U census remains
867 compiled / 167 stock admitted on the pinned 1,031-function cohort.

`live-replace-reject/` adds two publications of independently loaded,
stock-admitted providers while four synchronized CPU call groups run.
Epochs 2 and 3 publish, a fully admitted epoch-4 candidate with stale
expected epoch fails with **ESTALE**, and callers finish at epoch 3/provider
59 with unchanged full results/checksums. Forced native fallback with the
stock tracer and native execution after drain also pass. This stress run
uses `acpi_pm` for a stable clock control; its costs are not the TSC timing
comparison. It records **four transition-window fallbacks**, preserving
retirement/reentrancy behavior, and zero ordinary BusyBox fallbacks.

Raw failures remain: `borrow-b/` stopped before measurement because TSC did
not become available. Three ABBA guests later warn that TSC is unstable
under inter-CPU skew; `borrow-b2` has a remote-CPU watchdog timeout but no
unstable warning. All measured groups observe TSC and run on one guest CPU;
the warnings remain a limitation. Call-window fallbacks are respectively
0/2/4/2, including the separate profile batches; they are not silently
included in a claim of zero fallbacks. The initial `baseline-profile/`
diagnostic also exposed profiling branches increasing native loop overhead;
the committed fixture separates the normal loop from the profiling loop.

To reproduce, refresh the owned snapshot's `function_route.c`,
`irq_route_dispatch.c`, `executor_root.c`, and its uninstrumented generated
BTF stubs; run `instrument-stages.py .build/s-entry-src`, then the existing
`build-bench-kernel.sh` command below. Run `run-composed.sh` with
`S_STAGE_PROFILE=1`, `S_KERNEL_APPEND='clocksource=tsc function_route.own_entry=1 s_binding_refs=0'`
(or `=1`), the repaired 25-provider directory and existing linked timer.
`summarize-stages.py RUN/console.log` emits the stage table. Set
`S_LIVE_REPLACE=1 S_PARALLEL_CALLS=1` and `clocksource=acpi_pm` for the
publication/drain stress. One kernel build directory is reused throughout.

### Direct entry: stock-patched jump to the BTF stub

R continues interface shape and admission work; S owns the component entry
path, native caller patching and its call-cost measurements. R can use the
repaired 25-object set at `.build/tools/s-nullable-breadth/candidate/` or
rebuild the two nullable entries from the same lowered cut inputs with the
current `entry.py`. This avoids carrying forward the previous 19 fallbacks.

Kernel `906e29d03`: the generic route now supports
`function_route.own_entry=1`. The stock x86
ftrace patcher installs a **jump** to the same BTF-generated C stub used by
the verifier-checked entry contract. The ordinary path enters that stub
without invoking the ftrace redirection callback or a register-saving
trampoline. `enabled_functions` records 25 `direct(jmp)` targets. Generated
stubs have explicit 16-byte alignment for the stock jump-address encoding.
Native fallback resumes after the patched fentry slot, preserving the
original prologue and preventing recursive entry. Admission, leases, result
scopes, gates and drain remain in the L1 route. There is no new verifier,
interpreter, JIT or code cache.

This is an intermediate step: native caller instructions still target the
native function's entry, which now jumps to the component stub. **Patching
those caller instructions directly remains open.** S first profiles the
runtime overhead behind this jump, as requested by the coordinator. Indirect native
calls already reach the same component entry through the jump. Compiled
callees in one linked BPF closure use ordinary BPF subprogram calls and the
whole closure must pass stock verification; this does not create calls
between independently loaded programs or merge their state/epochs.

The continuation lacks ENDBR and a CFI entry preamble. The mode therefore
rejects hardware IBT enforcement and CFI-enabled kernels at attachment rather
than disabling their checks. The tested kernel has IBT configured, with no
hardware IBT enforcement in the four-vCPU KVM guest, and CFI disabled. The
patched slot must precede the original prologue. R's future stubs should be
regenerated from their BTF contracts with the current generator.

The private reused build is `.build/kernel-s-entry`, native Linux inputs
`f696333e3`, canonical full-Clang-LTO configuration, Clang/LLVM 18.1.3. The
small L1 gate/route sources are based on `94ef8c32f`, with this entry change;
the image does not include U's subsequent scalar-import registry change.
All providers use stock-verifier admission and the matching syscall-probe
libbpf archive. Large images and IR stay outside `results/`. The measured image SHA-256 is
`317980584057812f9917fdb243423c31c85f5c4c3f52178e19e6789a67f6fd62`.

| Four-vCPU BusyBox window | Callback | Entry jump |
| --- | ---: | ---: |
| Composed providers | 25 | 25 |
| Exercised functions | 22 | 22 |
| Selected-set load/attach failures | 0 | 0 |
| Native fallbacks | 0 | 0 |
| Native-import calls | 0 | 0 |
| Compiled calls | 810 | 461 |
| Identical output (`first_divergence=-1`) | yes | yes |

Raw: `results/s-direct-entry-20261004/{redirection-breadth,entry-breadth}/`.
Compiled totals vary with scheduling. The entry-jump guest reports
`COMPOSED_DONE`; the harness stops it after that success marker. The extended
performance runs below also record the completed guest's phase return codes.

The 129-candidate entry-jump diagnostic enables **25**, exercises **23**
(including background activity), reports **0 fallbacks / 0 native imports**,
and has byte-identical output. **104 candidates remain unavailable**:
82 errno 13, 11 errno 22, one errno 28, eight errno 2 and two libbpf errno 4005.
There are **zero errno-95 failures**. The eight symbol-resolution and two
native-data-relocation exclusions remain open. This diagnostic intentionally
fails its complete-admission oracle (`COMPOSED_GUEST_EXIT 1`); it is not a
passing 129-provider run. Raw: `results/s-direct-entry-20261004/diagnostic129/`.

| Per-call median (ns), same image/set | Callback A | Entry A | Entry B | Callback B |
| --- | ---: | ---: | ---: | ---: |
| Native | 2.451 | 2.451 | 2.451 | 2.451 |
| Linked compiled-to-compiled | 14.062 | 14.062 | 14.062 | 13.438 |
| Native-to-compiled entry | 165.414 | 140.618 | 148.968 | 156.692 |
| BusyBox composed command (ms) | 3.208 | 2.849 | 5.734 | 3.101 |

Each guest has four vCPUs; timers are pinned to guest CPU 1. There are 31
samples after two warmups, 1,024 native/entry calls per batch and 32 linked
BPF calls per batch. All paths return 189 for inputs `1 128 64`; all checksum
and full-width return comparisons pass. The linked timer is generated around
the unchanged source body and passes the stock verifier. All 25 providers
load in each run, 22 execute in the 23-command window, and ordinary windows
have zero fallbacks. Forced native fallback with the stock function tracer
and native execution after drain both pass. These diagnostic fallback calls
are intentional and are separate from the zero-fallback ordinary windows.

Raw ABBA runs:
`results/s-direct-entry-20261004/{redirection-cost-a,entry-cost-a,entry-cost-b,redirection-cost-b}/`.
The mean of the two guest medians moves **161.053 to 144.793 ns/call (-10.1%)**.
The first callback guest and second entry guest logged a TSC inter-CPU-skew
warning in final clock diagnostics; the other two did not. All recorded
phases used `tsc` and each timer stayed on CPU 1. The raw warnings remain;
these are observed medians, not a stronger clock-accuracy claim. BusyBox
spread on the shared host does not establish an end-to-end speedup. The older
151-ns callback result used a different variant; it is not the control here.

Validation: 25 entry-generator tests, the generated ten-argument direct ABI
fixture, both composed BusyBox guests, and all four full performance/fallback/
drain guests pass. The main change is the entry path: **25 composed (+0),
22 exercised (+0), 0 selected load/attach failures, 0 native fallbacks**;
callback cost drops about 10.1% in the observed per-guest medians. The latest
pinned cut remains **867 compiled / 167 admitted (+0 / +0)** (U, `c54db761`).
S's obsolete archived object/initramfs build outputs were removed while raw
logs/reports were retained; shared disk use returned below 80% during this run.

### Source-handled null inputs: 19 fallbacks removed

Generated entries now permit source-checked null input pointers by default.
The original source body and its null checks remain intact. A helper returning
null for a **nonzero** native argument still selects native fallback: the entry
checks both the raw argument and helper result. Recognizing a source null check
is not a safety proof; the complete generated entry must pass the unchanged
stock verifier. Non-nullable inputs and staged output guards are unchanged.

The two rebuilt entries use the same lowered cut inputs, BTF and contracts as
R's current 25-provider set. The other 23 provider objects and the route kernel
image are unchanged. The image SHA-256 is
`569d3ebf972907c6c9b2b01a45779693a98ba06a6e17e891efed5bd9ec2b422a`;
Linux native inputs remain pinned to `f696333e3`, clang/LLVM 18 BPF v3.
The kernel uses the stock verifier and the libbpf syscall-probe archive from
R's `56526faa` runner fix. No kernel change is required.

| Four-vCPU KVM BusyBox result | Before | Both entries rebuilt | Change |
| --- | ---: | ---: | ---: |
| Enabled composed providers | 25 | 25 | 0 |
| Functions actually exercised compiled | 21 | 22 | +1 |
| `rw_verify_area` compiled calls | 49 | 56 | +7 |
| `rw_verify_area` native fallbacks | 7 | 0 | -7 |
| `is_valid_gup_args` compiled calls | 0 | 12 | +12 |
| `is_valid_gup_args` native fallbacks | 12 | 0 | -12 |
| All provider native fallbacks | 19 | 0 | -19 |
| Native-import calls | 0 | 0 | 0 |
| All provider compiled calls | 480 | 767 | +287, scheduling-dependent |
| Byte-identical BusyBox output | yes | yes | unchanged |

Raw: `results/s-composed-breadth-20261004/nullable-input/{baseline,both}/`.
The intermediate `candidate/` rebuilt only `rw_verify_area`: 56 compiled calls,
zero fallbacks there, and 12 total fallbacks. Its exercised total includes a
background `ksoftirqd_should_run` call and is not a new-function gain.
The final gain is `is_valid_gup_args` executing 12 calls compiled instead of
falling back. All three guests reported `first_divergence=-1` and exit 0.
A repeat also had 22 exercised functions and zero fallbacks, but kernel printk
split `COMPOSED_DONE` on the serial console; the host harness missed completion.
The harness now also recognizes the runner's explicit zero exit status, emitted
only after the composed/output checks pass. The repeat with this correction is
under `repeat-fixed/`: 25 enabled, 22 exercised, 473 compiled calls, zero
fallbacks/imports, `first_divergence=-1`, guest exit 0. The original interleaved
log remains under `repeat/`.
The 25 host tests pass, including execution of a generated entry that checks
legitimate null, nonzero failed lookup, and successful nonzero lookup.

The latest pinned 1,031-function per-function cut remains **867 compiled /
167 stock-verifier admitted** (U, `c54db761`): **+0 / +0** from this route fix.
Enabled composition remains **25 (+0)**; actual compiled participation moves
**21 to 22 (+1)** in the comparable BusyBox windows.

### Non-verifier load exclusions

The recorded errno-95 example is libbpf rejecting static `i_native_calls` map
linkage (`results/r-f696-cut-route-20261004/stage-sample/`), already repaired
by I's generic counter-export change (`3aca4844`). R's loader correction
(`56526faa`) also makes global-data candidates reach the stock verifier on the
`CONFIG_NET=n` guest. S claims no gain for either prior change.

The latest 129-object diagnostic has no errno-95 exclusions. The remaining
non-verifier causes are eight missing-BTF external-data/static-call resolutions
(`phys_base`, `jiffies`, `__per_cpu_start`, `__SCT__apic_call_send_IPI`) and two
unsupported native-data-section relocations (`__tracepoints` and
`__rt_sched_class`). These remain unresolved; copying native global state into
ordinary BPF maps would not preserve native state or pointer identity.
Raw failures: `results/r-f696-cut-route-20261004/round5-static-diagnostic129/`.
Other candidates now fail stock verification rather than object linkage;
the zero-argument census admission does not imply real-argument entry admission.

## Linking

[`compose/link.cpp`](../../tools/componentizer/compose/link.cpp) resolves
compiled symbol declarations from supplied LLVM IR providers before native
import binding and BPF lowering. The existing whole-kernel splitter already
keeps same-IR direct-call closures together. The new linker covers separately
supplied source units and emits a call-site graph automatically. Both paths
use normal BPF subprogram calls inside a loaded root; compiled-to-compiled
edges do not pass through the native redirection mechanism. Composition
requires stock-verifier admission of the resulting root and closure, not
just separate admission of the inputs. Independent component state/epochs
are not merged. Arena compat safety is isolation, not verification.

```
sh experiments/s-composed-perf/check-link.sh .build/tools/s-composed-perf
```

Host diagnostic passed with Clang/LLVM 18.1.3: two separately compiled C
units linked; `s_entry -> s_mix` emitted a BPF subprogram relocation and
preserved the noinline callee. Reverse-order transitive providers resolve
automatically. Ambiguous providers and mismatched return/argument ABIs are
rejected, including a second import resolved by the same LLVM link operation.
That last regression reproduced an unchecked secondary ABI before `d247957c`.
The scalar fixture is experimental code, not a hand-written replacement for
a Linux function. Host diagnostics do not establish execution.

## Twenty-five providers: atomic acquisition gate

Kernel `94ef8c32f`: the generic L1 acquisition gate now stores its closed bit
and acquired-call count in one atomic word. Admission and drain closure linearize on that word;
fully ordered compare/exchange and read-modify-write operations replace the
IRQ-saving spinlock. Reopening publishes the drained provider before admitting
new calls; the drainer uses an acquire read when observing completion. The
final acquisition still wakes a pending drainer after an
aborted drain. Fops, bops and mqops use the same closed-gate accessor. The
global invocation token, caller-frame contract, zeroed result scopes, leases,
pointer/writeback validation and stock verifier semantics are unchanged.
This is a policy-free L1 change, with no per-function implementation.

The final source, including the acquire read at drain completion, passes a
new four-guest ABBA round after restoring the original benchmark configuration.
The two configurations match byte for byte. Results in four-vCPU / 3-GiB KVM:

| Final pooled retained metric | Spinlock gate | Atomic gate | Change |
| --- | ---: | ---: | ---: |
| Native ns/call, 1,024 calls/batch | 2.451 | 2.451 | 0.0% |
| Redirected compiled ns/call, 1,024 calls/batch | 178.143 | 150.994 | −15.2% |
| Linked compiled ns/call, 32 calls/batch | 13.906 | 13.750 | −1.1% |
| Four-CPU concurrent redirected ns/call | 1,381.774 | 1,655.892 | +19.8% |
| Composed BusyBox ms | 13.290 | 13.002 | −2.2% |
| Native BusyBox control ms | 12.831 | 11.802 | −8.0% |

The ordinary redirected pairs both improve: **172.338→151.019** and
**178.852→150.657 ns**. Concurrent cost increases; this is not a universal
route improvement. Composed BusyBox medians are **13.550 / 13.113 ms** before
and **15.095 / 12.248 ms** after. Its pooled movement is smaller than the
native control's, and **does not establish an end-to-end speedup**. Each group
retains 62 ordinary, 248 concurrent and 42 BusyBox samples after two warmups.
Four-CPU common intervals in ABBA order are
**43.590 / 51.072 / 48.033 / 49.839 ms**. All phases use `tsc`.

All four final guests admit **25/25**, exercise **23/25** during BusyBox,
and pass full return, stdout/exit, tracer-forced fallback, re-enable and
post-drain checks. Atomic BusyBox compiled/fallback deltas are **22,869/0**
and **21,936/0**, including `timestamp_truncate` **5,489 / 5,442** and
`shmem_file_open` **599** each. Ordinary fallback deltas in ABBA order are
**0 / 2 / 0 / 0**; concurrent **4 / 2 / 4 / 2**. Counter windows include
background activity and cannot assign each fallback to a timed call;
these samples are retained. The unexercised functions, linked admission,
batch/clock limits and frozen-source/cohort limits below still apply.
Raw: `results/s-composed-perf-20261004/twentyfive-atomic-gate-final/`,
including `comparison.md` and compiled BTF/disassembly. Final atomic image
SHA-256: `da0392dd0f4c2282b6af13e195f6848d9dd04407512c1e7e0a3399cb6fac2456`.

The initial six completed four-vCPU / 3-GiB KVM guests use the frozen R `0cbef164`
**25-provider** set and the preceding `e4d1ebfe1` route/frame implementation.
Four guests compare the spinlock and atomic gates with automatic direct
ftrace entries enabled, in spin/atomic/atomic/spin order; the other two use
the redirection handler. The provider objects, generated signatures/contracts,
native Linux 7.1.8 / Clang 18.1.3 source/config, 88-byte fixed-mtime BusyBox
oracle and unchanged linked PELT closure are fixed. All phases use `tsc`.

| Pooled retained metric | Spinlock gate | Atomic gate | Change |
| --- | ---: | ---: | ---: |
| Native ns/call, 1,024 calls/batch | 3.369 | 3.164 | −6.1% |
| Redirected compiled ns/call, 1,024 calls/batch | 175.533 | 155.188 | −11.6% |
| Linked compiled ns/call, 32 calls/batch | 13.750 | 13.750 | 0.0% |
| Four-CPU concurrent redirected ns/call | 1,363.651 | 1,358.990 | −0.3% |
| Composed BusyBox ms | 13.049 | 14.870 | +14.0% |
| Native BusyBox control ms | 13.402 | 14.385 | +7.3% |

Each pooled group retains 62 ordinary, 248 concurrent and 42 BusyBox samples,
following two warmups per guest. The two ordinary redirected pairs move
**174.857→153.490** and **179.830→185.785 ns**: the second repeat is slower.
Composed BusyBox individual medians are **13.033 / 13.115 ms** before and
**13.996 / 15.209 ms** after. Coordinated four-CPU common intervals are
**41.193 / 43.227 / 49.425 / 57.470 ms** in ABBA order. Thus this run shows
a lower pooled ordinary redirected cost, no consistent per-repeat gain,
and **no end-to-end BusyBox improvement**. Shared-host scheduling, background
calls and overlap remain in the retained measurements. Native and linked
timers have different batch/loop amortization; these are body-plus-loop
costs, not isolated machine CALL instruction costs.

The single handler pair moves redirected **187.514→171.752 ns (−8.4%)**,
concurrent **1,236.682→1,169.876 ns (−5.4%)**, and composed BusyBox
**14.182→13.122 ms (−7.5%)**. Its native control moves **3.770→4.531 ns**,
and linked cost stays **13.750 ns**. It is a diagnostic pair, not a replicated
handler speedup, and is not pooled with direct-entry measurements.

All six guests admit **25/25** providers on the stock verifier and exercise
**23/25** in BusyBox windows. Atomic ABBA compiled/fallback deltas are
**22,592/0** and **22,597/0**; `timestamp_truncate` contributes **5,466** and
**5,554**, `shmem_file_open` **599** each. The handler candidate reports
**22,278/0**. `is_mergeable_anon_vma` and `tracefs_d_revalidate` remain
unexercised. Counters include phase queries and scheduler activity, not only
the command process. All BusyBox windows have zero fallbacks. ABBA ordinary
and concurrent windows have zero fallbacks; the atomic-handler ordinary
window retains **two PELT fallbacks**, concurrent zero. Full result **189**,
exact stdout and exit, forced fallback under the stock function tracer,
re-enable and post-drain checks pass. The linked root remains at stock
**348,386/1,000,000** processed instructions, **1,372 JIT / 2,216 translated
bytes**, with ordinary BPF subprogram calls and no redirection.

The native diagnostic image is non-LTO; these providers originate from an
older LTO image. All **96 saved BTF signatures match**, but this experiment
**does not establish matching-image LTO coverage**. Arena compat provides
isolation, not verification. The live set and linking are unchanged by this
gate step, so its projected boundary counts remain those of R25 below;
no new measured native/compiled transition reduction is claimed.

Gate regressions pass in separate four-vCPU / 1-GiB KVM guests for both
implementations: **16 normal drains, 16 aborted-pending drains**, and
**four CPU-pinned readers / 64 cutovers / zero mixed epochs**. Atomic readers
complete **2,409,719** acquisitions; spinlock readers **2,722,883**. These
are bounded regression checks, not a proof or a performance comparison.
The final-source four-vCPU repeat also passes all 32 drain cases and 64
cutovers with **2,124,047 acquisitions / zero mixed epochs**; raw
`twentyfive-atomic-gate-final-drain/`.
The harness now requires both pass markers, an explicit successful guest
status and a successful QEMU reboot exit; the minimal image cannot use the
old I/O-port exit fixture without `CONFIG_X86_IOPL_IOPERM`.

An initial timing comparison was **invalid**: restoring old source timestamps
let Kbuild reuse the preceding spinlock object in the nominal atomic image.
Its raw results are retained under `twentyfive-atomic-gate-stale-build/`, with
`INVALID-COMPARISON.txt`; none support an atomic-gate performance claim.
The build helper now refreshes the small L1 source directory when switching
variants and copies the private gate header and all three gate consumers.
The corrected compiled image has the **32-byte atomic gate BTF layout** and
`lock cmpxchg` entry code, rather than the old 40-byte spinlock layout and
IRQ-saving lock call. The corrected six-guest round above follows that fix.

Raw evidence: `results/s-composed-perf-20261004/twentyfive-atomic-gate/`,
including `comparison.md`, `handler-comparison.md`, compiled-gate BTF and
disassembly; `twentyfive-{atomic,spin}-gate-drain/` contain the gate checks.
The incomplete old exit-channel attempt remains under
`twentyfive-atomic-gate-debug-exit-unavailable/`. The first broader runtime
check failed at a host build after cleanup removed two selected headers;
those headers were restored from the pinned Linux source, and raw failure
is retained in `twentyfive-atomic-gate-runtime-missing-header/`. The next
runtime check passed control/native drain but lacked stock syscall test-run
support (`CONFIG_NET=n`) and modules, so eight checks did not run successfully;
raw failures remain under `twentyfive-atomic-gate-runtime/`.
The supported diagnostic configuration adds stock networking/test-run,
modules, I/O-port privilege and virtio support (required by the existing L1
NAPI link), restoring newly selected sources from pinned Linux. Nine runtime
checks pass, including tail/non-tail calls, two-role publication, replacement,
multimap leases and native drain/rollback. The IRQ fixture initially failed
with GCC against the Clang-built kernel, then lacked the module linker script;
`LLVM=1` and stock `modules_prepare` resolve those host build failures. Its
stock module load still rejects distilled BTF: `bin_attribute`, size 72,
has multiple same-size candidates in base BTF. **IRQ admission remains
unvalidated**; that rejection precedes the gate fixture and is not bypassed.
All diagnostic logs are in `twentyfive-atomic-gate-runtime-supported/`;
its configuration is not pooled with benchmark timings.

Reproduction uses the same frozen inputs and `run-composed.sh` options as
the frame step below, with `S_KERNEL_CALLS=1024`, linked BPF batches 32 and
`S_PARALLEL_CALLS=1`. The valid spin/atomic image SHA-256 values are
`2078753b65f1fb2094f9e38f307e7321740ff90c87cafdb87378ec89852e5f1d` /
`4075f37789cf09d5bf1499bda038aeefb4d749f021619606c7a220e12d719b36`.
One owned kernel build/source directory is reused; large images remain
outside results. Obsolete S images/provider directories, unused snapshot
sources and redundant final-link outputs were removed, releasing about
1.9 GiB before subsequent builds; other lanes' outputs were untouched.

The latest canonical matching-image set is **1,031 functions**.
`b691a797` complete standard closure reports **265 compiled / 101 stock
verified**, ordinary **265/95** plus six dead-entry admissions.
`0679b774` native-cut mode reports **855/140**, ordinary gain **+590/+45**
against closure's ordinary phase; the later `7650a00e` standard ordinary
round remains **265/95**. See [M2 STATUS](../m2-busybox-set/STATUS.md).
M2's latest typed-closure baseline (`ce07c858`, recorded by `27c4bf07`) is
**284 compiled / 110 stock verified**, four four-vCPU batches, raw
`results/m2-canonical-f696-20261004/typed-b691-i-ce07/`. Its mode differs
from standard closure and native cut.
The subsequent counter-export cut round (`3aca4844`, reported by `2660ff9f`)
reports **857 compiled / 140 admitted**, **+2/+0** against 855/140, in nine
four-vCPU guests; see [I's result](../i-indirect/STATUS.md), raw
`results/i-cut-20261004/map-export/`. This is cut-mode evidence, not closure
or live composition coverage.
This S change moves compilation/admission and live-set counts **+0/+0**.
R has subsequently established **22 admitted / 18 exercised** providers on
the new canonical-source cohort, with **458 compiled calls / 19 fallbacks**
and identical output; see [R's report](../../runtime/composed-canonical.md).
That image and its shorter command differ from this frozen 25-provider
experiment. These timings do not measure the new 22-provider cohort.

## Twenty-five providers: reuse the caller's frame

Kernel `e4d1ebfe1` removes the function route's 96-byte argument-frame copy.
Generated stubs already own initialized writable twelve-word stack frames;
the dispatcher now runs the provider on that frame. Native argument words
0..10 stay unchanged, and word 11 is reserved token scratch. The C header
makes this ownership contract explicit. The global token, zero-initialized
result scope, per-CPU nesting, gate/epoch leases, pointer checks, full-result
checks and staged field/writeback validation remain in place. No verifier,
JIT or budget changes; no Linux function body is rewritten.

The frozen live set is R's `0cbef164` **25 providers**, including the rebuilt
boolean-argument entries and the paired `timestamp_truncate` result. Native
source/config, Linux 7.1.8 / Clang 18.1.3, L1 gate `f696333e3`, original
one-branch direct trampoline, generated stubs and provider objects are fixed.
All **96 generated BTF signatures match** the native image. These diagnostic
images have `CONFIG_LTO_NONE=y`; provider IR came from an earlier LTO image.
They **do not establish matching-image LTO coverage**. Arena compat isolation
is not verification.

The final command extends the tmpfs/null-device workload with `touch -t
202001020304.05 /hello` and `stat -c '%s %Y %y' /hello`, both under `TZ=UTC`.
It checks the fixed mtime's seconds and nanoseconds, alongside file size,
with **88 exact stdout bytes** and successful exit under `set -e`. Raw
`busybox-command.txt` and `busybox-expected.txt` contain the complete oracle.
This replaces R's time-dependent `ls -l` formatting with deterministic output.
It changes the command from the 24-provider row, so cross-cohort BusyBox
elapsed times cannot isolate the cost of adding a provider.

Final longer-batch ABBA results, four real four-vCPU / 3-GiB KVM guests:

| Pooled retained metric | Copied frame | Reused frame | Change |
| --- | ---: | ---: | ---: |
| Native ns/call, 1,024 calls/batch | 2.588 | 2.671 | +3.2% |
| Redirected compiled ns/call, 1,024 calls/batch | 197.876 | 181.059 | −8.5% |
| Linked compiled ns/call, 32 calls/batch | 13.750 | 13.453 | −2.2% |
| Concurrent redirected ns/call | 1,663.339 | 1,690.256 | +1.6% |
| Composed BusyBox ms | 16.348 | 14.233 | −12.9% |
| Native BusyBox control ms | 16.561 | 13.722 | −17.1% |

Each pooled mode retains 62 ordinary, 248 concurrent and 42 BusyBox samples
following two warmups per guest. Longer native/redirected batches investigate
the short-batch variation below; the linked BPF timer stays at 32 calls
because 1,024 exceeds the unchanged stock complexity limit. Batch sizes and
clock/loop amortization differ between native and linked paths; these are
body-plus-loop costs, not isolated CALL instruction costs. The unchanged
PELT source closure uses ordinary BPF subprogram calls, without redirection;
its stock admission still processes **348,386/1,000,000** instructions.
The native and redirected representative result is **189**. Every guest
phase uses `tsc`. Native BusyBox control variation exceeds the composed
movement, so **no causal BusyBox speedup is established**.

Short-batch results are retained, including the contradictory repeat:

| Workload / kernel batch | Redirected ns/call | Concurrent ns/call | Composed BusyBox ms |
| --- | ---: | ---: | ---: |
| Size-only stdout, 32 | 205.469→184.688 (−10.1%) | 1,145.431→2,116.826 (+84.8%) | 19.712→14.962 (−24.1%) |
| Fixed-mtime stdout, 32 | 208.906→232.031 (+11.1%) | 1,328.239→2,066.871 (+55.6%) | 13.064→12.846 (−1.7%) |

The fixed-mtime candidate's individual ordinary medians are **252.188** and
**179.688 ns**; baseline **213.125** and **206.562**. Native/linked controls
are unchanged at pooled **3.438 / 13.750 ns** in that round. Shared-host
scheduling, background routed calls and overlap remain in these timings.
Long-batch repeats give **197.358→178.833** and **199.976→183.745 ns**.
The fixed-mtime single handler pair moves **216.562→182.188 ns (−15.9%)**,
BusyBox **14.019→13.161 ms (−6.1%)**, native control **4.688→3.438 ns**.
That pair is diagnostic, not a replicated handler speedup.

All full runs admit **25/25** on the stock verifier. The longer-batch BusyBox
windows exercise **23/25**, with candidate compiled/fallback deltas
**22,509/0** and **22,205/0**. `timestamp_truncate` contributes **5,443** and
**5,444** compiled entries; `shmem_file_open` **599** each. Counts include
phase-query and scheduler activity, not just the command process. The
fixed-mtime 32-call candidate windows exercise **23/25** and **22/25**;
`should_flush_tlb` has a zero delta in the latter. `is_mergeable_anon_vma`
and `tracefs_d_revalidate` remain unexercised. All BusyBox windows have zero
fallbacks. Each long concurrent window has **two PELT fallbacks**, and the
`reused-b` ordinary kernel-call window also has **two**. Counter windows
include background calls and cannot attribute each fallback to a timed call;
the samples retain them. Coordinated common intervals in ABBA
order are **105.591 / 65.175 / 57.740 / 86.741 ms**. Full return, stdout/exit,
forced native fallback with the stock function tracer, re-enable and
post-drain checks all pass.

The attempted direct-trampoline hot fall-through layout was **reverted**:
ordinary cost **207.812→210.469 ns (+1.3%)**, concurrent **+20.7%**, BusyBox
**−2.4%**. It is not part of the committed frame change. Its host ten-argument
ABI fixture passed, which is a host diagnostic, not kernel execution evidence.

On the fixed earlier native graph, R24→R25 projected native→compiled calls
increase **393→473**, compiled→native stays **0**, compiled→compiled **6**,
and compiled roots with unobserved parents **12**. This root-set projection
is neither measured compiled transitions nor D_L; linking requires resolution
inside the same admitted compiled root and does not merge independent epochs.

Raw base: `results/s-composed-perf-20261004/`. Completed runs/reports:
`twentyfive-long-frame/`, `twentyfive-mtime-frame/`, `twentyfive-frame-reuse/`,
and discarded `twentyfive-hot-fallthrough/` (including `boundaries/`). Each
run saves generated C/contracts, route/gate source, native BTF audit, config,
compiler identity and object/image hashes. Reproduction uses
`run-composed.sh` with the frozen 25-object directory, unchanged source-direct
object, saved command/expected-file inputs, `S_PARALLEL_CALLS=1`,
`S_KERNEL_CALLS=32` or `1024`, and `tsc=reliable clocksource=tsc`; direct patching
remains opt-in via `function_route.direct_calls=1`. Image SHA-256, copied /
reused: `b4345498b1c0ca2c7430b08c5d0e9d65d082e7516cad454443da9fed02b69437` /
`2078753b65f1fb2094f9e38f307e7321740ff90c87cafdb87378ec89852e5f1d`.
One kernel build/source directory is reused; large images/IR stay outside results.

The new matching-image M2 cohort is **1,031 functions**. Its latest complete
standard closure round (`b691a79765ff`,
`results/m2-canonical-f696-20261004/standard-b691`) reports
**265 compiled / 101 stock verified**; the dead-entry retry added six admissions
to the ordinary phase’s 265/95.
The older cohort's final standard counts were **260/999 / 101/999**. These
are different cohorts, not a before/after comparison. This route-performance
change claims **+0/+0** compilation/admission gains and **+0/+0** live-set
gains relative to R's established 25-provider set.

## Twenty-four providers and a one-branch direct trampoline

The generic x86 direct-entry generator now recognizes native fallback with
the unsigned test `parent_ip - stub_begin < stub_size`. Callers below the
stub underflow and callers at/above its end fail the same test. This replaces
two conditional branches with one while retaining the existing registration
API, argument registers, caller stack, fallback, gate and invocation checks.
Registration computes the size from the bounds returned by L1. All 93 stubs
are generated automatically; no Linux body or JIT is rewritten. Direct-entry
patching remains opt-in.

The BusyBox timer also accepts `S_BUSYBOX_EXPECTED_FILE`, copying its bytes
into the guest and checking full output plus exit status. Expected output
is read before timing; defaults preserve the earlier command's oracle. This
supports R's frozen `b731da2a` 24-provider cohort, including `shmem_file_open`.
The new workload extends the null-device command with a tmpfs mount, file
write/read/unlink and unmount, under `set -e`. Every command must produce
exactly **38 bytes**, `EBPFOS\nhello from the initramfs\nSHMEM\n`. Full command
and expected bytes are saved in each raw directory. A separate KVM negative
control rejects a 37-byte expected prefix missing the last newline.

Native Linux 7.1.8 / Clang 18.1.3, `CONFIG_LTO_NONE=y`, saved source/config,
L1 route/header/gate `f696333e3`, provider objects and LLVM 18.1.3 linked PELT
timer stay fixed. All 93 saved native BTF signatures match both images. The
provider IR came from the earlier canonical LTO split; like R's 24-provider
run, these non-LTO native images **do not establish matching-image LTO
coverage**. Stock-verifier admission and live diagnostic substitution are
reported separately from the canonical census. Arena compat isolation is
not verification.

Six real four-vCPU / 3-GiB KVM guests run handler A, two-branch patched A,
one-branch patched A, one-branch patched B, two-branch patched B, handler B.
Every observed phase uses `tsc` after the requested-clocksource wait.
Ordinary native/redirected/linked batches contain 32 calls; coordinated
concurrent batches contain 1,024. Each pooled mode retains 62 ordinary,
248 concurrent and 42 BusyBox samples after two warmups per guest. Call
times include the unchanged source body, loop and clock amortization.

| Pooled mode | Handler | Two-branch patched | One-branch patched |
| --- | ---: | ---: | ---: |
| Native ns/call | 3.125 | 3.125 | 4.219 |
| Redirected compiled ns/call | 209.859 | 204.844 | 199.219 |
| Linked compiled ns/call | 13.438 | 13.750 | 14.062 |
| Concurrent redirected ns/call | 1,624.339 | 1,771.536 | 1,254.650 |
| Composed BusyBox ms | 11.662 | 12.766 | 10.657 |

The range-check change moves ordinary redirected cost **−2.7%**, concurrent
cost **−29.2%**, and BusyBox **−16.5%**. Individual ordinary medians move
**205.312→201.875** and **203.750→196.562 ns**. Native control movement
**+35.0%** (one candidate guest starts at 5.312 ns) and linked movement
**+2.3%** limit attribution; no causal speedup is established. Concurrent
common intervals for the paired two/one/one/two comparison are **50.159 /
32.014 / 51.901 / 114.508 ms**; native BusyBox medians are **11.229 / 10.626 /
10.068 / 11.350 ms**. Handler→two-branch patching moves ordinary cost
**−2.4%**, concurrent **+9.1%**, and BusyBox **+9.5%**. Shared-host scheduling
remains in all comparisons.

All 24 providers pass stock admission in every full run. Candidate command
windows exercise **22/24** and **21/24**; `should_flush_tlb` has a zero delta
in the latter, and `is_mergeable_anon_vma` / `tracefs_d_revalidate` remain
unexercised. `shmem_file_open` contributes **546 compiled entries** in every
window. Candidate BusyBox compiled/fallback deltas are **15,081/0** and
**15,266/0**; all six paired concurrent windows have zero fallbacks. Complete return
**189**, stdout/exit, forced native fallback with the stock function tracer,
re-enable and post-drain checks pass. The linked root still processes
**348,386/1,000,000** verifier instructions, 1,372 JIT / 2,216 translated
bytes. The host ten-argument trampoline ABI diagnostic passes; it is not
kernel execution evidence. No verifier or budget changes.

A final full KVM check after the stdout reader's error handling was finalized
also passes all oracles: native / redirected / linked **3.438 / 205.031 /
13.438 ns**, composed **10.556 ms**, **22/24** exercised, BusyBox
**14,864/0**, two concurrent PELT fallbacks. This repeat's ordinary cost
overlaps the original range, reinforcing the attribution limit. Raw:
`twentyfour-final-check/` under the same results base.

The added tmpfs work changes the command, so **5.084→10.657 ms** against the
23-provider row is not a provider-growth cost. On the fixed original native
graph, projected native→compiled edges grow **386→393**, compiled→native
stays **0**, compiled→compiled **6**. These are root-set projections on a
separate native trace, not measured compiled transitions or D_L.

Raw: `results/s-composed-perf-20261004/twentyfour-{handler-a,two-branch-a,one-branch-a,one-branch-b,two-branch-b,handler-b}/`,
`twentyfour-{range,entry}-comparison.md`, `twentyfour-boundaries/`,
`twentyfour-stdout-prefix-negative/`, and `twentyfour-direct-abi-host.log`.
Generated C/contracts, config, object/image hashes, compiler identities,
interval markers, stock logs and per-provider deltas accompany the runs.
Baseline / candidate image SHA-256:
`dcb7eb993932636168a58c88cd9285ceb8a913bad8637409f1229850ffef38b1` /
`a95e29f96f1c7c65fd06043cf50921e01b675faf37f8551ef25fbf1a3f25b697`.
One kernel build/source directory is reused; large images and IR remain
outside results.

Latest complete standard-driver census is `c7172f31fc4a`,
`results/m2-canonical-u-c717-20261003`: **260/999 compiled / 101/999 stock
verified**. Lane I's separate frozen Step 5 configuration (`677feac12fd3`,
`results/i-indirect-20261003/step5`) reports **276/999 / 109/999**; it is not
the standard-driver configuration. This S change moves either census
**+0/+0**; interrupted standard-driver counts are excluded.

## Twenty-three-provider timing with the committed gate optimization

The build helper now accepts `S_ROUTE_FIELD_CONTRACTS` and copies
`component_graph.c` with the pinned L1 route/header. Earlier performance
variants deliberately retained the original gate to isolate other changes;
the pinned-source helper previously updated only the route and header.
Copying the gate also brings the committed generic wakeup optimization into
the reused performance build. The kernel mechanism is already `0e7d46a0a`:
the last acquisition wakes only pending waiters, including aborted drains,
using upstream `wq_has_sleeper()`. No new kernel edit remains from this run.

R's frozen `5f4fa4e5` cohort has 23 providers, including source-checked field
writes in `bprm_stack_limits` and `d_flags_for_inode`. All native/direct stubs
are generated from the 93 saved BTF signatures and source-inferred
word/identity/pointer/field contracts; all 93 match final vmlinux BTF.
L1 route/header are pinned at `f696333e3`. Native Linux bodies, compiler,
config, provider objects and linked timer are identical between the final
pair; only the gate's exit wakeup code changes. Native is Linux 7.1.8,
Clang 18.1.3 / `CONFIG_LTO_NONE=y`; BPF is LLVM 18.1.3 source-derived code.

The final comparison runs original gate E, optimized gate C, optimized gate
D, original gate F, all with generated direct-entry patching enabled, real
four-vCPU / 3-GiB KVM and TSC. Ordinary native/redirected/linked batches are
32 calls; coordinated concurrent batches are 1,024. Per pooled mode there
are 62 ordinary, 248 concurrent and 42 command samples, dropping two
warmups per guest. Times include the unchanged PELT body, loop and clock
amortization. The extended BusyBox command is unchanged from the row below.

| Pooled mode | Original gate | Optimized gate | Change |
| --- | ---: | ---: | ---: |
| Native ns/call | 3.125 | 3.125 | 0.0% |
| Redirected compiled ns/call | 222.844 | 202.188 | −9.3% |
| Linked compiled ns/call | 14.062 | 13.750 | −2.2% |
| Concurrent redirected ns/call | 2,096.641 | 1,455.026 | −30.6% |
| Composed BusyBox ms | 5.719 | 5.084 | −11.1% |

The ordinary reduction repeats in both candidate guests (201.875 and
204.688 ns), with equal native controls. Linked timing precedes route
publication, so its movement is a control, not a gate benefit. Concurrent
common intervals are **67.352 / 51.631 / 41.636 / 78.470 ms** in execution
order; native BusyBox medians are **4.940 / 5.663 / 4.909 / 4.804 ms**.
Shared-host scheduling remains a confounder for concurrent and BusyBox
changes; no causal BusyBox speedup is established. Relative to the frozen
21-provider patched row, command time moves **11.174→5.084 ms (−54.5%)**,
with a changed set, image, gate and host conditions; this is not a set-growth
attribution. Direct-entry patching remains opt-in.

All 23 providers pass stock admission. The candidate command windows
exercise **20/23**; `should_flush_tlb`, `is_mergeable_anon_vma` and
`tracefs_d_revalidate` have zero deltas there. An earlier optimized-gate
guest exercises 21/23, including six `should_flush_tlb` calls. Both new
field providers run in every final window: **163 / 302** compiled calls.
BusyBox compiled/fallback totals in execution order are **8,833/0,
8,299/0, 8,633/0, 8,350/0**. Concurrent PELT fallback counts are **2 / 2 /
4 / 0**, retained in timings. Full return **189**, complete stdout/exit
status, forced fallback, re-enable and post-drain checks pass. The linked
root still processes **348,386/1,000,000** verifier instructions and emits
1,372 JIT / 2,216 translated bytes. Verifier semantics/budgets are unchanged.
The identical committed gate previously passed 16 normal / 16 pending-abort
drains and the 10/10 runtime suite; see `gate-sleeper-thirteen-{drain,runtime}/`
under the 20261003 results base.

Two preliminary guests (`fast-gate-b`, `global-d`) changed from `tsc-early`
to `tsc` between phases. The comparison refused to pool them. The harness
now waits for the explicitly requested clocksource before timing and rejects
a run whose observed phase clocks differ. Final guests report readiness
after **3 / 0 / 0 / 1** additional seconds and `tsc` throughout. Affected
raw logs remain diagnostic only.

Two generic probes were reverted: a CPU-tagged invocation sequence moved
ordinary/concurrent/BusyBox medians **+1.2% / +5.0% / +5.5%**; selective
buffer initialization moved **+3.4% / −20.8% / −9.6%**. The original global
token, buffer initialization and invocation checks remain. A preliminary
old-gate handler→patched comparison moved ordinary cost **+1.6%**, concurrent
**+61.5%**, and BusyBox **−22.7%**, with native controls **−35.5%**; it does
not establish a patching benefit on this set.

The fixed original native graph projects **368→386 native→compiled** edges
as the set grows 21→23; compiled→native stays **0**, compiled→compiled **6**.
This is a root-set projection on a separate native trace, not measured
compiled transitions or D_L. Raw:
`results/s-composed-perf-20261004/twentythree-{global-e,fast-gate-c,fast-gate-d,global-f}/`,
`twentythree-fast-gate-comparison.md`, `twentythree-boundaries/`; other
`twentythree-*` directories retain the preliminary/rejected probes and their
comparisons. Each guest has generated C/contracts, config, hashes, stock
logs and per-provider deltas. Baseline / candidate image SHA-256:
`96e76f525084ad951d8f5e0d561b1173ac1415dfca312dde2268a1fc1c560e19` /
`696f15e698b86856898a5132511b8690c266b89786488e565dc532a9c2a2fa9c`.
One source/build directory is reused; images/IR stay outside results.
Latest matching-image census remains `c7172f31fc4a` / driver `679355c8`,
`results/m2-canonical-u-c717-20261003`: **260/999 compiled / 101/999 stock
verified; this S change moves those counts +0/+0**.

## Twenty-one-provider timing with inferred pointer contracts

The build helper now passes `S_ROUTE_POINTER_REFINEMENTS` to the generic
route generator. This lets the same automatic direct-entry generation use
R's source-inferred pointee contracts, including its new `should_flush_tlb`
provider, while preserving the native ABI. No replacement body is written
by hand. The frozen cohort is R's committed `ac217ac1`, twenty-one objects
from `twentyone-refined`; R has continued growing the set since this run.

The source snapshot, native bodies, config and L1 route `f95274bd0` are
unchanged from the twenty-provider variant below. Only the generated stubs
are updated using the committed `ac217ac1` generator and its saved
word/identity/pointer contracts. All 93 native BTF signatures match.
Instrumented image SHA-256:
`f0684469cafd3522bb5e630fd826b11b7987f2694233ac85008b91cf6d491f8d`.
Native Clang 18.1.3 / `CONFIG_LTO_NONE=y`, LLVM 18.1.3 provider/source timer,
original gate and conditional diagnostic stores are unchanged. The single
S kernel build directory is reused; images and IR remain outside results.

Four real four-vCPU KVM guests run handler A, patched A, patched B, handler B
on this image with TSC, identical objects and the extended BusyBox command
below. Ordinary native/redirected/linked batches each contain 32 calls;
concurrent batches contain 1,024 calls with coordinated four-process starts.
Pooled modes retain 62 ordinary, 248 concurrent and 42 command samples
after two warmups per guest. Per-call timings include the unchanged Linux
PELT source body, loop and clock amortization; they are not an isolated
machine CALL instruction's latency.

| Pooled mode | Handler | Patched entry | Change |
| --- | ---: | ---: | ---: |
| Native ns/call | 3.281 | 3.438 | +4.8% |
| Redirected compiled ns/call | 216.875 | 210.938 | −2.7% |
| Linked compiled ns/call | 15.312 | 13.750 | −10.2% |
| Concurrent redirected ns/call | 1,189.571 | 1,173.955 | −1.3% |
| Composed BusyBox ms | 9.209 | 11.174 | +21.3% |

Ordinary redirected cost moves **−2.7%**, but native control variation is
larger. Linked timing occurs before route publication, so its variation is
also a control, not an effect of entry patching. The four CPU groups share
**377.544 / 4,103.998 / 75.353 / 1,608.810 ms** in execution order; native
BusyBox medians vary **9.755 / 20.233 / 7.750 / 7.527 ms**. Shared-host
scheduling materially affects these runs. Patching remains opt-in; neither
the concurrent reduction nor a BusyBox speedup is established causally.
As the frozen set grows 20→21, handler composed time moves **6.490→9.209 ms
(+41.9%)**, with a changed image/set and substantially different scheduling.

All twenty-one providers pass stock admission; each BusyBox window exercises
**19/21**, up from 18/20. `should_flush_tlb` has **14 / 18 / 34 / 12**
compiled entries. BusyBox compiled/fallback deltas are **8,744/0, 8,653/0,
10,495/0, 8,860/0**; `is_mergeable_anon_vma` and `tracefs_d_revalidate`
remain unexercised. Ordinary call windows have zero fallbacks; concurrent
PELT windows record **40 / 2 / 0 / 2**, retained in the timings. Full return
**189**, complete stdout/exit status, forced fallback, re-enable and
post-drain checks pass. The linked root still processes
**348,386/1,000,000** verifier instructions (1,372 JIT / 2,216 translated
bytes); verifier semantics and budgets are unchanged.

On the fixed original native graph (59,192 calls / 989 names), the projected
native→compiled edges move **359→368**, compiled→native stays **0**, and
compiled→compiled stays **6**. These are root-set projections on a separate
native trace, not measured compiled transitions or D_L; direct closures,
inlining and unobserved calls can change actual boundaries.

Raw: `results/s-composed-perf-20261003/canonical-twentyone-direct-{handler-a,patched-a,patched-b,handler-b}/`
and `canonical-twentyone-direct-comparison.md`, including configs, generated
stubs/contracts, object/image hashes, native timer, interval markers and
per-provider deltas. Latest matching-image full-set result: pass
`c7172f31fc4a`, driver `679355c8`,
`results/m2-canonical-u-c717-20261003`: **260/999 compiled / 101/999 stock
verified; this S change moves those counts +0/+0**.

## Twenty-provider three-path timing with a pinned L1 source

The build helper now supports `S_ROUTE_KERNEL_REVISION` and
`S_ROUTE_GENERATOR`. It updates only the committed L1 route C/header in the
owned source snapshot and can use a frozen generator while other lanes edit
the shared compiler. Native Linux bodies and the kernel build cache are
reused. This closed the twenty-provider image's missing three-path timing.

S overlaid committed kernel `f95274bd0`, used the generator from R's
`713d8b64` with its word/identity contracts and frozen twenty-provider objects,
and generated all 93 direct entries. All 93 final BTF signatures match.
The original gate stays in this variant; R's word route includes S's
conditional diagnostic stores. Instrumented image SHA-256 is
`f8aa7120164be63dfa4f9a0e60099bd6a955f9b8e737482796e2c37399b71e60`.
Native compiler is Clang 18.1.3, `CONFIG_LTO_NONE=y`; provider objects/linked
timer are unchanged LLVM 18.1.3 canonical source closures. This image adds
native instrumentation and generated direct entries to R's twenty route.

Four real four-vCPU KVM guests alternate handler A, patched A, patched B,
handler B on that one image, explicit TSC, the same extended command and
provider objects. Ordinary batches are 32 calls (62 retained samples per
mode pooled across two guests); concurrent batches are 1,024 calls (248
retained samples per mode), with coordinated ready/release starts. All four
CPU groups share **80.853 / 77.762 / 95.547 / 97.363 ms** in execution order.

| Pooled mode | Handler | Patched entry | Change |
| --- | ---: | ---: | ---: |
| Native ns/call | 3.594 | 3.281 | −8.7% |
| Redirected compiled ns/call | 222.203 | 216.406 | −2.6% |
| Linked compiled ns/call | 13.750 | 13.750 | 0.0% |
| Concurrent redirected ns/call | 1,939.711 | 2,207.469 | +13.8% |
| Composed BusyBox ms | 6.490 | 6.582 | +1.4% |

Patching moves ordinary routing **−2.6%**, but native control variation is
larger and the individual call medians overlap (handler A 217.500 versus
patched A 219.375 ns). Concurrent cost rises **13.8%**; patching remains
opt-in. No causal BusyBox speedup is claimed. Each command mode pools 42
samples after two warmups per guest. Relative to the nineteen-provider
coordinated handler baseline, composed time moves **5.614 → 6.490 ms
(+15.6%)**; the route/set/image and host scheduling changed together.

All twenty providers pass stock admission; every command window exercises
**18/20**. In execution order BusyBox compiled/fallback deltas are
**7,670/0, 7,802/0, 8,404/0, 7,823/0**, and every concurrent window has zero
fallbacks. Full call result **189**, complete native/composed stdout and
exit status, forced native fallback, re-enable and post-drain checks pass.
The linked root remains **348,386/1,000,000** verifier instructions,
1,372 JIT / 2,216 translated bytes. No verifier or budget changes.
The fixed root-set boundary projection stays **359 N→C / 0 C→N / 6 C→C**.

Raw: `results/s-composed-perf-20261003/canonical-twenty-direct-{handler-a,patched-a,patched-b,handler-b}/`
and `canonical-twenty-direct-comparison.md`; configs, generated C/contracts,
build logs, hashes, interval markers and per-provider deltas accompany them.
Images/IR stay outside results, with one reused S kernel build directory.
Latest corrected census `c56afd5f8a95` / driver `679355c8`,
`results/m2-canonical-u-c56a-fixed-20261003`: **260/999 compiled / 101/999
stock verified (+0/+0 from S)**. M2 corrected the earlier 259/100 report:
a clocksource printk split a success RC, and an LLVM crash did not reproduce
in its full rerun. The earlier historical rows above retain the then-reported
counts; they do not represent a performance-caused loss or gain.

## Coordinated four-CPU starts and the growing twenty-provider set

The independently launched call groups above exposed a real measurement
problem: one guest had no execution interval shared by all four CPUs. The
harness now waits until all four pinned processes open their call device
and report ready, then releases them with one parent marker. Waiting is
outside every measured interval. The driver records each release and the
reports distinguish coordinated from independent starts. Wakeup and host
scheduling skew remain; this is not synchronization on every call/batch.

The same frozen nineteen-provider image/objects and 32-call ordinary batches
were rerun in handler A, patched A, patched B, handler B order. Every guest
is real four-vCPU KVM with TSC; each call mode retains 31 samples and each
command mode retains 21 after two warmups. Concurrent groups retain 124
1,024-call batch samples per guest.

| Run | Native ns/call | Redirected ns/call | Linked ns/call | Concurrent pooled ns/call | Composed ms | Four-CPU common interval ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Handler A | 3.438 | 215.938 | 13.438 | 2,100.819 | 5.369 | 69.967 |
| Patched A | 3.125 | 216.875 | 13.438 | 2,287.860 | 5.803 | 75.024 |
| Patched B | 3.438 | 211.250 | 14.062 | 2,312.521 | 5.282 | 74.599 |
| Handler B | 3.438 | 226.562 | 13.438 | 1,990.245 | 6.138 | 69.544 |
| Pooled handler | 3.438 | 224.375 | 13.438 | 2,049.250 | 5.614 | — |
| Pooled patched | 3.438 | 211.250 | 13.750 | 2,294.714 | 5.553 | — |

Start skew is **0.152 / 0.015 / 0.128 / 0.115 ms**, in execution order.
The harness change replaces the prior zero-overlap case with a measured
common interval in all guests. Against the previous independently launched
comparison, pooled concurrent handler/patch costs move **1,699.975 / 1,845.567
→ 2,049.250 / 2,294.714 ns**; that change reflects the measurement protocol,
not a runtime optimization. In this coordinated comparison patching reduces
ordinary cost **5.8%**, increases concurrent cost **12.0%**, and moves BusyBox
**−1.1%**. It remains opt-in; no concurrent or causal BusyBox speedup is
claimed. Native controls are equal in the pooled comparison.

Stock admission, full return **189**, native output, forced fallback,
re-enable and drain checks all pass; the linked root still processes
348,386/1,000,000 instructions. All nineteen providers load, and every
BusyBox window exercises 17/19. Their compiled/fallback counts are
**7,576/0, 7,538/0, 7,598/0, 7,627/0**. Ordinary call windows have zero
fallbacks; concurrent windows record **2, 8, 3, 0** PELT fallbacks. These
remain in the timings. Raw:
`results/s-composed-perf-20261003/canonical-nineteen-sync-{handler-a,patched-a,patched-b,handler-b}/`
and `canonical-nineteen-sync-comparison.md`.

Meanwhile R's `713d8b64` added bounded word-array copy-in, admitting
`fast_mix` as a twentieth provider. S froze those twenty objects and the
exact matching image SHA-256
`3be3d0c80838e81856fc398a1beb302064e99574aff746ec335079cfe402e9e6`.
The same extended command in four-vCPU KVM reports native/composed/drained
**6.550 / 6.762 / 5.969 ms** (21 retained samples), complete output equality
and passing fallback/drain oracles. All twenty load through the stock
verifier; the command window exercises **18/20**, with **7,998 compiled /
0 fallback** entries, including 57 to `fast_mix`. `is_mergeable_anon_vma`
and `tracefs_d_revalidate` have zero deltas.

Against the prior exact uninstrumented nineteen-provider image run, composed
time moves **6.777 → 6.762 ms (−0.2%)** and native **6.553 → 6.550 ms**.
The route/image also changed, so this is a measured growth row, not a causal
speedup. **Per-call paths are unmeasured on the twenty-provider image**;
its native timer has not been added. The fixed original native graph
projects root-set growth **353 → 359 N→C boundaries**, with C→N=0 and named
C→C=6 unchanged. These are projections, not observed compiled transitions
or D_L. Raw: `results/s-composed-perf-20261003/canonical-twenty-word/`,
including `perf.md`, matching image hash/config and boundary tables.

Latest canonical census `c56afd5f8a95` remains **259/999 compiled / 100/999
stock verified** (`results/m2-canonical-u-c56a-20261003`); this performance
harness contributes **+0/+0**. The frozen route cohort comes from the earlier
101-admission snapshot. Images and IR remain outside `results/`, with one
reused S kernel build directory.

## Nineteen-provider three-path comparison and patched entries

The generic build helper now accepts `S_ROUTE_DIRECT_FTRACE=1` with a saved
BTF manifest and output/identity contracts. It automatically emits direct
entries for **all 93 eligible scalar/pointer signatures**, including the
scalar inout contract, alongside S's native timer. All 93 signatures match
the final BTF. No Linux callee is rewritten, and the existing stock ftrace
patch/unpatch machinery handles native boundaries. Compiled callers still
link to compiled source subprograms directly, with no native redirection.

S froze R's committed `a1a5c334` nineteen-provider set and copied its saved
native source/config into the reused S source/build directories. Native
compiler is Clang 18.1.3 with R's `CONFIG_LTO_NONE=y`; provider objects and
linked timer are the unchanged LLVM 18.1.3 canonical source closures. R's
original gate and unconditional diagnostic writes remain in this variant,
so this comparison isolates entry patching, rather than combining S's earlier
optimizations. The instrumented image SHA-256 is
`74b861fefb70d193455dea6e9bb6d91f7693672729556bfbbeb45e72ba4ff652`.
It adds generated direct entries/native instrumentation to R's nineteen
image; it is distinct from the uninstrumented image below.

All four real four-vCPU KVM guests use this one image, unchanged provider
objects, extended BusyBox command and TSC. Runs alternate handler A, patched
A, patched B, handler B, selecting `function_route.direct_calls=0/1` at boot.
`S_KERNEL_CALLS=32` now makes all ordinary native/redirected/linked batches
**32 calls**, with 31 retained samples per path after two warmups. Concurrent
CPU groups retain 1,024-call batches. Clock/loop/body overhead remains in
the timings; these are not isolated instruction latencies.

| Run | Native ns/call | Redirected ns/call | Linked ns/call | Composed BusyBox ms |
| --- | ---: | ---: | ---: | ---: |
| Handler A | 3.438 | 225.938 | 13.438 | 5.043 |
| Patched A | 3.438 | 214.375 | 14.062 | 5.806 |
| Patched B | 5.625 | 215.000 | 14.062 | 5.570 |
| Handler B | 3.438 | 226.250 | 13.750 | 6.797 |
| Pooled handler | 3.438 | 226.094 | 13.750 | 6.104 |
| Pooled patched | 4.062 | 214.688 | 14.062 | 5.585 |

Patched ordinary routing moves **−5.0%**; each patched median is below both
handler controls. BusyBox moves **−8.5%**, with 42 retained samples per mode,
but the sequential shared-host groups and native control variation establish
no causal BusyBox speedup. Concurrent pooled cost moves **1,699.975 →
1,845.567 ns/call (+8.6%)**. Patched B's group intervals have no overlap
shared by all four CPUs, so these independently launched groups do not
establish a concurrent patching benefit. Their raw intervals are retained.

All native/compiled/full-width results equal **189**. The linked root again
passes stock admission at **348,386/1,000,000** processed instructions
(1,372 JIT / 2,216 translated bytes); no budget changes. All nineteen
providers pass stock admission, and each BusyBox window exercises **17/19**
(`is_mergeable_anon_vma` and `tracefs_d_revalidate` remain zero). In execution
order the command windows record **7,570/0, 7,534/0, 7,513/0, 7,724/0**
compiled/fallback entries. Ordinary calls have zero fallbacks; each handler
concurrent window has two PELT fallbacks, while patched concurrent windows
have zero. Forced native fallback under the stock function tracer,
re-enable, native results after drain and complete command output all pass.
Some optional ELF/BTF metadata warnings remain in the unmodified raw logs.

Raw: `results/s-composed-perf-20261003/canonical-nineteen-direct-{handler-a,patched-a,patched-b,handler-b}/`
and `canonical-nineteen-direct-comparison.md`. Configs, generated source,
contracts, compiler logs, object hashes and per-provider deltas accompany
the runs; images and IR remain outside results. The fixed native graph's
nineteen-root boundary projection stays **353 N→C / 0 C→N / 6 named C→C**;
patching reduces handler work at a boundary, not the number of boundaries.
Latest full census `c56afd5f8a95`,
`results/m2-canonical-u-c56a-20261003`: **259/999 compiled / 100/999 stock
verified**. That other lane's round lost one compilation/admission versus
260/101; this performance change contributes **+0/+0**. The frozen composed
set derives from R's earlier 101-admission snapshot.

```
S_ROUTE_DIRECT_FTRACE=1 \
S_ROUTE_MANIFEST=.build/tools/s-canonical-direct-inputs/signatures.json \
S_ROUTE_OUTPUT_CONTRACTS=.build/tools/s-canonical-direct-inputs/inout-contracts.json \
S_ROUTE_IDENTITY_CONTRACTS=.build/tools/s-canonical-direct-inputs/identity-contracts.json \
sh experiments/s-composed-perf/build-bench-kernel.sh \
  .build/s-perf-src .build/kernel-s-perf .build/tools/s-bpftool/bpftool \
  __accumulate_pelt_segments
```

## Current nineteen-provider BusyBox timing

R's `a1a5c334` adds guarded scalar inout staging and grows the admitted set
to nineteen. S froze `.build/r-canonical-route/nineteen-inout/*.o` and ran
R's exact matching image SHA-256
`1515a459c0f77f0e6e9c3b86e2b11a3e8579abe8e717ef0b2fd564b8fc7bca40`
in four-vCPU KVM, with the same extended command and explicit TSC setting.
This image has no S native call device, so **per-call paths remain unmeasured
on this image**; the three-path and optimization comparisons below retain
the frozen twelve-provider variant. The matching nineteen-provider image
also predates S's conditional diagnostic-write change.

Native/composed/drained BusyBox medians are **6.553 / 6.777 / 6.267 ms**,
with 21 retained samples each and full output/exit-status equality.
Composed min/p95 are 5.263/9.686 ms. Stock admission, forced native fallback,
re-enable and drain checks pass. The command window records **7,768 compiled
entries / 0 fallbacks**, exercising **17/19** published providers;
`is_mergeable_anon_vma` and `tracefs_d_revalidate` have zero deltas. R's
separate traced oracle exercised 18/19; these command/observer windows differ.

Compared with the frozen twelve-provider TSC baseline, composed time moves
**5.298 → 6.777 ms (+27.9%)** and native 5.004 → 6.553 ms. The route image
and set changed, and guests run sequentially on a shared host; this is not
a causal growth penalty or speedup. Projecting the growing root set onto
the original canonical native graph moves **252 → 353 N→C boundaries**,
with C→N=0 and named C→C **0→6**. Those six edges can remain inside a compiled
source closure; this projection does not prove observed linked execution
in the nineteen-provider timing run.

[`run-composed.sh`](run-composed.sh) now automatically writes `perf.md`
after its existing execution oracles pass, including BusyBox-only runs.
Raw: `results/s-composed-perf-20261003/canonical-nineteen-inout/`.
Latest canonical census `f119bb670d1d` remains **260 compiled / 101 stock
verified of 999 (+0/+0)**; this performance harness does not change it.

## Avoiding repeated route diagnostic writes

Kernel `2b45831fd` conditionally updates `last_epoch` and
`last_provider_id` when a successful call changes their values. These fields
are ioctl diagnostics, constant for calls through the same published binding.
Avoiding two shared writes on repeated calls is generic across generated
routes. Invocation tokens, epoch leases, per-CPU counters, output staging,
publication and drain are unchanged. Verification is unchanged.

S rebuilt the frozen canonical source/configuration with only this route
change and the same generated native timer, reusing `.build/kernel-s-perf`.
The comparison retains **R's original gate** on both sides to isolate the
new diagnostic-write change; the parent kernel also contains the previously
verified gate optimization and R's later inout support. This experiment
therefore measures the isolated change on the frozen twelve-provider variant,
not every subsequent kernel change together. Baseline image is the
`13c764f5…` instrumented image below; candidate image SHA-256 is
`9f3514c5f74b328ad420faa01bed5e86ea1878801e215afc8bf42002a908acee`.
All guests use four-vCPU KVM and `tsc=reliable clocksource=tsc`.

Runs alternate baseline A, candidate A, candidate B, baseline B. Each retains
31 call samples, 21 command samples and 124 concurrent CPU batch samples
following two warmups per group. The direct timer and provider objects are
identical; all paths return 189 and all twelve providers pass stock admission.

| Run | Native ns/call | Redirected ns/call | Linked ns/call | Concurrent pooled ns/call | Composed BusyBox ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline A | 2.451 | 213.892 | 13.438 | 1,794.966 | 5.404 |
| Candidate A | 2.451 | 214.712 | 13.750 | 1,537.305 | 5.504 |
| Candidate B | 2.705 | 216.646 | 13.750 | 1,575.709 | 7.044 |
| Baseline B | 3.018 | 216.010 | 13.750 | 1,827.227 | 5.629 |
| Pooled baseline | 2.480 | 214.761 | 13.438 | 1,820.777 | 5.507 |
| Pooled candidate | 2.563 | 214.917 | 13.750 | 1,548.745 | 5.911 |

Concurrent routing cost moves **−14.9%**, and each candidate's concurrent
median is below both controls. Single-CPU routing moves **+0.1%** and
BusyBox **+7.3%**. The change reduces concurrent routing overhead in this
experiment; it establishes no single-CPU or BusyBox speedup. Shared-host
scheduling remains variable, and concurrent processes start independently.

All native output, full-width return, forced fallback, re-enable and
after-drain checks pass. The BusyBox windows exercise **12/12** providers
with compiled/fallback counts **3,653/0, 3,774/0, 3,670/0, 3,615/0** in
execution order. PELT has two native fallbacks in baseline A's concurrent
window and candidate A's ordinary and concurrent call windows; the other
call windows have zero. These fallbacks are retained in the reported costs.
Diagnostic queries still show epoch 1 and the selected provider IDs.

Raw: `results/s-composed-perf-20261003/canonical-twelve-diagnostics-{baseline-a,candidate-a,candidate-b,baseline-b}/`;
`canonical-twelve-diagnostics-comparison.md` contains the pooled comparison.
[`compare-composed.py`](compare-composed.py) reports individual and pooled
retained samples and rejects different observed clocks or configured
workloads/sets. Its mixed HPET/TSC diagnostic reproduced that rejection.
Raw configs, source-change patch and build logs accompany the candidate runs;
images/source/IR stay in `.build/` or R's saved source directory.

This change leaves the fixed graph's twelve-set boundary projection at
**252** (10→12 growth: 156→252) and live participation at 12/12. Latest
canonical census `f119bb670d1d`,
`results/m2-canonical-p-f119-20261003`: **260 compiled / 101 stock verified
of 999**, unchanged (**+0/+0**).

## Canonical twelve-provider call baseline

R's committed `4f953e33` set adds `irq_fpu_usable` and
`rcu_is_cpu_rrupt_from_idle`, both through generic machine lowering. S froze
those twelve provider objects and reused the canonical source/configuration
and one S build directory. The instrumented image adds only the generated
native call timer; its SHA-256 is
`13c764f59ab0743158b23f9f701a1fee868dd6f80fdba3533d941f62ec2a53d8`.
It differs from R's uninstrumented image below. Native function bodies and
R's original route/gate are unchanged; these timings are not measurements
of S's previously optimized gate. Clang/LLVM 18.1.3, stock verifier/budgets,
real four-vCPU KVM, and the same extended BusyBox command below are used.

The generic source timer now supports `S_TIMER_TRIGGER=1`: a stock
`raw_tracepoint/sys_enter` program calls the generated timed caller, which
links directly to the unchanged Linux source callee. The caller's clock
interval excludes the trigger, filtering and map access. This preserves
R's `CONFIG_NET=n`, where `BPF_PROG_TEST_RUN` returns `-524`. The generated
caller is a private BPF subprogram with matching static BTF linkage. Its
full root passes stock verification at **348,386/1,000,000** processed
instructions (1,372 JIT bytes / 2,216 translated bytes). The timer applies
R's existing constant-table lowering through `S_ABI_PLUGIN`, retaining the
source closure's actual global initializer. No replacement callee is written
by hand. Native timing uses a generated BTF-typed indirect call; these are
body-plus-loop/clock costs, not isolated CALL instruction latencies.

| Path | Calls/batch | Median ns/call | Min | p95 |
| --- | ---: | ---: | ---: | ---: |
| Native | 1,024 | 2.451 | 2.441 | 2.559 |
| Redirected compiled | 1,024 | 211.393 | 205.278 | 274.841 |
| Direct compiled caller→callee | 32 | 13.750 | 13.438 | 14.062 |

All 31 retained batches per path return **189**, including the full-width
checksum check. The direct path avoids redirection and measures **93.5% less
ns/call** than the redirected path, with different batch sizes/clock
amortization. Concurrent redirected groups on CPUs 0–3 have a pooled median
of **1340.882 ns/call** across 124 retained batches; their starts are unsynchronized. All normal
call, BusyBox, forced native fallback and post-drain output checks pass.

BusyBox native/composed/drained medians are **5.004 / 5.298 / 5.324 ms**
(21 retained samples each); the command window records **3,575 compiled /
0 fallback** entries and exercises **12/12** providers. Concurrent calls
record 137,885 compiled entries and zero fallbacks. Relative to the prior
ten-provider uninstrumented run, composed command time is **6.732 → 5.298
ms (−21.3%)**; the image instrumentation and boot clock setting also differ,
and native times move 8.490 → 5.004 ms. This does not establish a growth
speedup. The measurement change closes the previously unmeasured canonical
per-call paths; it does not optimize the route yet.

The original canonical image's fixed native graph projects **116 → 156 →
252 N→C edges** for the actually loaded 9→10→12 sets. C→N and named C→C
stay zero; unknown-parent compiled roots stay 12. The twelve-set extension
adds 96 projected boundaries. This projects root names onto the previously
traced command, not observed transitions in the instrumented image or D_L.

Raw: `results/s-composed-perf-20261003/canonical-twelve-trigger-tsc/`
(`perf.md`, console, config, build logs, object hashes and boundary tables).
The boot explicitly sets `tsc=reliable clocksource=tsc`; every sampled phase
reports TSC. The retained `canonical-twelve-trigger-static/` run switched to
HPET and measured native/redirected/linked **19.980 / 235.508 / 613.125 ns**;
its less-amortized linked clock cost is not joined to the TSC comparison.
Earlier diagnostics hit missing-global, unsupported test-run, LLVM flag
mismatch and global-BTF-caller failures. Failed guest outputs remain under
`canonical-twelve-timed-{original,final}/` and
`canonical-twelve-trigger-{final,ok,local}/`.
Only the static and explicit-TSC runs complete all three paths.

Latest canonical census: `52a3e325eea7`,
`results/m2-canonical-u-52a3-20261003`: **260/999 compiled, 101/999 stock
verified**, unchanged by this timer (**+0/+0**). Twelve providers execute in
composition; admission and this measured live subset are distinct counts.

## Current canonical route: nine to ten providers

R's `d8f4d282` and `bd99ff9e` moved composition to the canonical-set route
image and then added constant-table lowering for its PELT provider. S ran
that exact unchanged image and frozen copies of R's 9- and 10-provider
objects. Image SHA-256 is
`33e1beddc37949ce4b92333953e6c33fec992fe38b9ac9b67e4df8b3c5d12542`,
source base `515e6c58c` plus R's kernel route `058d3fb9f`; its own matching
LTO IR remains under `/tmp/r-canonical-route-20261003/`. Compiler is
Clang/LLVM 18.1.3 and admission uses the unchanged stock verifier/budgets.
These two runs use R's original gate, not S's optimization measured below.

The generic harness accepts `S_BUSYBOX_COMMAND` and `S_BUSYBOX_ONLY=1`,
so an existing route image can be timed without rebuilding it to add S's
native call device. Per-call native, redirected and linked paths are
**unmeasured on this image**; the complete three-path measurements below
use the saved older-source performance variant and must not be joined to
this canonical image. The canonical guest uses TSC in every sampled phase,
rather than the older variant's `kvm-clock`; both are real four-vCPU KVM.

Both current sets run this identical command, with 21 retained samples after
two warmups, complete output equality and zero exit status:

```
echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello; /bin/busybox mknod /testnull c 1 3; /bin/busybox cat /testnull; /bin/busybox rm /testnull
```

| Canonical route set | Native ms | Composed ms | Drained ms | Command-window compiled / fallback | Providers exercised |
| --- | ---: | ---: | ---: | --- | ---: |
| Nine | 5.302 | 5.401 | 5.150 | 2,623 / 0 | 9/9 |
| Ten | 8.490 | 6.732 | 5.336 | 3,129 / 0 | 10/10 |

The observed composed median moves **5.401 → 6.732 ms (+24.6%)** as R's
set grows 9→10. Native timing also changes substantially (ten-set native
min/p95 6.097/18.067 ms), so these sequential shared-host groups establish
neither a causal growth penalty nor a BusyBox speedup. Tracing is off during
the ordinary timings. Forced native fallback under the stock function tracer,
re-enable, and native behavior after drain all pass. The added PELT provider
contributes 414 successful entries in the ten-set command window;
`exact_match` contributes 23 in each window. Phase queries and scheduler
activity contribute to counters. Some optional ELF/BTF metadata warnings
remain in the raw logs; stock program loading and L1 admission pass.

A new native graph for the **same image and extended command** has 59,192
visible calls, 989 names, 57,673 observed-parent calls and 1,519 unknown-parent
roots. All four trace buffers have zero overruns/drops. Under the two actual
loaded root sets its boundary projection changes **116 → 156 N→C edges**,
with C→N=0, named C→C=0 and 12 unknown-parent compiled roots in each.
Thus adding the PELT root adds 40 native/compiled call boundaries on this
fixed path; its caller remains native. These are graph projections, not
substitution counters or D_L. Their graph/image/command differs from the
older 4/6/10/11 curve below, so those curves are not combined.

Raw: `results/s-composed-perf-20261003/{canonical-nine-handler-final,canonical-ten-handler,canonical-native-graph}/`;
the graph's `boundaries/` contains weighted edges and the set inputs.
The first command attempt caught a startup harness bug: `cat` ran before
BusyBox installed its applet links and emptied the command variable. It
failed the native-output oracle (`canonical-nine-handler/console.log`);
the final harness uses `/bin/busybox cat` during startup. That failed run is
not used for timings. The stdout and exit-status checks were retained.

## Thirteen providers on the older-source performance variant

S also followed R's `8b4ba953` / kernel `058d3fb9f` route on the saved
performance variant, adding automatically generated scalar-output
`calc_wheel_index` and pointer-identity `exact_match` entries. R's generic
analyzers derive both contracts from source IR/BTF; no function body was
written by hand. Both added bodies come from the saved source IR under
`/tmp/r-busybox-860/`, and use stock admission. This cohort is separate
from the canonical 999-function route above.

| Thirteen-provider entry, final gate | Native ns/call | Redirected ns/call | Linked compiled ns/call | BusyBox native / composed / drained ms |
| --- | ---: | ---: | ---: | --- |
| Handler | 2.480 | 190.869 | 13.750 | 6.069 / 5.762 / 6.299 |
| Patched entry | 3.066 | 189.297 | 13.750 | 5.327 / 6.418 / 7.162 |

Both runs use the extended command above; all 13 providers load and execute.
BusyBox-window compiled/fallback totals are **3,813/0** and **4,217/0**,
with `exact_match` **23/0** in each and the new wheel-index output **33/0**
and **50/0**. Handler kernel/parallel windows retain **2/6** PELT native
fallbacks; patched windows retain **0/0**. Every call-result comparison still
passes (189). Parallel pooled medians are recorded in the raw batches;
individual CPU medians span 2,391–2,592 ns (handler) and 1,228–2,056 ns
(patched). All clocks are `kvm-clock`. Call batches/sample counts are the
same as the eleven-provider measurement below.

This image adds high-resolution timers, module unloading and other runtime
test options, and its command differs from the eleven-provider command;
its cost is not a paired attribution to two added providers. There is no
thirteen-provider original-gate control. Image SHA-256:
`1ecd5ad9db6d3c54a94c2dca7765e9513227ee82acb8ab8ec7bd9b15b0139c6c`.
Raw: `results/s-composed-perf-20261003/thirteen-gate-sleeper-{handler,patched}/`.

The final common gate passes **16 normal and 16 pending-abort drains** in
four-vCPU KVM and the complete **10/10 runtime suite**, including native
in-flight drain, state rollback, multi-map lease, package replacement and
hardirq drain/replace/import-fault rollback. IRQ stream counters match:
376 generated/delivered, zero pending, 58 blocked and zero failures.
Raw: `gate-sleeper-thirteen-{drain,runtime}/` under the same results base.
Initial minimal-image test attempts lacked ioperm, devport, modules or
unloading support; another exposed a duplicate distilled module-BTF type
(`gate-irq-lowres-diagnostic/`). The final test image enables high-resolution
timers/module unloading and disables **module debug BTF only**; kernel BTF,
BPF verification and all verifier limits remain enabled and unchanged.
The IRQ fixture now prints dmesg on failure so such diagnostics remain
visible. All earlier incomplete/failed attempts are retained in results.

## Avoiding empty gate wakeups; eleven-provider measurements

`ebpfos_component_gate_exit()` previously locked and visited the wait queue
on every acquisition release, including an empty queue. The generic L1
change (kernel `0e7d46a0a`) wakes only when the last acquisition exits and upstream
`wq_has_sleeper()` reports a waiter. That helper includes the memory barrier
paired with waiter publication. This changes neither admission nor leases,
epoch publication, abort or rollback. Each routed call still takes its leases;
the existing opt-in direct-ftrace entry patch remains optional.

The last acquisition must wake even after an abort clears `draining`:
a drainer already waiting for acquisitions can sleep again after the abort.
An earlier uncommitted `draining && acquired == 0` candidate missed that
case. The experiment-only [gate fixture](gate-regression.c) reproduced the
lost wake in four-vCPU KVM (`gate-abort-prototype/console.log`:
`abort=1 waiting=1 finished=0`). Its performance rows named `gate-wake-*`
and `eleven-gate-wake-*` are superseded prototypes, not results of the final
change. A per-CPU token trial also failed to improve ordinary call costs and
was reverted. No token/diagnostic-record changes are included.

R's `29149e2b` / kernel `ca36d432c` adds the write-only struct output
`set_normalized_timespec64` to the previous ten providers. The two controls
and two final runs below use identical provider objects, generated stubs,
source timer, route overlay, configuration and scalar inputs `(1, 128, 64)`;
only the common gate changes between image pairs. Linux 7.1.8, Clang/LLVM
18.1.3, real four-vCPU KVM, `kvm-clock` throughout. Large images and IR stay
in the reused `.build/kernel-s-perf` and source caches outside `results/`.
The saved source base is `3a117fa64`, with R's route overlay; this measurement
variant is separate from the canonical census image.

| Eleven-provider image / entry | Native ns/call | Redirected ns/call | Linked compiled ns/call | BusyBox native / composed / drained ms |
| --- | ---: | ---: | ---: | --- |
| Original gate, handler | 2.480 | 211.904 | 14.375 | 2.183 / 3.453 / 3.525 |
| Final gate, handler | 2.480 | 213.506 | 13.750 | 2.892 / 2.849 / 2.145 |
| Original gate, patched entry | 2.480 | 225.840 | 14.375 | 2.712 / 2.996 / 2.725 |
| Final gate, patched entry | 2.461 | 194.941 | 13.750 | 3.270 / 8.559 / 2.295 |

Calls have 31 retained samples after two warmups, native/redirected batches
of 1,024 and linked batches of 32. All native/compiled results equal 189.
Timings include the unchanged Linux body, loop and amortized clock reads;
they are not isolated call-instruction latencies. The linked root's unchanged
stock-verifier closure cost is 348,639 of 1,000,000 instructions; the rejected
1,024-call linked timer was not made admissible by raising the budget.
BusyBox has 21 samples after two warmups and validates the entire stdout and
zero exit status for `echo EBPFOS | cat; cat /hello`. Ordinary timing runs
have tracing off. Stock-function-tracer fallback, re-enable and drain also
pass, and the native call cost returns to 2.461 ns after draining.

The observed ordinary handler median changes **+0.8%**, patched entry
**-13.7%**. Final redirected min/p95 are 194.014/297.998 ns (handler) and
186.025/229.443 ns (patched). BusyBox handler time changes 3.453 to 2.849 ms,
while patched time changes 2.996 to 8.559 ms; patched composed min/p95 are
6.495/9.787 ms. These sequential shared-host groups establish no BusyBox
speedup or monotonic cost as the live set grows. All samples are retained.

`S_PARALLEL_CALLS=1` now launches four separate call groups pinned to guest
CPUs 0–3. Each retains 31 batches, with complete return comparisons and a
separate route-counter window. It records group intervals to confirm actual
overlap, rather than claiming a synchronized start.

| Entry | Original concurrent ns/call | Final concurrent ns/call | Observed change | Final shared interval ms |
| --- | ---: | ---: | ---: | ---: |
| Handler | 1,893.262 | 1,153.042 | -39.1% | 38.674 |
| Patched entry | 2,193.789 | 1,031.914 | -53.0% | 16.021 |

These medians pool the 124 retained per-CPU batches. The individual CPU
medians remain in the raw reports; host scheduling and different overlap
intervals limit attribution of their magnitude. Final parallel windows
record 137,833/0 and 137,961/0 compiled entries/native fallbacks.
Final BusyBox windows record **2,233/0** (11/11 providers exercised) and
**2,678/0** (10/11 exercised; no successful `ksoftirqd_should_run` observed).
The new normalized-timespec output contributes **181/0** and **201/0**.
Counters include phase-query and scheduler activity, not only command edges.

Raw reports, provider deltas, configs, generated glue and gate sources:
`results/s-composed-perf-20261003/{eleven-gate-base-handler,eleven-gate-base-patched,eleven-gate-sleeper-handler,eleven-gate-sleeper-patched}/`.
Original image SHA-256:
`d108cc7fbaccba98568086b80c6c3841d6e6c6db31d7b3aeacce7d6b6dcf564e`;
final measured image:
`2ac863fd9e3c206033c2c222783851d0d13e870767cf764542b68bf94dee79ae`.

The fixed native graph projection now grows from **123 → 176 → 193 → 199**
N→C call edges for the 4/6/10/11 root sets; C→N and named C→C edges remain
zero. This is the same 41,196-call graph with zero trace overruns, not a
new execution count or D_L. The new provider adds six projected boundary
calls rather than removing boundaries: its caller remains native. The
real linked-call timer exercises a compiled source subprogram closure,
while this BusyBox named-root graph has no C→C edge to eliminate.
Raw: `direct-final-graph/boundaries-eleven/{boundaries.md,edges.tsv}` under
the same results base. Direct linking still requires admission of the full
composed root; separate provider admission does not establish that.

The latest canonical matching-image census is M2's `ddf17dc8df06`,
`results/m2-canonical-q-ddf17-20261003`: **260 compiled / 101 stock verified
of 999**, ordinary 260/95 plus six dead-entry admissions. This runtime and
measurement change moves that census **+0 compiled / +0 verified**. The live
provider set uses the older matching-source IR and is not added to that
census. Arena isolation is not verification; fixed-input differentials are
not proofs of complete semantics.

## Ten live providers with R's nullable-pointer entry

R's `8839236a` records a ten-provider nullable-pointer run. S followed that
frozen set: the six below plus `__x64_sys_rseq`, `d_op_flags`,
`inode_just_drop` and `sigaction_compat_abi`. The report generator now lists
each provider's BusyBox-window successful-call and fallback deltas and the
number actually exercised, rather than reporting only aggregate entries.

| Same-image configuration | Native ns/call | Redirected ns/call | Linked compiled ns/call | BusyBox native / composed / drained ms |
| --- | ---: | ---: | ---: | --- |
| Ten providers, handler | 2.480 | 195.000 | 13.750 | 3.255 / 3.443 / 2.051 |
| Ten providers, patched entry | 2.461 | 279.482 | 13.750 | 2.523 / 11.301 / 7.307 |

Both four-vCPU KVM runs pass stock admission, exact command output, native
fallback under the stock function tracer, re-enable/drain, and return
comparison (189). Calls remain on CPU 1 with 31 samples, BusyBox has 21
samples, both after two warmups; every phase uses `kvm-clock`. The call
fixture and batch sizes remain those below. Costs include body, loop and
clock overhead. The patched row has redirected min/p95 **188.174/798.057 ns**
and composed min/p95 **3.971/23.705 ms**. Its drained command group is also
slow. All samples are retained; these sequential shared-host groups do not
show a patched-entry or BusyBox speedup, or establish a monotonic growth cost.

All **10/10** providers have positive compiled-call deltas in both BusyBox
windows: **1,885 / 0** successful entries/fallbacks in handler mode and
**3,640 / 0** with patched entry. `rw_verify_area` records **589 / 0** in
each, compared with **465 / 71** in the earlier six-provider patched window.
These are separate command windows, not a paired attribution of 71 calls.
The kernel-call windows have **34,596 / 0** and **34,862 / 2** respectively;
the two patched-window fallbacks are PELT entries and are reported. Phase
queries and background activity also contribute to counters.

The fixed native graph projects **123 → 176 → 193** crossing edges for
4/6/10 names, all N→C, with zero C→N/C→C and **1/5/8** unknown-parent
compiled roots. Full growth: **56 → 57 → 123 → 123 → 176 → 193** for
1/2/3/4/6/10 names. Tables are in `direct-final-graph/boundaries-ten/`.
These remain name projections, not successful-substitution counts; none of
these live named roots has an observed C→C edge in this graph. The linked
call timer exercises its ordinary compiled PELT subprogram closure.

Raw: `results/s-composed-perf-20261003/{wide-ten-handler,wide-ten-patched}/`.
Image SHA-256: `b63666e851a0852eb4e649ef5e3272900863bfaaff75b4d98b2b5979780aca78`.
The same saved-source S variant and build directory were reused; only the
BTF-generated stub set grew. This is a benchmark variant, not the canonical
census image. R had removed its temporary object directory, so the four new
providers and nullable `rw_verify_area` were regenerated with the committed
generic `entry.py --nullable-checked-pointers` from unchanged source bodies
in `/tmp/r-busybox-860/lto-vmlinux.o.0.4.opt.bc`. Ordinary `llvm-extract`
selected those definitions; debug stripping removed metadata. No function
body instructions, prototypes or calling conventions were edited. Cached
IR/objects stay in `.build/tools/s-live-ten-build` and `s-live-ten`; raw
contains generated stubs, BTF signatures, config and input hashes. The five
other previously supplied providers are unchanged.

Sorted provider stock-verifier instruction counts are **3,289 / 12 / 4 /
66 / 12 / 34 / 7 / 22 / 74 / 12**, all zero maps. The private linked timer
still verifies its full closure at **348,639/1,000,000** instructions.
No budget or verifier-analysis changes. R's older eleven-provider run also
contained `kernfs_active`; it was absent from R's newer ten-provider frozen
set and is not claimed in this timing. These ten live-argument admissions
are separate from synthetic-entry census admissions.

Latest completed ordinary canonical rerun: **262 compiled / 94 admitted
of 999**, pinned pass `49efde9a`, raw `results/q-kop-post-invlpg-20261003`,
recorded in [P's opcode report](../p-planner/kop-opcodes/STATUS.md) at
`bd959d30`. Its dead-entry retry was not included; the last retry-inclusive
M2 row remains **257 / 100** below. This reporting/instrumentation change
moves the census by **0 compiled / 0 admitted**. Arena isolation is not
verification, and neither counters nor boundary projections are `D_L`.

## Six live providers on R's typed-argument route

R's **`721afbc90`** expands the proven set to six: the four scalar providers
below plus `arch_cpu_idle_exit` and `rw_verify_area`. S measured that set in
four-vCPU KVM with the same generic counter/direct mechanisms. The typed
route source is byte-identical to R's committed route plus S's preceding
`ad6798b01` changes; this remains a benchmark variant of the saved kernel,
not a new canonical BusyBox census image. The hrtimer candidate rejected by
R is excluded from this six-provider set, not counted as live.

The timers now retain the **full last return value** alongside the summed
checksum, normalize native returns to their declared integer width, and
accept compiled integer returns up to 64 bits. The comparison checks the
checksum modulo 2^64 against that full return; dividing a wrapped checksum
by its batch size loses high bits and can either reject matching returns
or miss a high-bit difference. Host regressions cover both cases. Source
subprograms get named parameter debug metadata when stripped, with BTF
linkage matching their private LLVM linkage. All source instructions and
calling conventions stay intact.

| Same-image configuration | Native ns/call | Redirected ns/call | Linked compiled ns/call | BusyBox native / composed / drained ms |
| --- | ---: | ---: | ---: | --- |
| Six providers, handler | 3.174 | 196.094 | 14.375 | 4.151 / 3.275 / 4.557 |
| Six providers, patched entry | 2.461 | 190.918 | 13.750 | 2.775 / 3.294 / 7.742 |
| Four providers, patched entry, same typed-route image | 2.461 | 190.352 | 13.750 | 2.483 / 2.969 / 3.324 |

There are 31 call samples and 21 command samples after two warmups per row.
Calls run on CPU 1, all phases use `kvm-clock`, the PELT input remains
`(1,128,64)`, and all full returns are 189. Native/redirected batches have
1,024 calls; linked batches 32. Costs include source body, loop and clocks.
Every BusyBox command has exact full output and zero exit. The variable
native/drained times, including the 7.742 ms drained group, are retained;
these sequential groups do not demonstrate a BusyBox speedup or monotonic
set-growth cost. The added L1 full-output/borrow scope also means this table
is not a controlled comparison to the earlier scalar-route image.

Raw evidence: `results/s-composed-perf-20261003/{wide-six-handler-local,
wide-six-patched-local,wide-four-patched-local}/`. Image SHA-256
`86a6b135bbdf3e084aa45b3a9c0fe0b1d214a45e4791e8ade781c281841c9824`.
The same `.build/kernel-s-perf` and `.build/s-perf-src` were reused, with R's
typed route/header and generated stubs overlaid; no second S kernel build
or large result image was created. Raw route/header, generated timer/stubs,
config, BTF dump, disassembly and provider hashes are in the six patched run.

The six providers pass the **stock verifier** at **3,289 / 4 / 34 / 7 / 22 /
76** processed instructions, and all use zero maps. The linked timer passes
at **348,639/1,000,000**, 1,192 JIT bytes. Its BTF describes the callee as a
static subprogram with named integer arguments. No verifier budget or
analysis changes. The generic 64-bit timer also compiles a host diagnostic
returning its 64-bit input; this is not a KVM claim for a 64-bit Linux return
or for R's rejected hrtimer provider.

Six patched BusyBox-window counters record **1,441 successful compiled calls
and 71 native fallbacks**, versus **567 / 0** for four providers on that image.
The 71 fallbacks are all `rw_verify_area`; its typed entry conservatively
rejects nullable arguments, and the native implementation handles them.
`rw_verify_area` also has **465 successful compiled calls** in that window,
and `arch_cpu_idle_exit` has **268**. Counters include the phase-query
processes and background kernel activity. Native fallback with the function
tracer active, repeated enable/drain, and native calls/commands after drain
all pass. Failures are reported rather than dropped from timing evidence.

The fixed native graph below projects **123 → 176 crossing edges** for four
versus six names, all N→C, with zero C→N or C→C and **1 → 5** roots whose
parent is unobserved. The full growth curve is **56 → 57 → 123 → 123 → 176**
for 1/2/3/4/6 names. This is a nominal name projection on one native graph,
not an observed count of successful substitutions; nullable-argument
fallbacks, inlining and unknown parents limit it. Tables:
`direct-final-graph/boundaries-six/`.

The first six-provider attempt (`wide-six-handler/`) hit the same stale PELT
readonly-data metadata and seal `-EXDEV` documented below. Reusing S's
already cleaned provider fixes it; that provider's executable source `.text`
is byte-identical to M2's original PELT provider. The other five supplied
providers are unchanged. The early timer metadata lacked argument names,
causing optional BTF loading to fail; the final named/local metadata loads
normally. Intermediate `wide-six-*-final/` timers labeled a private source
subprogram global in BTF and are excluded from these final numbers. The
final local-linkage run retains the ordinary full-closure verifier analysis.
R's subsequent unused-argument entry optimization (`9a29ceaa`) is not
included in these frozen providers; it requires its own execution/timing run.

At this six-provider step, the completed canonical result was **257 compiled / 100 stock-verifier
admitted of 999**, pass/driver `be605af82a13`, recorded as `74a0f8c9e3b2` in
[M2 STATUS](../m2-busybox-set/STATUS.md), raw
`results/m2-canonical-latest-pu-20261003`.
This instrumentation step changes census counts by **0 compiled / 0 admitted**.
The six real-argument admissions are a separate execution result. Arena
compat isolation is not verification, and boundary/call counts are not `D_L`.

## Generic route optimization and set growth

Kernel **`ad6798b01`** replaces globally contended atomic route counters with
per-CPU counters, summed by the existing query ioctl. Gate/epoch handling,
provider admission, native fallback and the stock verifier are unchanged.
The default handler path's observed median fell **192.832 → 187.236 ns**
(−5.596 ns, about 2.9%). This is a short source-call measurement on a shared
host, not a demonstrated BusyBox speedup.

There is also an **opt-in x86-64 direct-ftrace entry path**. The BTF stub
generator's `--direct-ftrace` emits the trampoline alongside every generated
stub; no function body, prototype, per-target hook or target-name rule is
written by hand. Upstream `register_ftrace_direct` patches the entry call to
the trampoline, avoiding the C IP-redirection handler when tracing is off.
The generated code preserves register/stack arguments and recognizes the
native fallback stub's caller range. `function_route.direct_calls=1` selects
it at boot; the default remains the existing handler. Publication still goes
through the normal L1 route on every native/compiled boundary.

| Four-provider configuration | Native ns/call | Redirected ns/call | Linked compiled ns/call | BusyBox native / composed / drained ms |
| --- | ---: | ---: | ---: | --- |
| Atomic counters, handler | 2.783 | 192.832 | 13.750 | 2.847 / 3.413 / 2.382 |
| Atomic counters, patched entry | 2.764 | 193.389 | 13.750 | 2.307 / 2.614 / 2.698 |
| Per-CPU counters, handler (default) | 2.764 | 187.236 | 13.750 | 2.232 / 2.336 / 2.614 |
| Per-CPU counters, patched entry | 2.764 | 188.184 | 14.062 | 2.359 / 2.425 / 2.220 |

The first two rows share one image, the last two another; source bodies,
providers, config and compiler stay the same. Direct entry alone showed
**no additional speedup**, so it remains opt-in. Each call row has 31 samples
after two warmups; each command row 21 after two warmups. All call modes
return 189 for `(1,128,64)`, with native repeated after drain. Timings include
the source body, loop and clocks, with 1,024 native/redirected calls versus
32 linked calls; they do not isolate the call instruction. All guests are
four-vCPU KVM, CPU 1 for calls, `kvm-clock` throughout. Full BusyBox output
matches exactly. Sequential groups and incidental shared-host activity limit
comparisons.

Raw rows: `results/s-composed-perf-20261003/{direct-final-handler,
direct-final-patched,percpu-handler,percpu-patched}/`. Optimized image SHA-256:
`dfcb3c70903f561a70d8b9b56c503fb08d71978e3bfeaa9455646228c74a4496`.
Its reusable source/build are `.build/s-perf-src` / `.build/kernel-s-perf`;
it uses saved kernel `3a117fa64` plus the exact S runtime changes committed
in `ad6798b01`, not R's pending typed-pointer implementation. The four
source-derived provider bodies come from M2's original matching LTO IR.
Raw source overlays, generated stubs/timer, config, build log and hashes are
in `percpu-patched/`; images and IR remain outside results. All four
providers and the linked timer pass the unchanged stock verifier as reported
below. The current four-provider set contains no C→C edges on the observed
BusyBox graph; the direct compiled-call timing uses a generated compiled
caller linked to the unchanged PELT source subprogram.

Both runtime modes also pass **disable/re-enable and forced native fallback
with the stock function tracer active**. The test publishes providers
normally and selects an absent role, exercising the existing L1 failure
path. Patched mode recorded 35,907 native fallbacks in that diagnostic phase,
with unchanged scalar results and BusyBox output. These traced fault timings
are labeled separately and excluded from performance comparisons. Normal
patched windows recorded **33,870 kernel-window compiled calls / 305
BusyBox-window compiled calls**, with zero fallback deltas. Counters include
phase-query and incidental kernel activity. The host ABI fixture additionally
checks ten register/stack arguments and a full-width return through the same
trampoline; it is a host diagnostic, not typed-provider KVM evidence.

The discarded `live-four-direct/` run exposed an odd trampoline address:
x86 reserves its low bit for a different direct-entry ABI. The generator now
aligns entries, and registration rejects the observed invalid address form.
The corrected source produces no objtool warnings. Its unwind hint describes
the stack after consuming the extra fentry return address. The failed guest
log is preserved. `live-four-direct-aligned/` and `live-four-direct-fallback/`
are earlier successful diagnostics; the final rows above supersede their
timing comparisons. `live-four-handler-paired/` completed guest execution but
its host wrapper was edited while running and exited with a shell parse
error; it is excluded from the final rows.

On the optimized image, nested live subsets were also measured:

| Live functions | BusyBox native ms | Composed ms | Drained ms | Redirected ns/call |
| ---: | ---: | ---: | ---: | ---: |
| 1: PELT | 3.451 | 3.580 | 3.891 | 208.271 |
| 2: add `irq_fpu_usable` | 3.287 | 7.694 | 2.526 | 188.516 |
| 3: add `rcu_is_cpu_rrupt_from_idle` | 2.418 | 2.824 | 3.061 | 187.129 |
| 4: add `ksoftirqd_should_run` | 2.359 | 2.425 | 2.220 | 188.184 |

Raw subsets: `growth-{1,2,3}/`, then `percpu-patched/`. All command output
matches, with zero BusyBox-window fallback deltas. One- and three-function
kernel windows each include two fallbacks; raw counters are retained. The
large two-function command median is reported as observed; these unpaired
groups do not establish a monotonic performance trend.

A native function-graph run on the same source/config variant has **41,196
calls / 1,129 visible names**, no trace overruns/drops. Projecting those exact
nested live sets onto that one graph gives **56 → 57 → 123 → 123 native/compiled
crossing call edges**, all N→C, zero C→N or C→C. The four-function set also
has one compiled root with an unobserved parent. These are graph projections,
not measured routed boundary counts; inlining, compiled closure members and
unobserved parents limit attribution. Full output and weighted edges:
`direct-final-graph/{console.log,trace.txt,boundaries/}`. Sparse compiled
islands increase boundaries; no direct-link benefit is yet available among
these four observed roots. Returning edges cross back as well.

To generate direct entries, run the normal BTF generator with
`--direct-ftrace` and rebuild its generated C. `run-composed.sh` accepts any
directory of R's real-argument provider objects, so later typed sets can use
the same timing/validation harness. This step establishes the four-function scalar set. R subsequently published
six providers in `results/r-composed-wide-20261003/typed-wide-kop/`, adding
`arch_cpu_idle_exit` and `rw_verify_area`; its wider hrtimer candidate was
rejected. Those later providers need a separate S timing step on that ABI. Latest canonical census: **257 compiled / 100 stock
admitted out of 999**, `results/m2-canonical-p9185-20261003`, recorded in
[M2 STATUS](../m2-busybox-set/STATUS.md). This runtime step changes those
counts by **0 compiled / 0 admitted**. Arena compat isolation is not
verification, and none of these boundary or call counts is `D_L`.

## Four-function live set, 2026-10-03

The harness now accepts a directory of real-argument providers, publishes
all of them, accumulates each route's counters, and drains all routes after
an arbitrary command. This uses R/M2's four proven scalar providers:
`__accumulate_pelt_segments`, `irq_fpu_usable`, `ksoftirqd_should_run`, and
`rcu_is_cpu_rrupt_from_idle`. Raw evidence:
`results/s-composed-perf-20261003/live-four-handler-clean/`.

| Path | Median ns/call | Calls/batch |
| --- | ---: | ---: |
| Native | 2.764 | 1,024 |
| Handler redirected to compiled source | 192.949 | 1,024 |
| Linked compiled caller to compiled source | 14.062 | 32 |
| Native after drain | 2.783 | 1,024 |

Each has 31 samples after two warmups, CPU 1 in a four-vCPU KVM guest,
`kvm-clock` throughout, and the same PELT result **189** for `(1,128,64)`.
The timer includes the source body, loop and clock amortization; the shorter
BPF batch has less clock amortization. The complete direct root passed the
stock verifier at **348,637/1,000,000** processed instructions, 1,182 JIT
bytes. Four real-argument providers passed at **3,289 / 34 / 7 / 22**
instructions. Every provider used zero maps; the source bodies and normal
verification remain intact. Arena compat isolation is not verification.

| BusyBox phase | Median ms/command | Min | p95 |
| --- | ---: | ---: | ---: |
| Native | 2.617 | 2.051 | 3.868 |
| Four-function composed | 3.340 | 2.213 | 5.388 |
| Native after drain | 3.264 | 2.393 | 4.411 |

Each has 21 samples after two warmups, tracing off, exact full output and
zero exit. The command window recorded **906 compiled entries / zero
fallbacks**; its phase-query processes and incidental kernel activity are
included. Sequential groups on a shared host do not establish the apparent
0.723 ms slowdown. The historical one-function numbers below used a
different image/run and are not a paired set-growth comparison.

The reusable build is `.build/kernel-s-perf`, source `.build/s-perf-src`,
with committed kernel `3a117fa64`, generated timer instrumentation and an
experimental direct-ftrace overlay disabled in this baseline. Image SHA-256
`2a6f69d4a0a23c7dddab19eab4f4c108b6a383a187338e4ece432fe4619d800a`.
The direct entry optimization is verified separately before landing. The
first discarded run (`live-four-handler/`) retained stale provider data and
stripped subprogram debug metadata: seal returned `-EXDEV` and libbpf
rejected missing function info. Ordinary LLVM constant-table lowering and
DCE remove the unused source table; the regenerated provider's executable
`.text` is **byte-identical** to M2's original PELT provider. The timer now
adds subprogram debug metadata when its input has been stripped, changing
no source instruction. All raw failures remain intact. Providers and IR
stay in `.build/tools/s-live-four` and `.build/tools/s-provider-entry`.

Reproduction uses `run-composed.sh IMAGE PROVIDER_DIRECTORY DIRECT_TIMER
__accumulate_pelt_segments RESULT_DIRECTORY`; a single provider file remains
supported. The latest completed historical 993-function selection is
**254 compiled / 99 individually stock-verifier admitted**, up **0 / 2**
from the previous 254/97 through `b1fe7f65`; its combined batch is not
reloaded or composed. The canonical matching-image cohort has since changed
to 999 functions and its full-set measurement is pending in M2. This
performance step changes census counts by **0 compiled / 0 admitted**;
four live provider admissions are separate from that census.

## Historical one-function measurement status

Lane R's `5a5deabe` supplies the real-argument scalar substitution route.
All three call modes and BusyBox with the **one-function live set** are now
measured below. Larger admitted-name sets remain boundary projections:
pointer/aggregate diagnostic entries are outside this route ABI. Loaded
diagnostic probes are not substitutions.

## Live source-derived call costs and BusyBox

Raw evidence: `results/s-composed-perf-20261003/composed-final/`. The guest
has four online vCPUs; the call timer is pinned to guest CPU 1. The native
source is `__accumulate_pelt_segments` from unchanged `kernel/sched/pelt.c`,
compiled with Clang/LLVM 18.1.3. The live compiled set contains that one
function. Native, direct compiled and redirected batches all return **189**
for `(periods, d1, d3) = (1, 128, 64)`, including after route disable/drain.
This fixed-input differential is not a proof over all inputs.

| Source call mode | Calls per batch | Median ns/call | Min | p95 |
| --- | ---: | ---: | ---: | ---: |
| Native kernel | 1,024 | 2.754 | 2.754 | 2.842 |
| Redirected native entry → compiled source | 1,024 | 211.553 | 211.494 | 271.641 |
| Direct compiled caller → compiled source | 32 | 14.375 | 14.062 | 14.688 |
| Native after drain | 1,024 | 2.754 | 2.754 | 2.842 |

Each row has 31 samples after two warmups. Costs include the source body,
loop and clock amortization, rather than isolating the call instruction.
The native timer is generated from BTF and uses a typed indirect call to the
native address. Redirected mode uses the same native entry with R's route
active. The direct BPF caller is generated from the source function's LLVM
type and calling convention and uses an ordinary BPF subprogram call.
Its shorter batch amortizes the two clock reads less. A 1,024-call source
timer was rejected at **1,000,001 processed instructions**; the 32-call timer
passes at **348,637**, with 1,182 JIT bytes. The published real-argument
provider passes at 3,289 instructions. No verifier limit or analysis changes.

| BusyBox set | Median ms/command | Min | p95 |
| --- | ---: | ---: | ---: |
| Native | 3.298 | 2.111 | 7.050 |
| One-function composed set | 3.007 | 2.129 | 3.543 |
| Native after drain | 3.547 | 1.897 | 8.104 |

These are 21 samples after two warmups, all with zero exit and exact full
output for `busybox sh -c 'echo EBPFOS | cat; cat /hello'`. The median
difference is −0.291 ms (about −8.8%); sequential groups on a shared host do
not establish a slowdown or speedup. The preceding stable-clock run
(`composed-pvclock/`) had native/composed medians 2.083/2.163 ms, the opposite
ordering. Timings cover fork through waitpid with tracing off. The route recorded **160 compiled entries
and zero native fallbacks** between the BusyBox phase queries. Those queries
and scheduler activity contribute to the window; 160 is not an exact
per-command attribution. The kernel-call window recorded 33,806 compiled
entries and zero native fallbacks. The preceding stable-clock run recorded
33,800 compiled entries and four native fallbacks; those raw results are
retained. The delta includes
background scheduler calls as well as the 33 × 1,024 benchmark calls.

The timer image uses the saved kernel `860ca4a0` source with R's generic route
overlay (`3a117fa64`) and experiment-only generated timer instrumentation.
SHA-256: `3f0086542be8a946a0a2217846d8c4bc4bdfa5ff9093d8e4335e255d8417d3eb`.
It enables `NET`, `VIRTIO_MENU`, `VIRTIO_MMIO`, `HYPERVISOR_GUEST`, `PARAVIRT`
and `KVM_GUEST`; all four recorded phases use **kvm-clock**. Earlier runs
observed the TSC watchdog switching to HPET, which dominated short batches
(`composed-settled/console.log`). No clock-reliability override was used.

`generate-bench.py` emits only typed caller instrumentation, never a native
function body. It shares R's BTF signature parser. `time-source.cpp` emits
only the BPF caller using LLVM APIs. `publish-run.c` holds admission and
publication while an arbitrary command runs, then disables/drains the route.
The ordinary map lease remains enforced. An old provider failed sealing
because libbpf bound a stale readonly table as metadata. Ordinary LLVM
`function(dce),globaldce` removes its unused address references before
entry generation; the callee's executable `.text` remains byte-identical to
R's original provider. The regenerated provider has zero used maps and seals
normally. LLVM 18.1.3's direct object emitter failed with
`Not supported instr: <MCInst 26>` on this source; the existing componentizer
assembly path corrects the ALU32 register spelling and uses stock `llvm-mc`.
The complete generated instructions remain visible to the verifier; the raw
compiler failure is `composed-final/source-llc.log`. Failure logs
(`composed-one/`, `composed-32/`, `composed-private/`,
`composed-maps/`) are retained. Arena compat isolation is not verification.

## Verified KVM step, 2026-10-03

Clang/LLVM 18.1.3 compiled the fixture; the guest ran Linux 7.1.8 from
kernel `860ca4a0b403a18ce27a7244d7084b8bd0f6fff5`. Two images were used:

- Matching BusyBox census image, SHA-256
  `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`:
  native timing and boundary graph (`native-clean/`).
- Same source/config with `NET`, `VIRTIO_MENU`, `VIRTIO_MMIO` enabled,
  SHA-256 `8855ce2a6517888f62bfc5ee6504a492ac335b4d359a77f02245fe3b806ca0bf`:
  fixture execution and native timing (`net-virtio/`). The stock syscall
  test-run implementation is under `CONFIG_NET`; enabling networking also
  required virtio for this snapshot's `restricted_napi` link dependency.

Raw output is under `results/s-composed-perf-20261003/`; both successful
runs report four online CPUs, `S_MEASURE_RC=0`, and zero graph overruns/drops
on all four CPUs. Images, initramfs and build output remain in
`.build/kernel-s-perf` and `.build/tools/s-composed-perf`, outside results.
Both fixture objects pass the stock verifier (1,000,000 instruction budget):
direct 5,141 processed instructions / 149 JIT bytes; inline 15,370 / 127.
Each of 33 executions per object matches all 64 result bits against the C
oracle. This establishes fixture execution, not live Linux substitution.

| Measurement | Samples after two warmups | Median | Min | p95 |
| --- | ---: | ---: | ---: | ---: |
| Direct compiled call, scalar body + loop | 31 | 2.159 ns/iteration | 2.158 | 2.560 |
| Inline compiled control, same body + loop | 31 | 1.837 ns/iteration | 1.826 | 1.855 |
| Native BusyBox, matching image | 21 | 3.929 ms/command | 2.668 | 5.038 |
| Native BusyBox, test-run image | 21 | 6.576 ms/command | 2.273 | 9.282 |

The difference of the two BPF group medians estimates **0.322 ns added per
subprogram call** for this scalar fixture. Each program clocks a loop of
1,024 calls with `bpf_ktime_get_ns`, excluding test-run dispatch and context
copy. Unpaired groups and shared-host scheduling limit precision. This is
not the cost of every compiled kernel function, nor a native-kernel-call
measurement. BusyBox time is guest `CLOCK_MONOTONIC` from fork to waitpid,
including shell/process/pipe work. Every command exits zero and its full
output is checked. Tracing occurs only in a separate window. The wide spread
and different configs prevent interpreting the two native timing rows as a
performance regression.

The first raw run (`first/`) was terminated during excessive serial verifier
logging. `summary-log/` records the matching image's real test-run failure,
`rc=-524`: `CONFIG_NET=n` selects the upstream `-ENOTSUPP` stub. In
`native-matching/`, native timing completed but reboot printk interleaved
with the graph payload; `native-clean/` reran with printk disabled before
trace export. Failed raw output is retained without alteration.

## BusyBox boundary curve

`native-clean/trace.txt` has 30,192 visible calls, 899 names, 29,386 calls
with an observed parent and 806 whose parent is unobserved. The same native
graph is classified under the exact admitted-name sets from historical
matching-image runs. The sets are separate snapshots, not necessarily
nested. These are **projected** boundaries, not observed compiled execution;
synthetic admission does not establish admission with live arguments.

| Proposed set | Names / visible names | N→C | C→N | C→C | Crossing call edges |
| --- | ---: | ---: | ---: | ---: | ---: |
| Live scalar set, projected onto this native graph | 1 / 1 | 14 | 0 | 0 | 14 |
| 9 admitted | 9 / 8 | 67 | 0 | 0 | 67 |
| 14 admitted | 14 / 13 | 121 | 8 | 0 | 129 |
| 50 admitted | 50 / 42 | 427 | 8 | 16 | 435 |
| 51 admitted | 51 / 44 | 442 | 8 | 16 | 450 |
| 163 codegen passes, including verifier failures | 163 / 138 | 2,530 | 16 | 312 | 2,546 |

For an actual growing-name curve, `--cumulative` projects nested unions of
those historical sets: **9 → 15 → 50 → 52 names** produce **67 → 129 → 435 →
450 crossing calls**, with C→C counts **0 → 0 → 16 → 16**. The union's members
were admitted in different historical runs; the union itself is not admitted
or substituted in one guest. These rows are in the raw boundary tables.

Sparse compiled islands initially increase native/compiled boundaries. The
51-name set has 16 `chacha_block_generic → chacha_permute` calls whose two
endpoints are admitted names; that direct edge already lives inside the
splitter's compiled closure. Such an edge needs no native redirection when
the closure is actually substituted. Full compilation of all graph-visible
endpoints would leave zero crossing edges among those observed endpoints;
that ideal is not achieved. Unknown-parent roots, inlining, uninstrumented
calls and compiled closure members outside the named sets limit the
projection. Returning boundary calls also transition back: twice the
crossing-call count is the corresponding entry-plus-return projection.
Dynamic indirect edges are visible to tracing but still need callback
resolution or a typed boundary before direct linking. Arena isolation is
not verification, and none of these counts is D_L.

The exact input coverage paths and weighted edges are recorded in
`native-clean/boundaries/{boundaries.md,boundaries.tsv,edges.tsv,roots.tsv}`.

## Reproduction

```
sh experiments/s-composed-perf/run-guest.sh \
  .build/kernel-s-perf/arch/x86/boot/bzImage results/s-composed-perf-new
python3 experiments/s-composed-perf/summarize.py \
  results/s-composed-perf-new --report results/s-composed-perf-new/timing.md
S_NATIVE_ONLY=1 sh experiments/s-composed-perf/run-guest.sh \
  /path/to/matching/bzImage results/s-composed-perf-native
python3 experiments/s-composed-perf/boundaries.py \
  --trace results/s-composed-perf-native/trace.txt \
  --compiled-file live_scalar=results/s-composed-perf-20261003/composed-final/compiled-set.txt \
  --coverage admitted51=results/r-scalar-root-20261003/full/coverage.tsv \
  --out results/s-composed-perf-native/boundaries
python3 experiments/s-composed-perf/test-boundaries.py
```

To repeat source-derived measurements, build a cached minimal variant with
R's route and KVM clock enabled, then add generated instrumentation without
editing the native target or call sites:

```
sh experiments/s-composed-perf/build-bench-kernel.sh \
  /path/to/kernel-src .build/kernel-s-perf .build/tools/s-bpftool/bpftool \
  __accumulate_pelt_segments
sh experiments/s-composed-perf/build-source-timer.sh \
  /path/to/abi.bc __accumulate_pelt_segments .build/tools/s-source-timer 32
opt -passes='function(dce),globaldce,verify' /path/to/abi.bc \
  -o .build/tools/source-clean.bc
python3 tools/componentizer/function_route/entry.py \
  --vmlinux .build/kernel-s-perf/vmlinux \
  --bpftool .build/tools/s-bpftool/bpftool \
  --abi .build/tools/source-clean.bc --output .build/tools/provider.o \
  __accumulate_pelt_segments
sh experiments/s-composed-perf/run-composed.sh \
  .build/kernel-s-perf/arch/x86/boot/bzImage .build/tools/provider.o \
  .build/tools/s-source-timer/source-direct.o __accumulate_pelt_segments \
  results/s-composed-perf-new-composed
python3 experiments/s-composed-perf/summarize-composed.py \
  results/s-composed-perf-new-composed \
  --report results/s-composed-perf-new-composed/perf.md
```

Inputs and generated IR/objects live in `.build/`; raw logs/configs/tables
live under `results/`. Use side-effect-free scalar targets and their valid
inputs for this instrumentation. The native kernel helper is experiment-only
and is not added to the pinned kernel source. The existing minimal x86 archive
list is the build helper's default; `S_KERNEL_LINK_OBJECTS` supplies another
build's list. This lane changes the historical full census by **+0 compiled /
+0 diagnostic admissions**; it measures real calls and command time for the
current safe live subset. Larger-set substitution and its measured boundary
curve require the corresponding typed routes and live-argument admissions.
