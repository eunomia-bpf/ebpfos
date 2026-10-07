# Original key-erasure closure and AVX source graph

**84/21,462 configured functions confirmed closure-complete (0.3914%), up
from 83.** The added function is `crng_fast_key_erasure`; its original
`chacha_block_generic` → `chacha_permute` callees repeat prior admissions.
This is one complete caller closure in a checked private fixture context,
not an arbitrary kernel pointer, ownership or RNG subsystem proof.
There are now **45 selections / 74,816 native/BPF paired cases / zero
differences**. Complete subsystem, switching and concurrent-view tests stay 0.

## Original source, compiler replay and stock admission

Producer: U `7c942970`, [source design and pilot](../u-imports/KEY-ERASURE-CLOSURES.md).
Read-only C++ LLVM graphs confirm all three original source bodies in the
loaded program, together with its fixture driver. No external source
implementation remains. The original configured body has specialized the
key to `base_crng`; the compiled closure retains that source global's actual
initializer and 48-byte layout. Its private fixture instance grants no
authority to a shared live RNG object.

Replaying the original canonical extraction and C++ data linker reproduces
source/data IR byte-for-byte. Rebuilt committed C++ memory-loop, write
declaration and subprogram producers reproduce the prepared source, 71 write
records, BTF declaration, driver, final IR and exact BPF object. The prepared
native oracle and its ABI report reproduce as well. These checks catch
source or object substitution; they do not prove every compiler lowering.
No M2 compiler or kernel change is made.

The exact object passes a new **four-vCPU KVM stock load** on the saved
canonical image: **273,613 analyzed instructions**, unchanged 1,000,000 limit,
states **13 / 2,057 / 163** (maximum per instruction / total / peak).
Four named loaded bodies include the driver and the complete three-body
source closure. Object SHA256:
`f55dc30e22ebbbace330b12f5adbf79a835a26a7cc50b7c294cb5fd90c870889`.
The known persistent `vmlinux` discrepancy is not used for a fresh denominator.

Execution is recorded in separately run native and BPF guests on clean
upstream Linux `e5604910b`, image SHA256
`171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Verifier source SHA256 remains
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
This execution bed supports the test-run context; the canonical image has
NET disabled. It provides no native implementation inside the source closure.

## Independent state review and failure controls

Each private case executes two sequential rotations with complementary copy
lengths 0–32. The second call consumes the newly rotated key. There are
512 separate-output and 512 state-alias cases, 256 distinct initial keys
and 2,048 source calls. Aliased output begins at byte 16 of the state.
Every copy length executes: 62 calls each, except length 16 with 64.

[Independent report review](key_erasure_state_review.py) checks all **40,960
reported words** against a bounded integer ChaCha20 test oracle: both
64-byte state snapshots, initial/intermediate/final keys, both separate
output snapshots, retained global generation/lock/padding bytes and guards.
It checks the complete input matrix as well as native/BPF agreement.
The source counter becomes 1 on each call. A standard zero-key block control
checks the independent formula; matching wrong aliased state, second rotated
key or global tail, and a missing input bank are rejected by report controls.
This is differential execution and bounded numeric checking, not a secrecy
or concurrent entropy-generation proof.

The earlier Boolean fixture checks exhaust the stock verifier at **1,000,001
instructions**, states **11 / 34,754 / 151**. A fresh exact-object canonical
load reproduces this rejection; zero BPF cases are credited. Replacing only
the fixture's per-byte Boolean comparisons with XOR differences preserves
its equality predicate and admits the new caller. Extracted source-only
closures have no instruction differences (`llvm-diff-18` exit 0). The verifier
limit and source bodies are unchanged.

The saved earlier write-declaration producer also refuses the same expanded
source with `write has no exact argument/extent contract` (signal 6). That
attempt has no earlier BPF object or verifier run. Keep it in the compilation
ledger, separately from the budget rejection. There are now **23 rejected
fixture contexts and nine compiler attempts**: four MC lowering, three BPF
codegen and two source write declarations. These are selections/contexts,
not nine or 23 additional rejected configured functions.

## Latest assembly and dispatch graph

P-ASM `756a46f0` adds an emitted `blake2s_compress_avx512` body. The read-only
LLVM census preserves every original defined-body edge and joins all seven
lifted assembly bodies with SC's typed binding/dispatch graph. It retains
all candidate targets and unresolved markers. The graph has **20,972 source
definitions**, 374 binding nodes and four generated dispatch helpers.
Generated helpers keep their dependencies and verification obligations;
they are excluded from source-function counts and the image denominator.
One report control covers this observed helper-counting error.

| Disjoint first structural barrier | Before this round | After |
| --- | ---: | ---: |
| No root source body | 491 | 490 |
| Closure reaches unavailable body | 13,712 | 13,709 |
| Closure reaches unresolved indirect call | 1,324 | 1,324 |
| Closed direct graph, unverified | 5,852 | 5,855 |
| Scoped closure-complete admission | 83 | 84 |

`blake2s_compress`, `blake2s_update` and `blake2s_final` leave the unavailable
body barrier but remain unverified. Their FPU/context, memory and complete
caller closure obligations remain. The AVX scalar lift exceeds the unchanged
512-byte BPF stack limit, so no object is loaded. The original AVX512 native
oracle traps with status 132 in the canonical guest, whose CPU lacks AVX512.
Native code generated from lifted IR passes a mathematical KVM diagnostic;
it is not same-function source equivalence or BPF execution. No AVX admission
or differential pair is credited. SC's closed SSA dispatches likewise give
no additional configured function a closure admission in this join.

There are **5,939 closed direct graphs**, 2,674 without a detected idiom
(unverified). General field-write handling conditionally covers 518 more
observed closure idiom sets; adding global writes, static-loop bounds and
per-CPU handling covers 1,178 more. These are design rankings, not inferred
verifier admissions. [IDIOMS.md](IDIOMS.md) and [MILESTONE.md](MILESTONE.md)
are regenerated. The original pipe view census keeps its original-IR scope;
no object domain is proved private and no interleaving proof is added.

Raw: `results/m2-key-erasure-round-20261007.tar.gz`: selected cited IR/objects,
actual fresh guest logs, producer records, frozen C++ sources, replay commands,
state reviews, failure controls and graph/report inputs. Whole linked IR and
images stay outside results. The adjacent receipt records every payload's
hash-checked archive readback before removing this lane's expanded output.
Forty-nine relevant host report controls pass; they are not KVM admissions.
Removed product Python generators remain **0/82 present**, with none restored
or invoked.
