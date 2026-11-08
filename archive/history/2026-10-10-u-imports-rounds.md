# u-imports — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="bitmap-array-closures"></a>

## Original report: `archive/experiments/u-imports/BITMAP-ARRAY-CLOSURES.md`

<a id="bitmap-array-closures-original-mixed-width-bitmap-conversion-closures"></a>
# Original mixed-width bitmap conversion closures

<a id="bitmap-array-closures-measured-result"></a>
## Measured result

Complete source bodies `bitmap_from_arr32`, `bitmap_to_arr32` and repeated
`__bitmap_complement` compile, pass stock admission together and execute as BPF.
Separate four-vCPU native/BPF KVM guests match **1,024 paired cases, zero
differences**. A fresh canonical-image load admits the exact same object.
There is no external native source implementation, function substitution,
new kernel service, verifier change or budget increase.

| Same complete three-body pilot | Original narrow index | Widened rounded count |
| --- | ---: | ---: |
| Compiled | 3 | 3 |
| Stock admitted | 0 | 3 |
| Running as BPF | 0 | 3 |
| Paired cases | 0 | 1,024 |
| Differences | Unmeasured | 0 |

Only the two conversions are new: completed scoped U contributions move
**49→51 compiled/admitted/running**, private write bodies **45→47**, plus
four numeric reference-counter bodies. U includes two earlier inlined queue
body diagnostics, excluded by M2. M2 last published **70/21,462** (`020c7887`);
these two newly loaded source functions await its evidence join. No new traced
execution, complete subsystem, switching or all-eBPF boot result is inferred.

<a id="bitmap-array-closures-generic-rule-and-soundness"></a>
## Generic rule and soundness

The C++ LLVM module pass `ebpfos-rounded-indices` recognizes a zero extension
of `q-1` or `(q-1)>>s`, where `q=(n+2^k-1)>>k`, `0<k<w`, and `0<=s<w`.
It requires a noundef scalar argument, a local definition whose every use is
an exact direct call, LLVM KnownBits maxima at **every** caller excluding
rounding overflow, and a dominating source nonzero branch on `n` or `n&mask`.
Escapes, public/unknown callers, potential wrap and unguarded forms stay
unchanged. No source/function-name rule, presumed range attribute or added
runtime guard is used.

The established domain is `0<n<=MAX-(2^k-1)`, so `q` is positive and fits
`w-1` bits. Widen `q` before decrementing. For the optional tail shift use
`floor((q-1)/2^s)=ceil(q/2^s)-1`: widen `q`, add `2^s-1`, shift, then subtract
one. The wider arithmetic cannot overflow, and the numerical index at that
source-guarded site is unchanged. Loads, stores, source rounding, masks,
iteration order and branches remain. This exposes a bounded positive count
for address scaling before a constant final-element offset. The existing
source-BTF integer-buffer attribution remains; L1 provides nothing new.
See [the idiom design](../idioms/kernel-writes.md).

The two source conversions each receive one matched tail-index normalization.
Complement receives none. Default LLVM loop strength reduction remains enabled.
The native oracle is compiled from the original source-body module
`closure.bc`, before this post-link representation pass; it retains the original
narrow decrement/logical shift/zero extension. Metadata-only write declarations
do not change its instructions. No native conversion is called by BPF.

<a id="bitmap-array-closures-admission-and-controls"></a>
## Admission and controls

Fresh canonical stock admission: **1,683 analyzed instructions**, unchanged
one-million limit, five states per instruction, 103 total/100 peak states.
Loaded BTF contains the driver and all three source functions;
**four JIT subprograms / 2,036 bytes**. All seven original source stores remain:
three 32-bit stores and four 64-bit stores, including complement's one store.
The source closures are leaves; the final driver calls their compiled bodies
and has no undefined symbols.

Original default codegen rejects after **763** analyzed instructions:
`R1 unbounded memory access` at the right-shifted, zero-extended tail index.
A discarded signed-shift/sign-extension prototype rejects after **777**:
`math between map_value pointer and register with unbounded min value is not allowed`.
Scaling its possible negative index loses the verifier's range. Those controls
complete their native runs but execute **zero BPF cases**; they earn no paired
result or coverage. Their raw logs and exact objects are retained.

Twenty-one host controls pass: seven eligible cases (including reversed/equal
nonzero branches, unshifted indices and the unsigned no-wrap boundary), thirteen
refusals (including wrap, another unbounded caller, public/escaped/uncalled
functions, undef arguments, missing/rejoined guards and wrong arithmetic),
plus original/lowered semantics. Each arm tests **256 byte inputs / 10,020
32-bit inputs**, including rounding/signed/unsigned boundaries and a refused
wrapping function. Refused bitcode is byte-identical. These bounded diagnostics
support the arithmetic argument; they are not a universal execution proof.
The current M2 host suite passes **279 tests**.

<a id="bitmap-array-closures-fixture-scope"></a>
## Fixture scope

The compiled driver owns four distinct unpublished buffers: two four-word
arrays and two eight-halfword arrays, each with guards. Original complement
and conversion exports construct the inputs. Both conversion orders cover
lengths 0–256 bits, partial 32/64-bit tails and the exact buffer end. Output
buffers begin with nonzero sentinels, so unchanged tail bytes are observable.
Intermediate results and **all 192 final state/guard bytes** are compared;
source inputs and guards are also checked unchanged. Packing halfwords for
observation uses integer operations, with no aliasing casts.

This proves admission in this linked private caller context only. It does not
prove arbitrary sizes, in-place aliases, isolated array subobject bounds inside
map storage, shared-object write authority, owned allocation/publication,
lifetime handoff or locking/context producers. General effect designs and the
complete subsystem remain open; no broad rollout is performed.

<a id="bitmap-array-closures-reproducer-and-artifacts"></a>
## Reproducer and artifacts

Saved matching source IR/BTF/config:
`/workspaces/canonical/20261006-2d3e88d9f/`; do not use its overwritten ELF for
a fresh denominator. LLVM **18.1.3**. Stock execution bed `e5604910b`;
fresh canonical admission image `2d3e88d9f`. Kernel unchanged/clean;
retired Python producers remain **0/82**. Product transformation is C++;
Python only orchestrates tools and reports/tests.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot bitmaparrays \
  --rounded-indices --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-bitmap-array-closures \
  --results results/u-bitmap-array-closures-20261007
```

Raw commands, native/BPF cases, actual body/JIT records, stock logs, source
write declarations, host controls and failed controls:
`results/u-bitmap-array-closures-20261007.tar.gz`. Cited original/annotated/final
bitcode and exact objects remain in `.build/u-bitmap-array-closures/`, with
controls under `before-rounded/` and `signed-control/`. Large IR and images
remain outside results. All **24** recorded producer identities match.

- Source bitcode SHA-256: `a7d02708463c60b7224d22a96ba3261ff19e6ae1e18261e65028448ef5ce77c1`.
- Original oracle/body module SHA-256: `e0d5e91beaac86614dd20cd5024a88856b9b33f8df10139d441c6f498edcc75a`.
- Final bitcode SHA-256: `6f253d629738ee5e3618e24dd673573d43086f110b4632943079effb9c405f3b`.
- Admitted object SHA-256: `952d31f886bddb794bd8076637e1d5f98a3f01e1f8b83247ffe570c5dbedaaac`.
- Original rejected object SHA-256: `00a1774fb1259a60e2d2c6689b03a2a4f78062db29dffe3964911dd778848d66`.
- Discarded signed-index object SHA-256: `f0cac5b71ff5096b2c4f04b435713a1221b9dc87be118de363ae51f1f4ac75b3`.

The archive has **101 byte-verified files / 2,899,698 payload bytes**,
SHA-256 `65afd7a298c656fd70400620ad3df8f03a5e98f025bc6dea7961941fcc4a730a`.
Expanded raw output and **71,535,104 bytes** of named duplicate own build outputs
were removed after verification. One component build directory retains this
pilot's cited artifacts; existing cited pilots retain their source/objects.

<a id="bitmap-range-closures"></a>

## Original report: `archive/experiments/u-imports/BITMAP-RANGE-CLOSURES.md`

<a id="bitmap-range-closures-original-bitmap-range-closures--2026-10-07"></a>
# Original bitmap range closures — 2026-10-07

**Two compiled / two stock-admitted / two running**: `__bitmap_set` and
`__bitmap_clear`, complete original leaf closures with no external source
implementation. Separate four-vCPU native/BPF KVM guests match **1,024
paired cases, zero differences**. The exact object also passes fresh admission
on the saved canonical image.

<a id="bitmap-range-closures-generic-rule-and-limits"></a>
## Generic rule and limits

The initial compiler run stopped before codegen: `write has no exact
argument/extent contract`. The existing symbolic integer-buffer declaration
could not follow the advancing pointer PHI or its exit/tail PHIs. The C++
analysis now walks GEPs, PHIs, selects and pointer bitcasts. Every terminal
must be the same source argument. Other arguments, mixed allocations, pointer
loads/calls, erased pointers and rootless cycles do not qualify.

This is source attribution, not permission or a bound. The original SSA
addresses, signed loop tests, four eight-byte read/modify/write stores, masks,
loads and zero-length paths remain. A read-only instruction report compares
both complete source bodies before/after annotation and retains both original
`mustprogress` loop attachments. Its first attempt compared renumbered metadata
IDs literally; correcting that report changed no compiler or guest execution.
Original physical signatures stay `void(ptr, i32, i32)`.

No per-function compiler case, loop cap, bitmap replacement algorithm, native
import, argument helper, field accessor or new L1 implementation is added.
The unchanged stock verifier must prove actual allocation accesses and
termination in the compiled caller's context. Arbitrary signed lengths,
independent arbitrary-buffer exports, shared synchronization, ownership
handoff and general field authority remain unproven. Map allocation bounds
are not a claim of isolation between every C subobject in the map.

<a id="bitmap-range-closures-fixture-and-evidence"></a>
## Fixture and evidence

The compiled caller owns two unpublished four-word buffers, each with two
guards. It constructs `start` in 0–127 and lengths in 0–63 or 129, so every
range ends at or before bit 256. One selection performs set/clear/clear; the
other clear/set/set. Numeric inputs include zero, all-ones and patterned words.
All 32 observed words, status and guard results match the separate native arm:
three intermediate snapshots, complete final 96-byte state, initial words and
range inputs. The unused buffer and all guards stay unchanged; repeated set
or clear is identical in all 1,024 cases.

Measured input coverage: **128 starting offsets / 65 lengths**, eight
zero-length cases, **760 word crossings**, four exact final-boundary cases.
The source graph has two definitions, zero direct/indirect source calls.
Both source bodies remain actual loaded FUNC records; no inline-only credit.
Canonical stock admission: **1,153 analyzed instructions**, unchanged
1,000,000 budget; states **2/60/60** (max per instruction / total / peak).
**Three JIT subprograms / 1,483 bytes**; no undefined object symbol.

**85 write-contract host controls pass**, including five new provenance
cases. The advancing-PHI control changes from compiler refusal to a symbolic
write; its store/address expression stays intact. Mixed local/argument roots,
loaded pointers, distinct arguments and a rootless loop remain refused.
**251 current M2 host tests pass**. Prior allocation rejection evidence stays
in the original bitmap pilot; no unsafe native input was executed here.
Compiler layout/triple warnings and the existing M2 header warning remain in
raw logs. All **22 producer identity hashes** match the files actually used.

<a id="bitmap-range-closures-measurement-and-reproduction"></a>
## Measurement and reproduction

U scoped source-body compiled/admitted/running **44→46 (+2 each)**;
private write/consumer bodies **40→42**. Both functions are configured native
image symbols but add no historical BusyBox-trace credit. M2's independently
published headline is **63/21,462**, after its prior bitmap join; these two
range bodies await that lane's evidence join. No complete subsystem, switch,
all-eBPF boot or generally handled effect idiom follows.

Input is saved LLVM18.1.3 IR/raw BTF/config/map at
`/workspaces/canonical/20261006-2d3e88d9f/`, not the overwritten `vmlinux` ELF.
Execution bed: `e5604910b`; separate fresh canonical stock admission:
`2d3e88d9f`. The kernel is unchanged. Transitional removal and authorized
stopped-lane cleanup stay delivered; removed Python producers remain **0/82**.

- Source bitcode: SHA-256
  `8ed7ffb8f054ec4ddf3ea9e265c193a75ea660753fc1ce229285c547d3f1d8e7`.
- Final bitcode: SHA-256
  `38f06ebb55fccc6be560b95eecab1779c039fd01b0be2a342a5d3d0d10180fb8`.
- Object: SHA-256
  `7cf6c5d78df2f82a72bdc8731ee72a56d5ac26315fa743a0037eec97b45f8437`.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot bitmapranges \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-bitmap-range-closures \
  --results results/u-bitmap-range-closures-20261007
```

Raw: `results/u-bitmap-range-closures-20261007.tar.gz`; original source, final
bitcode, exact object and diagnostic tools remain in
`.build/u-bitmap-range-closures/`. Large IR and images stay out of results.
The archive has **68 byte-verified files / 1,315,514 payload bytes**, SHA-256
`9e313fbafa857c996f365f2d2f5ed95f0474ba9ff97a9a6f317611fc369dd3f0`.
Expanded raw output and **83,317,100 bytes** of redundant own build outputs
are removed after byte verification; cited source/final bitcode and the object
remain.

<a id="bitmap-shift-bounds"></a>

## Original report: `archive/experiments/u-imports/BITMAP-SHIFT-BOUNDS.md`

<a id="bitmap-shift-bounds-original-bitmap-shift-closures-coupled-bounds-and-clearing"></a>
# Original bitmap-shift closures: coupled bounds and clearing

<a id="bitmap-shift-bounds-measured-result"></a>
## Measured result

Complete original `__bitmap_shift_left`, `__bitmap_shift_right` and
`__bitmap_complement` source bodies compile, pass stock admission together
and run as BPF in the existing private-buffer fixture. Separate four-vCPU
native/BPF KVM guests agree on **1,024 paired cases, zero differences**.
No external native source implementation or function substitution is used.

| Same three-function pilot | Previous clearing prototype | Coupled-bound form, indices preserved |
| --- | ---: | ---: |
| Compiled | 3 | 3 |
| Stock admitted | 0 | 3 |
| Running as BPF | 0 | 3 |
| Paired cases | 0 | 1,024 |
| Differences | Unmeasured | 0 |

Completed U contributions move **46→49 compiled/admitted/running**; scoped
write bodies **42→45** plus four numeric reference-counter bodies. The U
aggregate includes two earlier inlined queue-body diagnostics, which M2
excludes from its headline. These three new source functions survive as
loaded BTF functions. M2 last published **67/21,462** (`79ce14ae`); this result
supplies three new closure-complete admissions for its next evidence join,
not a completed subsystem or boot result. No new traced-execution credit is
inferred from this private fixture.

<a id="bitmap-shift-bounds-generic-compiler-rule"></a>
## Generic compiler rule

`tools/componentizer/idioms/coupled_bounds.cpp` normalizes a guarded distance
loop's exit. The IR must contain, on the same header/backedge:

- A counter starting at zero and advancing by one.
- An absolute index starting at `zext(start)` and advancing by one.
- An equality/inequality comparing the next counter to `zext(end-start)`.
- A dominating unsigned condition establishing `start < end`; invariant
  integer bounds with defined or frozen leaves; matching widths; and an
  existing next index dominating the comparison.

The pass replaces only that comparison with the existing next absolute index
versus `zext(end)`. No guard, bound, permission, assumed equality, instruction
budget, L1 service or native binding is added. Nonmatching forms stay
unchanged. Source memory accesses, write widths, masks, iteration order and
other exits remain. The source right-shift loop has exactly one matching exit;
the other two source bodies receive no coupled-bound rewrite.

Soundness is an induction on the paired PHIs: at iteration `k` they are `k`
and `start+k`. On the guarded path the narrow subtraction cannot wrap and
`N=end-start>0`; through the original exit both wide counters are representable,
and `start+N=end`. The exit comparisons therefore agree. Undef leaves are
refused; a freeze is stable. Poison in a dominating comparison already makes
that entry undefined. Original arithmetic flags are retained. See the
[written idiom design](../idioms/kernel-writes.md).

The earlier generic nonvolatile dynamic memset expansion remains: two source
clearing intrinsics become LLVM's ordinary byte loops with exact original
fill, length and destination. No native clearing function remains. Native
oracle bitcode comes independently from original source, retaining its
memset intrinsics and original exit condition.

<a id="bitmap-shift-bounds-why-preserve-integer-indices"></a>
## Why preserve integer indices

LLVM loop strength reduction converts a bounded absolute index into a separate
advancing pointer whose relation the stock verifier loses. The explicit pilot
uses standard `llc-18 -disable-lsr`, applied to the whole linked object, so
addresses retain their integer-index form. This changes optimization only,
not execution semantics or verifier rules. It is not a global rollout.

| Exit form | Default codegen | Index-preserving codegen |
| --- | --- | --- |
| Previous distance exit | Rejected: upper word read, 3,622 analyzed insns | Rejected: lower word read, 4,539 |
| Normalized absolute-index exit | Rejected: upper word read, 3,463 | **Admitted: 3,904** |

