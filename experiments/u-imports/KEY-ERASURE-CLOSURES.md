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
python3 experiments/u-imports/run-write-closures.py \
  --pilot keyerasure --memory-loops \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --source-linker .build/u-population-closures/component-link \
  --build .build/u-key-erasure-closures \
  --results results/u-key-erasure-closures-20261007
python3 experiments/u-imports/key_erasure_review.py \
  results/u-key-erasure-closures-20261007
```

The source linker is built from `component_link/link.cpp` and
`tools/ownership/btf_model.cpp` using LLVM18 and saved libbpf C API/library.
