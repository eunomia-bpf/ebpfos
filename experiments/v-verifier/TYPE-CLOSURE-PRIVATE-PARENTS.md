# Private encoded-parent closure, 2026-10-07

The complete original `rb_next_postorder` algorithm is admitted and running
inside its owning compiled fixture: **256 paired inputs and forty-word
states, zero differences**, with exact-object canonical stock admission.
The prior inlined successor rejected its original parent/color mask. A generic
C++ LLVM rule now carries the actual private base from every source producer.
The unchanged coverage checker excludes the inlined root, so headline gain
is **zero**.

The [expanded topology continuation](TYPE-CLOSURE-TREE-TOPOLOGIES.md)
finds that LLVM folded this fixture's parent-word preservation flags under
the readonly source contracts. The archived flags are logical equalities,
not independently executed byte observations. That continuation uses
volatile fixture reads and checks their actual full-word dataflow. The
256-case return/state comparison and original admission above remain valid;
neither establishes dynamic corruption detection by the folded flags.

## Source, construction and completeness

Source/IR is pinned at `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, cohort
`20261006-2d3e88d9f`, LLVM 18.1.3. `rb_next_postorder` has one complete IR
body, including its frontend-inlined `rb_left_deepest_node`, and no source
callees, global storage or assembly. The selected function is configured in
the image and outside the BusyBox trace. No native source dependency is bound.

The unchanged fixture generates exact 24-byte `rb_node` and eight-byte
`rb_root` declarations through the C++ extractor/libbpf C API from saved
source BTF. It builds four private whole nodes, eight acyclic child graphs,
two colors, NULL paths and selected inputs. These closures expose no
constructor export. Source queries operate on the actual objects; the fixture
normalizes pointer returns to object identities and compares complete actual
parent/color words with their saved inputs. Forty-word post-states also
include every child relation and zero-initialized unused fields. This is not
balanced insertion, shared publication or concurrent reclamation.

The separate native four-vCPU KVM guest executes the original x86 source
closure on the same logical objects and inputs. The eBPF guest executes the
complete lowered source closure and its compiled test driver. Ordinary
component-local LLVM inlining avoids the stack-pointer-return call boundary;
explicit source `noinline` and ordinary inlining legality/cost rules remain.

## Generic compiler form and soundness

The C++ pass is `ebpfos-private-encoded-slots`, implemented in
`tools/componentizer/idioms/private_encoded_slots.h` and registered by
`pointer_low_bits.cpp`. It is opt-in for this pilot, before tag-offset outlining.
Python only builds/invokes tools and records structured reports.

For `M = 2^k - 1`, actual whole private allocation `p` aligned above `M`, and
complete tag `0 <= t <= M`, both `address(p) | t` and `address(p) + t` satisfy
`word & ~M == address(p)`. A pure low-bit word decodes to NULL. This equality
does not follow for arbitrary scalar words, unknown bases or larger offsets.

The pass checks the source IR, not an error message or function name:

1. The word read is a nonvolatile, nonatomic eight-byte integer load and
   clear mask with a proper contiguous low-bit complement. Its address resolves
   through finite acyclic PHI/select choices and constant offsets to actual
   private allocations with at least eight bytes at the cell.
2. Every potential cell has a proved source producer dominating that read.
   Every overlapping writer is an exact nonvolatile, nonatomic eight-byte
   store of the supported expression. Partial writes, overlapping memory
   fills, unknown/private-indirect writes and unsupported effects exclude it.
3. Possible private-address bytes are tracked through SSA and private
   stores/loads. External stores or returns exclude recovery, including an
   address loaded back from another private object. Unknown calls are excluded
   even with read-only annotations. Ordinary comparisons can report scalars.
4. Every original source store retains its original pointer and complete
   value. An additional compiler-local pointer slot records its actual decoded
   base on the same source path. The original selected cell selects the matching
   pointer slot. The mask result is replaced with the base's integer projection.
   The existing source NULL tests, uses and control flow retain their values.

Induction over supported stores establishes that each carrier equals the
masked source word. Dominating initialization establishes the first value;
complete writer/escape analysis preserves it. The stock verifier checks every
carrier store/load and actual base use. No runtime check, trust-producing cast,
opaque decoder, source-field replacement or public ABI change is introduced.
Compiler temporaries do not change the source BTF layout or data type version.

This is executable lowering, not a type annotation. The final AND instruction
is replaced using the proved relation; the before-pass source IR is retained.
Original complete encoded words, source field stores, NULL branches, child
loads and traversal backedges remain. The original native oracle never uses
the lowering. No bytecode rewrite, verifier change or raised limit is made.

## Actual stock results and controls

The pass recovers **one decoder, four private cells and eight source
producers**, including four NULL-parent initializations. The existing generic
encoding pass still lowers the four source tagged stores to real pointer
additions and fully verified scalar-index calls. Its implementation is not
an opaque native service.

The object SHA256 is
`6769955d3f82a632cc0ceda570a78be0e1549fa01741a461ba9202cf8f915e71`.
Execution and exact-object canonical admission each report:

```text
processed 2935 insns (limit 1000000) max_states_per_insn 9 total_states 226 peak_states 125 mark_read 0
```

Both execution guests report four vCPUs and complete successfully. All 256
returns and full post-states match. Canonical verified bodies are
`tree_closure_driver`, `tree_fixture` and `__ebpfos_pointer_offset_index`.
The read-only C++ census records 21 surviving successor instructions and
nine traversal-helper instructions inside the admitted `tree_fixture`.
Debug intrinsics alone do not qualify.

The archived native and eBPF returns each contain **208 NULL results, 20
node-a results, 16 node-b results and 12 node-c results**. There are no
node-d returns in this successor fixture; this is a result distribution,
not a claim of full CFG-edge coverage. All four complete-parent-word
preservation flags equal one in every state row. All fifteen unused state
words remain zero. This accounting was read from the archived guest logs;
it is not an additional execution. The compiler and original KVM evidence
entered shared `main` in commit `1ceb5324`.

The [previous inlined successor](TYPE-CLOSURE-TREE-INLINING.md) completes its
native 256-case oracle but rejects stock admission at
`R4 bitwise operator &= on pointer prohibited`, classes (a)/(b)/(c) **0/1/0**.
That recorded control is reused; no retired generator or new baseline
execution is claimed. Its raw archive is
`results/v-tree-next-library-inline-2d3e88d-20261007.tar.gz`, SHA256
`adc70d31b16961ad5284baf620ef989cdc079c8aba82dcea23457d76a421a254`.

The unchanged M2 checker rejects the positive pilot's coverage join with
`measured source root absent from verified program`, even when supplied the
real inline instruction census. Its raw rejection and command are retained.
All fourteen unchanged checker tests pass. No source coverage is added.

## Compiler diagnostic tests

The synthetic host fixture compares **1,024 inputs / 3,072 scalar
observations**, including equality of complete encoded words with saved
producer values, with zero differences. The C++ controls check original
source store operands remain identical and the pass is idempotent. Fourteen
excluded cases cover volatile reads, atomic producers, unknown words, missing
initialization, noncontiguous masks, overlapping tags, insufficient alignment,
public bases, partial writes, variable private writes, encoded-word escapes,
stored/loaded pointer escapes, unknown read-only calls and address-byte escape
through a memory fill. They are excluded before unsafe execution.

The initial host build and lifetime-intrinsic dispatch errors were fixed
before KVM. The final fixture contains lifetime intrinsics and the regression
executes that handling. Host tests are compiler diagnostics, not admission.
Build/run the C++ controls with:

```sh
clang++-18 -O2 $(llvm-config-18 --cxxflags) -std=c++17 \
  tools/componentizer/idioms/test_private_encoded_slots.cpp \
  $(llvm-config-18 --ldflags --system-libs --libs core irreader analysis transformutils) \
  -o .build/v-type-closures/test-private-encoded-slots
