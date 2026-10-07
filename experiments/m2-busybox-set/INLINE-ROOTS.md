# Inlined tree roots: admission and accounting, 2026-10-07

**Headline unchanged: 59/21,462 (0.2749%).** The following two executed
algorithms remain diagnostics, outside the confirmed function set. Ordinary
component-local inlining is allowed by the design. The current evidence join
requires a measured root to survive as a named body in the verified program;
surviving inline debug scopes alone cannot satisfy that condition. This is an
accounting limitation, not a stock-verifier rejection.

## Exact recorded objects, fresh canonical stock admission

| Original root | Recorded separate native/BPF pairs | State words per pair | Fresh stock instructions / limit | Max / total / peak states | Verified source owner |
| --- | ---: | ---: | --- | --- | --- |
| `rb_first_postorder` | 256 / 0 differences | 40 | 4,240 / 1,000,000 | 25 / 352 / 143 | `tree_fixture` |
| `rb_next_postorder` | 256 / 0 differences | 40 | 2,935 / 1,000,000 | 9 / 226 / 125 | `tree_fixture` |

M2 copied each exact archived object before loading it in the pinned
four-vCPU canonical KVM image. Both load successfully, with the same verified
body membership and statistics as V's recorded admissions. The first program
contains `tree_closure_driver` and `tree_fixture`; the successor also contains
the compiled `__ebpfos_pointer_offset_index`. There is no external native
source implementation. Original source bodies are inlined into the owner:
first-node root 10 instructions, successor 21, and traversal helper 9 each.
These instruction counts are debug-scope observations, not source equivalence
certificates or independent public export proofs.

Independent report review checks both full paired forty-word states, logical
fixture relations, four complete-parent-word equality flags and fifteen unused
zero words per case. First-node results: NULL128/a32/b32/c16/d48. Successor:
NULL208/a20/b16/c12, no d result. Return words equal the reported result
identity. The review does not implement traversal or establish edge coverage;
the separately executed original native closure remains the traversal oracle.
Eight acyclic fixture topologies and two colors do not prove balanced
construction, shared lifetime, RCU, concurrent publication or reclamation.
Neither root appeared in the historical BusyBox trace.

The earlier equality flags above were subsequently found to be folded under
the source readers' readonly contracts. The report review checked their
reported values; it did not establish four executable byte observations.
The expanded continuation below supplies actual volatile field reads.

## Source-to-object replay diagnostic

`replay-inline-closure.py` invokes the archived C++ extractor against saved
matching linked IR and raw BTF. Both original selected bitcodes, source graphs
and generated BTF declarations reproduce byte-for-byte. It then builds the
archived C++ plugins and fixture and invokes the recorded LLVM pipeline in a
private build directory. Python only orchestrates and compares artifacts;
there is no source/IR text parser or generated replacement algorithm.

The fixture changed in the shared checkout during this audit. The replay now
uses its archived C snapshot, preserving the producer's input. Standard Clang
file/debug prefix maps record the old source paths; no generated object is
rewritten. The initial include-path failure and retry diagnostics are retained.

**Neither final bitcode nor whole object reproduces byte-for-byte.** With the
archived fixture and path mapping, both objects' executable `.text`/`syscall`
sections, symbol/string tables, license and relocation sections match their
recorded versions. Raw `.BTF` and `.BTF.ext` still differ, as do some ordinary
debug sections. The read-only libelf C++ comparator retains BTF and BTF.ext as
required inputs; it does not treat them as ignorable debug metadata. It does
not interpret these differences or certify semantic equivalence. Rebuilt
objects were neither executed nor promoted to an admission result. Fresh KVM
claims above apply solely to the exact original archived objects.

The unchanged body join still rejects both original objects with
`measured source root absent from verified program`. Its commands and failures
are retained. No optional bypass or new acceptance gate is installed. A future
inlined-root measurement needs evidence connecting the complete original body
to its actual verified owner and caller context; debug labels or a matching
return subset cannot replace that obligation.

## Switching consequence and current counts

An inlined root is not a separately patchable entry or frame. Replacing it
requires recompiling and draining every compiled owner containing its code,
including owners outside its nominal source group. A stack with no frame
named after the root can still execute or resume that old implementation.
The [switching design](../../docs/idioms/component-switching.md) now makes this
owner obligation explicit. The observed scopes are a partial owner inventory;
missing scope evidence cannot exclude a function from an update.

