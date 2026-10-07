# Original bitmap writer closures — 2026-10-07

**Three compiled / three stock-admitted / three running**, with no external
source implementation: `__bitmap_and`, `__bitmap_or`, `__bitmap_xor`.
Their complete leaf closures run in one compiled private-buffer driver.
Separate four-vCPU native/BPF KVM arms match **1,024 paired cases, zero
differences**. The canonical image freshly admits the exact object.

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
python3 experiments/u-imports/run-write-closures.py --pilot bitmaps \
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