The three rejected controls report `value_size=144 off=144 size=8`. Old controls
are in [the clearing prototype report](#bitmap-shift-closures); new default
and index-preserving objects are freshly loaded on the canonical image. The
flag alone did not earn admission. Canonical stock admission analyzes 3,904 instructions with unchanged limits
(six states per instruction, 172 total/159 peak); four loaded JIT subprograms
total 1,926 bytes. The admitted program keeps all five source
write records (three word stores and two generated byte stores).

<a id="bitmap-shift-bounds-scope-and-checks"></a>
## Scope and checks

The compiled driver constructs its output through the original complement
export, then executes both shift orders on unpublished four-word buffers.
Inputs cover shifts 0–255, separate/in-place sources, intermediate words,
source/spare buffers and all guards. All 144 buffer/guard bytes are observed;
there are no unsafe native cases. These caller-context admissions do not prove
arbitrary bitmap sizes, isolated C subobjects inside map storage, shared
ownership, concurrent access or independently admitted arbitrary-buffer exports.
Locking/context, owned allocation and lifetime handoff remain open.

Thirteen host controls pass: equivalent positive and negated guards, equality
and inequality exits, frozen bounds, and unchanged signed/weak/reversed guards,
unrelated starts/steps, nonzero counter, non-distance and undef bounds.
Original/lowered arms each check all **65,536 eight-bit bound pairs**, **257
32-bit short spans** near signed/unsigned boundaries, and equal/reversed bounds.
These bounded host diagnostics support the rule; they are not a universal
proof. The current M2 host suite passes **271 tests**. The source transformation
is checked through LLVM IR APIs; Python only invokes tools and reports results.

<a id="bitmap-shift-bounds-reproducer-and-artifacts"></a>
## Reproducer and artifacts

Source: saved matching IR/BTF/config under
`/workspaces/canonical/20261006-2d3e88d9f/`; do not use its overwritten
`vmlinux` ELF for a fresh denominator. Clang/LLVM **18.1.3**. Execution bed:
unchanged stock `e5604910b`; fresh canonical admission: `2d3e88d9f`.
Kernel verifier and budgets are unchanged; transitional removal remains
complete and retired Python producers remain absent.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot bitmapshifts \
  --coupled-bounds --preserve-loop-indices \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-bitmap-shift-closures \
  --results results/u-coupled-bounds-20261007
```

Raw commands, native/BPF cases, stock logs, actual loaded body/JIT records,
source write declarations, host controls and failed default-codegen control:
`results/u-coupled-bounds-20261007.tar.gz`. Original/final/oracle bitcode and
objects remain in `.build/u-bitmap-shift-closures/`; previous failed prototype
artifacts are under `before-coupled/`. Large IR and images stay out of results.

- Source bitcode SHA-256: `83726a406806123d92a1d19e738e33b2788525794b650393cdffa6e8a8a555af`.
- Final bitcode SHA-256: `75e443e81b8137dc990310f62f40092c2c5e9117a4ca146bec192bf29a012e7b`.
- Admitted object SHA-256: `ff64b4754a8e3c41d608f9b3a533d1752b77190388f12b5a4652ee968edfb2d0`.
- Original oracle bitcode SHA-256: `1598c6da2b67adcc3f5bf90af6170e29b7302f68fc4a8ee8388dc1170dd0f9aa`.
- Rejected default-codegen control SHA-256: `11c66a7b953b98433a6d1c24c78a27645d8fc9acc9ab8fb74814f0d041841c6d`.
- Control input bitcode SHA-256: `ca977cb85bd02c240559d7d74f6e7eb541dc65399b538c52f75926e507250a1b`.

The archive has **116 byte-verified files / 15,619,945 payload bytes**,
SHA-256 `c7ff35d187d2d4be968b004f02653ca63f188958c8ee574f47538f0bc54df3e5`. Expanded output and
**64,632,944 bytes** of named redundant own build outputs are removed
after verification. The accepted index-preserving control object is identical
to retained `closure.o`; that duplicate is removed. All **27** producer
identities match; removed Python producers remain **0/82**.

<a id="bitmap-shift-closures"></a>

## Original report: `archive/experiments/u-imports/BITMAP-SHIFT-CLOSURES.md`

<a id="bitmap-shift-closures-argument-sized-clearing-failed-bitmap-shift-closure-pilot"></a>
# Argument-sized clearing: failed bitmap-shift closure pilot

<a id="bitmap-shift-closures-result"></a>
## Result

The generic C++ prototype replaces nonvolatile, nonconstant-length LLVM
memset intrinsics with LLVM's standard byte-loop expansion. It removes the
write-contract pass's constant-extent refusal for the three original leaf bodies
`__bitmap_shift_left`, `__bitmap_shift_right` and `__bitmap_complement`.
The composed component still fails stock admission. This is a verified
compile prototype with failure evidence, **not a completed idiom proof or a
rollout**. The retained first failure is `LLVM ERROR: memory intrinsic needs
a constant extent contract` in `before-memory-loops/write-contract.log`,
before codegen; that attempt does not establish a backend failure.

| Attempted closure | Before clearing expansion | After |
| --- | ---: | ---: |
| Source bodies emitted as BPF | 0 | 3 |
| Source bodies admitted in the composed fixture | 0 (no object to load) | 0 |
| Source bodies running as BPF | 0 | 0 |
| Paired native/BPF cases | 0 | 0 |

Completed U contributions remain **46 compiled/admitted/running** (42 scoped
write bodies plus four numeric reference-counter bodies). M2's last committed
headline after `79ce14ae` is **67/21,462** closure-complete (+4 from earlier
range/descriptor evidence, joined while this pilot ran). This failed pilot adds
zero. The latest successful U test remains
[two original bitmap range closures](#bitmap-range-closures): two compiled,
two admitted, two running, 1,024 paired four-vCPU cases with zero differences.
General shared field authority, locking/context, owned allocation, reference
handoff, complete subsystems, switching and kernel boot remain unproven.

<a id="bitmap-shift-closures-code-and-soundness-scope"></a>
## Code and soundness scope

`memory_loops.cpp` calls LLVM `expandMemSetAsLoop`, retaining the original
length, destination and fill, including the zero-length case. Constant,
volatile and memmove operations remain unchanged. No synthetic length cap,
new bounds permission, L1 service or native source implementation is supplied.
The existing dynamic memcpy expansion is retained. The bitmap pilot explicitly
opts into this pass; its source word loops, shifts and masks are unchanged.
The write declaration attributes three word stores and two generated byte
stores to their original integer-buffer arguments; it supplies no extent.

The compiled driver owns three unpublished four-word buffers and six guards,
uses the original complement export to initialize its output, and exercises
shifts 0–255 of a 256-bit bitmap. It covers both call orders and separate or
in-place input, intermediate words, complete final buffer state, spare buffer
and guards. The separate native oracle retains the original memset intrinsics.
No unsafe native case or native function substitution is used.

Eleven host controls pass: dynamic 32/64-bit lengths, alignment, unchanged
constant/volatile operations and memmove, plus byte semantics. Original and
lowered host arms each pass **16,705** transfers (all 256 fill bytes with
lengths 0–64, and 65 copies), checking unaligned destinations, guards and the
unchanged copy source. These bounded diagnostics are not KVM admission or a
proof for arbitrary inputs. The current M2 host suite also passes **263 tests**.

<a id="bitmap-shift-closures-stock-rejection"></a>
## Stock rejection

LLVM/Clang **18.1.3** emits all three bodies, with no undefined object symbol
or external source implementation. The separate four-vCPU native execution bed
completes **1,024 cases**. The BPF bed executes **zero cases**, and a fresh
four-vCPU canonical load of the exact object repeats the rejection:

```text
__bitmap_shift_right, bitmap.c:109
invalid access to map value, value_size=144 off=144 size=8
R7 max value is outside of the allowed memory range
processed 3622 insns (limit 1000000)
max_states_per_insn 10 total_states 190 peak_states 158
```

This is the original upper-word source read, not a clearing store. The verifier
loses the relationship between its advancing source pointer and a separate
trip counter. A diagnostic `llc-18 -disable-lsr` object also fails fresh
canonical load in the original lower-word read (`bitmap.c:114`, R2 min value
outside the allocation), after 4,539 analyzed instructions. No such flag is
added to the pipeline. The clearing loop has not been independently admitted.
A read-only ScalarEvolution diagnostic cannot prove the examined replacement
latch equality; no assumption or unproved source-bound rewrite is emitted.
Next design a generic equivalent form that preserves this coupled bound.
There is **no measured differential result**: native cases are not paired.

<a id="bitmap-shift-closures-inputs-and-replay"></a>
## Inputs and replay

Source: saved matching linked IR, BTF and config at
`/workspaces/canonical/20261006-2d3e88d9f/`, not its overwritten `vmlinux` ELF.
Execution bed: unchanged stock kernel `e5604910b`; fresh canonical admission:
`2d3e88d9f`. The verifier and budgets are unchanged. Transitional removal and
stopped-lane cleanup remain delivered; removed Python producers stay **0/82**.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot bitmapshifts \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-bitmap-shift-closures \
  --results results/u-bitmap-shift-closures-20261007
```

The command fails on stock load and retains the raw rejection; it does not
manufacture a successful differential summary. Raw command vectors, host
controls, native output, rejected-object logs and the reporting-only failed
summary are archived at `results/u-bitmap-shift-closures-20261007.tar.gz`.
Source/final bitcode, original oracle bitcode and the two rejected objects
remain in `.build/u-bitmap-shift-closures/`; the original final bitcode and
rejected objects are under `before-coupled/` after the next pilot reuses this
build directory. No large IR or image is in results.

- Source bitcode SHA-256: `83726a406806123d92a1d19e738e33b2788525794b650393cdffa6e8a8a555af`.
- Final bitcode SHA-256: `84419f5f94ee84c527d1177f27da5bb0eec33a231fd40e18ac60d6c7aeb71707`.
- Default object SHA-256: `99bd540663392658be83b06b09640cb3c20b913fc9faea1196036ca5c0b22b96`.
- Diagnostic no-LSR object SHA-256: `e2e8373020c0870de82c171eef08babaeaca721c6a45bb0d55957c5ec581d621`.

The archive has **77 byte-verified files / 14,155,975 payload bytes**,
SHA-256 `061f9e575e1e281b2ca4b5b1c96d8012fa34da31488b9592d570b45ebf57108c`. Expanded raw output and
**106,940,284 bytes** of named redundant own build outputs are removed
after byte verification; the cited source/final/oracle bitcode and both objects
remain. All 25 recorded producer identities matched before pruning.

<a id="bitmap-write-closures"></a>

## Original report: `archive/experiments/u-imports/BITMAP-WRITE-CLOSURES.md`

<a id="bitmap-write-closures-original-bitmap-writer-closures--2026-10-07"></a>
# Original bitmap writer closures — 2026-10-07

**Three compiled / three stock-admitted / three running**, with no external
source implementation: `__bitmap_and`, `__bitmap_or`, `__bitmap_xor`.
Their complete leaf closures run in one compiled private-buffer driver.
Separate four-vCPU native/BPF KVM arms match **1,024 paired cases, zero
differences**. The canonical image freshly admits the exact object.

<a id="bitmap-write-closures-generic-compiler-rule"></a>
## Generic compiler rule

The source loops depend on their `bits` argument. The old source-write
analysis required a constant footprint and stopped before codegen. The C++
analysis now records a symbolic write when the destination derives from an
exact source-BTF integer-pointer argument and its offset is nonconstant.
The SSA destination remains the actual address expression; per-instruction
`ebpfos.source.write.symbolic` records argument, element width and write width.
The report uses `type=symbolic-bytes`, `offset/stride/count=dynamic`, never a
zero extent, invented trip count or permissive allocation declaration.

The four source eight-byte stores, their loads, loops, masks and return paths
remain. No instruction is lifted here: these source closures contain no
assembly or source callee. No loop cap, rewritten bitmap implementation,
native import, argument helper, field-access service or new L1 code is added.
Constant-negative offsets, erased addresses, pointer-valued dynamic stores,
record/union writes without an exact footprint and dynamic copy lengths still
fail analysis. Fixed footprints keep their prior report format.

The annotation grants no authority. The stock verifier judges the actual
accesses and loops in a caller whose live allocations and scalar inputs it
tracks. General kernel-field authority, independent arbitrary-size exports,
shared bitmap locking and ownership transfer remain open.

<a id="bitmap-write-closures-fixture-and-measured-evidence"></a>
## Fixture and measured evidence

The compiled fixture owns three unpublished four-word buffers with guard
words. It calls all three original exports in both orders. Aliasing selects
distinct output, output equal to the left input, output equal to the right
input, or all selected operands equal. Each mode has 256 paired cases.
All bit counts 0–256 occur; two cases have zero bits, 128 have 256 bits, and
504 exercise the AND partial-word tail. Zero and patterned inputs cover both
Boolean results. Inputs are bounded fixture construction, not a source change
or an arbitrary-input termination proof.

Every case compares 32 words: three intermediate destination snapshots,
all final input/output words, all six guards, bit count and alias mode;
the AND result is also compared. Final buffer/guard state is the complete
144 bytes, with no state hash or pointer normalization. Each valid native and
BPF arm finishes with all guards intact.

The exact loaded object has BTF records for all three source functions and
the driver, **four JIT subprograms / 1,673 bytes**. Canonical stock admission:
**5,110 analyzed instructions**, unchanged 1,000,000 limit; states
**10/263/190** (max per instruction / total / peak). The final object has no
undefined symbol. Original source graph: three definitions, zero direct or
indirect source calls.

An admission-only negative fixture passes **4,096 bits** to the same source
closure. The canonical four-vCPU guest refuses load (`status=-13`, `errno=13`):

```
invalid access to map value, value_size=144 off=144 size=8
R0 min value is outside of the allowed memory range
```

It stops at an original source input load after 186 analyzed instructions,
with the same verifier budget. This is an allocation-bounds control, not a
claim that map storage itself enforces every C subobject boundary. The unsafe
case is never run in either arm or used as a native differential input.
The full rejection is retained.

Host controls: **80** write-contract cases, **18** subobject cases, **12**
global-write cases and **8** caller-placement cases pass; **251** current M2
host tests pass. Dynamic-write controls check unchanged store instructions
and retained annotations; refusal controls include pointer/null stores and
erased addresses. Raw compiler data-layout warnings and the existing header
warning in the M2 host run remain visible. A post-run report initially expected
38 CASE tokens; it was corrected to the actual five-header-plus-32-word format,
37 tokens. No fixture or recorded execution changed.

<a id="bitmap-write-closures-identities-result-and-reproduction"></a>
## Identities, result and reproduction

Input is saved original LLVM18.1.3 IR/raw BTF/config from
`/workspaces/canonical/20261006-2d3e88d9f/`, not the overwritten `vmlinux` ELF.
The separate execution bed is `e5604910b` with stock test_run support; fresh
canonical admission uses the saved `2d3e88d9f` image. The kernel is unchanged.
All 22 producer identity hashes still match the files actually used.

- Object: `.build/u-bitmap-write-closures/closure.o`, SHA-256
  `9a408d99025191252a53752c9577b4ad10f978dfb544d926fa9339718d458c6a`.
- Final bitcode: SHA-256
  `3cbf740a2fd6663baaed18b7ea4e22632e583778f4e63b259b864350641ed412`.
- Negative object: SHA-256
  `5fc231a077ead2db1029d4c2bfb0ed732e77489ddafc7fbcfe5b40c1c8b52650`.

U scoped source-body compiled/admitted/running move **41→44 (+3 each)**;
private write/consumer bodies **37→40**. These are three configured source
symbols but add no historical BusyBox-trace credit. M2's published headline
remains **59/21,462** pending its independent evidence join; the existing
inlined queue diagnostics remain excluded there. No generally handled idiom,
complete subsystem, concurrent switching or all-eBPF boot follows.
Transitional removal remains complete; deleted Python producers remain 0/82.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot bitmaps \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-bitmap-write-closures \
  --results results/u-bitmap-write-closures-20261007
```

Raw: `results/u-bitmap-write-closures-20261007.tar.gz`. Cited original source,
final bitcode, positive/negative objects and tools stay in
`.build/u-bitmap-write-closures/`; large IR and guest images stay out of results.
The archive contains **66 byte-verified files / 7,872,445 payload bytes**,
SHA-256 `9378b7e24f74818e8e798e878eafef9145e6a138568ce5e1689b360044f137fb`.
Expanded raw output and 85,315,242 bytes of redundant own build outputs are
removed after byte verification. Source/final bitcode and the cited objects
remain; the archive includes the exact rejected object and complete failure.

<a id="borrow-write-closures"></a>

## Original report: `archive/experiments/u-imports/BORROW-WRITE-CLOSURES.md`

<a id="borrow-write-closures-private-borrowed-descriptor-lifecycle--2026-10-07"></a>
# Private borrowed descriptor lifecycle — 2026-10-07

The C++ source-write analysis accepts a direct pointer argument stored into
one complete BTF pointer field with the same stripped pointee type. It records
the argument index and keeps the original store. This declaration grants no
pointer trust, ownership, lifetime or publication permission: the stock
verifier checks the actual linked caller and pointer spill/reload.

| Original source body | Compiled | Stock admitted | Running | New |
| --- | ---: | ---: | ---: | ---: |
| `bpf_dynptr_init` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_set_rdonly` | 1 | 1 | 1 | 1 |
| `__bpf_dynptr_is_rdonly` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 | 0 |

Each is a complete singleton source closure from the configured image. One
compiled fixture links all four unchanged bodies as static subprograms with
their original prototypes. There are zero external source implementations.
The constructor stores its actual pointer argument, offset and encoded size;
the source setter/getter implement the read-only flag; the null setter clears
the complete descriptor. Seven write records describe five scalar leaves,
one NULL pointer clear and one pointer argument store. The C++ BTF header
emitter supplies the exact descriptor and enum declaration; fixture assertions
check the original ABI. No kernel, verifier, bytecode or native registry is
changed.

The previous C++ rule rejects this same four-body source extraction with
`non-scalar write needs a separate contract` (`old-rule-selected.log`). With
the rule, the exact final object passes fresh canonical four-vCPU KVM stock
admission: **332 analyzed instructions**, unchanged **1,000,000** limit,
**five JIT subprograms**, **759 JIT bytes**. The loader records all four source
bodies plus the driver from the actual admitted kernel BTF.

Separate native and eBPF four-vCPU guests execute **1,024 paired cases, zero
differences**. Two modes each cover 512 seeds: the compiled constructor receives
NULL or a real pointer into a private live four-word payload; one mode sets
the read-only flag, both read it and clear the descriptor. The driver reads
through the actual pointer retained in the descriptor, checks guards and all
payload words, and checks the cleared descriptor. The native arm also checks
independent expected size/type/flag/offset results. The loader's
`WRITE_EXECUTED functions=2` counts fixture modes, not source bodies.

This is private non-owning borrowing into a private stack descriptor. Its
metadata flag does not alter verifier access permissions. The memory is an
ordinary source-layout object, not a verifier-owned BPF dynptr resource.
Neither storing nor clearing its pointer consumes an owned reference. Shared
publication, ownership transfer, allocation/destruction, synchronization and
arbitrary caller contexts remain unproven.
[Design and limits](2026-10-10-kernel-writes-before-typed-control.md#private-pointer-argument-retention).

Source IR, saved raw BTF, config and admission image are canonical Linux
`2d3e88d9f` / LLVM18.1.3. Execution uses the separately identified post-removal
`e5604910b` test bed with NET/test-run support. The overwritten canonical ELF
is not used. All **62** host write-contract controls pass, including
incompatible pointees, offset/integer-derived pointers and byte/local pointer
publication refusals. Accepted source stores remain unchanged. ELF/entrypoint
checks, the runtime transaction reference-model host tests and **145** current
M2 host tests pass. Retired Python producers remain **0/82**, and the three
retired native-cut selectors remain absent.

U's distinct source pilots move **14→17 compiled, admitted and running (+3
each)**; the null setter is a repeated control. None of the three new bodies
is in the 1,012-function BusyBox trace. M2's latest independently published
headline is **26/21,462**; these three await its evidence join. Complete
subsystem/switching admissions remain zero; all-eBPF boot is untested. This
step proves a scoped idiom pilot and performs no broad rollout.

Raw: `results/u-borrow-writes-closures-20261007.tar.gz`, with `final-artifact/`
holding the final successful identities, reports, admitted BTF membership and
serial/verifier logs. `final/` retains the initial successful run. Preliminary
candidate extraction considered `bpf_dynptr_data` but discarded its raw
register ABI before implementing the pilot; it is not credited. The old-rule
refusal and host checks remain in the archive. Large IR, tools and objects
stay in `.build/u-borrow-writes-closures/`, using the existing kernel image.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot borrows \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-borrow-writes-closures \
  --results results/u-borrow-writes-closures-20261007/repeat
```

<a id="byte-read-closures"></a>

## Original report: `archive/experiments/u-imports/BYTE-READ-CLOSURES.md`

<a id="byte-read-closures-private-byte-stream-and-cursor-closure--2026-10-07"></a>
# Private byte-stream and cursor closure — 2026-10-07

The transitional removal remains delivered by `a2df0567`; its
[inventory and build results](2026-10-06-transitional-removal.md)
remain the removal record. This step extends the
[field-write design](../idioms/kernel-writes.md) with an explicit byte
view of a source `void *`, exercised in a closed private caller context.
It adds no native binding, argument helper or kernel change.

<a id="byte-read-closures-compiler-rule"></a>
## Compiler rule

`write_contract.cpp` declares an existing non-atomic `i8` store from a BTF
`void *` formal only when every address-graph terminal is that same formal.
All GEPs must use byte elements in address space zero; PHIs, selects and
bitcasts retain the root. Loaded/erased/mixed roots, record projections,
larger stores and pointer representations refuse. The existing exact typed
scalar rules handle the cursor. Symbolic byte offsets retain their original
SSA expression, width and stores. This is a source-write declaration, not a
permission, inferred object layout, allocation bound or lifetime proof.
The stock verifier still checks the actual caller's storage.

The orchestration option `--memory-loops` invokes the existing C++ pass using
LLVM's standard nonvolatile dynamic memory-intrinsic expansion. One dynamic
memcpy becomes its original length-controlled byte loop. No cap, additional
bounds guard, substituted algorithm or source rewrite is introduced. The
native oracle uses the original intrinsic and source branches. Its memcpy
non-overlap precondition remains required. Code generation uses default LSR,
without the rounded-index or coupled-bound pilot options.

<a id="byte-read-closures-measured-outcomes"></a>
## Measured outcomes

| Caller context / diagnostic | Compiled source bodies | Stock admitted | Running | Paired cases / differences |
| --- | ---: | ---: | ---: | --- |
| Constant available windows 0, 32, 64 | 3 | 3 | 3 | 1,024 / 0 |
| Earlier variable window `(seed >> 3) & 63` | 3 | 0 | 0 | None: 1,024 native cases, no BPF cases |
| Previous write-contract tool on the same lowered input | Stopped before codegen | Not attempted | Not attempted | No execution claim |

The successful object contains `memory_read_from_buffer`, `chacha_permute`
and `chacha_block_generic`, linked into one driver with no undefined source
implementation. All three source FUNC records are present in both the
running program and the fresh canonical admission. ChaCha provides the
source bytes through its original compiled export. Both ChaCha members were
already covered; **one new memory reader moves completed U compiled/admitted/
running coverage 51→52**, private writes 47→48. The aggregate includes two
previous inlined queue-body diagnostics excluded from M2's image-root count.
M2 currently publishes **72/21,462**; this new source admission awaits its
join. No traced-root, shared-object, complete-subsystem or boot credit is
inferred.

For the same current lowered source, the previous C++ declaration tool exits
with `write has no exact argument/extent contract`. This step removes that
compiler barrier. The variable-window failure is a different earlier caller
context, **not** a before/after demonstration that its bounds are fixed.
It stops at `invalid access to map value, value_size=264 off=264 size=1`,
after 3,920 analyzed instructions (states 4/52/52). The stock analysis does
not establish the relation between the cursor and remaining copy length.
Narrowing the pilot to constant windows proves neither arbitrary extents nor
that broader caller. Its exact final IR/object and failure are retained.

<a id="byte-read-closures-execution-and-observations"></a>
## Execution and observations

Separate native and BPF runs use real KVM with four vCPUs. The private driver
owns a ChaCha state, distinct 64-byte source/output buffers and a signed
64-bit cursor, each with guards: **all 264 state/guard bytes** are observed.
It also records the complete intermediate 64-byte output after the first
read, both calls' returns/cursors, final output and input selection. Two
selections × 512 seeds exercise zero, partial, full and clamped copies,
available windows 0/32/64, offsets 0/1/31/63/64/65/−1/S64_MAX and a second
read into the output suffix. Original error and exhausted-offset branches
remain. Guard checks and observations belong to the test fixture, not the
compiled source's admission path. This remains bounded differential evidence.

Fresh admission on the canonical stock image processes **8,304 instructions**
with unchanged limit 1,000,000; max states per instruction 4, total 126,
peak 86. The execution bed reports four JIT subprograms / **2,793 bytes**.
The declaration retains **22 write records**: 17 ChaCha fields, two stack
records, its output-buffer record, the memory-reader byte store and the cursor
store. **93 write-contract host controls** and **279 current M2 host tests**
pass. A host test initially raced a relink of its executable and received
EACCES; its raw diagnostic remains. Sequencing the completed build before
running a copied executable resolved that orchestration race.

<a id="byte-read-closures-identities-evidence-and-reproduction"></a>
## Identities, evidence and reproduction

Input: canonical Linux `2d3e88d9f`, LLVM18.1.3, saved matching IR/BTF/config
and image under `/workspaces/canonical/20261006-2d3e88d9f/`. The overwritten
canonical `vmlinux` ELF is not used. Execution bed: clean kernel
`e5604910b9cd2999d749654d202118fa727c1c83` (Linux 7.1.8 with NET test-run
support), image SHA256 `171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Canonical admission image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Unchanged upstream verifier SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Exact successful object SHA256
`2492fdf898813cdd4cf0b71248b332e93987d4314b7ec7e342a9535ff1485bab`.

Raw: `results/u-byte-read-closures-20261007.tar.gz`, **82 files / 3,303,410
payload bytes**, SHA256
`829acce2499272ec696ee70d4eb8c4f5e32b37900bfe754a084bf5e3160a133d`.
Every archived member was byte-checked before deleting the expanded run.
Includes commands, input/artifact hashes, source-write tables, original-tool
refusal, all guest outputs and the broader-context rejection. Cited original
source/oracle IR, memory-loop input, final IR, objects and runners remain in
`.build/u-byte-read-closures/`; the rejected final/object remain under its
`variable-window-control/`. Duplicate source/oracle copies were byte-checked
against the retained originals before removal; 56,915,304 redundant build
bytes were pruned. Deleted Python producer presence remains **0/82**.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --pilot bytereader --memory-loops \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-byte-read-closures \
  --results results/u-byte-read-closures-20261007
```

Shared write authority, ownership publication, isolated C subobject bounds
inside map storage and complete locking/allocator/reference producer closures
remain open. No rollout or general idiom handling is claimed.

<a id="clone-write-closures"></a>

## Original report: `archive/experiments/u-imports/CLONE-WRITE-CLOSURES.md`

<a id="clone-write-closures-private-descriptor-cloning--2026-10-07"></a>
# Private descriptor cloning — 2026-10-07

The retained C++ compiler admits a complete source descriptor-copy protocol
in a private compiled caller context. Source IR, saved raw BTF, config and
admission image are canonical Linux `2d3e88d9f` / LLVM18.1.3. Native Linux
runs separately as the oracle; no native implementation is bound into the
compiled program.

| Original source body | Compiled | Stock admitted | Running | New |
| --- | ---: | ---: | ---: | ---: |
| `bpf_dynptr_clone` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_is_null` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_is_rdonly` | 1 | 1 | 1 | 1 |
| `bpf_dynptr_init` | 1 | 1 | 1 | 0 |
| `bpf_dynptr_set_rdonly` | 1 | 1 | 1 | 0 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 | 0 |

Every selected body is a complete singleton closure. All six original
prototypes and bodies remain as static source subprograms in one fixture
program. Closure auditing finds zero external source implementations.
The clone's original memcpy/memset survives unchanged. No new compiler rule,
kernel change, native registration, trust helper or bytecode rewrite is used.

The C++ write analysis records eleven field entries: constructor/setter/clear
footprints plus the clone's two full public `bpf_dynptr.__opaque` words on
each copy/NULL-clear path. Its report names nine integer-declared leaves, one
pointer clear and one pointer argument store. The opaque words can contain
a real pointer; the footprint is not a claim that their contents are scalar
or that ownership transfers. Actual pointer spill/reload state is checked by
the stock verifier in the linked caller. The compiler still refuses copies
through explicitly typed pointer leaves.

Fresh canonical four-vCPU KVM admission reports **573 analyzed instructions**
under the unchanged **1,000,000** limit, **seven JIT subprograms**, **1,114 JIT
bytes**. Actual loaded kernel BTF records all six source bodies and the driver.
Separate native/eBPF four-vCPU guests execute **1,024 paired cases, zero
differences**. The loader's `functions=2` denotes two fixture modes, not six
source bodies.

Both source and destination descriptors are constructed through the compiled
source export. There are 512 seeds per mode, covering NULL/non-NULL source,
offset/size values and both read-only flag states. Cloning a NULL source
returns `-EINVAL` and clears the previously constructed destination. A valid
copy preserves pointer identity, metadata and public query results. Clearing
the source alias leaves the copy's borrowed pointer usable for a payload read;
clearing the copy then leaves both descriptors NULL. Return values, metadata,
query states, guards and all payload words are compared; the native arm also
checks independent expected results.

These are ordinary private source-layout descriptors and a live, non-owning
payload, not verifier-owned BPF dynptr resources. There is no allocation/free,
reference consumption, escaping pointer, shared publication or destruction
proof. Public/private layout views preserve the source ABI and do not grant
authority for integer-derived pointers. General ownership, shared destinations
and arbitrary caller contexts remain unproven.
[Design and limits](../idioms/kernel-writes.md).

Differential execution uses the separately identified post-removal `e5604910b`
test bed with NET/test-run support. Canonical admission uses the pinned image;
the overwritten canonical ELF is not used. ELF/entrypoint checks, runtime
transaction reference-model host tests and **149** current M2 host tests pass.
Final artifact identities and admitted body membership match; retired Python
producers remain **0/82**. The preceding cleanup audit found no new core native
binding/substitution definition; twelve foreign dirty performance recipes
remain protected by the shared-checkout rule.

U's distinct source pilots move **17→20 compiled, admitted and running (+3
each)**; three controls are not counted again. None of the new bodies is in
the 1,012-function BusyBox trace. M2's latest independently published headline
is **29/21,462**, pending this evidence join. Complete subsystem/switching
admissions remain zero; all-eBPF boot is untested. No broad rollout is done.

Raw: `results/u-dynptr-range-closures-20261007.tar.gz`, with `final/` containing
the successful exact-object identities, write reports, admitted BTF members
and full serial/verifier logs. Initial extraction considered range adjustment:
that body writes a separate FILE pointee and needs its own ownership/view
design; it is not admitted or credited here. Only the six-body clone selection
is executed. Large IR and objects stay in `.build/u-dynptr-range-closures/`;
unused range/clone textual IR is removed, and the existing kernel is reused.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot clone \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-dynptr-range-closures \
  --results results/u-dynptr-range-closures-20261007/repeat
```

<a id="closure-cut"></a>

## Original report: `archive/experiments/u-imports/CLOSURE-CUT.md`

<a id="closure-cut-per-function-direct-call-cut-2026-10-04"></a>
# Per-function direct-call cut (2026-10-04)

The splitter now has an opt-in `--cut-native-callees` mode. It leaves the
selected root as a definition and converts each direct callee with an exact
matching-image address and BTF `FUNC` name into a one-target typed import.
Lane I's dispatch pass lowers that import to a counted native call, or to a
compiled export only when a callable provider definition has actually been
supplied in the same IR. Callees lacking an exact BTF name remain in the
unit and are counted as fallbacks. In particular, an LTO suffix is not
silently stripped from a static name: the base name can denote a different
native address. The previous whole-closure mode remains the default.

The current canonical cohort is 1,031 BusyBox-executed functions from Linux
`f696333e3`, linked IR SHA-256 `c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`
and four-vCPU image SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Both rounds use the same pinned `b691a797` P/U/ABI revision, lowering table,
feature bits, entry shape and stock verifier. The cut uses the current
splitter (binary SHA-256 `ba98a501047efeac13d05089b9977dd18771461cdad0d04c7269c2b52efd5df2`)
and the committed lane I dispatch pass. Preflight unmapped-operation
stops fell from **737 to 94 selected roots**. That is a compiler projection,
not a verifier admission or an executed component.

The completed whole-closure baseline produced **265/1,031 BPF objects** and
**95/1,031 stock-verifier admissions** in real four-vCPU KVM. Raw baseline:
`results/m2-canonical-f696-20261004/standard-b691/`.
The cut produced **855/1,031 BPF objects and 140/1,031 stock-verifier
admissions**: gains of **590 compiled** and **45 admitted** functions. All nine
cut guest batches used the exact image above, exited 0, and recorded guest
begin/end markers. Raw cut run: `results/u-closure-20261004/canonical-cut/`.
Its extracted roots contain 3,230 distinct native-import candidates and 71
missing-BTF fallback bindings. Of the compiled objects, 733 have at least one
native dispatch site; their emitted IR has 3,428 such sites in total. These
are static sites, not calls observed in BusyBox.
Of the 140 admitted objects, 64 contain native dispatch sites, 266 sites in
total. Across admitted roots the median is zero and the maximum is 20 sites.
The per-root table is `canonical-cut/native-call-sites.tsv`. The first run's
coverage counter collapsed repeated sites for the same target; 257 rows were
recounted from `arena_abi.log`, with the original coverage preserved as
`canonical-cut/coverage-before-site-recount.tsv`.

Host fixture tests cover closure preservation, the cut, typed counted
dispatch, missing-BTF fallback and recursion. A real four-vCPU KVM fixture
with registered `bpf_ebpfos_effect_current_handle` compiles and passes the
stock verifier (1/1). A second fixture imports BTF-visible `get_random_u32`:
it compiles but the stock verifier rejects it with `calling kernel function
get_random_u32 is not allowed` (0/1 admission). BTF visibility alone does not
grant kfunc call permission. Raw logs and guest outputs are under
`results/u-closure-20261004/fixture-effect/` and
`results/u-closure-20261004/fixture-arbitrary-native/`.

`native_imports` is the number of distinct cut callees in a root's extracted
unit; `native_calls` counts emitted native dispatch sites. The latter is a
static dependency count. Workload `D_L` requires reading the counter map
during composed BusyBox execution; a verifier load does not execute a root.
No compiled-export binding is claimed in this round. The missing-BTF
fallback and the stock verifier's kfunc allowlist remain the two unresolved
import classes exposed by this cut. Arena compatibility gives isolation,
not verification.

In the full cut guest logs, 324 load cases contain `calling kernel function
... is not allowed`, including imports of `get_signal`, `get_random_u16` and
`_raw_spin_lock`. Another 29 cases report a missing extern BTF name. The
first-failure table records 369 pointer-type rejects, 178 libbpf-open
failures, 63 invalid accesses and 46 other verifier rejects; a first failure
can precede a later import error in the same program. These are the largest
remaining admission limits of the cut, separate from the compile gain.

<a id="context-diagnostic"></a>

## Original report: `archive/experiments/u-imports/CONTEXT-DIAGNOSTIC.md`

<a id="context-diagnostic-declared-preemption-analysis--2026-10-07"></a>
# Declared preemption analysis — 2026-10-07

This is a compiler diagnostic correction, not an idiom admission or rollout.
Transitional removal remains complete at `a2df0567`; the kernel stays clean
at `e5604910b`. Native caller helpers and lock-wrapper registrations stay
removed. The end-state lock producer/context mapping remains open.

<a id="context-diagnostic-observed-defect-and-correction"></a>
## Observed defect and correction

The retained C++ `u-entry-context` analysis previously treated any external
declaration, assembly call and numeric helper call as effect-free. It could
therefore report a balanced context without examining the actual operation.
It also bypassed a compiled definition named like a stock preemption primitive.

Unresolved callees, callbacks, numeric helper IDs, nonempty assembly and
unrecognized intrinsics now leave the declared-call summary unresolved.
Recognized primitive declarations require the exact void/no-argument signature;
compiled definitions are traversed. Direct aliases resolve to their actual
compiled definitions. Empty compiler barriers and explicitly listed
debug/lifetime/memory intrinsics contribute no declared preemption calls.
The unused return-conditioned balancing analysis is removed.

The output is named `declared_preemption`, explicitly distinguishing it from
a complete hardware/source-context proof. Source counter writes, IRQ state,
CPU affinity and arbitrary machine effects are outside that summary; even a
zero delta cannot grant sleeping permission or prove a lock protocol.
The pass returns `PreservedAnalyses::all()` and never emits or balances calls.

<a id="context-diagnostic-source-diagnostics-and-host-checks"></a>
## Source diagnostics and host checks

Original bodies come from saved matching LLVM IR
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. Only these three roots
were extracted: callees remain declarations, so this is deliberately **not**
a closed component or a compilation/admission result.

| Actual configured source root | Prior declared-call summary | Corrected summary |
| --- | --- | --- |
| `_raw_spin_lock` | `delta=0 minimum=0` | Unresolved |
| `_raw_spin_unlock` | `delta=0 minimum=0` | Unresolved |
| `mutex_trylock` | Unresolved | Unresolved |

The before-pass, after-pass and verifier-only LLVM bitcode outputs are
byte-identical. All 18 controls preserve their complete normalized input IR;
nine change their diagnostic, including a direct-alias case that now resolves
its actual acquisition. Controls cover missing/opaque/transitive callees,
machine assembly, callbacks, numeric helper calls, unknown intrinsics,
malformed and defined primitive names, unequal exits, recursion and cycles,
as well as balanced, unreleased and underflowing declared calls.

The plugin builds with LLVM18.1.3 and warnings enabled. Retained ELF/program-set
and closure-entrypoint host checks pass, as does the runtime reference model's
100,000-call check. The host's `BPF_PROG_LOAD: Operation not permitted` is
retained as a host diagnostic, **not** counted as admission.

Reproduce the focused controls:

```sh
clang++-18 -O2 -Wall -Wextra -Wno-unused-parameter -fPIC -shared \
  $(llvm-config-18 --cxxflags) -std=c++17 \
  tools/componentizer/imports/entry_context.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core passes) \
  -Wl,-z,defs -o /tmp/entry-context.so
python3 tools/componentizer/imports/test_entry_context.py \
  --plugin /tmp/entry-context.so
```

<a id="context-diagnostic-measured-change"></a>
## Measured change

Two misleading real lock-body summaries become unresolved; no source instruction
changes. **New compiled/admitted/running credit: 0/0/0.** U's scoped body
totals remain **41/41/41**. M2's published headline remains **59/21,462**;
its join excludes the two inlined queue roots. General locking, allocation,
owned-reference protocols and complete-subsystem switching remain unproven.

Latest execution evidence remains
[the two queue constructors](#queue-init-closures): 1,024 identical paired
cases in separate four-vCPU KVM arms, with the source bodies inlined into the
verified driver, plus fresh exact-object canonical stock admission. No new
guest run is claimed for this read-only diagnostic correction.

Raw: `results/u-context-diagnostic-20261007.tar.gz`. Cited selected source
bitcode and before/after plugins stay in `.build/u-context-diagnostic/`;
large IR is kept out of results.
The archive has 17 byte-verified files / 26,771 payload bytes, SHA-256
`725f49427993195e679caeaa2b650e49d2466e56a4b4ce46c8e8737e990ef5f7`.
Expanded logs and three identical redundant bitcodes (27,670,644 bytes) are
removed after archive verification; their hashes remain in the report.
The deleted Python producers remain absent: 0/82.

<a id="counter-closures"></a>

## Original report: `archive/experiments/u-imports/COUNTER-CLOSURES.md`

<a id="counter-closures-complete-private-file-counter-closures--2026-10-07"></a>
# Complete private file-counter closures — 2026-10-07

**New source functions: 2 compiled / 2 admitted / 2 running.**
`__file_ref_put` and its complete direct callee `__file_ref_put_badval`,
extracted from the canonical `2d3e88d9f` Linux LTO IR, run together in the
stock verifier's checked private-fixture caller context. No source callee
is omitted, replaced or registered as a native import.

| Measurement | Result |
| --- | --- |
| Distinct source functions | 2 |
| Linked definitions / direct calls | 3 / 3 (includes fixture entry) |
| JIT subprograms / bytes | 3 / 500 |
| Verifier instructions / unchanged budget | 182 / 1,000,000 |
| Paired KVM cases / differences | 1,024 / 0 |
| Guest CPUs / exit status | 4 / 0, both BPF and native guests |
| Host contract diagnostics | 24 pass |
| External source implementations | 0 |

The C++ write analysis now handles naturally aligned 32/64-bit scalar
atomic writes, preserving the actual IR operation, memory order and result.
It selects anonymous records from the exact prototype's BTF typedef,
including `file_ref_t.refcnt.counter`. Narrow/unaligned atomics and directly
pointer-derived atomic values remain unsupported. These source footprints
grant no write permission or reference ownership.

The existing section pass drops `.smp_locks` metadata; the existing MC lifter
maps the source locked compare-and-exchange to the ordinary BPF atomic.
Its `unmapped=1` diagnostic is the retained empty acquire compiler barrier;
the final closure audit rejects all nonempty unlifted assembly. The source
volatile recovery store, success/failure branches and compiled direct call
remain. Canonical `CONFIG_BUG=n` already removed WARN from the input IR.
The canonical callee's always-false return is optimized to `void`; the
fixture matches that actual LTO ABI and reports the source's false result.
The native arm normalizes only the component ABI and instrumentation
attributes and retains the original x86 assembly.

Sixteen boundary states cover positive, maximum, saturation, released/dead
and no-reference values. Equal and unequal observed counts exercise both
CAS outcomes. Returns, counter post-state and surrounding guard words match
the separately executed original native closure on identical logical inputs.
The native oracle and BPF test bed are separate four-vCPU KVM guests; the
test bed is clean post-removal kernel `29b9b93fd`, with NET/test_run enabled,
rather than the canonical minimal image. Compiler, source IR/BTF/config,
test image, object, final IR and verifier-source identities are in raw output.

This proves **private counter behavior and checked bounded accesses**. It
does not prove ownership-producing gets/puts, leaks/double-put rejection,
destruction, RCU reuse, preemption, concurrent reclamation, shared-object
authority or all-eBPF boot. No successful CAS manufactures a verifier-owned
reference. [Reference-count design](../idioms/reference-counts.md)
keeps those outstanding obligations explicit.

Raw: `results/u-reference-closures-20261007/final/`; host diagnostics in
`results/u-reference-closures-20261007/host-contracts.log`. The earlier
fixture include failure is retained in `driver-failure/`. Large IR and
images stay in `.build/`.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot counters \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --build .build/u-reference-closures \
  --results results/u-reference-closures-20261007/final
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-reference-closures/write-contract
```

U's distinct scoped source closures move **4 -> 6 compiled, admitted and
running (+2 each)**. The four prior scalar/array/buffer pilots remain scoped
to their published caller contexts; no general idiom rollout is inferred.
M2 owns the canonical accounting join and must load this actual full object
on its pinned image before adding these two functions to its headline.

<a id="cut-authority-cpp"></a>

## Original report: `archive/experiments/u-imports/CUT-AUTHORITY-CPP.md`

<a id="cut-authority-cpp-c-cut-authority-build-2026-10-05"></a>
# C++ cut authority build (2026-10-05)

`cut_authority.cpp` replaces the C registration generator and the removed
Python field and source-fallback projections. It reads the cut splitter's
binding/function tables, M3's ownership TSV, and the matching image's BTF.
It emits a kernel `BTF_ID_FLAGS` include, a status table, a per-root C++
splitter fallback table, and per-program scalar field declaration candidates.
The fallback table is consumed by `split.cpp --denied-native-targets`; the
field table has the loader's existing per-program column format. No source or
IR text is parsed.

The same C++ tool now emits the splitter's BTF FUNC inventory directly from
the matching image (`--btf-functions`). The retained Python census runner
invokes that mode, replacing its separate C BTF-name helper. On the pinned
image it emitted 20,536 FUNC records, byte-identical to the previous helper's
output. Re-running the C++ authority step reproduced all 18 kfunc entries,
3,205 fallback edges and 307 field rows byte for byte. A re-split of cohort
root 1316 again produced a `get_random_u16` definition and marked it
`compiled_denied_kfunc`. Raw output: `results/u-cpp-import-cut-20261005/`.

The generated registration is currently installed only for the sleepable
syscall hook. For `--program-type RAW_TRACEPOINT`, the C++ cut now marks 63
BTF-eligible names `program_type_not_registered` instead of emitting a
misleading syscall include; the raw-hook include has zero entries and the
source fallback table has 3,252 edges. It still emits 307 raw-tracepoint
field candidates, which the L1 field callback can check per loaded program.
The syscall output remains byte-identical to the previous 18-entry set.

`split.cpp --native-authority-report` now consumes the C++ status table
directly. For root 1316 it compiled in `get_random_u16` and recursively
resolved unavailable source-backed imports; its closure grew from 27 to 72
definitions, leaving one native candidate and seven missing-BTF fallbacks.
That is a host cut result, not BPF codegen or verifier admission. It exposes
the cost of compiling effects for which no safe native kfunc contract exists;
the per-root `--denied-native-targets` mode remains available for measured
incremental retries. Raw split: `results/u-cpp-import-cut-20261005/cut-report/`.

The re-split now treats the report's `eligible` rows as the complete generated
native set. A compiled-in callee can expose a deeper native call that was
absent from the first split's binding table; that call must not be assumed
registered. A regression fixture checks both an unlisted second-level callee
and an explicitly eligible one. On the pinned image, root 1316 moved from
72 definitions and one native candidate to 73 definitions and zero native
candidates: `_get_random_bytes` became a source fallback. The runner accepts
`--native-authority-report` and includes its content hash in resume inputs.
Raw split: `results/u-authority-closure-20261005/`. This is a host cut result;
codegen, verifier admission and composed execution were not rerun. The latest
exact-image cut remains 891 compiled / 224 admitted, with no measured change.

The same source fallback and compiled-provider choice now applies to targets
in whole-LTO indirect-call inventories. The cut previously inspected those
targets only for missing BTF and wide ABI, so a BTF-visible target absent from
the generated kfunc set could still dispatch natively. The LLVM fixture now
checks that a denied callback target is compiled in and does not increment
the native-call counter, while an admitted provider is recorded as a compiled
export. No pinned-cohort codegen or guest load was run for this correction;
compiled, admitted and composed deltas are unmeasured.

On the pinned `f696333e3` image and the 1,031 selected cut units, the C++
generator found 1,363 distinct native import candidates. With the same
18-entry syscall-hook budget, its generated kfunc include and status table
were byte-identical to the prior C generator. The C++ source fallback table
has 3,205 root/callee edges whose BTF contract is not registered and whose
source body exists in the linked unit. A real split of root 1316 consumed that
table: `get_random_u16` changed from `native_candidate` to
`compiled_denied_kfunc` and appears as a definition in the output bitcode.
This is a host compiler result, not a verifier admission.

The field output has 307 rows for 142 selected programs, after excluding 16
programs with candidates from more than one component. Each row matches a
unique exact-image BTF struct member by name, byte offset, member type ID,
scalar size and non-bitfield status. For example, `hrtimer_reprogram` retains
`hrtimer_cpu_base.expires_next` at BTF ID 36527, offset 24, size 8. These
are M3 ownership **candidates**, not proof of exclusive ownership or a grant
until a component's loader supplies its own rows to the kernel. Pointer
fields remain excluded; the stock BTF access checker still runs.

`--field-load-dir` now emits the loader's three-column BTF ID, offset and size
files directly from the C++ authority build, with a relative `programs.tsv`
index. The directory must be empty so declarations from an earlier build
cannot be reused by accident. On the pinned image, all 307 rows matched the
review table exactly across 142 per-program files; a second write to the same
directory was rejected without changing existing declarations. The physical
field set is identical to the earlier 307-row output. M3's newer type-version
hashes changed some review rows, while BTF IDs, offsets and sizes did not.
Raw build output: `results/u-field-decls-cpp-20261005/`. The existing kernel
load API accepts this numeric format; this build step did not load a new BPF
program or change the last 891 compiled / 224 admitted result. Composed
execution remains unmeasured in the unified pipeline.

Raw build output and comparison: `results/u-audit-20261005/`. No BPF object
or image changed in this step, so the last exact-image cut remains
**891 compiled / 224 admitted**, with **165** native-permission,
**0** exclusive-map and **0** unregistered-effect first failures. The new
unified end-to-end pipeline has no completed KVM round yet; running-count
change is unmeasured, and no composed gain is claimed. Arena compatibility
provides isolation, not verification.

The field build now emits every BTF struct ID with the same exact M3 layout
version and matching scalar member. The prior one-ID condition discarded
fields when identical BTF records appeared twice. On the same matching-image
R cut table (1,031 selected units) and M3 ownership file, the before/after
candidate output is **381 / 153 programs → 423 / 160 programs**: 44 rows
added, two removed when another component candidate made one program
multi-owner. This is a candidate table, not an ownership proof or admission.
The focused four-vCPU guest consumed the C++ generated two-ID numeric file
for a test-only `task_struct.flags` declaration: undeclared load rejected
(`fd=-13`), declared load admitted (`fd=3`), and a mismatched file was
rejected before load. This probe did not attach or execute the program and
does not assert M3 ownership of `task_struct.flags`. Raw output:
`results/u-field-handoff-20261005/`. Canonical BPF codegen and admission
were not rerun; the latest exact-image cut remains **891 / 224** and the
unified composed count remains unmeasured.

The cut now handles an import that has a native address but no source body
and no permitted kfunc contract without aborting the entire split or leaving
it as a native call. It records `unavailable_native_import` for that root,
leaves its unit empty, and continues to emit other selected roots. Both
orchestrators report that first failure distinctly. The LLVM fixture built
a denied declaration and a healthy sibling in one pass; the denied root was
empty, the sibling unit was emitted, and the binding table named the denied
symbol. On the current 1,031-unit cut inventory, all 3,881 native-candidate
edges have source bodies, so this branch affects zero current roots. Raw
count: `results/u-unavailable-import-20261005/`. There was no new cohort
codegen or guest load; the latest unified checkpoint is 369 built objects,
with admitted and composed counts unmeasured.

The unified orchestrator now uses the C++ authority build as an optional
two-cut step. The first cut supplies import sites; `cut_authority.cpp` emits
the matching-image BTF registration include and admission report. A second
cut consumes that report, and the same C++ binary emits M3-owned scalar
field declarations from the final function table. The generated registration
include is a kernel build input; field files are passed to the guest loader.
The hook type is explicit, so a syscall-only registration cannot authorize
raw tracepoint imports.

On a matching-image two-root diagnostic, raw tracepoint registration had
zero eligible imports. `arch_align_stack` hit an unavailable source-less
native import and emitted no unit; `rw_verify_area` emitted and compiled one
object. Stopping traversal at the first unavailable import reduced the
discarded root's visited closure from 35,004 to 1,174 definitions without
changing that 1/2 build result. Raw:
`results/u-authorized-unified-20261005/round-short/`. This is a host build;
no guest admission or composed execution was run. The last full unified
checkpoint remains 369 built with admission and composition unmeasured;
historical exact-image cut remains 891 compiled / 224 admitted.

The cut now resolves every indirect inventory target through its ordinary
native/import decision. Previously it visited only source-backed fallback
targets, so a declaration used solely through a callback could be absent
from `bindings.tsv` and therefore from generated kfunc authority. The LLVM
fixture checks that a permitted indirect declaration is recorded as a
native candidate, while a denied source-less declaration blocks its root.
Static-call `__SCT__` trampolines remain lane I key resolutions and are not
treated as native imports; their target inventory is still visited.

On three matching-image BusyBox roots, the provisional C++ authority report
grew from **2 to 51 import candidates**. Both versions built **1/3 objects**:
`rw_verify_area` built, while `notifier_call_chain` and `filp_flush` stopped
at an unavailable source-less target after the authoritative cut. The new
first unavailable target is `arch_bpf_timed_may_goto`. Raw before/after:
`results/u-indirect-authority-20261005/{round-before,round-final}/`.
This closes a manifest omission; it does not establish a compilation or
admission gain. The latest full unified checkpoint remains 369 built, with
stock admission and composed execution unmeasured.

The unified recipe can now build `cut_authority.cpp` and its BTF model from
the same committed C++ revision as its LLVM passes. The opt-in
`--build-cut-authority --program-type RAW_TRACEPOINT|SYSCALL` arguments put
the tool path and hook type in the extraction configuration; optional
`--field-ownership` adds the C++ field output. Python only copies complete
C++ files and invokes the compiler. On the recorded full matching-image cut
bindings, this prepared binary reported **1,507 distinct imports** and zero
eligible registrations for the non-sleepable raw tracepoint hook. Its field
declaration output contained **423 rows for 160 programs** and was byte
identical to the earlier C++ result. Raw build and tables:
`results/u-authority-recipe-20261005/`; build directory
`.build/u-authority-recipe/`. This builds tables only; the latest complete
unified compiler checkpoint is now **778/1,031** objects, with stock
admission and composed execution still unmeasured.

The recipe now builds `split.cpp` from that same committed revision too.
Previously an external splitter binary could omit indirect inventory imports
that the pinned C++ authority tool would otherwise classify. On the same
three-root matching-image cohort, the paired binaries were byte-identical to
the separately tested ones, the authority and field tables matched byte for
byte, and the result remained **51 candidates / 1 of 3 objects built**.
`notifier_call_chain` and `filp_flush` still stop at an unavailable source-less
target. Raw: `results/u-authority-paired-20261005/`. This is a host compiler
check; no stock-verifier admission or composed execution was measured.

Kernel `aa8878771` now accepts the C++ kfunc include as the
`EBPFOS_CUT_IMPORTS_INCLUDE` Kbuild input to its one syscall-hook set. The
checked-in include remains the default. Using the reused U kernel build's
`vmlinux` BTF and the recorded full cut bindings, C++ emitted 80 typed kfunc
entries; both default and generated `imports-generated.o` builds passed.
Kbuild's saved command lists the generated file as an input dependency. Raw
include, report, build logs and command:
`results/u-kernel-authority-20261005/`. The object build does not establish
that a full kernel linked, booted, or admitted any new BPF program; the
latest full unified compiler checkpoint remains 776/1,031 with stock
admission and composed execution unmeasured.

The slot-form recipe now rejects `--program-type SYSCALL` when generating
authority for a `RAW_TRACEPOINT` slot entry. Without this check the recipe
overwrote the entry hook's program type and could select the syscall-only
kfunc set for a raw tracepoint program. The mismatch failed before any build
directory was created; raw diagnostic:
`results/u-hook-authority-20261005/reject.log`. The latest full slot-form
checkpoint remains **60/1,031 compiler candidates** with stock admission and
composition unmeasured; this recipe correction has no measured count change.

BTF type ID zero denotes a void function result. The C++ classifier now
continues through the ordinary argument checks for such imports, then keeps
effect-unknown void calls out of the generated kfunc set. On the pinned 1,507
imports, this resolves the old 728 `unsupported_return` first reasons into
590 mutable-pointer effects, 113 void results needing effect semantics, 12
unsized pointers, two foreign pointers and one unsupported argument; ten
aggregate returns remain unsupported. The generated 80-entry syscall include
is byte-identical to the prior one, and the raw-tracepoint include still has
zero registrations. Thus this improves the decision table without asserting
that BTF alone can safely register lock, release, scheduling or IRQ effects.
Raw reports: `results/u-void-authority-20261005/`. The latest full validated
slot-form cohort remains **60/1,031 compiler candidates**, with admitted and
composed counts unmeasured; compiled/admitted/composed movement from this
classifier change is **0 / unmeasured / unmeasured**.

The generated 80-entry syscall include was also linked into the reused U
kernel build and booted in a four-vCPU KVM guest. A load-only BPF object
calls `get_random_u64`, a name present in the C++ generated include. The
stock verifier rejected the ordinary sleepable syscall program with
`calling kernel function get_random_u64 is not allowed` (`-EACCES`) and
admitted the identical object with `BPF_F_EBPFOS_COMPONENT` (load result
zero). The guest rebooted cleanly. This confirms that the generated BTF ID
registration reached the running kernel and remained scoped to component
programs; it does not show execution of the kfunc, a BusyBox component, or
composition. Raw link and boot logs:
`results/u-void-authority-20261005/{kernel-link.log,bzimage-build.log}`;
raw guest and image hash: `results/u-generated-kfunc-final-20261005/`.
The latest unified cohort still has **60/1,031 compiler candidates**;
compiled/admitted/composed movement for that cohort is **0 / unmeasured /
unmeasured**.

The cut's indirect inventory now excludes a function address used only as an
integer call encoding, as well as addresses retained only in `.discard.*`,
`llvm.used` or `llvm.compiler.used`. These references cannot supply a C
function pointer to an indirect call; ordinary pointer tables, callback
arguments and static-call keys remain candidates. A host fixture checks all
three excluded paths while its direct, indirect and static callback
differentials still pass.

On the pinned image, `arch_bpf_timed_may_goto` was used only as a 32-bit BPF
call offset, and `blake2s_update` was retained only by discard/compiler
metadata. The largest open-call signature inventory fell from 1,367 to 807
functions. A full two-cut extraction and BPF codegen rerun of all 1,031
BusyBox roots removed the spurious `arch_bpf_timed_may_goto` bindings but
still built **13/1,031** objects, the same as the current authority-cut
baseline. The first unavailable import shifted to the genuine assembly call
`write_ibpb` in 839 roots; two first stop at `asm_load_gs_index` and two at
`blake2s_compress_avx512`. The stock verifier and composed workload were not
run, so their changes are unmeasured. Raw cut, fixture and build:
`results/u-callback-cut-20261005/`; baseline:
`results/m2-unified-validated-slot-20261005/current-slot/`.

<a id="cut-kfunc-registration"></a>

## Original report: `archive/experiments/u-imports/CUT-KFUNC-REGISTRATION.md`

<a id="cut-kfunc-registration-generated-cut-import-kfunc-set-2026-10-04"></a>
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

<a id="denied-targets"></a>

## Original report: `archive/experiments/u-imports/DENIED-TARGETS.md`

<a id="denied-targets-per-root-source-fallback-for-denied-native-imports-2026-10-04"></a>
# Per-root source fallback for denied native imports (2026-10-04)

The exact-image generated kfunc set remains bounded by the kernel's existing
256-ID syscall hook capacity. In the preceding selected cut, 105 first
failures were denied native calls. The generated report classifies 45 of
their signatures as unsupported returns, 38 as mutable pointers needing
an effect contract, 17 as pointer returns needing lifetime metadata, four
as foreign pointers, and one missing from that split manifest. None was a
first-failure BTF ID or program-type mismatch; none could be made safe by
raising a limit. The matching BTF has pointer tags but no declaration tags
for ownership. Registering void functions merely from their prototype
would expose context-sensitive functions such as `__schedule` and `do_exit`
without their preconditions, so that rule was not landed.

The cut splitter now accepts a per-root `id, callee` table for the existing
source-body fallback. `denied_frontier.py` generates exact symbol targets
from each root's guest denial and the pinned linked-IR inventory; a later
round retains that root's earlier targets while adding its newly exposed
import. The source body is compiled into the caller, and the stock verifier
checks the combined program. `select_provider.py` keeps the previous
object unless the retry is admitted or newly compiles. No verifier rule,
registration limit, or kernel source changed.

| Pinned 1,031-function cut | Retry roots | Retry BPF | Retry admitted | Selected BPF | Selected admitted | Native permission | Exclusive map | KOperation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior | - | - | - | 872 | 205 | 105 | 0 | 0 |
| First feedback round | 105 | 58 | 12 | 872 | 217 | 93 | 0 | 0 |
| Second feedback round, focused | 22 | 15 | 4 | 872 | 221 | — | — | — |
| Third feedback round, focused | 7 | 6 | 1 | 872 | 222 | — | — | — |
| Fourth feedback round, focused | 3 | 3 | 1 | 872 | 223 | — | — | — |
| Final full reload | — | — | — | **872** | **223** | **87** | **0** | **0** |

The first and final selected rounds each completed all nine four-vCPU KVM
batches with exit 0 and matching case markers. The intermediate selected
counts use focused four-vCPU KVM admission of changed objects; the final
row reloaded all 872 compiled objects. Each feedback round adds the denied
source callee to that root's earlier targets.
The fourth round's two remaining candidates stop at unsupported struct
return ABI and read-only pointer access, with no new denied native callee.
The final 223 admitted objects contain 1,077 static native dispatch sites,
versus 902 in the prior 205 admitted objects. These are sites, not observed
workload calls or runtime `D_L`. The final 649 rejected loads include 120
static-map linkage, 112 missing extern BTF, 108 invalid map FD, and 87 native
kfunc permission first barriers.

Raw compiler coverage, binding tables, full and focused guest logs:
`results/u-denied-targets-20261004/`. Guest kernel SHA-256 is
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`;
loader libbpf SHA-256 is
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
The latest separate composed BusyBox route remains 23 substituted / 20
exercised; no composed rerun or runtime `D_L` measurement was made here.
Synthetic-entry admission is not live execution. Arena compatibility
provides isolation, not verification.

<a id="field-access-load"></a>

## Original report: `archive/experiments/u-imports/FIELD-ACCESS-LOAD.md`

<a id="field-access-load-per-program-field-declarations-2026-10-05"></a>
# Per-program field declarations (2026-10-05)

Kernel `e07ffd605` accepts an administrator-supplied field declaration on
`BPF_PROG_LOAD` for a syscall component program. The standard syscall
program-type `btf_struct_access` callback matches the program's exact BTF
type ID, offset and size. The upstream BTF walker still checks member bounds
and scalar type. Read-only, untrusted and nullable pointers are refused, as
are pointer-valued destination fields. The declarations are scoped to one
loaded program, capped at one page of rows, and freed with that program.
libbpf and the guest loader pass an optional per-program table before load.
Loads without a table retain their previous behavior.

`program_fields.py` projects M3's exact writer and source candidates onto the
cut programs. `rebase_program_fields.py` requires the **whole BTF layout
version** to match the target image before changing a type ID. Of 315 input
rows, 286 rows for 134 programs matched a unique layout on the tested image;
29 were excluded, mostly because the target BTF has duplicate matching
struct layouts. `hrtimer_reprogram`'s `expires_next` declaration moved from
BTF ID 36527 to 36356 at byte offset 24, size 8. M3 calls these ownership
**candidates**: the table does not prove exclusivity, alias safety or
synchronization. The trusted runtime must decide which candidate rights a
component may actually receive.

In a focused four-vCPU KVM load of `hrtimer_reprogram`, the control verifier
stopped at the write to `hrtimer_cpu_base +24`. With its declaration it
accepted that scalar write and stopped at the next store, a pointer at `+32`.
That pointer field is not declared because the stock BTF write callback does
not verify the type or lifetime of the stored pointer. Both focused loads
were rejected; the field rule did not bypass the pointer check.
The focused comparison was repeated after kernel commit `e07ffd605` using
image SHA-256
`622580566d8a36a3c69cd1f1ba06ed988808a7ca7a0509ae01f84d3303067f8d`;
the same verifier steps and rejections occurred. Its source object was the
retained normalized copy from the paired run after shared result cleanup
removed the older source-object directory.

The full paired diagnostic used the same 891 frozen objects, image SHA-256
`f94eb07b846d520a4f6a9b7ea5ea32d62c872357bf6387dde63701439e865302`,
and libbpf archive SHA-256
`cf4768108f7a440587048318311841cf9341b24276d387ba2c9e2284aa60d09b`.
All nine four-vCPU guests in each arm completed with QEMU exit code zero.

| Frozen cut objects on paired image | Compiled | Stock admitted | Native permission | Exclusive map | KOperation permission |
| --- | ---: | ---: | ---: | ---: | ---: |
| No field declarations | 891 | 222 | 158 | 0 | 20 |
| Generated scalar declarations | 891 | 222 | 159 | 0 | 20 |

The admitted IDs are identical. Three first diagnostic strings changed: the
`hrtimer_reprogram` verifier advanced to the pointer store; two unrelated
cases had different console or libbpf diagnostic completeness. The native
permission difference of one is one of those later surfaced diagnostics,
not a newly denied call caused by the declaration.

This rebuilt image has different BTF numeric IDs from the pinned image.
**127** frozen objects encode a stale kfunc ID; none of those was admitted,
and 20 expose it as their first KOperation permission failure. The paired
run measures the declaration effect but is not an exact-image canonical set
result. The latest exact-image result remains **891 compiled / 224 admitted**,
with **165** native permission, **0** exclusive-map, and **0** unregistered
KOperation first failures. The declaration moved the paired result by
**0 compiled / 0 admitted**. The latest separate composition remains
26 substituted / 23 exercised; it was not rerun. Synthetic-entry admission
is not live execution; arena compatibility provides isolation, not
verification. Raw guest logs, decision tables and hashes are under
`results/u-field-access-20261005/`.

<a id="field-declarations"></a>

## Original report: `archive/experiments/u-imports/FIELD-DECLARATIONS.md`

<a id="field-declarations-m3-field-declaration-inputs-2026-10-04"></a>
# M3 field declaration inputs (2026-10-04)

`field_declaration.py` joins M3's field-level `field-ownership.tsv`, its
versioned manifest and the matching image's raw BTF. It emits **3,325**
syscall-program scalar field candidates
with the component, exact BTF type ID and layout version, field name, byte
offset, byte size and writer source. It omits ambiguous field owners,
pointer or aggregate fields, bitfields, duplicate names, mismatched offsets,
and fields without one writer source. The exact-image table and generation
output are in `results/u-owned-fields-20261004/`. Its exclusion test passed.

The earlier whole-struct filter produced 2,490 rows. M3's field-level table
adds 884 rows and removes 49 that its
exact field evidence does not support. The `hrtimer_cpu_base.expires_next`
candidate remains at BTF ID 36527, offset 24, size 8. The generated rows
are declaration **inputs**, not a grant: M3 labels single-source matches as
candidates and cannot prove exclusive ownership, aliasing or lifetime.

`program_fields.py` now projects those rows onto compiled cut functions by
an exact writer-function and source match. It excludes a function if its
candidate fields name more than one component. On the committed M3 snapshot
and frozen cut cohort, it emits **315 field rows for 140 compiled programs**;
**14** multi-component programs are excluded, and **26** of the 140 programs
already pass the stock verifier for unrelated reasons. The `hrtimer_reprogram`
row maps to program 6355 and the same `expires_next` BTF layout. Raw inputs
and output: `results/u-owned-fields-20261004/`.

The selected 1,031-function cut still has **891 compiled / 224 admitted**
synthetic entries on the matching image. Its latest first-failure table has
26 read-only cases: 16 say `only read is supported` at a BTF pointer and ten
stop at another read-only memory form. Of the 16 BTF writes, only
`hrtimer_reprogram` clearly matches a scalar field of an M3 single-source
candidate: `hrtimer_cpu_base.expires_next`, BTF ID 36527, offset 24, size 8.
Several other first writes target `task_struct`, which M3 marks
shared/unresolved. Therefore no admission change is claimed from the
declaration input alone.

Previously the stock `btf_struct_access` callback received a verifier log,
BTF pointer state, offset and size, without a program or component. The
current component descriptor is sealed **after** BPF program load, too late
for verification. A union of all candidate fields would grant every syscall
component the other components' fields. The generated rows are therefore
not installed as write authority. Exact per-component binding at load time
must be resolved before enabling this declaration; M3's ownership is itself
candidate evidence, not a proof of exclusivity or lifetime. The standard
verifier's type, offset and size checks remain unchanged.

Kernel commit `953b1ab38` passes the loading `bpf_prog` to the standard
`btf_struct_access` program-type callback. It preserves the existing
sched-ext callback and all current write decisions. The canonical config's
`kernel/bpf/verifier.o` compiled; raw output is in
`results/u-field-hook-20261005/verifier-build.log`. That config disables
sched-ext, so its callback was updated by signature inspection but was not
compiled in this variant. No field-write grant or syscall callback is
installed yet, and no admission gain is claimed for this plumbing step.

The unchanged cut objects and registration image were rerun in nine
four-vCPU KVM batches: **891 compiled / 224 admitted**, **165** native
permission first failures, **0** exclusive-map failures, and **0**
unregistered KOperation failures. Case 14092's console log spliced an RCU
stall into both its `PROGRAM PASS` and case-return lines, initially making
the parser count 223. Its intact `LOAD_RESULT 0` and a focused one-case
guest retry both show admission; the parser now uses that load result when
the human-readable lines are torn. The corrected rerun has exactly the same
admitted IDs as the prior complete run. Raw evidence and hashes:
`results/u-program-fields-20261005/`; prior run:
`results/u-global-data-probe-20261004/full891/`.

This step changes declaration inputs and admission parsing only. Its
accepted-function delta is **0 compiled / 0 admitted**; no program received
field-write permission. The latest separate composed route is 26 substituted
and 23 exercised; composition was not rerun.

<a id="file-mode-closures"></a>

## Original report: `archive/experiments/u-imports/FILE-MODE-CLOSURES.md`

<a id="file-mode-closures-private-file-mode-closures--2026-10-07"></a>
# Private file-mode closures — 2026-10-07

Three original configured Linux bodies compile together, pass the stock
verifier and run in a private compiled caller context. Each has a complete
singleton source closure; the generic-file-open checks in `shmem_file_open`
were already inlined by the original LTO build and remain intact.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `nonseekable_open` | 1 | 1 | 1 |
| `stream_open` | 1 | 1 | 1 |
| `shmem_file_open` | 1 | 1 | 1 |

The existing private-write design keeps the original four-byte stores to
`file.f_mode` (offset 4), masks, branches and prototypes. The write report
contains three exact source records. It grants no shared write permission,
lock state, lifetime or ownership. Static subprogram verification follows
the compiled fixture's real writable allocation.

The C++ fixture declaration builder now selects read-only pointer argument
layouts from their exact source BTF prototypes too. Previously only write
arguments selected a layout, so the read-only inode fell back to an ambiguous
tag name. Arguments unused by the IR do not select or conflict with an
accessed layout; actually used read/write parameters with different layouts
still fail. Typedef chains retain their exact source identity. This changes
fixture declarations only: no read, store, branch, pointer or executable
instruction is replaced. It introduces no native argument-access helper.

The compiled driver constructs private source-layout objects: a 504-byte
inode and 168-byte file, with size/offset assertions. It applies all three
source exports in two orders. Sixteen initial mode patterns, eight nonnegative
inode sizes, presence/absence of `O_LARGEFILE` and two guard patterns yield
**1,024 paired cases with zero differences** in separate native/eBPF
four-vCPU KVM guests. Native execution independently checks the expected
mode after every operation and the original `-EOVERFLOW` return. In particular,
the source `FMODE_CAN_ODIRECT` store still occurs on that failure path.
File flags, position, inode size, every other object byte and surrounding
guards remain unchanged. Nonzero file positions and arbitrary mode patterns
are source behavior diagnostics, not valid live stream-file construction.

The exact object also passes fresh stock admission in the canonical
four-vCPU guest: **7,467 analyzed instructions**, unchanged **1,000,000**
limit; max states 4 / total 137 / peak 130. Actual loaded kernel BTF records
all three original bodies and the driver: **four JIT subprograms, 1,036
JIT bytes**. No external source implementation or native import is present.
The loader's `functions=2` denotes operation orders, not source bodies.

Source/config/saved raw BTF are canonical Linux `2d3e88d9f` / LLVM18.1.3.
Paired execution uses separately identified `e5604910b` with NET/test-run;
canonical admission uses its original NET=n image. The overwritten canonical
ELF is not used. Kernel remains clean; verifier semantics and limits unchanged.

All **68 host write-contract controls** pass (62 existing plus six fixture
layout controls). These exercise exact read-only layout selection, unused
parameter exclusion, typedefs, conflicting read/read and read/write layouts,
and ambiguous unknown prototypes. Replaying the prior inode analysis produces
byte-identical closure bitcode and declarations. ELF/entrypoint checks,
the 100,000-call runtime reference model and **164 current M2 host tests** pass.
Initial ambiguous-name and unused-parameter conflicts are retained in raw
output. Removed Python producer presence remains **0/82**.

Distinct U pilots move **23→26 compiled/admitted/running (+3 each)**.
The latest independently committed M2 headline is **40/21,462**; these three
bodies await its independent join. `shmem_file_open` has eight events in the
historical BusyBox trace; that does not prove its live workload calling context.
Full subsystem/switching admissions remain zero, all-eBPF boot untested.
Shared authority, locking, ownership and file lifecycle remain open. Twelve
foreign dirty transitional performance recipes are preserved under the shared
git rule; this pilot does not complete their removal.

Raw: `results/u-file-mode-closures-20261007.tar.gz`, with commands, identities,
write sets, actual admitted BTF membership, canonical verifier output, both
execution logs, initial failures and host controls. Large IR/objects stay in
`.build/u-file-mode-closures/`; existing kernel images are reused.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --pilot filemodes --build .build/u-file-mode-closures \
  --results results/u-file-mode-closures-20261007/final
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-file-mode-closures/write-contract
```

<a id="final-cut-authority"></a>

## Original report: `archive/experiments/u-imports/FINAL-CUT-AUTHORITY.md`

<a id="final-cut-authority-final-cut-native-registration-2026-10-05"></a>
# Final-cut native registration (2026-10-05)

`runtime/unified_cohort.py` now invokes the C++ BTF authority tool once for
the provisional cut and again after source fallbacks and compiled-provider
bindings. The second invocation emits the include consumed by Kbuild. On the
frozen c775 1,009-function cohort, the provisional table had 27 names; the
final cut had 27 import sites referring to exactly three names:
`__accumulate_pelt_segments`, `delta_to_ns_safe`, and `name_to_int`. The
recompiled image registered those three through the standard TRACING kfunc
set. Its exact-image BTF generated the same include byte for byte. The image
SHA-256 is `0bca95de4dd6877923b6d3f1956565f65db5cd13c91ff94a4b154555f6f24d11`.

| c775 cut / image | Compiled | Stock admitted | Running composed | First native permission | First typed offset | Distinct-kfunc limit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R broad cut, 27 registrations | 747 | 19 | 16 | 322 | 49 | 5 |
| U authority-filtered cut, 27 registrations | 145 | 22 | 18 | 0 | 22 | 0 |
| U authority-filtered cut, final 3 registrations | 145 | 22 | 19 | 0 | 22 | 0 |

Both filtered runs used the same source cohort and C++ compiler recipe. The
admitted function set is identical. `kernfs_active` was bound but uncalled in
the first run and exercised in the second; the extra running function is an
observed workload difference, not a registration gain. Lane I's native VAR
metadata linker change also entered the new image, moving four missing-VAR
ELF failures to later diagnostics without admitting them. The broad cut and
filtered cut compile different units: 824 filtered roots stop at unavailable
native imports before codegen. Thus the 322-to-zero permission comparison
does **not** mean 322 new functions passed the verifier.

The 322 broad-cut permission failures classify against the C++ BTF report as
220 mutable-pointer effects, 64 pointer-result lifetimes, 11 pointers without
verifier-visible size/type, 10 unavailable for non-sleeping tracing, eight
void effects, seven foreign pointers and two unsupported arguments. BTF
prototypes alone cannot supply the missing effect or lifetime rules. The
remaining 22 filtered typed-offset failures include embedded-container
reads, negative offsets, variable indexing and anonymous-record call checks.
The earlier broad 49-to-filtered 22 change mostly moves roots to extraction;
it is not a verifier fix. A focused `name_to_int` inlining probe stayed
rejected at the same anonymous-record call check.

Direct stock feedback found 22 admitted providers and three exact
compiled-export target edges. A focused C++ recut built all three affected
roots; two were admitted and one retained its existing write rejection.
Their BPF object hashes were unchanged from the source-fallback cut, so this
round did not reduce native calls or change admission. None of the five
broad-cut distinct-kfunc-limit roots has an admitted-provider edge in the
recorded target table; the verifier limit was left unchanged.

The final image and the preceding filtered run completed four-vCPU KVM
loading and composed BusyBox execution with identical native-control output
and no first divergence. Raw output: `results/u-c775-final-round-20261005.tar.gz`,
`results/u-c775-retain-round-20261005.tar.gz`,
`results/u-provider-c775-20261005.tar.gz`, and
`results/u-inline-trial-20261005.tar.gz`. R's broad reference is
`results/r-unified-c775-20261005.tar.gz`. The final archive includes both
the generated include and full binding manifest; images and IR remain out
of `results/`.

<a id="global-load-closures"></a>

## Original report: `archive/experiments/u-imports/GLOBAL-LOAD-CLOSURES.md`

<a id="global-load-closures-private-load-accounting-closure--2026-10-07"></a>
# Private load-accounting closure — 2026-10-07

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `do_timer` | 1 | 1 | 1 | 1 |
| `calc_global_load` | 1 | 1 | 1 | 1 |

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 closure keeps its
direct `do_timer` → `calc_global_load` edge. Actual loaded BTF records both
source bodies and the compiled fixture driver. No unresolved call, inline
assembly or undefined object symbol remains. `calc_global_load` appears in
the historical BusyBox trace (five events); `do_timer` is a configured image
function outside that trace. This adds two configured-source proofs and one
historically executed-source proof, not an all-eBPF BusyBox execution.

<a id="global-load-closures-compiler-form"></a>
## Compiler form

The C++ write analysis now describes writes to a defined source global using
its unique matching-image BTF `VAR`. Its LLVM storage must structurally match
the complete BTF layout. Every write must cover complete scalar leaves at a
statically established offset. Original addresses, widths, volatility,
atomics and ordering remain unchanged. The new metadata carries the actual
global's identity separately from argument fields; it grants no permission.
Missing or ambiguous BTF, external/thread-local/externally initialized
storage, incompatible layouts, dynamic extents and partial scalar writes
remain refused. Pointer publication and union writes remain unsupported.

This source closure writes five eight-byte leaves: `avenrun[0..2]`, volatile
`calc_load_update`, and `jiffies_64`. The C++ component linker retains the
actual initializers of those objects and `calc_load_tasks`. No source
definition or load-average algorithm is reconstructed by the fixture.

The original linked IR has a declaration for linker-defined `jiffies`, which
the saved map places at the same address as `jiffies_64`. The linker's optional
`--data-symbols` rule resolves only a required data declaration to exactly one
initialized definition at that same nonzero address, with an identical LLVM
storage shape and address space. Ambiguous or incompatible storage fails;
different addresses stay unresolved. Address equality is a build-time
witness: no native address, object import, function binding or runtime lookup
enters the output. Both source clock names use one compiled data definition.
No per-function spelling case is present in either compiler rule.

The [design](2026-10-10-kernel-writes-before-typed-control.md#defined-source-globals-pilot-design)
preceded the pilot. The driver owns an isolated instance of all four source
globals, initializes its test inputs directly, calls both original exports
in each order, and records the complete final 48-byte state plus two
intermediate words. It checks that the clock increment and read-only active
counter are preserved. Answer copies are observations, not source-object
copy-in or staged writeback. L1 adds no operation for this private subset.

<a id="global-load-closures-measured-result"></a>
## Measured result

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. Both source exports run on every case. Each call order
has 192 zero-update, 264 one-update and 56 two-update cases. There are 256
unsigned clock-wrap cases and 224 negative-active-count cases. Initial load
estimates include zero, large values and all-one words; comparisons retain
the full unsigned values rather than hashes.

The exact object also passes fresh stock admission in the canonical
four-vCPU NET=n image: **430 analyzed instructions**, unchanged
**1,000,000 limit**, max states per instruction 2 / total 28 / peak 28;
**three JIT subprograms, 816 JIT bytes**. Execution uses the separately
identified `e5604910b` NET/test-run bed. Source IR, saved raw BTF, config,
symbol map and image identities are recorded; the overwritten canonical
ELF is not used. There is no kernel change or native substitution.

All **76 prior write controls**, **11 global-write controls**, **seven data
alias controls**, the existing compiled caller-context/codegen controls and
**197 M2 working-checkout host tests** pass. The global controls also compare
the original store/atomic instructions before and after contract generation.
Same-size different storage shapes, partial writes and ambiguous aliases are
explicit negative controls. Removed Python product generators remain absent
(0/82); Python only orchestrates the tools and records their reports.

U's distinct source contributions move **33→35 compiled/admitted/running
(+2 each)**, private writers/consumers **29→31**. M2's latest published set is
**53/21,462** (`b0f05cf6`), including the preceding VMA writer; these two new
bodies await its independent join. General shared field authority, scheduler
locking, timer interrupt context, SMP synchronization, ownership transfer,
switching and all-eBPF boot remain unproven. Complete subsystem/switching
admissions stay zero. General locking/allocation/owned-reference pilots stay
at zero; this private global-data result does not claim those idioms.

Raw: `results/u-global-write-closures-20261007.tar.gz`, **65 byte-verified
files, 410,967 payload bytes**, SHA-256
`1921fb0bd57c171c0b9c6858997bebb2bc4ef108e9faf46affc5b5effa269092`.
Cited source/final IR,
object, source-BTF fixture declaration, linker and executable test artifacts
remain under `.build/u-global-write-closures/`; redundant intermediate and
inspection outputs (231,692,590 bytes) are deleted after recording their
hashes and fully verifying the archive. Expanded raw results are also removed.
Object SHA-256:
`1a52c74196ad2ed2e17761b8781653585b7036063124ee0c88d99d4dce0b761a`.
Final IR SHA-256:
`362cf2a6d24687f8e22b3e5931ee51f6fc7e8d3da1841c67df78537f7748341e`.

<a id="global-load-closures-reproduce"></a>
## Reproduce

```sh
mkdir -p .build/u-global-write-closures
tools/componentizer/component_link/build.sh .build/u-global-write-closures/component-link
python3 archive/experiments/u-imports/run-write-closures.py --pilot globalload \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-global-write-closures \
  --results results/u-global-write-closures-20261007
python3 tools/componentizer/idioms/test_global_write_contract.py \
  --tool .build/u-global-write-closures/write-contract
python3 tools/componentizer/component_link/test-data-aliases.py \
  --tool .build/u-global-write-closures/component-link
```

<a id="hchacha-closures"></a>

## Original report: `archive/experiments/u-imports/HCHACHA-CLOSURES.md`

<a id="hchacha-closures-integer-buffer-write-closure--2026-10-07"></a>
# Integer-buffer write closure — 2026-10-07

The retained code audit found no further native-route implementation in
`tools/`, `runtime/` or `kernel/kernel/ebpfos/`. Prior removal/build/regression
evidence is in the [removal record](2026-10-06-transitional-removal.md).
No native caller argument helper is introduced.

The generic C++ source-write analysis now records byte footprints for buffers
of any BTF integer element type, rather than requiring one-byte elements.
This supplies no pointer trust, enclosing allocation or write permission.
Stores/copies and their widths, addresses, alignment and ordering remain
unchanged; stock caller-context verification proves the actual accesses.
Void, pointer-element and record buffers receive no integer-buffer rule.

The previous tool stops on the original `hchacha_block_generic` at
`write is not an exact scalar BTF field` (`baseline.log`). After the rule,
the complete original closure compiles, links, passes the stock verifier and
runs, without unresolved external or indirect source calls.

| Source closure | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `chacha_permute` | 1 | 1 | 1 |
| `hchacha_block_generic` → `chacha_permute` | 2 | 2 | 2 |
| Distinct source bodies in this pilot | 2 | 2 | 2 |

One compiled fixture calls both source functions as private subprograms. The
write report records 16 state-word stores, two 16-byte output copies at offsets
0 and 16, and the 64-byte local copy and scrub. The original memory-clobber
barrier remains. The fixture supplies aligned private state and integer/byte
output storage, with surrounding guards; no live native object is used.

Separate real four-vCPU KVM guests run the BPF closure and original source
compiled natively: **1,024 paired cases, zero differences**. Compare all
16 state words, all 64 output bytes (including the unchanged tail beyond
HChaCha's 32-byte output), and guards. Inputs cover rounds 8/12/20, zero/varied
words and high/wrapping counter values. Stock admission processes 13,118
instructions under the unchanged 1,000,000 limit; actual JIT output has three
subprograms and 2,299 bytes.

The exact object is freshly loaded in canonical `2d3e88d9f` four-vCPU KVM.
`verified-bodies.json` reports the fixture, `chacha_permute` and
`hchacha_block_generic` together in one admitted program. Canonical test-run
is unavailable, so execution evidence uses the explicitly separate
post-removal `e5604910b` test bed. Source IR/BTF is canonical Linux 7.1.8,
LLVM 18.1.3. Exact image/compiler/source/object identities are recorded.

All 31 host contract cases pass, including integer-element writes, gaps,
fixed memory extents, negative/unknown extents, void-buffer refusal and the
existing atomic/record checks. The earlier ChaCha buffer pair is rerun with
the changed shared fixture: **2 compiled / 2 admitted / 2 running**, all
1,024 cases identical.

U's distinct source pilots move **6→7 compiled, admitted and running (+1
each)**; `chacha_permute` was already counted. The latest published M2
headline remains **13/21,462** before its independent evidence join.
General ownership, shared-field authority, concurrent synchronization,
switching and all-eBPF boot remain unproven.

Raw: `results/u-hchacha-closures-20261007.tar.gz`: `final/` (closure audit,
identities, both serial logs and verifier output), `canonical-admission/`
(fresh canonical load and exact object), `buffers-regression/`,
`host-contracts.log`, `baseline.log` and `artifact.tar.gz`. Large IR and
images stay in `.build/`; the small exact object is retained for replay.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot hchacha \
  --build .build/u-hchacha-closures \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --results results/u-hchacha-closures-20261007/repeat
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-hchacha-closures/write-contract
```

<a id="inode-count-closures"></a>

## Original report: `archive/experiments/u-imports/INODE-COUNT-CLOSURES.md`

<a id="inode-count-closures-private-inode-byte-accounting--2026-10-07"></a>
# Private inode byte accounting — 2026-10-07

Three original Linux `2d3e88d9f` / LLVM18.1.3 bodies compile, pass the stock
verifier and run in a private compiled caller context. Each body has a closed
singleton source closure; all three are linked and admitted together.

| Original source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `inode_set_bytes` | 1 | 1 | 1 |
| `__inode_add_bytes` | 1 | 1 | 1 |
| `__inode_sub_bytes` | 1 | 1 | 1 |

The existing C++ write analysis records nine source write sites, covering
exactly `inode.i_blocks` (eight bytes at offset 112) and `inode.i_bytes` (two
bytes at offset 108). Source stores, arithmetic shifts, carry/borrow branches
and original prototypes are retained. No compiler rule or kernel change is
needed. The declarations describe the source footprint; they grant no shared
write authority. Static subprogram checking preserves the actual caller's
writable allocation facts.

The fixture owns an unpublished, ordinary 504-byte source-layout inode.
The original `inode_set_bytes` export constructs its accounting fields;
the test then adds and subtracts, or subtracts and adds, through the original
source exports. BTF-generated fixture declarations include size and offset
assertions. No live native inode is supplied, copied, replaced or routed.

Separate four-vCPU native and eBPF KVM guests match **1,024 paired cases,
zero differences**. Sixty-four initial/delta combinations are repeated with
eight guard patterns per operation order. Inputs include zero, 511, 512, 513,
1,023, 65,535, 1 MiB and the signed 64-bit maximum, as appropriate. The native
arm independently checks the full block count and remainder after the first
operation, and both fields must return to their initial values after the
inverse operation. Every other inode byte and both surrounding guards remain
unchanged. Counter underflow tests the original unsigned block encoding;
it does not describe a valid live filesystem accounting state.

Fresh stock admission of the exact same object in the **canonical** four-vCPU
guest reports **6,690 analyzed instructions**, unchanged **1,000,000** budget,
max states 4 / total 118 / peak 113. Loaded kernel BTF records all three source bodies
and the driver: **four JIT subprograms, 721 JIT bytes**. The loader's
`functions=2` denotes fixture operation orders, not source-body count.
Differential execution uses the separately identified `e5604910b` test bed
with NET/test-run support. Saved canonical raw BTF is used; the overwritten
canonical ELF is not an input.

Limits: this is private integer-field accounting, with sequential fixture
invocations. Source locking prerequisites for a shared inode, concurrent
observation, inode allocation/lifetime and ownership transfer remain open.
`inode_get_bytes` is not selected or credited: its full closure includes spin
locking, preemption and contention code. No callee is omitted from the three
tested bodies. [Write design](../idioms/kernel-writes.md).

ELF/program-set and closure-entrypoint checks, the runtime reference-model
host tests and **154** current M2 host tests pass. All 16 recorded source/tool/
object identities match. Retired product Python producers remain 0/82;
the core removal audit finds no new binding/substitution mechanism. Twelve
foreign dirty performance recipes remain preserved under AGENTS.md.

U's distinct source pilots move **20→23 compiled/admitted/running (+3 each)**.
None of these three bodies is in the 1,012-function BusyBox trace. M2's latest
independently published headline remains **32/21,462**, pending this evidence
join; complete-subsystem/switching admissions remain zero, all-eBPF boot
untested. This is an idiom pilot, with no broad rollout.

Raw: `results/u-inode-count-closures-20261007.tar.gz`: source-write and closure
audits, admitted BTF membership, separate-oracle cases, full serial/verifier
logs and identities. Large IR/objects remain in `.build/u-inode-count-closures/`.
The existing kernel build is reused; unused candidate extraction artifacts
are deleted.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot inodecounts \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-inode-count-closures \
  --results results/u-inode-count-closures-20261007/repeat
```

<a id="key-erasure-closures"></a>

## Original report: `archive/experiments/u-imports/KEY-ERASURE-CLOSURES.md`

<a id="key-erasure-closures-original-key-erasure-closure--2026-10-07"></a>
# Original key-erasure closure — 2026-10-07

**Three compiled / three stock-admitted / three running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.
An independent scalar ChaCha20 reviewer checks all **40,960 output words**.

`crng_fast_key_erasure` calls the original compiled `chacha_block_generic` →
`chacha_permute`. M2 lists this as a one-body field/global-write deficit:
the two ChaCha bodies repeat prior proofs, but their admission is now measured
in this complete caller closure. All three source bodies have actual loaded
FUNC BTF records. No external source implementation remains.

<a id="key-erasure-closures-generic-compiler-form-and-soundness"></a>
## Generic compiler form and soundness

The configured LTO body has three formals: the key is already specialized to
`base_crng`. Its original debug prototype has four parameters, and saved BTF
omits this function's FUNC record. The old saved C++ producer refuses this
same extracted/expanded source with `write has no exact argument/extent
contract`; no old BPF object or old load result exists for this closure.

The C++ write analysis now follows direct, expression-free `dbg.value`
origins in the function's own scope. Every surviving formal needs one
consistent original parameter index, in order, matching the debug subroutine
type. If BTF retains the original prototype, compare it; otherwise find
compatible complete struct/array layouts and integer widths/signedness in
saved source BTF. Distinct matching object layouts remain ambiguous.
Equivalent integer spellings describe the same byte storage, never a nominal
record or lifetime. Changed members/counts, conflicting/missing origins,
expressions, reordered parameters, variadics, nonvoid results and unsupported
union/bitfield/recursive descriptions stay unresolved. No source argument,
adapter, cast, runtime lookup, native binding or verifier pointer trust is added.

Existing C++ linking retains `base_crng`'s actual zero initializer. Source
BTF and LLVM agree on its 48-byte storage and the ordinary member boundaries;
its unused lock union remains opaque with its original extent. The access
analysis still refuses any write needing a union interpretation. Libbpf C
emits the global's anonymous C declaration for the compiled fixture. Aggregate
result-buffer checks keep their stricter structural agreement.

The **71 source write records** comprise33 ChaCha state fields,32 source-global
key bytes,4 private stack ranges,1 fixed output range and1 symbolic output
byte store. The declarations grant no bounds, ownership or shared authority.
The stock verifier follows actual caller allocations through the unchanged
static subprograms. LLVM's standard memory-loop pass lowers the original
variable-length nonvolatile memcpy; its original length and ordering stay.
The native oracle retains the source intrinsic. `llvm-diff-18` finds no source
instruction differences between extraction and its prepared oracle. All explicit stack zeroing
and empty memory-clobber compiler barriers stay in the closure. There is no
secret-erasure proof for expired frames, registers or arbitrary callers.

No kernel change, product Python generator, source/IR text rewriting, opcode
substitution, native import or staged object writeback is introduced.
Transitional removal remains delivered in `a2df0567`; retired producers remain
absent. Python orchestrates and independently reviews numeric outputs only.

<a id="key-erasure-closures-pilot-protocol-and-controls"></a>
## Pilot protocol and controls

The compiled caller owns a private source-global instance, 64-byte state,
32-byte separate output and two guards. Each case initializes the global
storage deterministically, then executes two source key rotations with
complementary lengths 0–32. One selection writes into the separate output;
the other aliases the output to state byte16, as the source permits. This
does not take over any native RNG object.

There are **512 separate-output / 512 state-alias cases**, 256 distinct initial
keys and 2,048 source calls. Every copy length 0–32 executes: 62 calls each,
except length 16 with 64. The source reconstructs the state and increments its
counter to 1 on each call. Observe both intermediate/final 64-byte states,
initial/intermediate/final 32-byte keys, intermediate/final separate output,
all untouched global generation/lock/padding bytes and both guards. The
independent reviewer checks every reported word against the scalar formula;
all outputs, untouched flags and guards agree in both guests.

The first full object compiles but stops at **1,000,001 analyzed instructions**
in the fixture's per-byte Boolean comparisons. Preserve that failed object,
IR, identities and full stock log as `budget-control`. Replace only the
fixture's byte comparisons with XOR differences: zero still means equality,
and any changed byte stays nonzero without separate branches for each byte.
No source body, verifier rule or budget changes. An earlier host-control run
raced rebuilding its executable; the permission failure is retained and the
controls rerun after compilation. Final control/guest producer hashes agree.

Final canonical admission: **273,613 analyzed instructions**, unchanged
1,000,000 limit; states **13/2,057/163** (max per instruction / total / peak).
**Four JIT subprograms / 3,276 bytes**. **13 new parameter/global-layout controls,
93 existing write controls, 12 bitfield controls and 296 current M2 host tests**
pass. Host diagnostics are not admissions. All 31 recorded identity hashes match.

This is private key rotation/output semantics. Shared locking/interrupt state,
entropy production, per-CPU RNG state, secrecy under concurrency, arbitrary
lengths, owned resource construction and real RNG subsystem operation remain
unproved. Complete subsystem/switching admissions remain 0; all-eBPF boot and
BusyBox are untested.

<a id="key-erasure-closures-measurement-and-reproduction"></a>
## Measurement and reproduction

Completed U scoped bodies move **59→60 compiled/admitted/running (+1 each)**;
private writes/consumers **55→56**. The two ChaCha bodies repeat. Two queue-body
diagnostics remain in U's scoped count. The latest published M2 headline is
**83/21,462**; this one new image-body proof awaits its independent evidence
replay/join. No traced BusyBox credit is inferred.

Input: saved canonical `20261006-2d3e88d9f` LLVM18.1.3 IR/raw BTF/config/image;
the overwritten `vmlinux` ELF is not used. Execution bed: clean upstream
Linux 7.1.8 `e5604910b9cd2999d749654d202118fa727c1c83` with NET test-run support.
Stock verifier source SHA256 remains
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Raw commands, identities, tables, compiler controls and guest logs:
`results/u-key-erasure-closures-20261007.tar.gz`. Cited original/prepared oracle/
final IR/object and budget-control IR/object remain in `.build/u-key-erasure-closures/`.
Final object SHA256
`f55dc30e22ebbbace330b12f5adbf79a835a26a7cc50b7c294cb5fd90c870889`.
Archive: **87 byte-checked files / 3,935,913 payload bytes**, SHA256
`6205c25659d67bd5a151d1f8bf9140826839404052a8ace8ff45355385470b3e`.
All members were byte-checked before deleting expanded raw output. Pruned
**177,528,751 duplicate/intermediate build bytes**; cited source/oracle/final
IR, final object, failed control IR/object and actual producers remain.
Removed Python producers remain **0/82**; the kernel checkout is clean.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --pilot keyerasure --memory-loops \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --source-linker .build/u-population-closures/component-link \
  --build .build/u-key-erasure-closures \
  --results results/u-key-erasure-closures-20261007
python3 archive/experiments/u-imports/key_erasure_review.py \
  results/u-key-erasure-closures-20261007
```

The source linker is built from `component_link/link.cpp` and
`tools/ownership/btf_model.cpp` using LLVM18 and saved libbpf C API/library.

<a id="kfifo-bounds-closures"></a>

## Original report: `archive/experiments/u-imports/KFIFO-BOUNDS-CLOSURES.md`

<a id="kfifo-bounds-closures-original-fifo-closure-with-tighter-constructor-bounds--2026-10-07"></a>
# Original FIFO closure with tighter constructor bounds — 2026-10-07

**Same 32-byte caller: 4 compiled/0 admitted/0 running → 4/4/4.**
Original `__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek` remain
one complete closure. Separate four-vCPU native/BPF KVM guests match 1,024
pairs; fresh stock load of the exact object in the canonical image passes.
Distinct U bodies remain **65/65/65 (+0)** because the four bodies already
passed with 64-byte backing. Logical source capacity remains 8 or 16 bytes.

<a id="kfifo-bounds-closures-generic-compiler-rule"></a>
## Generic compiler rule

The C++ private scalar analysis now exhaustively transfers a small domain of
source-bounded integer leaves through arithmetic, comparisons, casts and
selects. Repeated SSA values retain their correlation. LLVM constant folding
evaluates every assignment; source LLVM ranges/known bits overapproximate the
leaves, and every private caller contributes. Unsupported/oversized domains
are declined rather than sampled. Only a proven constant identity is emitted.
[Design and limits](2026-10-10-kernel-writes-before-typed-control.md#retaining-a-constructors-finite-scalar-correlation).

The source constructor's mask becomes bounded by 15, rather than the previous
broad mask fact. Five observations, each with two selector assignments, cover
the consumers' two/one/two caller contexts. The source copies, fields, pointer
cells, barriers, signatures and complete bodies stay. Field declarations are
unchanged: six scalar fields, one pointer-argument store, two borrowed byte
paths and four byte-output stores. No kernel or verifier change is needed.

Controls exposed an earlier undef operand being simplified during ordinary
inlining, before the load observer saw it. C++ now conservatively excludes
the connected defined call context with any executable undef/poison origin,
before inlining; debug-only locations are ignored. This also covers an origin
in a called producer. Uninitialized observations retain the existing later
check. Nine controls cover correlated/independent selectors, signed/wide
domains, undef/poison operands, producer-return/store origins and multiple
callers. All 1,028 defined host cases match, and rerunning the pass adds no
identity. Existing 8,192 scalar cases and 10,144 minimum-distance pairs pass.
The current 318 M2 host tests pass.

<a id="kfifo-bounds-closures-actual-admission-and-execution"></a>
## Actual admission and execution

| Caller and compiler | Compiled | Stock admitted | Running | Raw result |
| --- | ---: | ---: | ---: | --- |
| 32-byte backing, recorded `0888ed23` scalar plugin | 4 | 0 | 0 | `before-32/`: map access off112/size112; 1,968 analyzed instructions |
| 32-byte backing, finite transfer | 4 | 4 | 4 | `final-32/`: fresh canonical admission and separate native/BPF execution |
| 16-byte backing, first finite prototype | 4 | 0 | 0 | `finite-16/`: map access off96/size96; 1,835 analyzed instructions |

The final rule also regenerates the prototype's exact rejected 16-byte object;
its retained KVM failure therefore remains applicable after the undef fix.

The before/after source closures and fixture are the same. The baseline uses
the retained previous C++ plugin; no deleted Python producer is restored or
called. The native oracle keeps the original assembly/copies and runs
separately. Each guest reports four CPUs. Independent review checks 51,200
values per guest: every return, cursor, buffer byte and guard. It includes
338 wrapped puts, 680 wrapped reads/peeks, 594 clamped puts and 1,904 clamped
reads. The complete 32-byte allocation tail and complete input stay unchanged.

Fresh canonical admission analyzes 25,093 instructions at the unchanged
1,000,000 limit, states7/943/189. Five JIT functions/2,547 bytes include the
fixture functions. The constructor retains 51 inlined source instruction scopes.
The source/declared/oracle bitcode is byte-identical to `0888ed23`; before/after
extraction, lowering, placement and codegen commands agree, apart from report
paths. The first/final accepted artifacts are identical and all 31 final
recorded artifact/producer hashes match the retained files.

Limits: the stock checker still loses the first split copy's offset/length
relation in the 16-byte caller. It checks actual map allocations, not each C
subobject independently. Heap allocation/free, ownership transfer, shared
publication, concurrency, arbitrary element sizes/extents and general lock or
lifetime-reference protocols remain unproved. Complete subsystem, switching,
two-view execution and all-eBPF boot/BusyBox tests remain zero.

<a id="kfifo-bounds-closures-reproduction-and-evidence"></a>
## Reproduction and evidence

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot kfifo \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-kfifo-tight-closures --private-scalar-ranges \
  --kfifo-backing-bytes 32 --results results/u-kfifo-tight-20261007/repeat
python3 archive/experiments/u-imports/kfifo_source_review.py --backing-bytes 32 \
  results/u-kfifo-tight-20261007/repeat/native-kvm.log \
  results/u-kfifo-tight-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-kfifo-tight-20261007.tar.gz`, including the before-32 and
prototype-16 failed objects/logs and failed host controls. Cited source,
closure/oracle/final IR and final object remain under
`.build/u-kfifo-tight-closures/`; large unused intermediates are pruned.
Canonical saved IR/BTF/config/image remain the same `2d3e88d9f` inputs as the
[initial round](#kfifo-source-closures). The persistent `vmlinux` mismatch
prevents a fresh ELF denominator; the saved source inputs are reused.

Object SHA-256:
`a4b99b8b8be254ec70eaf5ffc1b913ebfcc42a4afdc06cad70857f2483548060`.
Final IR SHA-256:
`9fad20417ff368ceb613777f844e448f5d742c3967dcd17f4240c892f033b01b`.
Latest independently published M2 headline: **91/21,462** (`d0a17b51`), adding
four roots from its independent replay of the initial FIFO proof. This tighter
repeat earns no additional distinct or BusyBox-traced body credit.

Archive: 322 files /18,026,872 payload bytes /5,915,254 compressed bytes;
SHA-256 `7c59d5cbf80dcfc64c767386f7aaa7c264ba0ce4935a830d14492cecd1a06aef`.
Every member was byte-compared before removing the expanded results directory.
Seventeen unused intermediate/diagnostic build files were pruned, reclaiming
144,602,068 bytes. One existing kernel variant is reused; no images are copied
into results.

<a id="kfifo-linear-closures"></a>

## Original report: `archive/experiments/u-imports/KFIFO-LINEAR-CLOSURES.md`

<a id="kfifo-linear-closures-original-fifo-linear-output-closure--2026-10-07"></a>
# Original FIFO linear-output closure — 2026-10-07

**9 compiled / 9 stock admitted / 9 running; two new distinct bodies.**
U's scoped total moves **71/71/71 → 73/73/73**, with private write/consumer
bodies **66 → 68**. This extends the existing original-source closure using
its generic C++ compiler rules; it is not a before/after compiler failure fix.
General locking, allocation/ownership and lifetime-reference proofs remain
zero. The transitional removal is complete; no native bindings, registrations,
caller helpers, routes or fallback are used.

<a id="kfifo-linear-closures-original-bodies-and-verifier-native-form"></a>
## Original bodies and verifier-native form

The complete record closure from [the preceding proof](#kfifo-record-closures)
remains compiled: `__kfifo_init`, `__kfifo_in_r`, `__kfifo_out_r`,
`__kfifo_out_peek_r`, `__kfifo_len_r`, `__kfifo_skip_r`, `kfifo_out_copy_r`.
Recursive extraction from the saved configured `2d3e88d9f` IR adds:

| Original export | Result and source tail write |
| --- | --- |
| `__kfifo_out_linear` | Clip requested length by available bytes and distance to the physical boundary; optional tail receives `out & mask`, including on empty queues |
| `__kfifo_out_linear_r` | Clip requested length by the source record header; empty queues return before touching the tail; otherwise optional tail receives unmasked `out + recsize` |

Both have native instances in the frozen image map but are absent from the
BusyBox-executed trace. The map identifies source bodies; it supplies no native
import. Eight original FUNC bodies remain in the admitted object's loaded BTF;
the complete constructor is ordinarily inlined in its allocating caller and
retains original instruction scopes. Ten JIT functions / 4,245 bytes include
the driver and observer. No external source implementation or unresolved
indirect call remains.

The existing C++ BTF/IR analysis declares each tail's four-byte unsigned-buffer
write at offset zero. The actual stack cell, descriptor and backing allocation
belong to the verified fixture caller. No annotation establishes a lifetime,
contiguous payload view or new authority. All source branches, memory effects,
signatures, loops and barriers stay. Source constructor/producer/consumers
create and maintain the actual record headers; no hand-built source record
replaces them. The ordinary linear export views the underlying encoded byte
queue, including headers. An unmasked record tail is observed as an integer,
not used as an authorized physical pointer.

The closure has 18 source-write records: seven scalar fields, one borrowed
pointer store, four byte writes through the source descriptor, two symbolic
output byte paths, one source stack cell and three four-byte output-buffer
writes. Section/MC lowering resolves seven assembly sites with zero unresolved
forms; four original memcpy operations become loops. Existing private scalar
analysis recovers 35 caller facts. No product compiler or L1 rule is changed.
[Design and soundness boundary](2026-10-10-kernel-writes-before-typed-control.md#linear-fifo-tail-outputs-pilot-design).

<a id="kfifo-linear-closures-admission-and-execution"></a>
## Admission and execution

The fixture keeps logical capacities 8/16, byte elements, one-/two-byte
record headers and distinct 64-byte backing / 16-byte input/output storage.
Both new exports run with real tail cells and NULL tail pointers before
consumption, after peek and after draining. Tail cells start with a sentinel
and have adjacent guards. The fixture retains all preceding cursor, return,
descriptor, input, output, complete final backing and guard observations,
adding 24 words of tail/results/guards per case.

Separate **four-vCPU native and BPF KVM guests** match **1,024 paired cases**,
zero differences. Independent reporting checks **75,776 values per guest**:

| Exercised behavior | Count |
| --- | ---: |
| Ordinary linear calls / record linear calls | 6,144 / 6,144 |
| Empty linear states; untouched empty record tails | 1,684 |
| Nonempty record tails beyond the masked physical range | 90 |
| Ordinary lengths clipped at the physical wrap boundary | 174 |
| Truncated record-linear lengths | 424 |
| Wrapped source puts / wrapped headers | 261 / 18 |
| Original whole-record skips | 694 |

Five corruption controls are rejected by the reviewer: masked record tails,
overwritten empty tails, ordinary tails left untouched, corrupted guards and
a missing case. These are report diagnostics, not additional executed proofs.

A fresh load of the **exact same object** in the canonical stock image also
passes. Both stock loads process **59,282 instructions** under the unchanged
1,000,000 limit; maximum states per instruction13, total2,098, peak537.
Fresh libbpf from the delivered removal is used for BTF tools and loading.
LLVM18.1.3, Linux7.1.8 and actual image/library/verifier/object identities
are recorded with raw output. All 31 recorded artifact/producer hashes agree
with retained files after execution. All **327 current M2 host tests pass**.

Limits: scoped private caller storage and valid sequential record protocols.
This does not prove shared publication, synchronization, heap allocation,
ownership transfer, public export lifetime, DMA, arbitrary extents or element
sizes, switching, views, an eBPF boot or BusyBox running on an eBPF kernel.
The stock checker validates actual allocation bounds; guards add differential
observations, not source-subobject admission semantics.

<a id="kfifo-linear-closures-reproduction-and-retained-artifacts"></a>
## Reproduction and retained artifacts

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot kfifolinear \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --libbpf .build/u-clean-libbpf/libbpf.a \
  --build .build/u-kfifo-linear-closures --private-scalar-ranges \
  --results results/u-kfifo-linear-20261007/repeat
python3 archive/experiments/u-imports/kfifo_linear_review.py \
  results/u-kfifo-linear-20261007/repeat/native-kvm.log \
  results/u-kfifo-linear-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-kfifo-linear-20261007.tar.gz`; all files are byte-compared
before deleting their expanded directory. Source, closure/oracle/final IR,
exact object, tools and oracle remain in `.build/u-kfifo-linear-closures/`.
Eight unused intermediates (54,806,000 bytes) are pruned. Large IR/images
are outside `results/`; one kernel build variant is reused without rebuilding.
Another 25 unused intermediates/duplicate text IR from four completed U
builds (192,400,200 bytes) are removed; their source, closure/oracle/final IR,
exact objects and producer tools remain. The removal list is retained in
`.build/u-kfifo-linear-closures/pruned-completed-outputs.json`.
Archive: 49 byte-compared files, 1,646,449 payload bytes; SHA-256:
`75012c1aef9175d14b9f0e8f10f975a201fafdf05ea1ded1caf0dacdf09a5fec`.

Object SHA-256:
`2773a66583d02c30f76f191780d91b80e0cbe68dafcd5ff2060bfd29eaf0856e`.
Final IR SHA-256:
`ef797b4ba496bbad61cd32458736c1149b983e23a155e357c77abed1a6e3fa0e`.

Latest independently published M2 result is **92/21,462** (`84b724b3`),
unchanged by this lane until its independent source/body/execution join.
This proof contributes **two newly measured configured source bodies and
zero BusyBox-traced functions**. It gives no inferred closure gain for other
callers or whole subsystems.

<a id="kfifo-record-closures"></a>

## Original report: `archive/experiments/u-imports/KFIFO-RECORD-CLOSURES.md`

<a id="kfifo-record-closures-original-fifo-record-closure--2026-10-07"></a>
# Original FIFO record closure — 2026-10-07

**7 compiled / 7 stock admitted / 7 running; six new distinct bodies.**
U's distinct pilot total moves **65/65/65 → 71/71/71**; private write and
consumer bodies move **60 → 66**. This is newly measured closure coverage
using existing generic C++ rules, not a before/after compiler rejection fix.
General locking, allocation/ownership and lifetime references remain zero.
The transitional removal remains delivered by `a2df0567`; no removed mechanism
is restored or used.

<a id="kfifo-record-closures-complete-source-and-verifier-native-form"></a>
## Complete source and verifier-native form

Extract the original configured-image bodies recursively from the saved
`2d3e88d9f` linked IR:

| Body | Source role | Stock representation |
| --- | --- | --- |
| `__kfifo_init` | Construct descriptor over supplied backing | Complete source constructor in its actual allocating caller frame |
| `__kfifo_in_r` | Write header and payload; advance producer | Private BPF subprogram, original borrowed-pointer writes |
| `__kfifo_out_r` | Copy up to requested bytes; consume whole record | Private BPF subprogram, real stack length-output cell |
| `__kfifo_out_peek_r` | Copy without consuming | Private BPF subprogram, shared compiled copy callee |
| `__kfifo_len_r` | Read source record header | Private BPF subprogram with original pointer loads |
| `__kfifo_skip_r` | Consume header and payload without copying | Private BPF subprogram, original cursor update |
| `kfifo_out_copy_r` | Decode header and perform split copy | Private BPF subprogram, original payload loops and barrier |

All seven have addresses in the saved image map. None is in the pinned
1,012-function BusyBox trace. The helper stays compiled into both consumer
closures. No unresolved source callee or external native implementation
remains. Loaded FUNC BTF includes all six remaining source subprograms;
source instruction scopes identify the inlined constructor. Eight JIT functions
and 3,130 bytes include the driver and observer.

C++ section interpretation and LLVM MC lifting resolve seven assembly sites;
four original memcpy intrinsics become byte loops. C++ BTF/IR analysis records
16 writes: seven scalar fields, one typed borrowed-pointer store, four byte
stores through the descriptor's data cell, two output byte paths, one stack
cell and one four-byte length-output write. The existing private scalar
analysis recovers 27 facts across every caller. Source stores, loads, lengths,
branches, signatures and barriers remain. No kernel/verifier change or new
L1 operation is needed. [Design and limits](2026-10-10-kernel-writes-before-typed-control.md#record-headers-truncated-consumption-and-skip).

<a id="kfifo-record-closures-execution-and-independent-review"></a>
## Execution and independent review

The fixture owns distinct input/output buffers, a 64-byte backing allocation
and a stack descriptor. The source constructor requests 15 or 16 bytes,
rounding to logical capacity 8 or 16; element size is one. Each of two caller
modes uses a one- or two-byte header, with 512 seeds per mode. Original exports
insert, read/consume, insert again, read length, peek, skip and attempt an empty
read. Length and skip are called only on an existing source-created record.
No hand-constructed record header substitutes for the source producer.

Separate native and eBPF four-vCPU KVM guests produce **1,024 identical pairs**.
The native oracle compiles the original extracted assembly/intrinsics without
the instruction lifts. Independent Python reporting computes the record
protocol from byte arrays and checks **51,200 values per guest**: every return,
intermediate cursor/header/buffer state, complete final backing, complete
input, pointer identity and guards. Coverage:

| Operation/path | Cases |
| --- | ---: |
| Accepted puts / rejected puts | 1,388 / 660 |
| Accepted zero-length records | 126 |
| Wrapped puts / wrapped headers | 261 / 18 |
| Reads / truncated reads | 694 / 277 |
| Peeks / truncated peeks | 694 / 289 |
| Wrapped payload copies | 127 |
| Skips | 694 |
| Empty reads / empty peeks | 1,354 / 330 |

A zero payload can return zero on successful insertion; observations of header
and cursor transitions distinguish it from rejected insertion. Truncated reads
consume the full original record; peek preserves the cursor. All backing tail
bytes, input and guards agree with the independent model.

A fresh load of the exact object in the canonical image also passes. Both
stock loads process **39,939 instructions**, unchanged 1,000,000 limit;
maximum states per instruction9, total1,328, peak282. Stock verifier source
identity and all actual images/inputs/producers are recorded with raw output.
The existing M2 host suite passes all 318 tests. All 31 recorded artifact and
producer hashes agree with the retained files after the run.

Limits: private nonaliasing caller storage, byte elements, bounded fixture
sizes and valid sequential caller protocols. Heap allocation/free, ownership
transfer, shared publication/synchronization, concurrency, arbitrary extents,
public independently verified consumer exports, switching and all-eBPF
boot/BusyBox are unproved. The stock checker checks actual map extents, not
every C subobject separately; reported guards and bytes detect fixture errors.

<a id="kfifo-record-closures-reproduction-and-recorded-artifacts"></a>
## Reproduction and recorded artifacts

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot kfiforecords \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-kfifo-record-closures --private-scalar-ranges \
  --results results/u-kfifo-record-20261007/repeat
python3 archive/experiments/u-imports/kfifo_record_review.py \
  results/u-kfifo-record-20261007/repeat/native-kvm.log \
  results/u-kfifo-record-20261007/repeat/bpf-kvm.log
```

Raw output: `results/u-kfifo-record-20261007.tar.gz`; cited source,
closure/oracle/final IR and exact object stay under
`.build/u-kfifo-record-closures/`. Unused build intermediates are pruned.
All 45 raw files were byte-compared with their archive before deleting the
expanded directory; eight unused outputs (54,764,492 bytes) were removed.
Archive SHA-256:
`51fae64d7ad4c3e9e6ec89eb26b493d75d63e3f6b4c4574d05d540ff636d77b0`.
Canonical saved IR/BTF/config/image are unchanged from the
[earlier FIFO closure](#kfifo-source-closures); the persistent `vmlinux`
discrepancy prevents a fresh ELF denominator.

Object SHA-256:
`7adb32260c4dea10c28201f3fde79930720a0f43fb4794aa16910622793b967b`.
Final IR SHA-256:
`fb76cad7daeb9235ce3b6b42afac957fc215e27399456811486247cb571f93ab`.
Latest independent M2 headline remains **91/21,462** (`d0a17b51`, +0 here),
pending its independent join of this new proof. BusyBox-traced credit is zero.

<a id="kfifo-source-closures"></a>

## Original report: `archive/experiments/u-imports/KFIFO-SOURCE-CLOSURES.md`

<a id="kfifo-source-closures-original-fifo-constructor-and-borrowed-buffer-consumers--2026-10-07"></a>
# Original FIFO constructor and borrowed-buffer consumers — 2026-10-07

**4 compiled / 4 stock admitted / 4 running**, one complete private closure:
`__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek`.
Separate four-vCPU native/BPF KVM guests match **1,024 input/post-state pairs**;
a fresh load of the exact object in the canonical image also passes.
This is borrowed storage and source writes, not allocation/ownership transfer.

Follow-up: [finite constructor bounds](#kfifo-bounds-closures) preserve the
same four-body result with 32-byte backing; the 16-byte case still rejects.
The 64-byte round and its evidence below remain the original result.

<a id="kfifo-source-closures-compiler-change-and-source-closure"></a>
## Compiler change and source closure

All four bodies are extracted unchanged from the saved `2d3e88d9f` LLVM18.1.3
whole-program IR. Their direct graph contains no external implementation.
The existing MC lifter lowers the constructor's BSR and expands the six
nonvolatile dynamic copies into visible LLVM byte loops. Empty memory-clobber
barriers and original cursor writes stay. No native import, registration,
argument helper, bytecode patch or verifier change is used.

C++ write analysis now declares byte stores through a simple loaded pointer
field of the formal's exact BTF record. Only void/byte pointees and byte GEPs
are supported; no payload extent or ownership is inferred. The 13 records are
six scalar field writes, one typed pointer-argument store, two stores through
the borrowed `data` field and four raw byte-output stores.

Ordinary LLVM inlining places a private constructor's complete body into its
actual caller stack frame when its declared destination and borrowed source
are different arguments. Standard function-attribute inference supplies
nonrecursion; original field/debug declarations remain on cloned writes.
Loaded BTF contains all three consumers plus the fixture driver/observer;
51 surviving source instruction scopes establish the inlined constructor.
Five JIT functions /2,559 bytes include the fixture functions, not a separate
JIT constructor.

The private scalar analysis now also observes `a-umin(a,b)` and unsigned
saturating subtraction in its disposable analysis copy. Their unsigned result
is nonwrapping and at most `a`. Combining LLVM known bits with interval facts
and both minimum operands recovers a maximum of 31 across every private caller
for each source split-copy distance. The existing constant identity mask
carries that bound to the stock checker. It neither clips the actual length
nor introduces a runtime admission check. Explicit undefined intrinsic
operands are excluded before optimizations can erase them.
The [design and limits](2026-10-10-kernel-writes-before-typed-control.md#borrowed-buffer-cells-and-minimum-distances)
explain the access declarations and identities.

<a id="kfifo-source-closures-execution-and-independent-review"></a>
## Execution and independent review

The driver owns distinct input/output buffers and a 64-byte backing allocation.
The source constructor establishes a logical capacity of 16 elements for a
16-byte request, or rounds 15 down to eight; element size is one. The original
exports fill, partially drain, refill, peek without advancing and drain again.
Each selection runs 512 seeds with varying request lengths. Inputs pass through
the original constructor; no native object is taken over.

Forty-eight reported words include both cursor values and byte states after
three stages, all five consumer returns, constructor status/mask/element size,
borrow identity, the complete input, complete final backing storage, guards
and request lengths. The independent Python report computes the ring operations
from integer counts and byte arrays, checking **51,200 reported values per
guest**. It finds 1,922 nonempty puts, 1,898 nonempty gets and 910 nonempty peeks;
338 puts and 680 gets/peeks wrap; clamping occurs on 594 puts and 1,904 reads.
Guards, input and backing tail remain unchanged. Native oracle IR retains the
original BSR and memcpy intrinsics.

Both stock loads analyze **25,368 instructions** at the unchanged 1M limit:
maximum states per instruction8, total949, peak191. First and final successful
objects are byte-identical; the final run drops a redundant orchestration-only
memory-loop requirement and corrects the summary's scalar classification.
All 31 recorded final input/producer identities still match.

Historical rejected controls are retained: unbounded mask/size reloads in the
16-byte backing caller; its bounded range still crosses the map boundary;
a wider backing caller exposes wrapped subtraction; a variable-divisor
identity fails to communicate a stock range and is discarded; the first
analysis-copy extension misses the bound until known-bit facts are combined.
These are failed loads, not extra admitted functions. The 16-byte allocation,
arbitrary element sizes/extents, shared authority, allocation/free, ownership
transfer and concurrent producer/consumer schedules remain unproved. Physical
map bounds do not establish isolated C-subobject bounds.

Host controls pass: 12 typed-cell byte cases, ten constructor placement cases,
seven minimum-distance cases with 10,144 pairs in three forms and idempotence,
the existing scalar-range suite (8,192 inputs), the existing write-contract
suite, and 311 current M2 tests. Host tests alone claim no stock admission.

<a id="kfifo-source-closures-measurement-and-reproduction"></a>
## Measurement and reproduction

Measured trial moves **4/0/0 → 4/4/4 compiled/admitted/running**. U's distinct
confirmed scoped bodies move **61→65 (+4 each)**; private write/consumer coverage
56→60. Locking, allocation/ownership and true lifetime reference counts remain
zero. M2's latest independently published headline is **86/21,462** after the
independent module-store replay; this new closure awaits its join. None of these four
functions is in the 1,012-function BusyBox trace. Complete subsystem/switching
admission and all-eBPF boot/BusyBox remain zero.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot kfifo \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-kfifo-source-closures --private-scalar-ranges \
  --results results/u-kfifo-source-closures-20261007/repeat
python3 archive/experiments/u-imports/kfifo_source_review.py \
  results/u-kfifo-source-closures-20261007/repeat/native-kvm.log \
  results/u-kfifo-source-closures-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-kfifo-source-closures-20261007.tar.gz`, with byte-verified
contents. Cited source/closure/oracle/final IR and object remain in
`.build/u-kfifo-source-closures/`; images are reused and unused intermediate
IR/build outputs are pruned. Archive counts/hash and reclaimed bytes are below.

Final object SHA-256:
`b4942c0b173ca9c70d7dfde0eada17b7d86cf7f8cd8374af1256884384d980dd`.
Final IR SHA-256:
`1c8b73687e62e0dd75f8d2f81ff80089e6f05ce3d8c7be888f851c9e15845287`.

Archive: 376 files /47,518,996 payload bytes /16,014,359 compressed bytes;
SHA-256 `cf6b1147e00c2a1dd475bb5da3a06c0a7b81fc337e1cca377edd5193a398138a`.
It retains the six control/first-success objects cited above. After verification,
283,988,878 bytes of unused intermediate/diagnostic IR and build outputs were
pruned, including the temporary textual inspection copy.

Final 311-test M2 host rerun: `results/u-kfifo-final-host-tests-20261007.tar.gz`.
The main archive retains the preceding 308-test run; all tests pass in both.

<a id="load-export-closures"></a>

## Original report: `archive/experiments/u-imports/LOAD-EXPORT-CLOSURES.md`

<a id="load-export-closures-private-load-accounting-exports--2026-10-07"></a>
# Private load-accounting exports — 2026-10-07

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `calc_load_fold_active` | 1 | 1 | 1 | 1 |
| `get_avenrun` | 1 | 1 | 1 | 1 |
| `calc_load_n` | 1 | 1 | 1 | 1 |
| `calc_global_load_tick` | 1 | 1 | 1 | 0 |
| `do_timer` | 1 | 1 | 1 | 0 |
| `calc_global_load` | 1 | 1 | 1 | 0 |

The original Linux `2d3e88d9f` / LLVM18.1.3 bodies are linked together with
their complete source callee closure and original source data definitions.
The timer's direct call to averaging remains compiled. Folding, load export
and repetition-based averaging are leaf bodies in this LTO input; the power
helper is already inlined in the original `calc_load_n`. All six source
bodies occur in the actual loaded program's BTF, alongside the fixture.
Zero undefined object symbols or external source implementations remain.
The three new bodies have saved matching-image function addresses but do
not occur in the historical 1,012-function BusyBox trace. Their credit is
configured-image closure credit, not newly executed BusyBox code.

<a id="load-export-closures-written-design-and-execution-form"></a>
## Written design and execution form

The [design](2026-10-10-kernel-writes-before-typed-control.md#folding-and-exporting-the-same-private-instance-pilot-design)
preceded the run. Existing C++ LLVM/BTF analysis keeps the source operations
and derives twelve write records: the eight prior tick/timer/average records,
one eight-byte `rq.calc_load_active` leaf from folding, and three eight-byte
output-buffer ranges at offsets 0, 8 and 16. Buffer extent, alignment and
lifetime come from the actual compiled caller, not the range declaration.
No compiler case for these function names or new L1 operation is needed.
The original power/rounding loop remains compiled; no repetition cap or
source guard is inserted. Source atomics, volatility and compiler barriers
remain intact through the existing section and instruction passes.

The compiled owner uses the same unpublished 2,944-byte source-layout queue
and isolated 48-byte source globals as the preceding tick pilot. It calls
the source folding export twice with opposite adjustments before using the
tick/timer/average path in both orders. The folding export constructs the
numeric active-count value consumed by that path. The owner then supplies
an aligned, guarded 24-byte buffer to the original `get_avenrun`, with
source-valid shift counts 0–63 and offset values including all-one words.
It also calls `calc_load_n` with the resulting source state, its source
one-minute exponent 1884, and zero, small and single-high-bit repetition
counts up to `1U << 31`.

Each answer records 24 full unsigned words: the complete final global state,
intermediate and final queue leaves, both folding returns, all three exported
load words, and the repetition-based averaging return and inputs. Every
unrelated queue byte, padding and surrounding guard is checked; output
buffer guards are checked too. No hashes replace state comparison. Queue
pointer cells stay NULL. The fixture directly initializes private scalar
inputs; it is not a scheduler constructor or a shared run-queue lifecycle.
Answer copies are test observations, not native object copy-in/writeback.

<a id="load-export-closures-measured-result"></a>
## Measured result

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. All six bodies run on every case. In each 512-case order,
488 first folding calls and 480 second folding calls return nonzero deltas;
the remaining calls exercise the unchanged-active branch. All 64 defined
shift counts occur. The original power loop executes zero through 32
iterations: its inputs include all 32 single-bit counts plus small counts
0–7 and 16–23 (44 distinct repetition values). Eight cases per order use
the highest single-bit count, requiring 32 iterations. These are bounded
test observations, not an exhaustive check of all 32-bit inputs.

The exact object passes fresh stock admission in the canonical four-vCPU
NET=n image: **21,572 analyzed instructions**, unchanged **1,000,000 limit**,
max states per instruction 17 / total 957 / peak 257; **seven JIT
subprograms, 2,644 JIT bytes**. The loaded BTF records every source body.
Execution uses the separately identified `e5604910b` NET/test-run bed.
All 27 input/source/artifact identities are read back unchanged. Saved IR,
raw BTF, config, map and canonical image are used; the overwritten canonical
ELF is not used. There is no kernel change, native binding or substitution.

All **76 write-contract controls** and **219 M2 working-checkout host tests**
pass. Compiling the current shared driver without the export extension also
matches all 1,024 rows of its preceding recorded native guest run; that
regression is a host diagnostic, not a new guest execution claim.
Removed Python product generators remain **0/82**. Python orchestrates the
C++ tools, builds and comparisons; it generates no product code.

U's distinct source contributions move **36→39 compiled/admitted/running
(+3 each)**; private writers/consumers **32→35**. The other three bodies
repeat previous proofs. M2's latest published set is **55/21,462**
(`bb364a4f`); the preceding tick and these three bodies await its independent
join. Locking, allocation/ownership and owned-reference pilots remain zero.
Shared authority, scheduler lifetime/construction, interrupts, SMP, complete
subsystems, switching and all-eBPF boot/BusyBox remain unproven. No general
idiom coverage or arbitrary entry-context admission follows from this pilot.

Raw: `results/u-load-export-closures-20261007.tar.gz`, **63 byte-verified
files, 669,816 payload bytes**, SHA-256
`82c29eebe58d8e8fe0b15b733729d6e90dcbd99636377f444efb9cda6ccab32c`.
It contains all paired outputs, stock logs, actual loaded membership,
coverage, identities, fixture source/types and host diagnostics. Cited
source/final IR, object, source-BTF declarations, plugins and executables
remain under `.build/u-load-export-closures/`. Redundant inspection,
intermediate and native objects (193,119,782 bytes) and expanded raw files
were deleted after hash checks and full archive byte readback.
Object SHA-256:
`fd0a6d7a6e3626985e610730fec95722ec89fb21bd81fbca90c893ab0b5ad0cb`.
Final IR SHA-256:
`d0610b0d2669242af1e8dbdf36a79ba0d70a24036b67f7bff698a45f6be76215`.

<a id="load-export-closures-reproduce"></a>
## Reproduce

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot loadexports \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-load-export-closures \
  --results results/u-load-export-closures-20261007
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-load-export-closures/write-contract
python3 -m unittest discover -s archive/experiments/m2-busybox-set -p 'test_*.py'
```

<a id="load-tick-closures"></a>

## Original report: `archive/experiments/u-imports/LOAD-TICK-CLOSURES.md`

<a id="load-tick-closures-private-tick-to-load-accounting-closure--2026-10-07"></a>
# Private tick-to-load-accounting closure — 2026-10-07

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `calc_global_load_tick` | 1 | 1 | 1 | 1 |
| `do_timer` | 1 | 1 | 1 | 0 |
| `calc_global_load` | 1 | 1 | 1 | 0 |

All three original Linux `2d3e88d9f` / LLVM18.1.3 bodies stay in the loaded
program's BTF. The timer's direct call to the averaging body remains a
compiled call. The tick body is a leaf in this configuration
(`CONFIG_NO_HZ_COMMON=n`); its folded accounting helper is already in its
original LTO body. It occurs in the historical BusyBox trace (20 events).
No undefined object symbols or external source implementations remain.
There is no native function binding, substitution or kernel change.

<a id="load-tick-closures-compiler-form"></a>
## Compiler form

The [design](2026-10-10-kernel-writes-before-typed-control.md#locked-global-counter-update-pilot-design)
preceded the pilot. The C++ LLVM MC lifter recognizes one naturally aligned
32/64-bit LOCK ADD/SUB/OR/INC/DEC with identical memory operands, matching
integer element types, unused flags and the source's full memory clobber.
It emits one sequentially consistent atomic RMW with compiler barriers on
both sides. Unknown alignment, differing addresses/types, missing clobbers,
segments and multiple instructions stay unresolved. Flags needing a result
stay outside this locked rule. No function name or kernel-wrapper case is
present. Only LOCK ADD64 has a real-function guest proof in this round;
the other accepted numeric forms have host controls.

The source tick's LOCK ADD64 updates `calc_load_tasks.counter`; the operation
is never split into an ordinary load/store pair. Empty compiler-barrier
assembly remains in IR and emits no machine instruction. The existing
section pass removes `.smp_locks` metadata before instruction lifting.
The source/BTF write analysis records this atomic eight-byte leaf and two
ordinary eight-byte `rq` leaves (`calc_load_active` at 2856,
`calc_load_update` at 2848), alongside the five preceding global-write
records. These records grant no shared-object permission or ownership.
The original source globals and clock alias share the compiled definitions
retained by the C++ linker; original initialization is preserved.

The compiled fixture owns an unpublished 2,944-byte source-layout run queue,
the four source globals (48 bytes), and surrounding queue guards. It clears
the entire queue before setting its four numeric inputs; unrelated pointer
cells remain NULL. The tick export runs twice, with the timer/average exports
between and after those calls in both orders. Six final words capture the
entire global state. The answer also records intermediate counters and queue
leaves. Every unrelated queue byte is checked against zero, including the
remaining half-word beside `nr_running` and padding; all guards must match.
Whole-word fixture observation uses C's `may_alias` extension with alignment,
width and offset assertions. There is no hash-only state comparison, object
copy-in, staged writeback or native caller helper. This is a directly
initialized private fixture, not a run queue constructed by the scheduler.

<a id="load-tick-closures-measured-result"></a>
## Measured result

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**, including every reported word and untouched-byte check.
Every case executes all three source bodies. Each order has 272 initially
due ticks, 130 nonzero first counter updates, 19 negative first deltas and
192 unsigned clock wraps. The timer-first order has 312 second due ticks;
the average-first order has none. The cases include unchanged active counts,
negative counts and source timing arithmetic near unsigned wrap.

Fresh admission of the exact object in the canonical four-vCPU NET=n image
passes: **16,452 analyzed instructions**, unchanged **1,000,000 limit**,
max states per instruction 10 / total 763 / peak 168; **four JIT subprograms,
1,782 JIT bytes**. Execution uses the separately identified `e5604910b`
NET/test-run bed. The saved matching IR, raw BTF, config, map and canonical
image are used; the overwritten canonical ELF is not used. All 26 recorded
input/source/artifact identities were read back unchanged.

Failures remain in the archive. First, LLVM turned the fixture's byte-clear
loop into unsupported `memset`; volatile fixture writes preserved the loop.
That byte-at-a-time fixture then returned `ENOSPC` during stock loading,
with a truncated verifier log (128,695 analyzed instructions reported).
Whole-word clearing and observation preserve its complete zero/unchanged
checks and admit without any source-body, verifier or budget change.
The ordinary-RMW host test also had a stale expectation of a fabricated
per-CPU pointer: all four unsupported forms now remain assembly, which the
corrected assertion checks. No per-message product fix is introduced.

Host diagnostics pass: **ten locked and ten ordinary opcode/width forms,
100,000 differential inputs each**; five arithmetic flag forms with 100,000
inputs each; both original/lifted four-thread sums of 400,000; six locked
refusals; four ordinary refusals; three flag refusals; **11 global-write
controls and 208 M2 working-checkout tests**. Host threads are diagnostics,
not an SMP guest proof. Removed Python product generators remain **0/82**.

U's distinct source contributions move **35→36 compiled/admitted/running
(+1 each)**; private writers/consumers **31→32**. The two consumers were
already credited. M2's latest published result is **55/21,462**
(`16c2a699`), including the preceding global pair; this tick proof awaits
its independent join. General locking/allocation/owned-reference pilots,
complete subsystem admissions and switching admissions remain zero.
Shared global authority, scheduler construction/lifetime, hardware interrupt
contexts, SMP synchronization and all-eBPF boot/BusyBox remain unproven.
No broad rollout is inferred from this private RAM pilot. L1 adds no operation.

Raw: `results/u-load-tick-closures-20261007.tar.gz`, **76 byte-verified
files, 740,654 payload bytes**, SHA-256
`f36a65d6b874a55c4cc49408ce519cf45880f71b84f05d3f5ebcebc6dccb1529`.
Original/lifted tick IR observations, failure logs, actual loaded membership,
all paired outputs, identities, fixture source and types are in that archive.
Cited source/final IR, object, BTF declarations, plugins and test executables
remain under `.build/u-load-tick-closures/`. Redundant intermediate/native
objects (136,394,320 bytes) and expanded raw files were deleted after hash
checks and full archive byte readback.
Object SHA-256:
`03883f9415c8d193213af96781ec980f50ae67cff35412576b830da07e5ff16d`.
Final IR SHA-256:
`c584d7cb3b9098a79b78765e465a14af2eeafefff5b4989b263649867054fdbf`.

<a id="load-tick-closures-reproduce"></a>
## Reproduce

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot loadtick \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-load-tick-closures \
  --results results/u-load-tick-closures-20261007
python3 tools/componentizer/plan/test_asm_locked_rmw.py \
  --plugin .build/u-load-tick-closures/x86.so
python3 tools/componentizer/plan/test_asm_memory_rmw.py
python3 tools/componentizer/plan/test_asm_memory_flag.py
python3 tools/componentizer/idioms/test_global_write_contract.py \
  --tool .build/u-load-tick-closures/write-contract
python3 -m unittest discover -s archive/experiments/m2-busybox-set -p 'test_*.py'
```

<a id="masked-write-closures"></a>

## Original report: `archive/experiments/u-imports/MASKED-WRITE-CLOSURES.md`

<a id="masked-write-closures-original-alps-masked-write-closure--2026-10-07"></a>
# Original ALPS masked-write closure — 2026-10-07

**Three compiled / three stock-admitted / three running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.

`alps_decode_pinnacle` and `alps_decode_rushmore` call the original compiled
`alps_decode_buttons_v3`. All three source bodies have actually loaded FUNC
BTF records. The two root decoders are new configured-image proofs; the
button decoder repeats V's earlier proof and adds no unique image credit.

<a id="masked-write-closures-form-and-soundness"></a>
## Form and soundness

The old saved C++ write analysis refuses this same source with `write is not
an exact scalar BTF field` (exit134). No before-change BPF object exists for
this pilot, so there is no before-change verifier rejection or run to count.
The new generic C++ rule declares complete BTF bitfields in ordinary masked
updates, alongside existing scalar declarations. Its **22 source write
records** comprise twelve ordinary member stores and ten bitfield records.
All bitfield storage accesses remain one-byte stores at record offset36;
their individual bit offsets288–295 and widths1 are recorded separately.

The old storage value must be from this same pointer within the block, with
no intervening possible write. LLVM known bits establish that inserted bits
cannot change the kept region; the changed mask must equal a union of whole
named BTF integer bitfields. AND clearing and constant OR setting have the
same condition. Partial fields, unmatched padding, unions, unrelated old
storage, volatile/atomic operations and possible clobbers stay refused.
The metadata grants no byte-wide field authority, bounds, ownership or lock.
Physical accesses are still checked by the upstream verifier against the
compiled caller's actual writable allocation. Concurrent packed-field
writers need their own source synchronization protocol.

No source instructions change: `llvm-diff-18` reports no differences between
extracted source and the prepared oracle component. Loads from the packet
remain between successive field stores, including when the input aliases
the output. Inlining preserves original bitfield declarations like existing
field/range/global declarations; the pilot itself retains all three actual
source subprograms. No function-name compiler rule, native registration,
argument helper, staged writeback or kernel change is introduced.

<a id="masked-write-closures-tested-protocol-and-limits"></a>
## Tested protocol and limits

The compiled fixture owns one unpublished 40-byte source-BTF `alps_fields`
record, guards and eight bytes of packet storage. Both root decoders execute
in each case, in the two opposite orders. **512 cases** use the independent
packet; **512** alias the six-byte source packet to record bytes33–38,
including flag storage at36. Each bank and order covers all256 initial flag
bytes. Other record and packet bytes vary deterministically with the input.

Each pair observes all initial, intermediate and final record bytes,
independent packet storage before/after, both returns, two guards and inputs.
Independent review confirms returns/untouched flags 0, unchanged packet and
guards, and all record bytes outside offsets0–19/36 unchanged. Both arms
agree on every reported value. This is a bounded differential pilot, not a
proof for all packet values or concurrent mouse processing. The unused
`psmouse` operand stays NULL as permitted by these original source bodies;
no device producer, pointer lifetime, ownership transfer or real hardware
protocol is established.

Canonical admission: **1,759 analyzed instructions**, unchanged 1,000,000
limit; states **4/44/44** (max per instruction / total / peak).
**Four JIT subprograms / 1,995 bytes**, all three source bodies loaded.
No external source implementations or undefined object symbols.
Host: **93 existing write controls, 12 bitfield controls, 12 register-result
checks (including the 1,024-state semantic comparison), 8 stack-borrow
controls and 289 current M2 tests** pass. Host results are diagnostics, not
admissions. The first constant-setting control failure is retained; generic
constant OR recognition resolves it. All 24 recorded identity hashes match.

<a id="masked-write-closures-measurement-and-reproduction"></a>
## Measurement and reproduction

Completed U scoped bodies move **56→59 compiled/admitted/running (+3 each)**;
private writes/consumers **52→55**. One ALPS body overlaps V's earlier proof,
so this step supplies **two new unique configured-image bodies**, pending
M2's independent evidence replay/join. U's scoped count still includes two
queue-body inlining diagnostics. The latest published M2 headline is
**77/21,462**, not incremented by this report. No BusyBox traced credit is
inferred. Complete subsystem/switching admissions remain 0; all-eBPF
boot/BusyBox is untested. Locking/allocation ownership proofs remain open.

Input: saved canonical `20261006-2d3e88d9f` LLVM18.1.3 IR/raw BTF/config/image;
the overwritten `vmlinux` ELF is not used. Execution bed: clean upstream
Linux 7.1.8 `e5604910b9cd2999d749654d202118fa727c1c83` with NET test-run support.
Stock verifier source SHA256 remains
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Raw commands, identities, field/bit tables, controls and complete guest
output: `results/u-masked-write-closures-20261007.tar.gz`.
Cited original/prepared oracle/final IR/object and actual producers remain
in `.build/u-masked-write-closures/`. Final object SHA256
`db124a0361404e35d731515ba44da50e2042a3eabafaf00ed4270f5d7ca2eb00`.
Transitional removal remains delivered in `a2df0567`; no retired generator
is invoked or restored (0/82 present). The archive contains **52 byte-checked
files / 941,583 payload bytes**, SHA256
`c46b95cb32b5ad8abc0275b24b6e989af961b9177a3324c3c289b2acec55db12`.
All members were byte-checked before deleting expanded raw output.
Pruned **26,867,716 intermediate/duplicate build bytes**; cited source,
prepared oracle, final IR and final object remain in the active build.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --pilot maskedwrites \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-masked-write-closures \
  --results results/u-masked-write-closures-20261007
```

<a id="minmax-closures"></a>

## Original report: `archive/experiments/u-imports/MINMAX-CLOSURES.md`

<a id="minmax-closures-coalesced-field-write-closure--2026-10-07"></a>
# Coalesced field-write closure — 2026-10-07

The previous C++ write analysis rejects the original min/max source at
`write is not an exact scalar BTF field`: LLVM coalesces structure assignments
into integer stores spanning two adjacent `u32` fields. The generic rule now
enumerates every complete integer/enum BTF leaf covered by such a store or
fixed record copy. It changes the source-write description, preserving the
instruction, address, alignment, volatility, ordering and branches. Padding,
partial leaves, pointers, unions, bitfields and multi-field atomics are refused.
Zero-length layout markers cover no bytes; the scalar regression exposed the
need to skip them. No permission, pointer trust or ownership is generated.

| Original source closure | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `minmax_running_max` → `minmax_subwin_update` | 2 | 2 | 2 |
| `minmax_running_min` → `minmax_subwin_update` | 2 | 2 | 2 |
| Distinct source bodies, shared callee counted once | 3 | 3 | 3 |

The compiled driver calls both roots, each invoking the intact shared callee.
All three are configured-image functions; none is in the 1,012-function
BusyBox trace. The linked program has four definitions and four direct call
sites, no external source implementation or unresolved indirect call. Private
storage has the source's 24-byte `struct minmax` layout and surrounding guards.
The write report has 38 scalar field records covering six distinct sample
leaves and four local-memory records; these are not 38 distinct fields.

Separate real four-vCPU KVM guests run the compiled BPF closure and the
original source compiled natively. **1,024 cases, eight updates each, zero
differences** in every return and six-word state after every update, plus
guards. The 512 inputs per root include zero/quarter/half/expired windows,
repeated and rising/falling measurements, and unsigned time/value wraparound.
This bounded comparison does not prove arbitrary shared or concurrent callers.

The exact final object passes a fresh stock load in the canonical image too:
**3,868 processed instructions**, unchanged 1,000,000 limit; four JIT
subprograms, 1,023 JIT bytes. Canonical syscall test-run is unavailable;
execution uses the explicitly different post-removal kernel `e5604910b`
with `CONFIG_NET=y`. Source IR, raw BTF, configuration and admission image are
canonical Linux `2d3e88d9f` / LLVM18.1.3. The saved raw BTF still matches the
published pin; the replaced `vmlinux` ELF is not used for this fresh pilot.

All **41 host contract cases pass**, including unchanged instructions,
coalesced/nested copies and the refusal boundaries. The original
`bprm_stack_limits`/`vm_stat_account` control is rerun: **2 compiled / 2
admitted / 2 running**, 1,024 paired cases and zero differences.

U's distinct complete source pilots move **7→10 compiled, admitted and
running (+3 each)**. The independently published M2 headline remains
**16/21,462** pending its evidence join; no whole-subsystem admission or
all-eBPF boot is claimed. General field authority, locks, allocation and
ownership transfer remain unproven. No native binding, caller helper,
substitution, arena adapter or kernel/verifier change is introduced.

Raw: `results/u-minmax-closures-20261007.tar.gz`: `final/` (commands,
identities, write report, both execution serial logs and canonical load),
`field-control/`, `current-host-contracts.log`, `baseline-contract.log` and
the recorded initial failures. Exact object and IR stay in
`.build/u-minmax-closures/`; the scalar control reuses
`.build/u-field-closures/`. Images remain in their existing kernel builds.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot minmax \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-minmax-closures \
  --results results/u-minmax-closures-20261007/repeat
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-minmax-closures/write-contract
```

<a id="null-write-closures"></a>

## Original report: `archive/experiments/u-imports/NULL-WRITE-CLOSURES.md`

<a id="null-write-closures-complete-private-pointer-clearing-bodies--2026-10-07"></a>
# Complete private pointer-clearing bodies — 2026-10-07

The generic C++ write analysis now enumerates complete zero-valued BTF pointer
fields, keeping the original store or memset. Both selected source functions
are complete singleton closures from the configured canonical image.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `pidfs_prepare_pid` | 1 | 1 | 1 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 |

Before this rule, the same extracted IR stops at `write is not an exact scalar
BTF field`. After it, the exact source prototypes and bodies remain as static
members of one compiled fixture program. There are two direct compiled calls
and zero external source implementations. The write contract records three
scalar fields and three pointer clears: `pid.ino`, `pid.stashed`, `pid.attr`,
and `bpf_dynptr_kern.data`, `.size`, `.offset`. The source store/memsets,
alignment and ordering remain unchanged. No kernel or verifier change is made.

Fresh canonical four-vCPU KVM admission reports **5,977 analyzed instructions**
(unchanged 1,000,000 limit), three JIT subprograms and 752 JIT bytes. The loader
reads the actual admitted kernel BTF and records both source bodies and the
driver. Separate four-vCPU native/BPF guests execute **1,024 paired cases with
zero differences**, comparing all cleared fields, guards and unrelated pid
bytes. The descriptor begins with NULL or a real non-owning pointer to a live
private stack word; that word stays unchanged. Pid construction starts with
NULL pointer cells, varied `ino`, and deterministic unrelated bytes whose
pointer representations are neither interpreted nor dereferenced.

This is private construction/borrow clearing. It neither releases a pointee
nor implements destruction, ownership transfer, reference publication or
shared-object authority. The descriptor fixture is ordinary private memory,
not a verifier-owned resource disguised as a dynptr. Full source lifecycle
and caller contexts remain necessary before applying this subset elsewhere.
[Design and limits](2026-10-10-kernel-writes-before-typed-control.md#private-pointer-clearing).

Source IR/raw BTF/config and admission image: canonical Linux `2d3e88d9f` /
LLVM18.1.3. Differential execution reuses the separately identified post-removal
`e5604910b` test bed with NET/test-run enabled. The overwritten canonical ELF
is not used. All 53 host write-contract cases pass, including complete NULL,
volatile NULL, mixed/nested zero spans and refusal of partial/nonzero/copy/
atomic pointer writes, mismatched pointer layouts and nondefault-address-space
NULL stores. Existing scalar/atomic/range/copy checks still pass;
accepted operations are compared before and after analysis. Remaining
ELF/closure-entrypoint host checks pass.

U's distinct source pilots move **12→14 compiled, admitted and running (+2
each)**. Neither new function is in the 1,012-function BusyBox trace. M2's
latest independently joined headline is **24/21,462** (`80999f7d`); this new
pair awaits its join. Complete-subsystem/switching admissions remain zero and
all-eBPF boot is untested. No broad rollout is performed.

Raw: `results/u-null-writes-closures-20261007.tar.gz`, including
`before-contract.log` (old-rule refusal), `final/` (initial bad image path),
`retry/` (first successful object), `final-artifact/` (final orchestration,
identities, write reports, actual BTF members and serial/verifier logs), host
checks and the retired-producer audit. Initial harness failures remain:
the canonical image path was mistyped; an atomic refusal fixture initially
tried to emit BPF instead of using a type-only BTF reference. A diagnostic
request for the unrelated full `dentry` type also found ambiguous BTF tags;
the pilot uses only the exact source argument layouts, without guessing that
pointee's definition. Large IR, objects and tools remain in
`.build/u-null-writes-closures/`; the existing kernel image is reused.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot nullwrites \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-null-writes-closures \
  --results results/u-null-writes-closures-20261007/repeat
```

<a id="p-compile-in"></a>

## Original report: `archive/experiments/u-imports/P-COMPILE-IN.md`

<a id="p-compile-in-p-x86-ir-transitive-compile-in-trial-2026-10-01"></a>
# P x86-IR transitive compile-in trial, 2026-10-01

Input: P round-9's 37 BPF codegen objects and the exact Clang x86 Kbuild
under `results/p-planner-20261001/build/` (Clang 18.1.3; vmlinux SHA-256
`da6a3d3c7df3150d6ed1c069f3ea39fc3c57480d93435175883a01679bc4b100`).
Inventory removes module-level asm metadata only from an analysis copy of IR
and excludes already-bound `.ksyms` declarations. The codegen IR is unchanged.

| Measure | Result |
| --- | ---: |
| Live starting imports | 346 occurrences, 175 names |
| Unique same-build C definitions | 164 names in 60 compiled provider units |
| Original imports defined after linking | 324 occurrences, 164 names |
| Original imports removed by global DCE | 6 occurrences |
| Original imports still external | 16 occurrences, 8 names |
| Compiled component exports bound | 0 |
| Native donor wrappers added | 0 |

Of the 16 remaining original occurrences, 12 are generated operations or
aggregate ABI imports, two are C state, and two call `snprintf`, whose build
has ambiguous definitions. The first expansion exposes 10,294 reachable
inline-asm call-site occurrences across 32 component copies. Two distinct
assembly-provided symbols also appear at the frontier. A second expansion of
ramfs compiled `arch_get_unmapped_area` and its top-down variant from
`arch/x86/kernel/sys_x86_64.c`; it exposed eight more inline-asm sites and a
six-argument local ABI failure. Thus 33/37 closures end at a KOperation or
ABI codegen frontier. These call-site totals include repeated C copied into
different components, not 10,302 distinct machine operations. The remaining
inline asm has 294 distinct text/constraint forms (292 with nonempty asm),
recorded in `P-KOPERATIONS.tsv` with site and component counts. Raw per-call
IR and containing function are under `results/u-imports-auto-20261001/` for P.

At the recursive frontier, there are 5,046 unresolved symbol
occurrences (1,332 names): 4,015 C function references (1,182 names), 913 C
state references (138 names), 14 references to two assembly-provided symbols,
71 generated-operation references (seven names), and 33 references to three
linker-defined symbols without a leaf C/assembly owner. The C functions are
pending further compile-in after the KOperation stops. The state references
need admitted arena roots. No native donor binding was installed, so the
binding-table donor count did not rise; the three linker-defined symbols are
unresolved donor/state candidates, not claimed native bindings.

Four objects still emit BPF ELF after the ramfs expansion. A real four-vCPU
KVM guest (Linux `7.1.8-00168-g8d3607b8e544-dirty`, image SHA-256
`94de0acf10766dd424c260c1ff353965a514fc514f98757d74854bcc47d2d680`)
tried all four: two stop at
missing external BTF, one at a missing program type, and one loads an object
with no recognized program. **Zero programs reached the stock verifier; no
component ran or took over.** Arena compat would provide isolation, not
verification. Raw output: `results/u-imports-p-live-20261001/`,
`results/u-imports-live-providers-20261001/`,
`results/u-imports-auto-20261001/`,
`results/u-imports-auto-frontier-20261001/`, and
`results/u-imports-auto-kvm-20261001/guest.log`.
The guest image was built after P's Clang IR snapshot; full layout parity
between them was not re-established in this trial.

<a id="p-compile-in-global-subprogram-and-state-safe-retry"></a>
## Global-subprogram and state-safe retry

U now promotes surviving C definitions to global BPF subprograms after P's
closure/DCE pass and removes inherited kernel text sections from those
subprograms. Recursive discovery continues along C edges even when another
path has inline assembly. Each intermediate IR is released before the next
link. A retained native writable global stops object emission unless it has
an admitted arena/map root; no such root was supplied for this P batch.

The 37-object bounded first pass at `results/u-imports-state-20261001/`
still defines 324/346 starting import occurrences. Six more are removed by
DCE; 16 stay external. Its reachable frontier has 5,034 unit-symbol rows:

| Frontier class | Rows | Distinct names |
| --- | ---: | ---: |
| Same-build C function, pending further compile-in | 4,008 | 1,173 |
| C state, pending arena root | 909 | 137 |
| Assembly-provided symbol | 14 | 2 |
| Generated operation | 70 | 7 |
| Linker-defined symbol without a leaf owner | 33 | 3 |

There are 10,294 reachable inline-asm call sites in 32 objects, in addition
to the symbol frontier. Thirty closures have retained writable globals
(2,198 unit-global rows, 1,266 distinct names) and stop before BPF emission.
Two fail BPF codegen on unlowered x86 assembly/register operations. Five
emit BPF objects; the ramfs object still has two unresolved C callees, so
its codegen success is not a closed component. Zero compiled-component
exports and zero native donor calls were bound. The 4,008 pending C rows are
**not** counted as donor bindings or as measured `D_L`.

A focused unrestricted recursion for `generic_ro_fops` compiled both
`kernel/locking/qspinlock.c` and `kernel/locking/mutex.c`, then stopped on
five unadmitted writable globals; its 10 retained functions are global
subprograms. Raw: `results/u-imports-cache-smoke-20261001/` and
`results/u-imports-subprogram-readwrite-20261001/`. The unrestricted AIO
expansion reached 118 further provider translation units in two rounds;
the trial was interrupted before closure because its intermediate IR and
provider set exhausted the shared build-space headroom. It is not included
in the 37-object counts.

The five emitted objects were retried in a real four-vCPU KVM guest at
`results/u-imports-state-kvm-20261001/guest.log` (Linux
`7.1.8-00178-gdbabc2008c7d-dirty`, image SHA-256
`4b0b1d9b058fac9af2d80e864feac0ce2fd8bfdeeb1a976dc666c11dbb3b641a`).
Three stop at missing external BTF, one at an untyped `.text` entry, and
one loads an object with no recognized program. **Zero programs reached
the stock verifier or executed.** This image is newer than P's IR build;
layout parity with that build was not established. Arena compat provides
isolation, not verification.

<a id="p-compile-in-reachability-preserving-provider-closure"></a>
## Reachability-preserving provider closure

Whole translation-unit linking retained unrelated source code and globals.
U now internalizes every provider definition except the imported function
roots, drops `llvm.used` export metadata, and runs LLVM global DCE before
linking. This keeps referenced constant and writable global definitions.
The earlier `llvm-extract` trial omitted those global definitions; its raw
directories carry `INVALID.txt` and none of its apparent state reductions
are counted here. A same-name static printk helper from two provider units
links as two local definitions under the corrected pass.

The corrected 37-object run at `results/u-imports-closure-37-20261001/`
still defines 324/346 starting import occurrences. Thirty objects stop on
unadmitted writable state, two fail BPF codegen, and five emit ELFs. The
retained closures have 6,946 inline-asm sites (230 forms), versus 10,294
before provider slicing. Writable state has 1,827 unit-global rows (1,196
names), versus 2,198 before slicing. These remain real blockers.

| Unresolved frontier | Unit-symbol rows | Distinct names |
| --- | ---: | ---: |
| Same-build C function, pending further compile-in | 3,727 | 1,166 |
| C state, pending admitted arena root | 761 | 125 |
| Assembly-provided symbol | 12 | 2 |
| Generated operation | 73 | 10 |
| Linker-defined symbol without leaf owner | 29 | 3 |

No compiled export or native donor call was bound. These pending rows are
static import candidates, not measured `D_L`. A real four-vCPU KVM guest
retried the five ELFs: three failed external BTF lookup, one had no typed
program entry, and one loaded with no recognized program. Zero programs
reached the stock verifier or executed. Raw:
`results/u-imports-closure-37-kvm-20261001/guest.log` (Linux image SHA-256
`8a71103569afcec2639c293ce5e5b4d0b1b700bfcbc091abba52045c9b1e70dd`).
This guest image is newer than the P IR snapshot; layout parity was not
established. Arena compat supplies isolation, not verification.

<a id="p-recursive-leaf"></a>

## Original report: `archive/experiments/u-imports/P-RECURSIVE-LEAF.md`

<a id="p-recursive-leaf-one-hop-same-build-c-closure-2026-10-02"></a>
# One-hop same-build C closure (2026-10-02)

The closed-leaf pass rejects an out-of-cut C slice with any unresolved symbol.
The generic one-hop pass now checks a parent with one unresolved same-build C
dependency, compiles that provider's exact Kbuild IR, and links the slices
only if the complete result has no undefined symbol, indirect call, writable
state, inline assembly, x86 intrinsic, or retained module assembly. It never
rewrites BPF bytecode or binds a native wrapper.

Of 287 prior C candidates, ten parent slices met the one-hop input shape;
they referred to eight distinct providers. One complete closure passed:
`__seq_puts` from `fs/seq_file.c` plus `strlen` from `lib/string.c`. The
other provider slices still expose external references or writable state.
Raw decisions and IR are in `results/u-imports-recursive-leaves-20261002/`.

Replaying the affected `fs/proc/root.c_proc_root_operations` object with the
same P x86-IR input changes its unbound donor edges from 117 to 116:
`__seq_puts` disappears. The retained state table is byte-for-byte equal,
and the outcome remains `unadmitted_state`. Original-import coverage stays
2/2 for this object. Raw baseline/new replay coverage and logs are under
`results/u-imports-recursive-leaves-20261002/{baseline-trial,new-trial}/`.
No new ELF was emitted; no KVM verifier, execution, or takeover claim follows.
Arena compat provides isolation, not verification.

The compact 37-object replay initially exposed a provider-selection bug: a
closed leaf for `__seq_puts` replaced the full `fs/seq_file.o` IR in the
in-cut `proc_mounts_operations` object and hid six sibling callbacks. The
trial now selects full IR for in-cut translation units. A focused replay
restored `proc_mounts_operations` to its prior 15 resolved imports, 55 donor
edges, and identical state table. Replacing that row in the completed
37-object replay gives 147/346 original imports defined by compiled C, 771
unbound static donor edges (772 before), 29 state stops, five codegen
failures, and three ELFs. `coverage-corrected.tsv` is this explicitly
reconciled table; every other row matches the prior 37-object run except
the one `proc_root` donor-edge removal. Two ELFs are byte-identical to the
prior run; the third has identical `.text` bytes but different debug data.
No new guest run was made; the earlier KVM admission evidence remains about
the two previously loaded typed packages.

The out-of-cut `seq_file.o` provider also supplies `seq_putc` and
`seq_write` to `proc_root`. Discovery now emits one multi-root bundle for
all three selected callbacks and their `strlen` dependency. It verifies the
combined IR has no undefined symbol, writable state, indirect call, or
machine operation. All three closed-leaf rows point at that same bundle;
their selection no longer depends on iteration order. The new bundle replay
again gives `proc_root` 116 donor edges and the same state table. An in-cut
`proc_mounts` replay still compiles its six sibling `seq_file.o` callbacks,
with 15 resolved original imports, 55 donor edges, and the same state table.
Raw bundles and focused replays: `results/u-imports-multi-root-20261002/`.

With discovery widened to at most two direct C dependencies, three more
same-build `seq_file.c` helpers close through `num_to_str` and `strlen`:
`seq_put_decimal_ll`, `seq_put_decimal_ull`, and
`seq_put_decimal_ull_width`. The checked multi-root bundle includes all
three, `__seq_puts`, `seq_putc`, and `seq_write`; it has no unresolved
symbol, writable state, indirect call, or machine operation. Seventeen
parents were examined, using 16 provider names; four parents closed,
including the earlier `__seq_puts` case. Raw:
`results/u-imports-two-deps-20261002/promotions.tsv` and `bundles/`.

A focused `proc_root` replay removes exactly those four donor edges, 117→113,
with the same retained state and `unadmitted_state` outcome. They appear in
no other object's prior donor-edge table. Replacing that one row gives the
explicitly reconciled 37-object table at
`results/u-imports-two-deps-20261002/coverage-reconciled.tsv`:
147/346 original imports compiled in, 768 unbound static donor edges,
29 state stops, five codegen failures, and three ELFs. This is a static
compile-in result; no new KVM verifier admission, execution, takeover, or
runtime `D_L` reduction is claimed.

The follow-on pass initially reported zero candidates because it looked for
the original C slices beside the new result table. The scanner now accepts
`--candidate-slices` for chained passes and fails if that directory is absent.
Reusing the original same-build slices, the three-dependency pass examined
16 parents and 18 provider names; none closed. The remaining candidates end
at external references, writable native state, or a missing same-build C
definition. Raw: `results/u-imports-three-deps-20261002/promotions.tsv`.
The reconciled coverage and KVM results above are unchanged.

The strict zero-undefined closure hides C providers whose next calls are
donor-dependent. With `--allow-donor-frontier`, the same generator includes
only state-free, machine-free, direct-call C slices while preserving their
unresolved symbols as counted donor edges. Two of the 16 three-dependency
parents qualify: `blkdev_issue_flush` closes through `bio_init` and
`submit_bio_wait` but exposes five donor calls; `find_task_by_pid_ns` closes
through `idr_find`, whose `radix_tree_lookup` call compiles in under the
existing `lib` boundary. Both bundles pass LLVM assembly and have no retained
writable state, inline assembly, module assembly, or indirect call. Raw
bundles and frontier: `results/u-imports-donor-c-20261002/`.

Focused x86-IR replays of `fat_file_operations`, `ns_file_operations`, and
`proc_root_operations` compile those original imports: resolved originals
rise 147→149/346. Static donor edges change 768→770: FAT replaces one edge
with five (`bio_associate_blkg`, `blk_status_to_errno`, `complete`,
`submit_bio`, `wait_for_completion_io`); the two PID callers each lose one
edge and add none. The three objects retain the same number of writable
roots and remain `unadmitted_state`; 29 state stops, five codegen failures,
and three ELFs remain in the reconciled 37-object table at
`results/u-imports-donor-c-20261002/coverage-reconciled.tsv`. This is
static compile-in evidence, not a runtime `D_L` improvement or new KVM
verifier admission, execution, or takeover. Arena compat is isolation, not
verification.

<a id="population-closures"></a>

## Original report: `archive/experiments/u-imports/POPULATION-CLOSURES.md`

<a id="population-closures-original-population-accounting-closure--2026-10-07"></a>
# Original population accounting closure — 2026-10-07

**Four compiled / four stock-admitted / four running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.

`pcpu_chunk_populated` → `__bitmap_set` and `pcpu_chunk_depopulated` →
`__bitmap_clear` form the complete original direct-call closure. Both callers
are M2's small field/global-write deficits. Two bookkeeping bodies are new;
the bitmap bodies repeat in this distinct caller context.

<a id="population-closures-form-and-soundness"></a>
## Form and soundness

Existing C++ component linking follows LLVM operands to retain the actual
`pcpu_reserved_chunk`, `pcpu_nr_populated` and `pcpu_nr_empty_pop_pages`
definitions and initializers. Without these definitions, the compiler refuses
the source globals with `global write has no exact source storage contract`;
there is no external address or fallback. The field-contract analysis records
**twelve original writes**: four chunk-member, four global, and four symbolic
bitmap stores. It grants neither ownership nor bounds from the declaration.
`llvm-diff-18` reports no instruction differences between extracted source
and its prepared component. Source calling conventions/visibility are
normalized consistently in both arms; source algorithms remain unchanged.

The source BTF chunk occupies 128 bytes; its zero-length `populated` tail begins
at 120. The caller supplies 160 bytes, so four bitmap words occupy 120–151.
The stock verifier follows this actual allocation through the unchanged
subprogram calls, including full-word loops, tail masks and zero-length paths.
No fabricated tail extent or permissions are added. Stock map allocation
bounds do not establish isolation between every C subobject in that map.

No product generator, source/IR text rewrite, per-function lowering,
native kfunc registration, argument helper, code substitution, staged object
copy or kernel change is introduced. C++ produces code; Python only orchestrates
and reports the pilot. The transitional removal remains delivered in
`a2df0567`; its [inventory](2026-10-06-transitional-removal.md)
and clean kernel pin remain unchanged.

<a id="population-closures-tested-protocol-and-limits"></a>
## Tested protocol and limits

The fixture owns one unpublished extended chunk and linked private globals.
One selection starts with zero population bits/counts, populates then
depopulates a range. The other starts with 256 population bits/counts,
depopulates then populates. Initial global totals include the chunk's
contribution. Both ordinary and isolated branches execute, **512 cases each**;
isolated updates leave the global empty-page total unchanged.

Inputs cover 128 starting offsets, 65 lengths (0–63 or 129), eight zero-length
ranges, 760 word crossings and four ranges ending exactly at bit 256. Each
paired record includes the intermediate four bitmap words/two chunk
counts/two globals, every final 160 storage byte, three guards, final globals
and inputs. Both operation orders restore their initial bitmap and counters.
All output-layout checks, guards and independently checked counter identities
pass. The first harness attempt omitted the loader's 40-word output flag;
the object loaded but the harness stopped before execution. That attempt is
preserved, the flag is corrected, and actual/expected output sizes now have a
diagnostic. The earlier inconsistent counter-initialization fixture is also
retained as a control; final credit uses bitmap-consistent counters only.

The chunk is unreserved: the original NULL `pcpu_reserved_chunk` initializer
stays, so its equality branch is not exercised. Other record pointers remain
NULL and are not dereferenced by these source bodies. Real page allocation,
page population, lock ownership, concurrent shared counters and arbitrary
chunk sizes are unproved. Configured source lockdep assertions are absent
from these bodies, which proves no synchronization. This bookkeeping fixture
does not construct or operate a complete Linux per-CPU allocation subsystem.

Canonical admission: **3,808 analyzed instructions**, unchanged 1,000,000
limit; states **13/157/82** (max per instruction / total / peak).
**Five JIT subprograms / 1,550 bytes**, with all four source FUNC BTF records
actually loaded. No undefined object symbols. **93 write-contract host
controls** and **284 current M2 host tests** pass. All 26 producer/artifact
identity hashes match the files used. Host diagnostics are not admissions.

<a id="population-closures-measurement-and-reproduction"></a>
## Measurement and reproduction

Completed U scoped source bodies move **54→56 compiled/admitted/running
(+2 each)**; private writes/consumers **50→52**. Two queue-body diagnostics
remain included in U's scoped count, not independent image-root credits.
The latest independently published M2 headline is **75/21,462**; new U
arithmetic and accounting source proofs await its evidence join. No traced
credit is inferred. Complete subsystem/switching admissions remain 0, and
all-eBPF boot/BusyBox is untested.

Input: saved canonical `20261006-2d3e88d9f` LLVM18.1.3 IR/raw BTF/config/image;
the overwritten `vmlinux` ELF is not used. Execution bed: clean upstream
Linux 7.1.8 `e5604910b9cd2999d749654d202118fa727c1c83` with NET test-run support.
Stock verifier source SHA256 remains
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Raw commands, identities, tables, compiler refusals, controls and complete
guest output: `results/u-population-closures-20261007.tar.gz`.
Original source/prepared oracle/final IR/object and actual producers remain
under `.build/u-population-closures/`. Archive: **62 byte-checked files / 1,613,264 payload bytes**,
SHA256 `1e2a7d21d646cbe222cd0b8a05d662d2e88d1afa8bbf620ce4a864f7c4ca824d`.
Final object SHA256
`6c28ca2b7bcaba4f81c9eca80e2155575b2c3ed2ac4297bce679ccd54a27b916`.
Pruned **179,652,552 duplicate/intermediate build bytes**. All archived members
were byte-checked before deleting the expanded run; removed Python producers
remain **0/82**. The native oracle uses retained prepared `closure.bc`.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --pilot population \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --source-linker .build/u-population-closures/component-link \
  --build .build/u-population-closures \
  --results results/u-population-closures-20261007
```

Build that linker from current `tools/componentizer/component_link/link.cpp`
and `tools/ownership/btf_model.cpp` with LLVM18 and saved libbpf C API/library.

<a id="provider-targets-cpp"></a>

## Original report: `archive/experiments/u-imports/PROVIDER-TARGETS-CPP.md`

<a id="provider-targets-cpp-c-provider-target-handoff-2026-10-05"></a>
# C++ provider target handoff (2026-10-05)

`cut_authority.cpp --provider-targets` reads a previous stock-verifier
coverage table and the C++ split's binding table. It emits exact-name
`id/callee` targets only when the provider both compiled and verified, and
the root has an import or source fallback to that provider. The C++ splitter
consumes this table through its existing provider-target option. No removed
Python generator participates.

The unified orchestrator performs a provisional native cut, applies C++
native authority, then asks the C++ tool for provider targets from the
authoritative binding table and prior admission coverage. It considers only
roots whose authoritative cut emitted a unit, then recuts with those targets.
This binds an admitted provider's source body into the importer for a fresh
compiler and verifier decision; the prior admission alone does not admit the
combined program.

On the recorded matching-image `u-audit` coverage and a partial diagnostic
binding table, the tool found **222 admitted providers and 111 target edges**.
A focused unified extraction of cohort root `vma_set_page_prot` emitted target
`12015/vma_wants_writenotify` and recorded that edge as `compiled_export` in
the final bindings. The LLVM cut fixture passed with the generated table,
including duplicate-edge removal and exclusion of a source-less unavailable
edge. Raw outputs: `results/u-provider-cpp-20261005/`; compiler work:
`.build/u-provider-cpp/`.

The full 1,031-root provisional cut found **823 provider target edges** from
those same 222 recorded admissions. The final raw-tracepoint authority cut
recorded **337 `compiled_export` bindings**; 25 edges occur in 24 units that
survived extraction. Both the previous cut and provider cut emitted 188 units;
843 roots still stopped at unavailable native imports. A paired build of the
24 affected surviving units yielded **0/24 BPF objects before and after**:
23 still stopped at entry shape and one at lowering. The other units were
unchanged, so the canonical compiled count stays **13/1,031, delta 0**.

No guest image or BPF object changed admission in this step. Stock-verifier
admission and composed BusyBox execution remain unmeasured in the unified
pipeline. Historical exact-image cut admission is a separate 891 compiled /
224 admitted result. Arena compatibility provides isolation, not
verification.

<a id="provider-targets-cpp-direct-guest-coverage-input"></a>
## Direct guest coverage input

The recorded guest reload table has `function` and `verified` but no
`bpf_codegen` column. The C++ target generator previously rejected that
table, even though `verified=pass` means an object was built and loaded. Both
the generator and splitter now accept this guest form; a combined compiler
table still requires `bpf_codegen=pass` as well. The LLVM fixture passes both
formats through target emission and the cut.

Against the recorded guest table, the generator reads **224 admitted
providers** and emits **111 edges** on the partial feedback bindings, versus
222 providers and the same 111 edges from the older combined coverage. The
two additional admissions are `arch_align_stack` and
`randomize_stack_top`; neither has an edge in that partial table. On the
full authoritative cut binding table, it sees 4,986 candidate edges,
including source fallbacks unavailable to the provisional frontier. Restricting
to its emitted units gives **32 edges**, seven more than the earlier
provider-first cut found in surviving units. A focused recut of
`atime_needs_update` binds newly exposed `timestamp_truncate` as
`compiled_export`; its BPF build still fails at the unchanged scalar slot
entry. The six roots containing the seven new edges all had that entry-shape
failure in the recorded baseline. These are host decisions only: the current
canonical compiler count remains 13/1,031, and unified admission/composed
execution remain unmeasured. Raw tables and focused run:
`results/u-provider-guest-table-20261005/`.

<a id="provider-targets-cpp-direct-stock-load-feedback"></a>
## Direct stock-load feedback

The C++ splitter and authority tool now also read the loader's direct
`function/accepted` TSV. `accepted=1` is a real stock-verifier guest verdict;
it needs no Python coverage conversion. The LLVM cut fixture exercises both
readers. On the matching-image a306 load table, 17 accepted providers produce
50 exact target edges. None of the five roots whose first diagnostic is
`too many different kernel function calls` has an accepted-provider edge, so
those five programs remain above the unchanged verifier limit after this
provider set is bound. This is a static edge comparison, not a fresh guest
admission count. The next full round must measure any newly affected roots.
Raw stock verdict, target and limit-root tables:
`results/u-provider-stock-20261005.tar.gz`.

<a id="providers-6531"></a>

## Original report: `archive/experiments/u-imports/PROVIDERS-6531.md`

<a id="providers-6531-admitted-providers-on-the-6531-pin"></a>
# Admitted providers on the 6531 pin

The C++ splitter now resolves direct calls through non-interposable LLVM
aliases, including alias chains, before deciding native imports or admitted
providers. Closure mode retains their bodies. The cut regression covers all
three choices and passes with LLVM 18.1.3. The canonical input contains eight
aliases but no calls through them, so this rule itself contributes no gain
to this cohort.

Using the existing admitted-provider binding on the matching 1,006-function
BusyBox cohort gives:

| Measure | Matched U control | Provider round | Change |
|---|---:|---:|---:|
| Compiled | 790 | 791 | +1 |
| Stock-verifier admitted and bound | 22 | 24 | +2 |
| Clean exercised functions | 20 | 21 | +1 |
| Native permission first failures | 234 | 234 | 0 |
| Container-offset first failures | 120 | 120 | 0 |
| Distinct-kfunc limit first failures | 18 | 18 | 0 |
| KOperation permission first failures | 3 | 3 | 0 |

`can_vma_merge_left` and `can_vma_merge_right` both move past load and run
(30 and 18 compiled calls respectively). No admission is lost. Their shared
`is_mergeable_anon_vma` body runs inside the composed providers; its separate
entry is uncalled, explaining the net exercised gain of one. `kernfs_active`
and `tracefs_d_revalidate` also remain uncalled.

The permission total is unchanged because newly compiled `current_time`
stops at `ktime_get_coarse_real_ts64_mg`, and `proc_pid_lookup` now stops at
`find_task_by_pid_ns` after its previous argument diagnostic. The splitter
also includes concurrent lane I native ABI fallback changes (02945347 and
6e83f223); the compiled gain is not attributed to the alias rule alone.

Sixty-three edges bind admitted compiled bodies. Static native candidate
edges fall from 43,025 to 42,972: 55 roots decrease and four increase after
providers expose dependencies. These are static counts; dynamic native-call
`D_L` remains unmeasured. Providers are statically linked bodies, and the
combined importers are admitted again by the stock verifier.

<a id="providers-6531-execution-and-limits"></a>
## Execution and limits

The round rebuilds the 59 affected roots, retains 947 matching-image outcomes,
loads all 791 resulting objects, and substitutes all 24 admissions together
in one composed KVM run. Each guest uses four vCPUs and 2 GiB under the shared
KVM lock. Kernel pin 6531fb1b5 and the control's actual native image/BTF remain
the same. The workload makes 2,148 compiled calls with zero fallbacks, equal
native-control BusyBox stdout and no first divergence. No kernel or verifier
limit changes are included.

An initial diagnostic trial passed raw linker names instead of the existing
C++ native identity table. Fourteen extern failures then masked later
diagnostics, including thirteen call-limit failures. That trial is retained
under `trial-raw-linker-names/` and excluded from the comparison. Corrected
input restores all eighteen call-limit failures and has no extern barrier.

The final alias inventory refactor was host-tested after extraction; with
no canonical alias calls or chains, it changes no executed alias path. Raw
compiler/image identities, build tables, every load verdict, composed logs
and the regression output are in
`results/u-providers-6531-20261006.tar.gz`. IR and images stay under `.build`.
The active generated COMMON set remains 253 IDs within the unchanged 256
bound. The newly generated `get_symbol_offset` ID is absent from that image
and is not a first failure; full native import coverage is not claimed.

Next: supply the missing mutation, context and pointer lifetime contracts
for denied imports, and measure container writes after the import barrier.

<a id="queue-init-closures"></a>

## Original report: `archive/experiments/u-imports/QUEUE-INIT-CLOSURES.md`

<a id="queue-init-closures-private-queue-construction--2026-10-07"></a>
# Private queue construction — 2026-10-07

| Complete original source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `__init_waitqueue_head` | 1 | 1 | 1 |
| `__init_swait_queue_head` | 1 | 1 | 1 |

Both are singleton source closures in the canonical Linux `2d3e88d9f` /
LLVM18.1.3 input. Their three physical parameters remain unchanged: the
source-layout object, name and lock-class key. The latter two are unused in
this configuration; the fixture passes NULL. Saved matching-image addresses
are `ffffffff812a5820` and `ffffffff812a5840`, respectively. Neither function
occurs in the historical 1,012-function BusyBox trace. This is configured-image
closure credit, not additional measured BusyBox execution.

<a id="queue-init-closures-compiler-form-and-soundness"></a>
## Compiler form and soundness

The [written design](2026-10-10-kernel-writes-before-typed-control.md#private-self-pointer-construction-pilot-design)
preceded the pilot. The C++ LLVM/libbpf analysis retains each original
four-byte lock initialization and both volatile eight-byte self-pointer
stores. It records six source writes: two complete numeric-union zero
representations and four bounded subobject borrows from argument 0, offset 8.
The exact BTF destination pointee is `list_head`; no integer address is
recovered, pointer cast authority added or runtime object imported.

The initial stock load rejected the pointer spill from a constructor into its
caller's stack frame. The generic C++ placement pass now uses LLVM's ordinary
IR inliner for a nonrecursive private constructor when its source and
destination borrow derive from the same argument and the actual caller owns
stack storage. LLVM inlining legality is checked. The component linker's
`noinline` staging hint does not prevent this placement; treating it as a
safety restriction reproduced the same rejection, also retained in the raw
evidence. Complete source bodies and their memory operations remain compiled.
The original function/field declaration is retained on the cloned writes.
No verifier or limit changes, bytecode repair or native helper is involved.

The final program has **one actual loaded BTF/JIT function**,
`write_closure_driver`. Both source constructors are inlined into it: ten
surviving instructions are attributed to each constructor across the two
call-order branches, with twelve further attributions to the source's
already-inlined `INIT_LIST_HEAD`. Do not interpret these counts as independent
constructor admissions or three JIT subprograms. Source extraction, final
closure and inlined-body reports are archived; the object has zero undefined
symbols. The stock checker sees the real allocation, GEP, pointer spills and
dereferences in one frame. The field report grants no pointer lifetime or
ownership.

<a id="queue-init-closures-whole-private-state-and-result"></a>
## Whole private state and result

The compiled driver owns two guarded, unpublished 24-byte source objects.
It seeds distinct lock words and all four padding bytes in each object;
both pointer cells initially hold NULL. Both source constructors run in each
case, in both call orders. All four final links are checked against their
actual expected self-address before reporting normalized offsets. Both stored
links of each object are dereferenced to check the opposite link, while the
caller allocation is live. Final lock words, padding, pointer identities and
all surrounding guards are checked. No raw pointer address or state hash is
exported instead of those checks.

Separate **four-vCPU native-source and BPF KVM guests match 1,024 paired
cases, zero differences**. A fresh four-vCPU load of the exact object in the
canonical NET=n image also passes: **6,430 analyzed instructions**, unchanged
**1,000,000 limit**, states per instruction / total / peak **12 / 409 / 93**;
**one JIT subprogram, 632 bytes**. Execution uses post-removal test bed
`e5604910b` with NET/test_run enabled. The canonical saved IR, raw BTF, config,
symbol map and image remain the source of identities; the overwritten ELF is
not treated as a new input. The separate native oracle executes the original
source stores. This is neither substitution into native Linux nor an eBPF boot.

Host results: **18 subobject/zero-storage controls**, **8 placement controls**,
**76 prior write controls**, **11 global-write controls**, and **237 M2 tests**
pass. Negative cases include middle/one-past/adjacent/negative/dynamic
projections, mismatched pointees, partial/nonzero/pointer-bearing/atomic union
writes, uncontracted/unproven-recursion/global/export placement and different source
arguments. Source stores remain byte-for-byte identical through write analysis.
The source report format for modules without projections remains unchanged.
The retired Python product generators remain absent: **0/82** present.

U's distinct scoped source contributions move **39→41 compiled / admitted /
running** (+2 each); the private-write/consumer subset moves **35→37**.
Latest independently published M2 result: **59/21,462** (`b9c45460`); its
current join excludes inlined roots, so these two scoped body proofs add no
headline credit in this run. Complete subsystem admissions and KVM switches stay
zero. Lock acquisition/release, IRQ context, shared publication, ownership
transfer, arbitrary constructor entry contexts and all-eBPF boot remain open.
L1 provides no new primitive for this private construction subset.

<a id="queue-init-closures-evidence-and-reproduction"></a>
## Evidence and reproduction

Raw output, full verifier logs, the rejected frame-spill cases, commands,
source write/body reports, host controls and actual identities:
`results/u-queue-init-closures-20261007.tar.gz` (60426592c29cdcf4cc31f023010069f585a51ce59ad8b2c0913840d4d68f0971).
Cited source/final bitcode, object, BTF fixture header and active tools remain
in `.build/u-queue-init-closures/`; redundant build outputs are pruned after
the archive is checked byte-for-byte: 68 files / 500,988 payload
bytes verified; 173,544,528 bytes of redundant build outputs removed.

Object SHA-256: `c9acf68885e609c9b656526cffcf0c95e1175644084cff0ca6ab479cbd7fa57b`.
Final bitcode SHA-256: `087038405f66dbbe042fb4767be733f431af253b248f88bf46f6c91b5fd92b74`.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot queueinit \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-queue-init-closures \
  --results results/u-queue-init-closures-20261007
```

<a id="readonly-closure"></a>

## Original report: `archive/experiments/u-imports/READONLY-CLOSURE.md`

<a id="readonly-closure-read-only-native-call-closures"></a>
# Read-only native call closures

The C++ cut now computes a read-only, non-sleeping effect summary through
direct calls. A body enters the worklist only when it has no stores, atomics,
volatile accesses or effectful intrinsics. A caller is proven after every
distinct callee is proven. Unknown callees, indirect calls and recursive
cycles never enter the worklist. The regression covers repeated calls, a
local helper without a native BTF entry, a deeper caller, effectful and unknown
dependencies, indirect calls, and both self and mutual recursion.

This supplies the existing import generator's read-only argument check.
It does not infer a returned reference's lifetime, a buffer's size, or an
unproven caller's pointer type. Those stock-verifier checks remain in place.

On the canonical `6531fb1b5` /1,006-function cohort, the body summary grows
from 2,027 to 2,169 matching native/BTF names. Five further imports become
eligible: `auxiliary_match`, `pnp_bus_match`, `serial_base_match`,
`serio_bus_match` and `ebpfos_effect_kfunc_filter`. Their 83 static binding
edges reach 26 roots. These are candidate edges, not dynamic native calls.
Ten other imports progress to their existing buffer-size/type barrier.

The matching image includes both this rule and the previous pure-intrinsic
rule (`e2cb8aa7`): 172 selected native imports and four context wrappers,
versus the control's 164 and four. The standard COMMON hook contains 77 other
IDs, giving 253 within the unchanged 256-entry bound. No kernel source or
verifier rule changes in this experiment. The generated imports and context
includes are byte-identical to the candidate image's build inputs.

The current image has different BTF identities and storage addresses from
the control, so the candidate rebuilds the full source cohort. It reuses
R's frozen C++ pass assets and LLVM 18.1.3, replacing the splitter and generated
authority output. Each stock-admitted object is then loaded and bound together
for the BusyBox workload in a four-vCPU, 2 GiB KVM guest under `kvm.lock`.
Kernel build/LTO hold `kernel-build.lock`; compile workers are capped at four.

The control is R's completed current-pin round:
`results/r-unified-6531-20261006.tar.gz`: 790 compiled /22 stock admitted /
21 clean running, 234 first native-permission failures, 120 container-offset
failures, 18 distinct-kfunc-call-limit failures and three KOperation permission
failures. The candidate full round completed as follows:

| Measure | Control | Candidate | Change |
| --- | ---: | ---: | ---: |
| Compiled | 790 | 790 | 0 |
| Stock admitted and bound | 22 | 22 | 0 |
| Clean exercised functions | 21 | 20 | -1 |
| First native-permission failures | 234 | 234 | 0 |
| Container-offset failures | 120 | 120 | 0 |
| Distinct-kfunc-call-limit failures | 18 | 18 | 0 |
| KOperation permission failures | 3 | 3 | 0 |

Every stock-load verdict and first diagnostic is identical. `kernfs_active`
was uncalled in the candidate workload; `tracefs_d_revalidate` was uncalled
in both. No admission gain or permission-cluster reduction is claimed.
The candidate composed all 22 admitted objects in one guest: 1,829 compiled
calls, zero fallbacks, equal BusyBox stdout and no first divergence. The
control recorded 4,805 compiled calls; this experiment does not establish
that the change caused the different invocation counts.

The 234 first denied callees classify as 142 missing mutation/context
contracts, 67 missing pointer-return lifetimes, 12 missing buffer-size/type
contracts, four void-result effect contracts, three missing non-sleeping body proofs
for the tracing program type, three foreign-pointer cases, two unsupported
arguments and one unsupported result. None of the eight added native IDs is
one of these first denied callees. Registering those remaining calls as
ordinary unrestricted functions would lose effects or lifetime checks;
BTF prototypes alone do not provide those contracts.

Raw candidate build, image-interface comparison, generated tables, regression
and control reports: `results/u-readonly-closure-20261006.tar.gz`.
`identities.json` records the actual splitter source/binary and frozen pass
identities; `comparison.json` records the identical load rows and denied
callee classes. The candidate image and compiled artifacts stay under
`.build/u-effect-active/`, with one active kernel build.

<a id="refcount-inc-closures"></a>

## Original report: `archive/experiments/u-imports/REFCOUNT-INC-CLOSURES.md`

<a id="refcount-inc-closures-private-source-incrementdecrement-closure--2026-10-07"></a>
# Private source increment/decrement closure — 2026-10-07

**Two compiled / two stock-admitted / two running**, **1,024 paired cases,
zero differences** in separate four-vCPU native/BPF KVM guests. The exact
object also passes a fresh load in the saved canonical stock image.

| Original configured-image body | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `refcount_inc.3570` | 1 | 1 | 1 |
| `refcount_dec_if_one` (repeated body, new composed caller) | 1 | 1 | 1 |

This extends the numeric reference-counter protocol subset. Ownership
acquisition, alias invalidation, last-put destruction and shared concurrency
remain unproved. There is no general get/put proof or new L1 service.

<a id="refcount-inc-closures-original-source-and-verifier-form"></a>
## Original source and verifier form

Both full source bodies come from matching Linux `2d3e88d9f` linked IR. They
have no external source implementation or unresolved indirect target. Existing
C++ section lowering drops only `.smp_locks` metadata; existing LLVM MC lifting
emits the original locked 32-bit fetch-add and compare-and-exchange. Preserve
the increment's zero/negative/overflow branches, volatile saturation store
and the decrement's release ordering. `CONFIG_BUG=n` has already eliminated
warning output; this pilot does not delete a warning path from the source.

The increment's LTO symbol lacks its own source-image FUNC BTF record. The
existing C++ direct-debug-origin recovery supplies its nominal `refcount_t`
parameter declaration from complete saved BTF layout agreement. It grants
neither bounds nor reference ownership. Source write analysis records exactly
three four-byte `refcount_struct.refs.counter` footprints: atomic increment,
volatile saturation and atomic decrement. It changes metadata/ABI preparation,
not the source protocol. `llvm-diff-18` finds no source instruction differences
between extraction and the prepared native oracle.

A compiled caller owns a 24-byte private allocation for the entire sequence:
two 8-byte guards, the 4-byte counter and explicit 4-byte padding. Both unchanged
source bodies verify as static subprograms with that actual pointer extent and
alignment. Neither counter operation constructs an owned object. Deliberately
invalid numeric inputs exercise the source error/saturation behavior, rather
than pretending every input is a valid acquired reference.

The canonical stock verifier processes **166 instructions**, under its unchanged
1,000,000 limit, with **13 total/13 peak states**. Actual loaded BTF records contain
the driver and both source bodies; **3 JIT subprograms /460 bytes**. Native/BPF
execution uses the post-removal `e5604910b` stock test bed with NET/test-run;
canonical admission uses the saved matching image. Neither is an all-eBPF boot
or native-function substitution.

<a id="refcount-inc-closures-lto-symbolbtf-name-observation"></a>
## LTO symbol/BTF name observation

The first complete object was admitted and executed, but the runner's final
membership check refused `refcount_inc.3570` because LLVM emits its source debug
name, `refcount_inc`, into FUNC BTF. The failure and both complete guest logs
remain in `name-control/`; no successful summary was fabricated for that run.

The C++ read-only body reporter now emits `--names`: exact defined LLVM symbols
paired with their debug names in the final module. Missing, empty or duplicate
debug names are refused, not resolved by removing suffixes. The runner compares
the complete table with actual loaded FUNC records before joining those symbols
and surviving inline scopes to source roots. This is an evidence correction;
it does not alter IR, bytecode, BTF, verifier rules or callable permission.
First and final objects have the same SHA-256. Components with ambiguous debug
names still need unambiguous emission/offset attribution before this reporter
can credit them; no arbitrary whole-image name matching is inferred.

Five controls pass: renamed symbol, explicit linkage name, ambiguous name,
missing scope and empty name. Thirteen existing parameter/global declaration
controls and 302 current M2 host tests pass. Retired product generators remain
absent, 0/82. Transitional removal stays delivered at `a2df0567`; kernel is clean.

<a id="refcount-inc-closures-cases-and-independent-review"></a>
## Cases and independent review

Each selection runs 512 cases. One increments then decrements; the other
decrements then increments. Initial values cover zero/one, nearby positive
counts, signed overflow, saturation/dead bit patterns and unsigned wraparound,
with neighboring offsets. There are 171 distinct initial 32-bit counts and
2,048 source calls. The source increment keeps its atomic operation even on the
zero/saturation cases. The one-to-zero decrement succeeds four times; 526 final
counts are saturated. Guards and padding remain unchanged in all cases.

`refcount_inc_review.py` independently computes 32-bit source bit-pattern
semantics and checks all 6,144 reported values in each guest: return,
untouched indicator, final/intermediate/initial counts and guard value.
This finite sequential fixture establishes neither contention schedules,
termination of get-unless-zero retry loops nor general ownership/lifetime.

The earlier proposed bitmap reservation exports are absent from this pin;
none was synthesized or substituted. This result credits only the two source
counter bodies above, with one distinct new image body.

<a id="refcount-inc-closures-count-change-and-reproduction"></a>
## Count change and reproduction

U scoped compiled/admitted/running bodies **60→61 (+1 each)**. The numeric counter
subset moves 4→5; private write/consumer bodies stay 56, including two queue
inlining diagnostics. M2's latest published headline is **84/21,462** after its
key-erasure replay; the new LTO-named counter body awaits independent join.
It is absent from the 1,012-function BusyBox trace. General locks, allocation/
ownership, complete subsystem switching and all-eBPF boot/BusyBox remain open.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot refinc \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-refcount-inc-closures \
  --results results/u-refcount-inc-closures-20261007/repeat
python3 archive/experiments/u-imports/refcount_inc_review.py \
  results/u-refcount-inc-closures-20261007/repeat/native-kvm.log \
  results/u-refcount-inc-closures-20261007/repeat/bpf-kvm.log
```

Raw: `results/u-refcount-inc-closures-20261007.tar.gz` (byte-verified archive).
It contains 87 files /300,239 payload bytes, SHA-256
`33e625bed9f9f55b2806720b4984016322195b269432e2de7a4875663379a16e`.
Cited source, prepared closure/oracle/final IR and object remain in
`.build/u-refcount-inc-closures/`; 113,272,220 bytes of duplicate/unused
intermediate builds are pruned after their needed evidence is retained.
Images are reused and large IR stays out of results.

Final object SHA-256:
`99322c009cb39f0d007f42d73d83eab5d4140b25a26866eb95327621b2f699f1`.
Final IR SHA-256:
`9d6f6cad0d47a10923406cbdea190a19a118b69c69241eea03d63570f85e71b5`.
All 29 recorded artifact/producer identities still match after the run; full
IR/BTF/config/image/libbpf/compiler and unchanged verifier identities stay in
the raw report. No changed canonical ELF is used for these declarations.

<a id="refcount32-closures"></a>

## Original report: `archive/experiments/u-imports/REFCOUNT32-CLOSURES.md`

<a id="refcount32-closures-complete-private-32-bit-counter-bodies--2026-10-07"></a>
# Complete private 32-bit counter bodies — 2026-10-07

The original configured `refcount_dec_if_one` and `refcount_warn_saturate`
bodies compile together with a private compiled fixture caller. Neither has
an external source callee. This extends the tested numeric counter subset;
it does not implement reference ownership, lifetime transfer or destruction.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `refcount_dec_if_one` | 1 | 1 | 1 |
| `refcount_warn_saturate` | 1 | 1 | 1 |
| Distinct bodies | 2 | 2 | 2 |

The existing C++ section pass removes only `.smp_locks` metadata. The existing
MC lifter handles the original locked 32-bit compare-and-exchange and its
success flag. The source volatile saturation store remains. Write analysis
records two exact four-byte `refcount_struct.refs.counter` footprints, one
atomic and one volatile, using the canonical `refcount_t` BTF layout. No
instruction-level rule, kernel change, native import or permission is added.
Canonical `CONFIG_BUG=n` has already eliminated warning output and the event
switch from source IR; the experiment does not remove an observable warning.

Separate real four-vCPU native/BPF KVM arms compare **1,024 paired cases,
zero differences** in returns, counter post-state and guards. Inputs cover
zero, one, nearby counts, signed boundaries, saturation boundaries and
wraparound bit patterns. The successful one-to-zero case and unsuccessful
CAS cases are both present. A compiled caller owns the full four-byte aligned
counter; no live native object is imported or taken over. These sequential
private observations do not establish races, alias invalidation or ownership.

The exact object passes a fresh stock load in the canonical image too:
**84 processed instructions**, unchanged 1,000,000 limit; three JIT
subprograms, 325 JIT bytes. Source IR/raw BTF/config/admission image are
canonical Linux `2d3e88d9f` / LLVM18.1.3. Paired execution uses the separately
identified post-removal `e5604910b` test bed with NET/test-run enabled. The
replaced canonical ELF is not used; the saved raw BTF matches the source pin.

The C/libbpf loader now records function membership from the loaded program's
kernel BTF. It preserves BTF diagnostics separately from program logs and
refuses to credit a typed closure when libbpf discarded optional BTF. This
addresses the observed discarded-BTF problem recorded by lane V. A fresh
function-info request asks only for the function array: reusing returned
map/JIT counts without their output buffers initially failed the metadata
query. Both initial failures remain in raw output. Code and verifier semantics
are unchanged by this reporting fix.

The min/max regression still has **3 compiled /3 admitted /3 running**,
1,024 paired eight-update cases and zero differences, with four source/driver
function records in both admitted images. Repeated controls add no functions.
All 41 host write-contract cases and the remaining ELF/closure-entrypoint
host checks pass.
U's distinct source pilots move **10→12 compiled, admitted and running (+2
each)**. M2's published headline is **21/21,462** after joining the preceding
min/max pilot; these two counter bodies await its independent join. Neither
is in the 1,012-function BusyBox trace. Whole-subsystem admission and all-eBPF
boot remain unproven; general lock/allocator/ownership producers remain open.

Raw: `results/u-refcount32-closures-20261007.tar.gz`: `final/` (commands,
identities, actual admitted BTF members, write reports, paired serial logs
and canonical admission), `minmax-control/`, `host-build.log`,
`host-contracts.log` and the initial
metadata-query failures. Large objects/IR stay in `.build/u-refcount32-closures/`
and `.build/u-minmax-closures/`; existing images are reused.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot refcount32 \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-refcount32-closures \
  --results results/u-refcount32-closures-20261007/repeat
```

<a id="rtc-return-closures"></a>

## Original report: `archive/experiments/u-imports/RTC-RETURN-CLOSURES.md`

<a id="rtc-return-closures-caller-owned-rtc-aggregate-result--2026-10-07"></a>
# Caller-owned RTC aggregate result — 2026-10-07

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 wrapper and its
entire direct-call closure compile, pass the stock verifier and run together:

| Original source body | Compiled | Stock admitted | Running | New distinct U body |
| --- | ---: | ---: | ---: | ---: |
| `rtc_ktime_to_tm` | 1 | 1 | 1 | 1 |
| `rtc_time64_to_tm` | 1 | 1 | 1 | 0 |

Clang already represents the structure return as `void(result *, nanoseconds)`
with a hidden `sret` argument. The new C++ rule retains that pointer and every
body instruction, removes the target-specific ABI marker, and describes the
actual pointer/void signature in emitted defined-function BTF/debug types.
Source formal argument numbers shift by one; source locations stay. Both
compiled callers and callees use that explicit ABI. The same preparation is
used for the separately executed native oracle; no native entry adapter runs
in the BPF arm.

The write analysis maps result argument zero to the source return record.
Saved matching-image BTF omits this wrapper's FUNC record. A narrow fallback
selects its unique complete `rtc_time` record only when source debug record
name, size, integer field names, signedness, offsets and widths agree with BTF
and the LLVM storage layout. No other pointer argument receives a contract
without its source prototype. Ambiguous, signed-mismatched, nested or pointer
records are refused by this fallback. Coerced aggregate returns and general
by-value arguments remain unsupported. See the [design and soundness
argument](2026-10-10-kernel-writes-before-typed-control.md#caller-owned-aggregate-return-storage).

The source graph contains exactly two definitions and the wrapper-to-calendar
call. The final graph adds the fixture and its two source calls. There are
**zero external source implementations or undefined object symbols** and no
external data dependency. Original wrapper zeroing and all nine calendar
stores remain: eighteen scalar field records at their physical argument
positions. The existing arithmetic lifter reports `changed=4 unmapped=0`.

The compiled owner supplies private, aligned, 36-byte result storage. It calls
the wrapper, then independently computes a nanosecond ceiling using unsigned
magnitude and calls the original calendar export into another private object.
It compares all nine fields, surrounding guards, four bytes of padding and
the answer's sentinel tail. Those checks are fixture observations, not runtime
guards inserted into the source functions. Source division and branches stay.

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. Inputs cover all twelve months, calendar years
1677–2262, negative sub-seconds, exact second boundaries, leap/century
boundaries and signed nanosecond extremes `LONG_MIN`/`LONG_MAX`.
Fresh stock admission of the exact object in the canonical four-vCPU image
analyzes **6,018 instructions**, with the unchanged **1,000,000 limit**;
max states 9 / total 232 / peak 119. Actual loaded BTF retains both original
source bodies and driver: **three JIT subprograms, 1,646 JIT bytes**.

Failures are preserved in the archive. The initial prototype-only rule stopped
at the missing source FUNC. A later fixture used signed division unsupported
by BPF codegen; its independent ceiling calculation now uses unsigned
magnitude. The third attempt admitted and ran but compared hexadecimal native
output with decimal BPF output: numeric decoding found 1,024 equal pairs,
while raw text differed. The final run uses decimal in both arms and performs
fresh canonical admission plus both execution guests; raw CASE lines match.

Execution uses the separate `e5604910b` NET/test-run bed; canonical admission
uses its NET=n source image. The overwritten canonical ELF is not used:
source IR/config/maps and saved raw BTF remain the recorded inputs.
No kernel change, native import, argument helper or substitution is involved.
This proves the tested private result protocol, not shared RTC authority,
hardware/clock behavior, general allocation or ownership transfer, locking,
arbitrary entry contexts, switching or all-eBPF boot.

All **74 write-contract host controls** pass, including aggregate layout and
signedness refusals, shifted ordinary pointer arguments, native explicit-ABI
execution and normal BPF codegen. ELF/entrypoint checks, the 100,000-call
runtime reference model and **183 M2 working-checkout host tests** pass.
Removed Python producers remain absent (0/82). U's distinct scoped
compiled/admitted/running bodies move **31→32 (+1 each)**; the write subset
moves **27→28**. M2's latest published set remains **50/21,462** (`995c0717`)
pending its join of this wrapper. The wrapper is a configured symbol, absent
from the historical BusyBox trace. Complete subsystem/switching admissions
remain zero.

Raw: `results/u-rtc-return-closures-20261007.tar.gz`, **144 byte-verified
files, 689,790 payload bytes**, SHA-256
`a71ff9aa404bf6a116d37afc28977becb30b80caa5cb67a9e9801aab7e821455`.
Cited source/final bitcode, exact object, layout header and binaries stay in
`.build/u-rtc-return-closures/`; the object SHA-256 is
`a593350e708bfe53d90d7b76ec4fa695c20a9d05e4123242509cc0d0c0d747ab`.
Redundant own intermediate outputs and expanded raw logs are removed only
after their hashes and byte-for-byte archive readback have been checked.

Reproduce (the measured run reused the prior RTC pilot's current C++ linker;
its binary and source identities are recorded in the archive):

```sh
mkdir -p .build/u-rtc-return-closures
sh tools/componentizer/component_link/build.sh \
  .build/u-rtc-return-closures/component-link \
  .build/u-rtc-return-closures/subprograms.so
python3 archive/experiments/u-imports/run-write-closures.py --pilot rtcreturn \
  --source-linker .build/u-rtc-return-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-rtc-return-closures \
  --results results/u-rtc-return-closures-20261007
```

<a id="rtc-write-closures"></a>

## Original report: `archive/experiments/u-imports/RTC-WRITE-CLOSURES.md`

<a id="rtc-write-closures-private-rtc-constructorconsumer-closure--2026-10-07"></a>
# Private RTC constructor/consumer closure — 2026-10-07

Three original canonical Linux `2d3e88d9f` / LLVM18.1.3 bodies compile,
pass the stock verifier and run together in a compiled private caller:

| Original body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `rtc_time64_to_tm` | 1 | 1 | 1 |
| `rtc_tm_to_time64` | 1 | 1 | 1 |
| `rtc_valid_tm` | 1 | 1 | 1 |

The source graph has three definitions and no remaining callee, indirect or
assembly dependencies. LTO-inlined calendar helpers remain inside the bodies.
The existing C++ component linker follows their IR operands to retain the
original twelve-byte `rtc_days_in_month` initializer. The read-only C++ body
report now lists retained data definitions; ordinary LLVM extraction selects
those initializers and bodies. Python reads only these reports and orchestrates
the C++/LLVM tools. It produces no source, IR or object repair.

The write analysis records all nine complete four-byte `rtc_time` fields.
The existing arithmetic lifter reports `changed=4 unmapped=0`. Original
stores, validator branches, table accesses and signatures remain; no
per-function lowering or native effect service is introduced. The exact
source BTF declaration is 36 bytes. The caller owns that unpublished object,
constructs it through the original conversion export, then invokes the
original inverse conversion and validator on the same allocation.

Separate **four-vCPU native and eBPF KVM guests match 1,024 paired cases,
zero differences**. Cases exercise all twelve months, epoch zero/-1,
2000's leap-day boundary, the non-leap centuries 1900/2100, and the final
second of year 9999. Round trips and validation are checked, including eight
deliberately invalid field cases. Every calendar byte, guard, surrounding
padding and answer sentinel tail is retained in the comparison. The source
validator's table-index check remains in the admitted code.

The exact object also passes fresh admission in the canonical four-vCPU
image: **2,949 analyzed instructions**, unchanged **1,000,000 limit**;
max states 8 / total 152 / peak 115. Actual loaded BTF retains the three
source bodies and driver: **four JIT subprograms, 1,858 JIT bytes**.
The final graph has four compiled driver-to-source calls; the object has
no undefined symbol. The loader reports two *selections*, independently of
the source body count, correcting its former ambiguous `functions=2` label.

The initial whole-module clone retained unrelated kernel file assembly;
the lifter stopped before codegen with an invalid-register diagnostic.
That failure is kept. LLVM extraction from the C++-selected module now keeps
its data initializers and selected bodies, omitting unrelated module assembly.
Source inline assembly and unresolved calls remain visible. An unresolved
object symbol stops the pilot rather than becoming a native dependency.

Execution uses separately identified `e5604910b` with NET/test-run support;
canonical admission uses its NET=n source image. Source IR, config and saved
raw BTF are canonical; the overwritten canonical ELF is not used. There is
no kernel change, native object takeover, caller helper or substitution.
This establishes private constructor/consumer behavior, not shared RTC
authority, hardware/clock access, arbitrary caller contexts, SMP, ownership
transfer or all-eBPF boot. Locking, allocation and owned references remain open.

ELF/entrypoint checks, the 100,000-call runtime reference model and **179
current M2 working-checkout host tests** pass. Removed Python producers
remain absent (0/82). U's distinct scoped bodies move **28→31
compiled/admitted/running (+3 each)**. M2 independently joined the prior
time pilot: **44→46/21,462** in `9e2df3d2`; these RTC bodies await its join.
They are configured symbols but absent from the historical BusyBox trace.
Complete-subsystem/switching admissions stay zero. Fourteen foreign dirty
transitional cleanup regions remain untouched under the shared git rule.

Raw: `results/u-rtc-write-closures-20261007.tar.gz`, **66 byte-verified files,
3,048,597 bytes**, SHA-256
`3c43e098e314536b3f4c2bb34d7d6e0035fcbf3c7ed8cf8fac1f66ac46cc3f05`.
Source/final bitcode, exact object, fixture declarations and binaries stay in
`.build/u-rtc-write-closures/`. Ten redundant own outputs (135,359,028 bytes)
were deleted after recording their hashes; expanded raw logs were deleted
after byte-for-byte archive verification.

Reproduce with the current C++ component linker (its exact build command is
recorded in `linker-build-command.json` inside the archive):

```sh
mkdir -p .build/u-rtc-write-closures
sh tools/componentizer/component_link/build.sh \
  .build/u-rtc-write-closures/component-link \
  .build/u-rtc-write-closures/subprograms.so
python3 archive/experiments/u-imports/run-write-closures.py --pilot rtc \
  --source-linker .build/u-rtc-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-rtc-write-closures \
  --results results/u-rtc-write-closures-20261007
```

<a id="status"></a>

## Original report: `archive/experiments/u-imports/STATUS.md`

<a id="status-u--effect-rules-2026-10-09"></a>
# U — effect rules, 2026-10-09

Completed canonical WK `181325Z`: **13,893 compiled / 2,809 own-body admitted /
2,584 closure-complete** of 20,965. Concurrent delta **+75 admitted / +47
closure-complete**, without exclusive U attribution. All original **14 U
regression bodies are restored**. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing closed record/link writer, core `init_rt_rq` (no new rule) | Recorded WK store rejection → **one targeted canonical-stock named admission / complete load**, 1,664-byte writable argument; **full WK delta pending** | **Incomplete**: separate native KVM completed 4,096 cases; matching L1 admitted the eBPF body, but the runner requested the wrong BTF name before execution (**zero eBPF cases**). 208 observations / 42 windows prepared. Failed attempts retained. Raw: `results/u-self-links-20261009.tar.gz`; summary: `results/u-self-links-20261009/summary.json`. New narrow contracts frozen while testing the operator-approved typed-object memory model. |
| Retire per-variable CPU arrays; retain original Linux section and CPU-index signatures | **0 new functions**. Canonical stock four-vCPU KVM accepts the actual `.data..percpu` but rejects its pointer producer BTF (`Invalid type_id`); typed-base read/write admission is **open**. Standard kfunc returned-memory bounds start at the returned address, whereas GS returns a relocation delta; relabeling it would be unsound. No replacement representation; GS sites remain unresolved. **WK retirement delta pending** | **Not run: prerequisite failed.** Load-only controls: existing `this_cpu_off` read admitted, write rejected read-only, delta dereference rejected scalar. Assembly pass builds; seven host suites pass, including unchanged original scheduler bodies/signatures and ordinary-memory controls. Raw: `results/u-percpu-base-20261009.tar.gz`; summary: `results/u-percpu-base-20261009/summary.json`; rule: `docs/idioms/per-cpu-pointers.md`. This continuation audits the upstream return contracts; no new execution or admission claim. Audit and four selected writer type-pass diagnostics: `results/u-next-effects-20261009.tar.gz`, `results/u-next-effects-20261009/summary.json`. |
| Close copy-only mixed saved-address choices across complete records; preserve optional siblings | Core `rcu_cblist_flush_enqueue`: **0 → 1 named admission / complete load**, canonical stock four-vCPU KVM, required **24 / 24** bytes and optional **16** bytes; all **21 BPF slots unchanged**. **Next sole full WK gain pending** | Separate canonical native / existing L1 eBPF four-vCPU KVM: **4,096 pairs / zero differences**, ten observations / two windows. Destination window: **1,024 empty + 1,024 nonempty** source lists; source window: **608 NULL + 1,440 supplied** callbacks. Original native body unchanged. Host: **seven contracts / two nullable graphs / 24 exclusions**, existing writers **26 / 27 / 21**. Raw: `results/u-store-patterns-20261009.tar.gz`; summary / coverage: `results/u-store-patterns-20261009/summary.json`, `coverage.json` |
| Prove full-width literal pointer markers in declared mutable numeric opaque storage | Core `bpf_iter_kmem_cache_new`: **0 → 1 named admission / complete load**, required **eight-byte** writable argument, paired canonical stock four-vCPU KVM. All **four BPF instruction slots unchanged**. **Next sole full WK gain pending** | Separate four-vCPU KVM: native canonical Linux / eBPF existing L1 image, **4,096 pairs / zero differences**, marker word and return observed; original native body unchanged under LLVM diff. Canonical image admitted the differential but its test-run returned unsupported (`-524`); both attempts retained. Host: **ten contracts / sixteen excluded views / one excluded atomic**, writer regression suite **26 / 27 / 21**. Raw: `results/u-literal-effects-20261009.tar.gz`; summary: `results/u-literal-effects-20261009/summary.json` |
| Close cross-record constructor graphs through fixed scalar effects and decoded KOperation footprints | Core `tlb_gather_mmu_fullmm`: **0 → 1 named admission / complete load** in paired canonical stock four-vCPU KVM; separate required **128-byte / 1,216-byte** writable arguments, original body unchanged under LLVM diff. **Next sole full WK gain pending** | Separate matching-image four-vCPU native/eBPF KVM: **4,096 pairs / zero differences**, **11 field/topology observations / three windows**, original native body unchanged under LLVM diff. Private objects and sequential atomic count updates; no concurrent ownership claim. Host: **six constructors / 22 exclusions**, BTF repeat stable. Raw: `results/u-constructor-effects-20261009.tar.gz`; summary: `results/u-constructor-effects-20261009/summary.json` |
| Preserve stock optional writable memory for closed source-record writers, including identical-layout static defaults | Core `trace_set_ring_buffer_expanded`: **0 → 1 named admission / complete load** in paired canonical stock four-vCPU KVM; original **seven-instruction body unchanged**. NULL accepted; read-only and one-byte-short records rejected at the incoming call. **Next sole full WK gain pending**; this step was not in frozen `212020Z` | Separate four-vCPU native/eBPF KVM: **4,096 pairs / zero differences**; **2,048 NULL/default + 2,048 supplied-record calls**, both objects observed, **3,904 observed field changes / zero unexpected or unselected writes**. Original native body unchanged under LLVM diff. New host suite: **four eligible / eleven excluded**. Raw: `results/u-record-effects-20261009.tar.gz`; summary and coverage: `results/u-record-effects-20261009/summary.json`, `coverage.json` |
| Canonicalize only selected exact effect loops; clean up only after actual unrolling | New regression `rcu_segcblist_advance`: **0 → 1 named admission / complete load** in paired canonical stock four-vCPU KVM, using WK's frozen type pass and the original extracted source body. Late unconditional LCSSA introduced pointer PHIs even when no loop was unrolled, breaking its field-write proof. **Next sole full WK verdict pending**; current WK type recovery also admits the old loop variant, so no exclusive gain claimed | Original native body unchanged under LLVM diff. Separate four-vCPU native/eBPF KVM: **4,096 pairs / zero differences**, all **14 observations / three windows**, **1,601 cases with observed field changes**. Private record/leaf inputs; sequential results, no concurrent RCU claim. Three loop host suites pass. Raw: `results/u-loop-normalization-20261009.tar.gz`; summary: `results/u-loop-normalization-20261009/summary.json` |
| Earlier cleanup guard (`67163d94`) plus existing V atomic writer contracts (`a03e02b1`) | **All original 14 U regressions admitted in completed WK `181325Z`**: twelve loops and two stores. **Three formerly rejected core atomic writers now admitted and closure-complete**: `ring_buffer_record_enable`, `ring_buffer_record_disable`, `refcount_dec_if_one`. These gains overlap the concurrent full-run total | `nr_processes`: **4,096 pairs / zero differences**, all 256 CPU masks, varied counts; `refcount_dec_if_one`: **4,096 pairs / zero differences**, counts 0–64, **63 observed decrements**. Separate four-vCPU native/eBPF KVM, unchanged original native bodies. Raw: `results/u-regressions-20261009.tar.gz`, `results/u-store-targeted-20261009.tar.gz`. Completed WK rows: `results/u-loop-normalization-20261009/wk-confirmation.json` |
| Existing return-address lowering, no new rule | WK's **106 unimplemented-opcode failures** split into **104 missing return-address descriptors** and two unsupported call ABIs. Three affected core bodies compile with existing matching-image L1 descriptors: `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`, `stop_one_cpu`. **No new canonical admission** | Compilation diagnostics only; no new execution claim. Raw: `results/u-opcode-targeted-20261009.tar.gz` |

The new loop repair leaves unselected loops unchanged and adds no bounds,
non-nullness, authority or verifier-budget change. Exact selected loops still
use upstream LLVM unrolling and preserve volatile/atomic effects. An unrelated
pointer-loop control is instruction-identical under LLVM diff; finite-effect,
constant-count and exact-count host suites pass.

WK's other two U losses, `absent_pages_in_range` and `mark_ptr_or_null_reg`,
are **not_checked**: their load entries hit the unchanged jump limit before
independent body verdicts. They are unmeasured, not new body rejections. No
loop/limit probe, full-image batch or per-CPU extension was launched. The
earlier unrestricted nullable candidate was discarded; the new optional
rule requires an explicit original-argument NULL observation and reproves
the complete field graph. The older writer host suite's stale expectations
are now repaired: existing numeric union views, full-slot clears and strided
scalar fields are checked as supported, while const objects, owned storage,
partial pointer slots, escapes and uncovered bounds remain excluded. All
actual writer bodies remain unchanged under LLVM diff; supported outlining
of a folded read-only body is measured separately from `.text` offsets.
Frozen WK and current compiler suites pass **26 writer / 27 source-layout
contracts / 21 exclusions**, including extraction, stale-extent rejection,
definition order and BTF idempotence. Optional controls still pass **4 / 11**.
This continuation changes tests only: **no new admissions or execution claim**.
Raw: `results/u-field-effects-20261009.tar.gz`; host summary:
`results/u-field-effects-20261009/summary.json`. Older failed attempts remain
in the compressed evidence. Timer writers already have required contracts in
WK `212020Z` units; no duplicate rule or U whole-image batch was added.

Paired admission used canonical stock image `2d3e88d9f`, LLVM **18.1.3**;
differential used existing L1 pin **`8ec9354cb`**, Linux **7.1.8+ #26**, image
**`07ec62c0109ae`**. Canonical assets stay in
`/workspaces/canonical/20261006-2d3e88d9f/`. Completed raw outputs are compressed;
the temporary U builds were removed. WK is the only full-image runner;
`212020Z` was already frozen before these repairs. Earlier evidence is in git
history. **Per-CPU instance arrays and their CPU-argument ABI rewrite are retired.** The original-area GS base rule is open after the canonical stock control; U owns it entirely.

<a id="time-write-closures"></a>

## Original report: `archive/experiments/u-imports/TIME-WRITE-CLOSURES.md`

<a id="time-write-closures-private-time-outputs--2026-10-07"></a>
# Private time outputs — 2026-10-07

Two original canonical Linux `2d3e88d9f` / LLVM18.1.3 bodies compile, pass
the stock verifier and run together in a private compiled caller context.
Both have singleton source closures; neither depends on an external source
implementation. The C++ source/final graph reports, undefined-symbol report
and actual loaded BTF membership are retained with the result.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `set_normalized_timespec64` | 1 | 1 | 1 |
| `time64_to_tm` | 1 | 1 | 1 |

The existing C++ write-contract analysis records ten complete output fields:
two eight-byte `timespec64` fields and eight `tm` fields (seven four-byte
integers and one eight-byte year). It also records three local stack writes.
Original stores, normalization loops and function signatures remain. The
existing C++ signed-division lowering reports `changed=3 unmapped=2`; the
two remaining statements are the original empty tied-memory assembly in
normalization, accepted by LLVM's BPF backend without an x86 instruction or
native call. No new per-function rule or kernel service is introduced.

The fixture owns unpublished 16-byte and 40-byte objects with their exact
source BTF layouts and surrounding guards. For 512 seeds it invokes each
source export, retaining all bytes of its output, including calendar padding,
and the unused answer tail. Seconds range from -2,208,988,800 to
37,869,163,200. Nanoseconds include negative, subsecond and overflowing
values; four signed offsets span day boundaries. Actual bounded integer
construction is visible to stock caller-context verification. The unselected
object and both guards must remain unchanged. The native arm independently
checks nanosecond normalization by division/remainder and calendar field
ranges, then compares its original-source output with eBPF.

Separate **four-vCPU native and eBPF KVM guests match all 1,024 paired
cases, zero differences**. The exact object also passes fresh stock admission
in the canonical four-vCPU image: **1,809 analyzed instructions**, unchanged
**1,000,000 limit**; max states 14 / total 96 / peak 62. Actual admitted BTF
retains both source bodies and the driver: **three JIT subprograms, 2,024 JIT
bytes**. There is no unresolved object symbol. Source and final C++ graph
reports retain the two source definitions and both driver-to-source calls.

Execution uses separately identified `e5604910b` with NET/test-run support;
canonical admission uses the original NET=n image. Source/config/saved raw
BTF are the canonical inputs; the overwritten canonical ELF is not used.
No kernel change, native function substitution or argument helper is used.
This is private output behavior, not shared clock state, general write
authority, arbitrary-input termination, SMP ordering or all-eBPF boot.

The first fixture assertion included three stack records in its output-field
set and failed before codegen; its failure and records remain in raw output.
The corrected assertion distinguishes local allocation writes from output
fields. ELF/entrypoint host checks, the 100,000-call runtime reference model
and **175 current M2 working-checkout host tests** pass. Removed Python
product generators remain absent (0/82).

U's distinct scoped bodies move **26→28 compiled/admitted/running (+2 each)**.
The independently committed M2 headline is **44/21,462** pending its
join. `set_normalized_timespec64` has 556 historical trace events;
`time64_to_tm` is configured but absent from that trace. Those facts do not
prove their live BusyBox caller contexts. Complete-subsystem and switching
admissions remain zero; all-eBPF boot is untested. Fourteen foreign dirty
transitional cleanup regions remain untouched under the shared git rule.

Raw: `results/u-time-write-closures-20261007.tar.gz`. Source/final bitcode,
exact object, fixture declarations and binaries remain in
`.build/u-time-write-closures/`; redundant intermediate outputs are deleted.
The orchestration now also runs the existing read-only C++ body-graph tool
for source and final IR and records undefined symbols without modifying them.

```sh
python3 archive/experiments/u-imports/run-write-closures.py --pilot timewrites \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-time-write-closures \
  --results results/u-time-write-closures-20261007
```

<a id="timespec-arithmetic-closures"></a>

## Original report: `archive/experiments/u-imports/TIMESPEC-ARITHMETIC-CLOSURES.md`

<a id="timespec-arithmetic-closures-closed-time-arithmetic--2026-10-07"></a>
# Closed time arithmetic — 2026-10-07

The transitional removal remains delivered (`a2df0567`, clean kernel
`e5604910b`). This step proves the
[field-write/aggregate design](../idioms/kernel-writes.md) on
`timespec64_add_safe`, `ns_to_timespec64` and the complete original
`set_normalized_timespec64` callee. No native binding, entry helper, kernel
change or rollout is introduced.

<a id="timespec-arithmetic-closures-generic-compiler-placement"></a>
## Generic compiler placement

Source x86 LLVM returns small records in registers and flattens their by-value
arguments. The BPF frontend chooses a different aggregate ABI. Preserve the
source LLVM call types inside the component; ordinary `InlineFunction` removes
local aggregate-return interfaces while retaining every source body operation.
The C++ [subprogram pass](../../tools/componentizer/component_link/register_results.h)
selects exact direct calls only, with local/non-variadic/non-noinline definitions
and an acyclic defined direct LLVM callee graph. Escaping/public interfaces,
indirect/missing callees, recursion, incompatible call types and musttail calls
remain unsupported. Inline assembly stays and still requires instruction
lifting and dependency resolution. This is not a general cross-component
by-value ABI converter.

Source debug scopes survive, and original field/range/global write declarations
stay on cloned writes with their function identity. Existing nested declarations
are preserved. No result buffer, extra object, inferred bounds/ownership,
source guard or alternative implementation is created. Standard LLVM inlining
preserves instruction effects and ordering; it neither edits BPF bytecode nor
changes verifier rules. The source-ABI test driver is also compiled LLVM code;
it supplies no entry or adapter for native Linux callers. The separate native
oracle retains original aggregate calls and original assembly.

<a id="timespec-arithmetic-closures-results-and-controls"></a>
## Results and controls

| Object / caller context | BPF compilation | Admitted source bodies | Running source bodies | Differential evidence |
| --- | --- | ---: | ---: | --- |
| Same stack caller, register-call placement disabled | Fails: aggregate returns unsupported | Not attempted | 0 | No BPF execution |
| Register calls inlined, earlier map-backed operands | 3 bodies compiled | 0 | 0 | 1,024 native cases; no BPF cases |
| Register calls inlined, caller-owned stack operands | 3 bodies compiled | 3 | 3 | 1,024 paired cases / 0 differences |

The baseline compiler diagnoses `aggregate returns are not supported` in both
new source functions and `only small returns supported` at their call sites.
Its ordinary internalization/stack-placement pipeline is otherwise the same.
This identifies the actual codegen barrier removed by the new generic pass.

The earlier map-backed caller instead compiles the complete object but loses
nanosecond bounds on field reload. The original normalization loop hits
`BPF program is too large. Processed 1000001 insn`; limit remains 1,000,000,
states 4/10,012/10,012. It is retained as a rejected control. Caller-owned stack
admission does not repair that context or establish general shared-field ranges.
Neither source loops nor source normalization/saturation branches were deleted.

Final fresh canonical admission: **650 analyzed instructions**, unchanged limit
1,000,000; max states per instruction 1, total/peak states 25/25. The execution
bed reports **two JIT subprograms / 1,962 bytes**: driver plus original
normalizer. The loaded program has FUNC BTF for both. Its source instruction
scopes retain `timespec64_add_safe` (16 instructions) and `ns_to_timespec64`
(42), plus the already source-inlined division helper. The two new bodies are
admitted inside the containing driver, not as independent JIT functions.
The original six write records remain: two exact `timespec64` member writes
and four private stack writes/initializations.

**Two new bodies move completed U compiled/admitted/running coverage 52→54**,
private write/consumer coverage 48→50; the normalizer repeats. U includes two
previous inlined queue diagnostics. M2 currently publishes **73/21,462**; these
two configured-image source admissions await its join. No traced-root credit,
complete subsystem, shared ownership, switching admission or boot is inferred.

<a id="timespec-arithmetic-closures-caller-and-observations"></a>
## Caller and observations

Separate native and BPF arms run in real four-vCPU KVM. The driver owns one
64-byte frame containing guards and all three original time records, and
observes every byte plus input seconds/nanoseconds and final scalar fields.
One selection constructs positive normalized operands through the original
normalizer, then calls the original safe-add export. It covers carry and
saturation at TIME64_MAX, zero seconds, large valid sums and overflowing sums.
The second selection uses original nanosecond conversion exports on positive,
negative, zero, ±1, second boundaries, S64_MAX and S64_MIN inputs. No negative
operand is passed to the safe-add API, whose source requires positive normalized
operands. Two selections × 512 seeds produce **1,024 full-state matches**.
This is bounded evidence in that private caller context, not universal
functional equivalence or independently callable argument-range contracts.

Host: **12 register-result controls**, including an actually transformed
aggregate/counter-effect IR pair with 1,024 native pre/post comparisons;
**eight existing stack-borrow controls** and **279 current M2 tests** pass.
The plugin and closure build pass. Host diagnostics are not KVM admissions.

<a id="timespec-arithmetic-closures-evidence-and-reproduction"></a>
## Evidence and reproduction

Canonical Linux `2d3e88d9f`, LLVM18.1.3, saved matching IR/BTF/config/image at
`/workspaces/canonical/20261006-2d3e88d9f/`; the overwritten `vmlinux` ELF is not
used. The unchanged stock verifier SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Execution bed: clean upstream Linux 7.1.8 pin
`e5604910b9cd2999d749654d202118fa727c1c83` with NET test-run support; image SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Fresh canonical admission image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Exact final object SHA256
`7cbe477837be71cd61d23cb1084f1450b003bb301b1fc75cecd0f46631748a2c`.

Raw: `results/u-timespec-arithmetic-closures-20261007.tar.gz`, **86 files /
5,060,093 payload bytes**, SHA256
`b4312204e0b225825ac3e3dea6a7726f471616fbc31193f66dab78fd9c63c1b8`.
All archived files were byte-checked before removing the expanded run.
Commands, producer/artifact hashes, write tables, source-scope membership,
compiler failures, rejected-map guest and all final guest outputs are included.
Original source/oracle IR, final IR/object, baseline IR and actual producers/
runners remain under `.build/u-timespec-arithmetic-closures/`; rejected-map
final/object remain under its `map-operands-control/`. Pruned **101,869,167**
redundant build bytes. Deleted Python producer presence remains **0/82**.

```sh
python3 archive/experiments/u-imports/run-write-closures.py \
  --pilot timespecarith --source-abi-driver \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-timespec-arithmetic-closures \
  --results results/u-timespec-arithmetic-closures-20261007
```

General shared write authority and complete lock/allocator/owned-reference
producer-consumer closures remain open. No per-function lowering cases are used.

<a id="tracing-cut-authority"></a>

## Original report: `archive/experiments/u-imports/TRACING-CUT-AUTHORITY.md`

<a id="tracing-cut-authority-tracing-cut-authority-reaches-the-native-image"></a>
# Tracing cut authority reaches the native image

The latest completed 5ed unified round has 216 first load failures in
`native_kfunc_permission`. I matched each diagnostic to a C++ authority report
generated from that round's 4,863 native candidates and exact image BTF:

| First denied callee classification | Roots |
| --- | ---: |
| Mutable pointer needs an effect contract | 143 |
| Pointer result needs a lifetime contract | 40 |
| Existing L1 effect, absent from the tracing set | 9 |
| Void result needs an effect contract | 7 |
| Foreign pointer | 6 |
| Not proved non-sleeping for tracing | 5 |
| Pointer needs size or type | 4 |
| Unsupported argument | 1 |
| Eligible typed import | 1 |

`bpf_ebpfos_effect_mb` now belongs to the existing non-sleeping L1 effect
set. That set is registered through the standard kfunc API for component
TRACING programs as well as syscall programs. Its existing flags remain in
force, including `KF_NORETURN` for the fatal BUG effect. A four-vCPU KVM
load of the `mb` probe denied the ordinary FENTRY program (`-EACCES`) and
admitted the same component program. No probe was attached or executed.

The native-round orchestrator now asks the C++ splitter and BTF authority
tool for the cut table before building the native image, passes the generated
include to Kbuild, and repeats authority resolution against the built image.
If the image changes the generated entries, it rebuilds with that table and
checks again. Bootstrap units are deleted after retaining the table and raw
logs. Python only orchestrates the C++ code generation.

For the archived 997-function 4bce source cohort, the C++ cut produced 4,861
candidate names. Its canonical Clang image selected 27 non-sleeping typed
tracing imports. A separate GCC kernel build based on the subsequent
`12cafedb2` kernel revision exposed only six of those from its own BTF;
the C++ tool emitted a six-entry include from that image and its Kbuild
completed without unresolved BTF IDs. In a four-vCPU KVM load, an ordinary
FENTRY call to generated scalar import `__accumulate_pelt_segments` was
denied (`-EACCES`), and the component call was admitted. The different
image BTF inventories are recorded separately; the GCC image is not the
canonical matching image.

Raw diagnostic TSVs and kernel build: `results/u-permission-5ed-20261005/`
and `results/u-permission-4bce-20261005/`. Raw guest logs and image hashes:
`results/u-tracing-nonsleep-20261005/` and
`results/u-tracing-generated-20261005/`.

**Matching-source unified result:** on the frozen 12cafe 1,004-root cohort,
the generated table matched the built image's BTF on the first comparison
(27 entries). The four-vCPU KVM round built **145**, admitted and substituted
**22**, and ran **18** clean functions: 6,177 compiled calls, 17 fallbacks,
identical workload output and no divergence. Native permission is the first
barrier for **3**, and typed container offset for **21**. The dominant first
barrier is now **824 unavailable native imports at extraction**; those roots
never reach a verifier load. The three remaining permission names are
`bpf_ebpfos_effect_tsc` (two roots) and `vdso_fault` (one). Raw full round:
`results/u-12cafe-native-20261005/`.

The preceding 5ed matching-source round was 730 compiled / 12 admitted /
11 running with 216 native permission first failures. Its source cohort and
runtime differ from 12cafe, so **216→3 is a first-class comparison across
rounds, not a paired gain**. A separate unchanged-object 12cafe control
retained 730 compiled objects and admitted 14, up from 12 on the earlier
image; `io_serial_in` and `io_serial_out` passed the new L1 I/O permission.
That control has no composed count and cannot measure a matching-source
compiler gain. The repository's newer 26081 pin is also unmeasured here.

The 143 mutable-pointer and 40 pointer-result cases in the 5ed audit cannot
be registered from BTF alone without losing verifier-visible effect or
lifetime rules. Their source-backed callees stay in the cut's compiled
fallback; otherwise the import remains unavailable. The remaining 824
extraction failures need a separately measured generic binding or operation,
and the 21 typed container offsets need pointer provenance/field access work.

On the `983303c45` pin, the non-sleeping TSC effect was still registered in
the sleepable syscall set. Kernel `c775e673d` moves that existing scalar
effect to the non-sleeping set, which is also registered for component tracing
programs. A paired four-vCPU KVM load of the identical TSC probe and libbpf
loader denied ordinary tracing on both images. Component tracing was denied
on `983303c45` and admitted on `c775e673d` (`-13` to `0`). The probe was
loaded only, not attached or executed. Raw build and guest logs, object hash,
and image hashes: `results/u-tsc-20261005.tar.gz`. This directly resolves the
TSC permission for the two roots observed in the 12cafe unified round; their
end-to-end outcomes still require a matching-source unified rerun.

<a id="vma-protection-closures"></a>

## Original report: `archive/experiments/u-imports/VMA-PROTECTION-CLOSURES.md`

<a id="vma-protection-closures-private-vma-protection-closure--2026-10-07"></a>
# Private VMA protection closure — 2026-10-07

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 source closure compiles,
passes the stock verifier and runs together:

| Source body | Compiled | Stock admitted | Running | New configured-image credit |
| --- | ---: | ---: | ---: | ---: |
| `vma_set_page_prot` | 1 | 1 | 1 | 1 |
| `vma_wants_writenotify` | 1 | 1 | 1 | 0 |
| `vma_fs_can_writeback` | 1 | 1 | 1 | 0 |

The two helpers repeat [V's earlier closure](../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md).
The new writer is in the matching saved image map and historical BusyBox trace
(38 events). Both source call edges remain, and the actual admitted program
contains all three source bodies, the driver and its fixture callback. The
object has **zero undefined symbols and external source implementations**.

<a id="vma-protection-closures-compiler-form-and-private-owner"></a>
## Compiler form and private owner

The source protection computation, notification branch and local volatile
read stay intact. The write analysis records exactly the original volatile
eight-byte `vm_area_struct.vm_page_prot.pgprot` store at offset 24; five other
write records describe private source stack operations. The current C++
component linker retains actual `protection_map`, `__supported_pte_mask` and
zero-initialized `noop_backing_dev_info` definitions. No protection table,
protection algorithm or native object is recreated by the fixture.

The production instruction pass now invokes the existing LLVM MC private
bit-string-update lifter, previously reached by V's diagnostic pipeline.
The two source non-LOCK bit updates lift (`changed=2 unmapped=0`), retaining
volatile accesses and compiler barriers. Aligned, unescaped private storage
and unused flags remain required; shared, published, unaligned or LOCK
updates remain unsupported. No new native primitive or verifier permission
is introduced.

Saved source BTF contains duplicate recursive VMA and ops records from
different compilation units. Standard libbpf structural deduplication maps
equivalent records to one source description; genuinely different layouts
remain distinct and rejected. Fixture records reached through an argument's
members are selected from that exact BTF graph, with by-value traversal and
at most one pointer hop. A tag name alone cannot select an unrelated layout.
Neither rule changes a guest BTF type, pointer kind, lifetime or write authority.

The compiled fixture owns an aligned 192-byte VMA and 112-byte ops record,
with NULL file/mapping state. Callback-presence profiles use actual compiled
`fixture_fault` addresses, with its real declared prototype. The driver calls
that export separately; the Linux predicates only inspect its presence.
After the source call, fixture pointer identities are checked before clearing
those cells for address-independent observation. All 192 VMA and 112 ops
bytes are compared, including flags, protection and every unrelated byte;
VMA guards are checked. Copies into the answer buffer are observations only,
not source-object copy-in or staged writeback.

The [design and limits](2026-10-10-kernel-writes-before-typed-control.md#private-vma-protection-update-pilot-design)
preceded the measured pilot. Actual bounded caller allocations supply the
stock verifier's writable pointer facts. L1 needs no additional operation
for this private subset. General shared write authority, mmap synchronization,
real file/mapping writeback, source ops-table callback invocation, CPU-dependent
later mask updates, hardware page-table effects, ownership transfer, switching
and all-eBPF boot remain unproven.

<a id="vma-protection-closures-measured-result-and-failures"></a>
## Measured result and failures

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. Every low permission/shared-bit combination is covered;
four callback-presence profiles have 256 cases each. Six initial and five
final protection values occur; 760 cases change the protection. Neighboring
SOFTDIRTY/HUGETLB/UFFD_WP/PFNMAP storage bits and an initial high protection
bit vary. Some source features are configured out; those inputs do not prove
the absent feature. The full normalized object state, rather than a digest,
is retained on every row. The native arm executes the original source and
x86 assembly separately, providing the protection oracle.

The exact object also passes fresh canonical four-vCPU stock admission:
**10,352 analyzed instructions**, unchanged **1,000,000 limit**;
max states 13 / total 413 / peak 114. Actual loaded BTF retains all five
program bodies: **five JIT subprograms, 2,271 JIT bytes**. Execution uses
the separately identified `e5604910b` NET/test-run bed; canonical admission
uses the original NET=n image. Saved IR/raw BTF/config/maps supply the source;
the overwritten canonical ELF is not used. There is no kernel change.

The archive preserves four failed attempts. First, the production pass
leaves two bit updates unlifted. Second, equivalent duplicate VMA BTF records
stop fixture generation. Third, the larger byte-comparison fixture exceeds
BPF codegen's stack budget. Moving observation reads to the answer buffer
allows codegen; fourth, stock admission rejects a combined stack of 528 bytes.
The final fixture removes redundant guards around the read-only ops record,
retaining VMA guards and full normalized post-state. Source bodies and verifier
limits remain unchanged. All three final guests complete successfully.

All **76 write-contract controls** pass, including exact member-derived
fixture selection and conflicting-layout refusal. Production MC host
comparison matches **24,192 complete word-array pairs**; seven unsafe controls
remain unlifted. ELF/entrypoint checks, the 100,000-call runtime reference
model and **185 M2 working-checkout host tests** pass. Python producers
removed by `bf36c005` remain absent (0/82).

Net new scoped source credit: **one compiled/admitted/running function**;
U's contribution **32→33**, private writers/consumers **28→29**. Repeated V
helpers receive no new credit. Latest M2 set is **52/21,462** (`98fe0bd3`),
including the prior RTC aggregate result and V's CPU-capacity update; this
writer awaits its join. Complete-subsystem/switching admissions remain zero.

Raw: `results/u-vma-protection-closures-20261007.tar.gz`, **158 byte-verified
files, 529,165 payload bytes**, SHA-256
`b01d557f09bedbfeea5b7b9a7b12ce66061c3d391421146a377fb2251b8a9ee5`.
Cited source/final bitcode, exact object, header and binaries stay in
`.build/u-vma-protection-closures/`; exact object SHA-256
`4a9009c8a025ca55d9cf146f0d0b738150c1b2fec01f1e9ac95340d079f1d586`.
Own redundant intermediate outputs and expanded logs are removed after
recorded hashes and byte-for-byte archive readback.

Reproduce with the current C++ linker (the measured run reused the prior
RTC pilot's linker; its binary/source identities are recorded):

```sh
mkdir -p .build/u-vma-protection-closures
sh tools/componentizer/component_link/build.sh \
  .build/u-vma-protection-closures/component-link \
  .build/u-vma-protection-closures/subprograms.so
python3 archive/experiments/u-imports/run-write-closures.py --pilot vmaprot \
  --source-linker .build/u-vma-protection-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-vma-protection-closures \
  --results results/u-vma-protection-closures-20261007
```


## Atomic raw-hook report before historical relocation

The raw-route loader was removed during the end-state pivot. Its source link below names the original commit, not a current build input. Commands and raw artifact names retain their historical context.

# Atomic effect registration for raw components

The current pinned 1,031-function BusyBox cohort has 13 BPF compiler
candidates and six stock-verifier loads. Its recorded load table reports two
atomic effect calls rejected because the raw tracepoint hook did not register
them: `recalc_sigpending` (`atomic_or8`) and `set_personality_64bit`
(`atomic_and8`). Composed execution has not been measured.

Kernel commit `9d339108f` registers the existing byte and word atomic effect
kfuncs for component raw tracepoint programs using the standard kfunc ID set.
The non-atomic, non-sleeping effect set stays on the syscall hook. The same
component-only filter applies to both hooks; the byte compare-exchange set
gets the same raw registration. No verifier rule or budget changes.

The reused U kernel build linked successfully. A four-vCPU KVM guest loaded
the **same 13 recorded BPF objects** using
[`raw_component_load.c`](https://github.com/eunomia-bpf/ebpfos/blob/fe667406/archive/experiments/u-imports/raw_component_load.c), which selects the component
flag for raw tracepoints and adds `BPF_F_SLEEPABLE` only for other program
types. Six loaded, seven failed. The two targeted first failures moved from
"calling kernel function ... is not allowed" to "args#0 pointer type UNKNOWN
is not supported". Both pass permission lookup and fail the stock verifier's
typed-pointer check. The measured counts are **13 → 13 compiled, 6 → 6
admitted, composed unmeasured → unmeasured**. The remaining failures are one
missing extern BTF and four read-only field accesses. This guest uses the
current development kernel and is a focused admission comparison, not a
matching-image BusyBox composition result.

Raw evidence: `results/m2-unified-typed-measurement-20261005/stock-loads.tsv`
(before); `results/u-atomic-raw-20261005/kernel-build.log`,
`guest-typed-flags.log`, `qemu-typed-flags-exit-code.txt`,
`kernel-image.sha256`, and the saved diagnostic loader source (after).
An initial guest run with the prior M2 loader reached the current kernel's
program-flag check with raw tracepoints marked sleepable and returned `EINVAL`
before verifier logging; `guest.log` records that harness failure.

The next admission step is a generated, BTF-typed field accessor with M3
ownership rights for these object fields. Passing a `void *` into the atomic
effect cannot preserve the task pointer's BTF type, and a cast would not
provide the required ownership check.


## Copy ABI report before condensation

# U — effect compiler rules, 2026-10-10

[WK](../../experiments/wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
`212020Z`: **13,893 compiled / 2,829 own-body admitted / 2,602 closure-complete**
of 20,965; no exclusive U attribution. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve complete-record copy ABI before address lowering | **1 restored in scoped stock KVM:** `copy_irq_alloc_info`, WK ready-checkpoint store regression. Frozen body rejects at instruction 22; corrected body admits (`processed 36 insns`). **Full WK delta pending.** Rebuild preparation and packet consumers. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. No new write authority or memory representation. |
| Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
| Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../idioms/kernel-writes.md). |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../idioms/per-cpu-pointers.md). |
| Existing frame-address lowering with matching L1 descriptors | **Pending WK.** Clean kernel pin `c8da94d59`, canonical configuration, image #32. Three affected core bodies compile; 104 RETURNADDR rows are candidates, not predicted admissions. | Four-vCPU KVM: two scalar observations admitted/executed; two dereferences rejected (`invalid mem access 'scalar'`). JIT contains each MOV. No source-PC differential claim. |

## Regressions and next WK check

The original **fourteen U loop/store regression bodies are restored**.
Active `001808Z` has eight previously admitted GS bodies failing compilation.
The ready checkpoint has eight offset rejections, the store loss restored
above, and five **not checked** before their bodies. CPU losses need a sound
memory model; arrays would change Linux addresses. The `show_stat` loss is
repaired by the packet rule above; WK must measure admission in its next run.
No full run, new loop probe or narrow memory contract was launched. The copy
fix must apply before preparation expands the source memcpy; changing only
the later BTF pass cannot recover the lost argument meaning.

Of 106 active opcode failures, 104 report RETURNADDR (`opcode: 22`); the
existing frame lowering needs descriptors absent from the canonical image.
WK can select the verified matching image/BTF with
`--kernel-build /workspaces/repository/.build/u-endstate-kernel`; fresh
compilation is required. `stop_one_cpu`, `__kmalloc_cache_noprof` and
`__kmalloc_cache_node_noprof` emit using frozen WK passes and this image BTF.
The other two opcode rows also have call-ABI failures. No native replacement
or new memory representation was added.

Latest raw archives (`results/`): `u-frame-image-20261010.tar.gz`,
**`u-copy-regression-20261010.tar.gz`**; earlier archives remain as cited.
Summaries distinguish diagnostics, admission and execution.
[Packet replay](../../archive/experiments/u-imports/replay-packet-lifetimes.py) changes one frozen pass.
[Frame image control](../../tests/koperation-frame-image.cpp) is a descriptor
smoke test; [copy control](../../tests/record-copy-regression/README.md) runs the
actual body. Initial BTF failures and recovered serial transport are retained.
Canonical assets stay in place;
only the active L1 kernel build is retained.

[Earlier rounds and the incomplete `init_rt_rq` execution](2026-10-10-u-imports-rounds.md#status).


## Completed loss scope report before condensation

# U — effect compiler rules, 2026-10-10

[WK](../../experiments/wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
`001808Z`: **13,851 compiled / 2,813 own-body admitted / 2,605 closure-complete**
of 20,965. Compared with `212020Z`: -42 compiled, -16 admitted (37 gained,
53 lost), +3 closed. No exclusive U attribution; all-eBPF boot/BusyBox untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve complete-record copy ABI before address lowering | **1 restored in scoped stock KVM:** `copy_irq_alloc_info`, WK ready-checkpoint store regression. Frozen body rejects at instruction 22; corrected body admits (`processed 36 insns`). **Full WK delta pending.** Rebuild preparation and packet consumers. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. No new write authority or memory representation. |
| Call-scoped lifetimes for compiler-owned scalar packets | **Pending WK.** Restores compilation: `show_stat` (33 packets, **384-byte** stack) and `event_trace_init_fields` (11, **80-byte**, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
| Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../idioms/kernel-writes.md). |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../idioms/per-cpu-pointers.md). |
| Existing frame-address lowering with matching L1 descriptors | **Pending WK.** Clean kernel pin `c8da94d59`, canonical configuration, image #32. Three affected core bodies compile; 104 RETURNADDR rows are candidates, not predicted admissions. | Four-vCPU KVM: two scalar observations admitted/executed; two dereferences rejected (`invalid mem access 'scalar'`). JIT contains each MOV. No source-PC differential claim. |

## Open and next WK check

Fourteen earlier U loop/store bodies restored. The completed round's
[53 admission losses](../archive/experiments/u-imports/wk-001808-losses.csv), extracted from
`results/wk-20261010T001808Z/per-function.jsonl.gz` and its function delta:
eight GS compilation failures; 13 offset body rejections; three scalar-pointer
body rejections; the copy store loss above; one return-register body stop
(`map_lsapic_id`, instruction 17, **`R0 !read_ok`** recovered from the cached
verifier member); **27 bodies
unmeasured** after entry/earlier checks exhausted loop or instruction limits.
These are verdict scopes, not per-rule attribution. CPU losses need sound
memory; arrays change Linux addresses. The frozen round predates the packet
and copy repairs; their next full-run admission remains pending. Copy repair
must precede preparation's memcpy expansion.

WK's diagnostic parser omitted `!read_ok`; its fix passes **49 host report
tests**, including this observed named-body failure. Admission counts are
unchanged. The CSV preserves both the frozen empty message and its recovery.

106 opcode failures: 104 RETURNADDR (`opcode: 22`) lack canonical descriptors; two also fail ABI. WK needs fresh compilation with `--kernel-build /workspaces/repository/.build/u-endstate-kernel`. Frozen passes/matching BTF emit `stop_one_cpu`, `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`. No native replacement, new representation, full run, loop probe or narrow memory contract.

## Evidence extracts

[Control counts/verdicts/timings](../archive/experiments/u-imports/control-results-20261010.csv) and
[priority outputs](../archive/experiments/u-imports/current-task-priority-20261010.csv) extract the retained
summaries and copy admission audit. Each CSV is under 18 KB. The priority
extract includes the canonical guest's `-524` test-run failure and the later
five matching L1 outputs; it establishes valid-task reads only.

Raw archives under `results/`, retained: `u-copy-regression-20261010.tar.gz`
(actual copy admission/execution); `u-packet-lifetimes-20261010.tar.gz`
(generic ABI differential); `u-packet-core-replay-20261010.tar.gz` and
`u-packet-state-replay-20261010.tar.gz` (compilation positives/negatives);
`u-frame-image-20261010.tar.gz` (descriptor control);
`u-percpu-retirement-20261010.tar.gz` (host checks);
`u-typed-memory-20261010.tar.gz` (unsafe candidate and valid-object reads);
`u-current-task-control-20261010.tar.gz` (GS/task differential).
Diagnostics/admission/execution remain distinct; no new control was run for
this extraction, and no raw data was deleted.
[Packet replay](../../archive/experiments/u-imports/replay-packet-lifetimes.py) changes one frozen pass.
[Frame image control](../../tests/koperation-frame-image.cpp) is a descriptor
smoke test; [copy control](../../tests/record-copy-regression/README.md) runs the
actual body. Initial BTF failures and recovered serial transport are retained.
Canonical assets stay in place; active L1 build retained.

[Full report/earlier rounds](2026-10-10-u-imports-rounds.md#copy-abi-report-before-condensation). [Audit](../../results/docs-cleanup-u-copy-abi-report-20261010.tar.gz).
