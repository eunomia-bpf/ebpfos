# Native pointer types through finite field choices, 2026-10-06

C++ LLVM/libbpf recovery `71aa4d5e` carries a loaded native pointer type
through finite field-index choices, including loop backedges. Paired stock
KVM loads remain **790 built / 22 accepted**. Candidate classes (a)/(b)/(c)
are **62/45/661**, versus control **63/45/660**. Three additional container
reads change two executables; **zero additional functions pass load or run
composed**.

## Observed compiler bug and generic fix

The retained `insert_vmap_area` cut traverses native `rb_node` child fields.
Its loop backedge indexes a byte GEP with an integer PHI whose incoming
offsets are **16 and 8**, then loads the next pointer. The preceding rule
handles selected addresses, but cannot type a GEP with a selected index.
Consequently the loop PHI lacks a native type, blocking the enclosing
`vmap_area` read at −16. LLVM API inspection demonstrates that the new rule
recovers the native loop fact: pointer values **10 → 19**, including one
reported induction application on the retained source cut.

The pass uses LLVM's GEP offset collector to separate a constant offset
from one variable index and its scale. It resolves exact integer choices
from constant leaves, PHIs, selects and integer casts. An `i1` has precisely
two bit patterns: zero extension maps true to **1**, while sign extension
maps it to **−1**. These patterns are handled explicitly. Wider unknown
integer leaves, non-boolean recursive choices, undef/poison leaves and
multiple independent variable indices remain unsupported. Scaling and
offset addition check signed overflow.

Every possible address must name an exact full-width native pointer field,
and every loaded native pointee ID and offset must agree. Partial pointer
reads, scalar alternatives, out-of-record offsets and differing pointee
types or tags do not produce a fact. The variable address is preserved;
the loaded value, rather than that address, receives one pointer type.
The same helper serves ordinary loads and the existing anchored induction
proof. Inductive atomic backedges remain excluded. Existing source guards,
stores, atomics and volatile semantics are retained.

These facts describe storage without granting pointer trust or write
authority. The unchanged experimental read consumers remain opt-in. This
step changes neither kernel source nor verifier semantics or limits, and
keeps the upstream classifier unchanged. It uses LLVM/libbpf APIs, without
source/IR text matching, bytecode rewriting or deleted Python generators.

## Paired measurement

Both arms freshly compile **57 targets: 33 container / 24 scalar**, from
identical retained cuts. All **65 source-unit hashes** match the preceding
[loop replay](BTF-LOOP-POINTER-FACTS.md). The protected completed cut has
**1,006 roots**; **949 build outcomes / 733 emitted objects** are reused,
with all 790 restored object hashes checked against the recorded census.
Both arms freshly load all 790 objects. This is a targeted rebuild, not a
fresh whole-cohort build or IR extraction.

The control uses `c2ef0bbb` type recovery before entry lowering and again
later. The candidate uses the new field-choice rule in those same positions,
with the protected compiler, runtime and unchanged read consumers. All 57
control objects exactly match the recorded objects. Only two paired objects
and their executable sections change.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 63/45/660 | 62/45/661 |
| Container / scalar first failures | 33 / 24 | 32 / 24 |
| Container reads typed / fresh target roots with reads | 13 / 7 | 16 / 9 |
| Container views in fresh targets | 21 | 23 |
| Native pointer reads in fresh targets | 183 | 183 |
| Target functions accepted | 0 / 57 | 0 / 57 |

The new rule adds two reported induction applications in the
`insert_vmap_area` target over the two pass placements. These are analysis
counts, not admissions. Three additional reads change these diagnostics:

| Function | Control | Candidate |
| --- | --- | --- |
| `begin_new_exec` | Beyond `vfsmount`, offset 200, size 8 | `calling kernel function down_write is not allowed` |
| `insert_vmap_area` | Negative `rb_node` access, offset −16 | `access beyond struct rb_node at off 32 size 8` |

Thus one first container failure leaves that cluster; the other reaches
another enclosing-field access. No function moves past load. The
[complete table](btf-member-pointer-facts-6531-20261006.tsv) retains every
build outcome, verdict, class, cluster and raw diagnostic.

Real composition binds the unchanged 22 admitted objects and exercises
**20 clean providers**, with **4,604 compiled calls / zero fallbacks**,
successful native-equal BusyBox output and no divergence. `kernfs_active`
and `tracefs_d_revalidate` remain unexercised. There is no composed coverage
gain.

Both full instruction-form audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**. No indirect calls,
reserved-register operands or invalid terminals are found. The native
fatal-bug no-return BTF flag is retained. The original 30 invalid-form fixes
at their LLVM IR origins remain in force.

The new host fixture recovers two loop pointers and one ordinary selected
field load, yielding three enclosing reads versus zero in the control.
LLVM API checks cover index PHIs, GEP scaling, zero/sign extension, exact
truncation, overflow, cycles, raw guards and negative cases. A native BTF
type-tag mutation excludes the differing fields. Idempotence and **2,000
allocated native differential chains with distinct next/right routes** pass. Existing loop, container,
nine definition-parameter, eight pointer-consumer and void-alias regressions
pass. Initial diagnostics exposed a fixture lacking an enclosing debug
variable and the missing boolean-cast case; both traces are retained.
Host checks are diagnostics; execution claims above come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. Four compile
workers maximum; no kernel build or LTO link occurs.

## Raw evidence and disk

`results/v-container-member-paths-6531-20261006.tar.gz` retains effective
recipes, 114 freshly emitted objects, compiler artifacts/sources, LLVM/BTF
origin inspection, host checks and initial diagnostics, three guest
transcripts, form audits and the complete census. Earlier V archives supply
reused objects and source cuts; this archive hashes the retained 65 inputs
without duplicating IR. Before building, 6,153,264 bytes of unused owned
diagnostic outputs were removed; no obsolete variant directory remained.
Archive: **5,287 files / 34,649,096 bytes**; SHA-256:
`1d5962848620a8530108b5ff5fab235443326d862c5213070b428e48622d9bac`. Every archived content hash is verified after packing;
`gzip -t` passes. Completed owned variants and expanded results are removed.
The single active build root now occupies 152 MiB.

**End counts: 22 accepted; classes 62/45/661; 20 clean composed;
new admissions 0.**
