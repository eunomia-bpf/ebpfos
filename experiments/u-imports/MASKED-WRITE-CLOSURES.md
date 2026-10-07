# Original ALPS masked-write closure — 2026-10-07

**Three compiled / three stock-admitted / three running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.

`alps_decode_pinnacle` and `alps_decode_rushmore` call the original compiled
`alps_decode_buttons_v3`. All three source bodies have actually loaded FUNC
BTF records. The two root decoders are new configured-image proofs; the
button decoder repeats V's earlier proof and adds no unique image credit.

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
python3 experiments/u-imports/run-write-closures.py \
  --pilot maskedwrites \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-masked-write-closures \
  --results results/u-masked-write-closures-20261007
```
