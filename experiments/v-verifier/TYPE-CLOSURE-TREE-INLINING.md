# Ordinary postorder closure inlining, 2026-10-07

The complete original `rb_first_postorder` algorithm is admitted and running
inside its owning compiled fixture: **256 paired returns and forty-word
states, zero differences**. The exact object also passes stock admission on
the canonical image. `rb_next_postorder` still rejects at its original
parent/color decoder. The unchanged coverage checker excludes the inlined
first-node root, so **zero new headline source functions** are claimed.

The [expanded topology continuation](TYPE-CLOSURE-TREE-TOPOLOGIES.md)
adds executable volatile parent-word observations. LLVM folded the word
equality flags in this earlier readonly fixture; these archived logical
post-states are not independent dynamic byte-preservation checks. Its return
and normalized-state comparisons and stock admissions remain recorded.

## Source closure and verifier-native form

The source/IR pin is `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, canonical
cohort `20261006-2d3e88d9f`, LLVM 18.1.3. Each selected root has one complete
source body, including the frontend-inlined `rb_left_deepest_node`, and no
source globals, assembly or callees. Neither root is BusyBox-traced.

The existing C++ extractor and libbpf C API generate unchanged 24-byte
`rb_node` and eight-byte `rb_root` layouts from saved source BTF. The fixture
constructs four distinct whole nodes and a root; these closures offer no
constructor export. The 256 inputs per root cover eight acyclic child
topologies, two colors, NULL paths and node selection. Returns compare
logical object identities. Forty full-width state words include child
identities and four equality flags comparing actual complete parent/color
words with their saved inputs. Unused state words are initialized to zero.
Balanced insertion, shared lifetime, concurrent mutation and reclamation
are outside this fixture.

The earlier retained-root pilot reached the source traversal, then stock
verification rejected returning its caller-owned stack pointer. Ordinary
component-local inlining removes that call boundary. The algorithm's actual
loads, branches and traversal backedges remain in `tree_fixture`; this is
standard LLVM optimization, with no hand rewrite, opaque operation,
bytecode post-processing or verifier change.

`--allow-root-inlining` is an explicitly diagnostic extractor option. It
avoids adding the default audit-only `noinline` to measured roots; explicit
source `noinline` is preserved. No `alwaysinline` is added. The native oracle
still compiles the original x86 source closure separately from its fixture.

## Observed LLVM context obstruction and correction

Two fresh controls still rejected the stack return. LLVM's inliner remarks
show the root was not inlined due to conflicting attributes, so those runs
are failed controls, not evidence against inlined traversal.

The kernel source carries `null_pointer_is_valid`, x86 `noredzone` and
`no-builtin-wcslen`; the initial fixture had different assumptions. Fixture
compilation now preserves kernel null semantics. The BPF clone removes only
the x86 red-zone codegen attribute: BPF has an explicit stack and no x86
red-zone ABI. The native source clone retains it.

LLVM's target-independent compatibility API then reports compatible, but
its actual `TargetLibraryInfo` comparison remains incompatible. A read-only
C++ attribute diagnostic on the failed IR identifies `no-builtin-wcslen`:
adding it to the caller makes library assumptions compatible. No source
restriction is removed. The generic C++ `v-closure-inline-context` pass
collects the union of `no-builtins` and `no-builtin-*` restrictions and adds
missing restrictions to every definition in the test component before
optimization. This only limits library optimizations; it changes no source
instruction, access, width, control-flow edge, ABI or pointer authority.
Ordinary LLVM legality and cost rules still control inlining.

The C++ regression exercises LLVM's real compatibility API and checks source
instruction identity, volatile-load preservation, null semantics, explicit
`noinline`, absence of forced inlining, conservative builtin exclusions and
idempotence. Build/run with:

```sh
clang++-18 -O2 $(llvm-config-18 --cxxflags) -std=c++17 \
  experiments/v-verifier/test_closure_inline_context.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core asmparser passes analysis mc mcparser x86) \
  -o .build/v-type-closures/test-closure-inline-context
