# Original mixed-width bitmap conversion closures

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
See [the idiom design](../../docs/idioms/kernel-writes.md).

The two source conversions each receive one matched tail-index normalization.
Complement receives none. Default LLVM loop strength reduction remains enabled.
The native oracle is compiled from the original source-body module
`closure.bc`, before this post-link representation pass; it retains the original
narrow decrement/logical shift/zero extension. Metadata-only write declarations
do not change its instructions. No native conversion is called by BPF.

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

## Reproducer and artifacts

Saved matching source IR/BTF/config:
`/workspaces/canonical/20261006-2d3e88d9f/`; do not use its overwritten ELF for
a fresh denominator. LLVM **18.1.3**. Stock execution bed `e5604910b`;
fresh canonical admission image `2d3e88d9f`. Kernel unchanged/clean;
retired Python producers remain **0/82**. Product transformation is C++;
Python only orchestrates tools and reports/tests.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot bitmaparrays \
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
