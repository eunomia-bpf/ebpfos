# Ordinary postorder closure inlining, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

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

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-tree-inlining).