.build/v-type-closures/test-closure-inline-context
```

The extractor's missing-assembly-storage regression passes. All fourteen
unchanged M2 closure-evidence tests pass, including the deliberate exclusion
of a root supported only by inline scope evidence.

## KVM results and remaining boundary

The positive object SHA256 is
`8b8050da6aef87102ffb742e9942c20dd9b743af73722b32ea945f2a56dde160`.
Both execution guests report four vCPUs and successful completion. Every
return and state word agrees with the original native x86 closure run in a
separate guest. Execution and exact-object canonical admission each report:

```text
processed 4240 insns (limit 1000000) max_states_per_insn 25 total_states 352 peak_states 143 mark_read 0
```

Canonical verified bodies are `tree_closure_driver` and `tree_fixture`.
The read-only C++ instruction census records ten original
`rb_first_postorder` instructions and nine `rb_left_deepest_node`
instructions embedded in `tree_fixture`, plus fixture identity reporting.
LLVM's remarks explicitly confirm normal cost-based root inlining.

The successor is also ordinarily inlined (23 source successor instructions
and nine helper instructions). Its separately run native oracle completes
256 cases, but eBPF admission fails at the source mask:

```text
R4 bitwise operator &= on pointer prohibited
processed 288 insns (limit 1000000) max_states_per_insn 0 total_states 14 peak_states 14 mark_read 0
```

Its four complete parent/color words and original decoder remain intact.
Inlining does not establish the aligned base behind an arbitrary encoded
parent load. No paired successor execution, canonical admission, RCU
protection or public stack-pointer-return contract is claimed.

The unchanged M2 evidence checker rejects the first-node coverage join with
`measured source root absent from verified program`, even when supplied the
actual inline instruction census. Its check and raw rejection are retained.
The positive pilot is recorded separately from confirmed source admissions.

## Evidence and limits

Compressed raw evidence and archive hashes are listed below. Each archive
contains source/compiler/fixture snapshots, source/final IR, closure graphs,
objects and raw KVM logs; the positive archive also contains regressions,
LLVM remarks, inline census and the unchanged checker's rejection. The
canonical archive records admission of the exact executed object.

| Archive under `results/` | SHA256 | Bytes |
| --- | --- | ---: |
| `v-tree-first-inline-2d3e88d-20261007.tar.gz` | `ae4bf7b0c7799f921a440b0e855d7fee234ab37b6f2ede83c63c48cb6f072d73` | 30,544,255 |
| `v-tree-first-context-inline-2d3e88d-20261007.tar.gz` | `d4af17d2f9ff71c8e8808dac0213717732d9380ddba36b3b23b7bd48a34d56b3` | 30,544,610 |
| `v-tree-first-library-inline-2d3e88d-20261007.tar.gz` | `79f170fafc0aa4c418fbd6d47b9335a4e784f265736411d1f5170e895bdf3869` | 30,544,333 |
| `v-tree-next-library-inline-2d3e88d-20261007.tar.gz` | `adc70d31b16961ad5284baf620ef989cdc079c8aba82dcea23457d76a421a254` | 30,546,172 |
| `v-tree-first-library-inline-canonical-20261007.tar.gz` | `b4b15ddea694c270c6adca4ac47202bc4003fa60d1ebbf59d262040c1fbea6d5` | 2,446,524 |

Execution uses retained Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42.
The image SHA256 is
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
its stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Retained image-source metadata distinguishes this execution identity from a
moving checkout. Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Saved raw BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.

This bounded private-input experiment proves neither arbitrary tree graphs
nor concurrent schedules. No L1 cast/return primitive is introduced. Product
code remains C++ LLVM passes; Python only orchestrates and reports.

**End counts: one inlined algorithm admitted/running, one rejected;
classes (a)/(b)/(c) 0/1/0. Headline gain zero: confirmed V counts remain
18 configured-image accepted/running functions, eight traced and 33,600
paired cases. The additional 256 diagnostic pairs are excluded from that
headline. All six designs are written; confirmed lists/container/record
5/5, explicit-index per-CPU 2/2, RCU 0/0, user copies 0/0, tags 3/3,
unions/bitfields/flag predicates 8/8. No whole-cohort recount or eBPF boot.**
