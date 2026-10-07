# Enclosing BTF views through union members, 2026-10-06

C++ LLVM/libbpf change `ac23a062` recovers enclosing-record views when the
native member is embedded through a union. Paired stock KVM loads remain
**790 built / 22 accepted**. Candidate classes (a)/(b)/(c) are **60/45/663**,
versus control **61/45/662**. Five additional reads clear one first container
error; **none of the fresh targets moves past load or runs composed**.

## Observed compiler bug and generic rule

The retained `free_tail_page_prepare` cut has a complete source `folio`
view of its native `page` argument, at offset zero. Matching-image BTF places
that page inside a union in the enclosing folio. The preceding embedding
walker follows structs but skips unions, so it drops this valid enclosing
view. The stock verifier first rejects a four-byte read beyond `page`,
at offset 80.

The walker now follows both struct and union record members. It still
requires the exact constant member offset and matching native storage
graph, and checks nested member sizes. Pointer alternatives, array elements,
bitfield storage and wrong offsets remain excluded. The existing enclosing
source-record match retains field layouts, qualifiers and tags; overlapping
union alternatives do not become interchangeable pointer types.

On the retained cut, the candidate recovers two enclosing views and five
folio reads at offsets **80, 84, 88, 92 and 144**, versus zero in the control.
The rule changes neither source guards nor stores, atomics, volatile
semantics or native pointer facts. It supplies a source-validated enclosing
read type without granting pointer trust, ownership or write authority.
The experimental consumer remains opt-in; the default recipe is unchanged.
No kernel source, verifier semantics or limits, bytecode rewriting,
source/IR text matching or deleted Python generator is involved. The
upstream classifier and loader are byte-identical to the preceding run.

## Paired measurement

Both arms freshly compile **55 targets: 31 container / 24 scalar**, using
the same `71aa4d5e` type-recovery plugin and the protected compiler and
runtime. Only union embedding differs from the `0332f676` control consumer.
All 55 control objects exactly match the preceding
[recorded objects](BTF-CONTAINER-ALIASES.md).

The completed protected cut has **1,006 roots**; **951 build outcomes / 735
emitted objects** are reused. All 790 restored object hashes and all 65
retained source-input hashes match the preceding census. Both arms freshly
load all 790 objects. This is a targeted rebuild, not a fresh whole-cohort
build or IR extraction.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 61/45/662 | 60/45/663 |
| Container / scalar first failures | 31 / 24 | 30 / 24 |
| Container reads / fresh roots with reads | 13 / 7 | 18 / 8 |
| Container views in fresh targets | 21 | 23 |
| Native pointer reads in fresh targets | 125 | 125 |
| Target functions accepted | 0 / 55 | 0 / 55 |

Only `free_tail_page_prepare` changes object bytes, executable sections and
its first diagnostic: `access beyond struct page at off 80 size 4` becomes
`calling kernel function bad_page is not allowed`. Its first enclosing-type
error clears, but native call permission still prevents admission. No
function moves past load. The
[complete table](btf-union-containers-6531-20261006.tsv) retains every build
outcome, verdict, class, cluster and raw diagnostic.

Real composition binds the unchanged 22 admitted objects and observes
**21 clean providers**, with **4,164 compiled calls / zero fallbacks**,
successful native-equal BusyBox output and no divergence.
`tracefs_d_revalidate` remains unexercised; `kernfs_active` is exercised
this time. The preceding run observed 20 providers from this same admitted
set, and earlier runs already observed 21. This variation is not a new
provider admitted by the union rule.

Both full instruction-form audits cover **790 objects / 2,639 functions /
790 published exits / 50 KOperation sidecars**, with no indirect calls,
reserved-register operands or invalid terminals. The native fatal-bug
no-return BTF flag remains intact. The previously committed fixes for the
original 30 invalid forms remain at their LLVM IR origins.

The new LLVM API fixture recovers five reads through direct/nested unions
and zero-offset embeddings, versus zero in the control. It checks exact
addresses, native parent IDs, raw guards and stores, atomic/volatile
attributes, negative cases and idempotence. A synthetic BTF bitfield
mutation tests exclusion inside the host inspector; neither compiler arm
nor the kernel receives mutated BTF. **2,000 native differential pairs**
pass. Existing container, loop, finite-field, void-alias and address-alias
regressions also pass. Host checks are diagnostics; execution claims above
come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. Four compile
workers maximum; no kernel build or LTO link occurs.

## Raw evidence and disk

`results/v-union-containers-6531-20261006.tar.gz` retains effective recipes,
110 freshly emitted objects, compiler artifacts/sources, LLVM/BTF origin
inspection, host checks, three guest transcripts, form audits and the
complete census. Earlier V archives supply reused objects and source cuts;
this archive hashes the retained 65 inputs without copying the large IR
inputs. Before building, no obsolete owned build variant or expanded
completed result remained.

Archive: **5,091 files / 33,305,084 bytes**; SHA-256:
`4437c0e18a1ac53ef8205d4ec86815a03552c4dc04fd0a23c5a7da684549bb21`.
Every archived content hash is verified after packing; `gzip -t` passes.
Completed owned variants and expanded results are removed; the one active
build root occupies 153 MiB.

**End counts: 22 accepted; classes 60/45/663; 21 clean composed;
new admissions 0.**