.build/v-type-closures/test-private-encoded-slots \
  tools/componentizer/idioms/private-encoded-slots-fixture.ll
```

## Evidence and limits

Execution uses retained Linux
`7.1.8-00303-g48cdc9785170 #108 SMP PREEMPT_DYNAMIC`, GCC 13.3.0 / ld 2.42,
image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Its stock verifier source SHA256 is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
saved image-source metadata is retained, rather than attributing a moving
checkout to the executed image. Canonical admission uses image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Source raw BTF SHA256 is
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.

Compressed archives below contain raw KVM logs, original/lowered IR, source
and final closure graphs, source/compiler/fixture snapshots, objects and
diagnostic controls. The canonical archive loads the exact executed object.

| Archive under `results/` | SHA256 | Bytes |
| --- | --- | ---: |
| `v-private-encoded-slots-unit-20261007.tar.gz` | `0dcf84f8532fac88a29777e741fb2a45600245a88b86852bf50b9b4e6d17b693` | 54,010 |
| `v-tree-next-private-slots-2d3e88d-20261007.tar.gz` | `c49db9d694a4a1ad1b70a9baa87c633c598ddd5f82d742f8ebc3b48bb5ef6a4b` | 35,126,682 |
| `v-tree-next-private-slots-canonical-20261007.tar.gz` | `8bf293e504f9364fc712e28161be10b909f753975fd214e6687c609e41cc16ba` | 2,448,077 |

The form excludes escaped/shared graphs, unknown bases, cyclic address PHIs,
dynamic offsets, unknown calls, partial/volatile/atomic encoded accesses,
overlapping memory fills and missing dominating initialization. It is not an
independent public decoder or a pointer-return ABI, and supplies no RCU kind,
reference, allocator, SMP publication or reclamation implementation.

**End counts: selected successor closure algorithm 1 admitted / 1 running,
classes (a)/(b)/(c) 0/0/0; prior control 0/1/0. Two complete tree algorithms
now have 512 diagnostic pairs, including the previous first-node pilot.
Headline gain zero: confirmed V coverage remains 18 accepted/running
configured-image functions, eight traced and 33,600 paired cases. All six
designs are written; confirmed lists/container/record 5/5, explicit-index
per-CPU 2/2, RCU 0/0, user copies 0/0, tags 3/3, unions/bitfields/flag
predicates 8/8. No rollout, whole-cohort recount or all-eBPF boot.**
