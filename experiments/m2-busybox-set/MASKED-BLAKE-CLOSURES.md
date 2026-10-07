# Original ALPS and assembly Blake2s closures

The checked private-fixture headline increases **80→83/21,462 (0.3867%)**:
`alps_decode_pinnacle`, `alps_decode_rushmore` and
`blake2s_compress_ssse3`. The repeated ALPS button decoder adds no unique
image credit. Two selections add **2,048 paired cases, zero differences**;
44 completed selections total 73,792 pairs. Arbitrary kernel caller contexts
remain unmeasured.

| Selection | Complete compiled source closure in one admitted program | Fresh canonical stock load | Separate native/BPF execution |
| --- | --- | --- | --- |
| ALPS masked writes (`f2c8628b`) | Both original decoders and `alps_decode_buttons_v3` | 1,759 analyzed instructions; states 4/44/44; four named bodies including driver | 1,024 pairs; 42 reported words, three full40-byte snapshots |
| Blake2s SSE assembly (`7459a75e`) | Original configured `blake2s_compress_ssse3` | 19,861 instructions; states 4/65/62; two named bodies including driver | 1,024 pairs; 50 reported words/all128-byte state and256-byte source |

Both exact objects pass new four-vCPU KVM loads on the saved canonical
`20261006-2d3e88d9f` stock image, under the unchanged 1,000,000 limit.
This step changes reporting only; no compiler or kernel code is modified.

## Independent review and replay

ALPS: canonical extraction, source/prepared IR, source BTF header, 22 write
records, ten bitfield records, final IR and exact object reproduce
byte-for-byte. The recorded hash-matched C++ declaration tool is used;
subprogram passes are rebuilt from frozen committed sources/headers.
Fresh read-only C++ graphs match the producer's source/final graphs and
confirm all three actual source bodies inside the verified program.
All eight flag bits are covered by whole named declarations; no byte-wide
field authority is inferred from one-byte storage accesses.

The two decoders run in opposite orders, with an independent packet or a
packet alias to record bytes33–38. Each bank/order covers every initial flag
byte. Independent report review checks initial record/packet arithmetic,
guards, returns, protocol/unused outputs and retained record bytes outside
offsets0–19/36. Every intermediate/final record word agrees between the
separately run source oracle and BPF. Decoder-written bytes are checked by
that differential oracle; this is not an independent decoder theorem.
There is no device producer, pointer-lifetime, concurrent packed-field or
ownership proof. Execution image: clean upstream `e5604910b`, SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.

Blake2s: freezing `7459a75e` reproduces the driver, lifted/final IR, lift
report and exact object through the C++ MC lifter, ordinary LLVM optimization,
compiler-proven constant-loop pass, subprogram pass and BPF backend. The
first replay used a copied object with a different filename: constant-section
metadata differed, with no instruction differences from `llvm-diff`.
The successful replay uses the original spelling after byte-comparing that
assembled object with the retained copy. Both diagnostics remain raw.

Independent bounded integer Blake2s review checks all state/source bytes
for1–4 blocks, four increments including UINT32_MAX, counter carry and both
finalization flags. The actual KVM compressed output reproduces the saved
case reports. The original round loop has compiler-proven nine backedges;
the scalar-counter form preserves its ten iterations rather than applying
a runtime bound. No generally handled assembly, loop or pointer idiom is
inferred. Execution uses historical `b809cfaaf37b-dirty #63`, whose image
hash was not recorded; no current hash is substituted. Native Linux runs
separately, including the original configured assembly object.

Exact admitted object SHA256s:

- ALPS: `db124a0361404e35d731515ba44da50e2042a3eabafaf00ed4270f5d7ca2eb00`.
- Blake2s: `9f8b02a419d700116954e0216553674813ef84724bce13cbd0ef2019cc5bbcef`.

## Failures and closure-wide coverage

The pointer-equality round-loop object fails stock admission at table offset
162 of a160-byte read-only map: `invalid access to map value`; 8,027 analyzed
instructions, states4/35/35, unchanged budget, zero BPF cases. It is the
22nd retained rejected fixture context, separate from the scalar-counter
object's success.

Two compiler refusals are also retained, bringing compiler attempts to seven:
four MC-lowering, two BPF-codegen and one source-write-declaration. Earlier
Blake2s scalar-vector IR exceeds the stock stack limit; typed GEP optimization
is measured separately. The previous ALPS C++ declaration analysis refuses
the same source with `write is not an exact scalar BTF field` (exit134).
That attempt has no before-change BPF object or verifier run. Oracle-link
failures remain diagnostic raw records, not kernel-function failures.

The read-only C++ census adds the sixth lifted assembly body to the compiler
graph, preserving all original defined-body edges and all incomplete binding
target sets. Available source bodies:20,971; unavailable image root bodies:491.
The 374 compiler binding nodes remain outside the denominator. The same
355 original direct closures still reach unavailable `blake2s_compress_avx512`;
this SSE leaf establishes no wrapper/context admission or complete crypto
subsystem.

There are5,935 closed direct graphs,2,674 with no detected idiom. General
field-write handling conditionally covers518 more observed closure sets;
adding globals/static-loop/per-CPU covers1,177 more. These are closure-wide
design rankings, not admission predictions. [IDIOMS.md](IDIOMS.md) and
[MILESTONE.md](MILESTONE.md) are regenerated. Compiler envelopes contain21
scoped admitted members in pipes/tmpfs20/ramfs and tty19; original-IR rows
retain their scope. Every complete candidate remains open.
Complete subsystem, switching and two-view KVM tests remain **0**.

Raw: `results/m2-masked-blake-round-20261007.tar.gz`, including actual guest
logs, exact objects, cited selected IR, frozen C++ producers, command arrays,
numerical reviews, failures and census/report inputs. No image or whole
linked IR is copied into results. The adjacent archive receipt records every
payload's checked readback before deleting this lane's expanded round.
Readback verified349 files/1,288,986,776 payload bytes; archive155,169,676
bytes, SHA256 `84387e52140a6f9269169c4b1cd58313ed86a0d2a19423b1b24885b26f16c094`.
Thirty-eight relevant host report controls pass; host tests are not KVM
admissions. Removed product Python paths remain0/82 present.

After replaying the archived command arrays and repeating both exact-object
canonical loads:

```sh
python3 experiments/m2-busybox-set/review-masked-blake.py --raw results/m2-masked-blake-round-20261007
```