237 M2 host tests pass, including common-mode state corruption, executable/BTF
object differences and read-only comparison controls. Removed Python product
generators remain 0/82. The full idiom and candidate joins remain at59 confirmed
functions,30 source selections/54,080 paired cases. These512 additional pairs
are uncredited diagnostics. Candidate envelopes and conditional idiom coverage
are unchanged. Complete subsystem admissions/switches remain0/0, and
all-eBPF boot is untested. No compiled reference migration, drain/publication
or independent runtime handover closure is supplied by this audit.

Raw M2 archives under `results/`:

- `m2-tree-first-inline-canonical-20261007.tar.gz`
- `m2-tree-next-inline-canonical-20261007.tar.gz`
- `m2-tree-first-inline-replay-20261007.tar.gz`
- `m2-tree-next-inline-replay-20261007.tar.gz`
- `m2-tree-inline-audit-round-20261007.tar.gz`

Producer archives: `v-tree-first-library-inline-2d3e88d-20261007.tar.gz` and
`v-tree-next-private-slots-2d3e88d-20261007.tar.gz`.
[Diagnostic records](closure-diagnostics.json) retain identities, scopes,
fresh admission references and report reviews.

## Expanded producer continuation (2026-10-07)

V `b37cafe1` adds four recorded graph banks and volatile full-word observations.
M2 checks all 2,048 paired returns and forty-word reports against the fixture
relations, including each bank, child/parent identity, four equality flags and
fourteen unused zero words. It does not implement a second traversal. First-node
results are NULL512/a128/b160/c64/d160; successor results are
NULL832/a80/b48/c60/d4. The successor returns d on seeds391/399/647/655.

The archived read-only C++ observer, built by M2, finds four distinct source-node
allocations and four volatile full-word reads whose equality results feed
the request flags in each final bitcode. The earlier successor bitcode
reports zero such reads/flags and fails that control. This confirms the observed
fixture instrumentation issue; it does not prove the lowering or lifetime.

| Original root | Producer canonical stock instructions / limit | Max / total / peak states | Paired cases / differences |
| --- | --- | --- | ---: |
| `rb_first_postorder` | 8,189 / 1,000,000 | 47 / 705 / 241 | 1,024 / 0 |
| `rb_next_postorder` | 6,429 / 1,000,000 | 20 / 473 / 235 | 1,024 / 0 |

M2 compares each producer's execution object with its canonical-load archive:
identical bytes. These are the producer's actual four-vCPU KVM runs, not new
M2 guest executions or a replay of the newer source pipeline. The earlier
source-projection replay section applies only to its earlier objects. The
unchanged source-body join excludes both new inlined roots too; their previous
diagnostics remain nested in `closure-diagnostics.json`. No body or generally
handled idiom is added to the headline.

U `88f96ba6` also records the two original wait/swait constructors, both inlined
into one private allocation-owning driver. Its 1,024 shared native/BPF cases
and one-function canonical admission pass; M2 checks all six reported words
against the fixture's zero-lock, padding, guard and self-link-flag relations.
The two rows in IDIOMS share those same cases and must not be summed as2,048
distinct tests. The unchanged join excludes these roots as well. No arbitrary
constructor context, shared publication, lock/wait protocol or switching proof
is inferred.

Latest diagnostics comprise four source algorithms across three selections
and3,072 distinct paired cases (two tree selections plus one shared queue
selection). Earlier512 tree cases remain historical diagnostics, separate
from the30 admitted source selections/54,080 pairs in the headline.
Known original-IR containing functions are in [INLINE-OWNERS.md](INLINE-OWNERS.md);
these static observations do not prove the runtime update/drain set complete.

Raw M2 reviews/observer controls: `results/m2-inline-owners-20261007.tar.gz`.
Producer raw execution: `results/v-tree-first-expanded-words-2d3e88d-20261007.tar.gz`,
`results/v-tree-next-expanded-words-2d3e88d-20261007.tar.gz`, their corresponding
`v-tree-*-expanded-words-canonical-20261007.tar.gz` archives, and
`results/u-queue-init-closures-20261007.tar.gz`.
