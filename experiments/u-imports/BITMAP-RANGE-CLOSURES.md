# Original bitmap range closures — 2026-10-07

**Two compiled / two stock-admitted / two running**: `__bitmap_set` and
`__bitmap_clear`, complete original leaf closures with no external source
implementation. Separate four-vCPU native/BPF KVM guests match **1,024
paired cases, zero differences**. The exact object also passes fresh admission
on the saved canonical image.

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
python3 experiments/u-imports/run-write-closures.py --pilot bitmapranges \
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
