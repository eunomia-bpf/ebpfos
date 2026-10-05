# Typed pointer/tag pair batch

## Contract and source rank

The MC-generated `AND64ri8` family accepts a typed pointer and scalar flags
that are already separate. It returns the identical pointer and writes the
masked scalar flags to a verifier-checked eight-byte output. Masks 1, 3 and 7
have four vanilla BPF proof instructions and bound x86 bytes. The stock
verifier retains the input pointer state; this operation cannot manufacture a
pointer from an encoded integer. See [interface.md](interface.md).

[cut-rank.tsv](cut-rank.tsv) ranks source mask candidates by **existing cut
source-bearing admissions**, then loader admissions and pointer-bitwise
failures. Inputs are
the matching-image 1,031-root IR, the pinned cut decision table, and the actual
891-object/221-admission load table from
`results/m2-p-div64-merged-20261004/full-load/coverage.tsv`. The decision-table
filename says 222; the raw table has 221 program admissions. The source-presence
join uses the retained `selected891-audited/source-bodies.tsv` snapshot in
`results/q-pointer-tags-20261005/cut-source-bodies.tsv`; its two whole-table
admission differences are outside these ranked candidates. Candidate masks
are not confirmed tag idioms or predicted admissions: a root with a pointer
failure can also contain ordinary flag masks. Root bodies are inventoried;
callee closures are not credited to this table. Shifts and pointer hashes are
excluded from the tag-failure grouping.

Mask-one set candidates include three source-bearing admissions and one probe;
`downgrade_write` has a first pointer-bitwise failure. Mask-one extraction includes one source-bearing admission and one probe,
and first failures in `folio_add_new_anon_rmap` and `next_uptodate_folio`.
Mutex owner candidates use masks three and seven. **No candidate has a retained
SSA pointer with sufficient proven alignment**. An aligned integer storage
slot is not proof of the encoded pointer's alignment, type or lifetime.
The inventory fixture checks this distinction and excludes a pointer hash;
the generator's three tests check MC bytes, native ABI behavior and generated
header/manifest consistency. These are host diagnostics.

No source lowering has landed. Kernel-memory tagged words require a storage
contract covering their writers and lifetime before their pointer half can
be recovered. This pair primitive alone does not unblock mutex, rwsem, folio
or xarray source bodies. No scalar-to-pointer cast, runtime-check substitute,
manual Linux rewrite or verifier change was introduced.

## Four-vCPU native execution

Kernel `db0079b98` adds the generated pointer/tag descriptor; the tested base
was `b7ff9a974`, with only this batch's L1 files added. Clang/LLVM 18.1.3 built
the image with networking (for syscall test-run) and VirtIO enabled. Image
SHA-256 is
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Image and raw output are retained in
`results/q-pointer-tags-20261005/primitive-kvm/`.

The stock verifier admitted six programs: masks 1, 3 and 7, each returning a
map-value pointer at a nonzero offset and a trusted task pointer. Subsequent
loads through the returned pointer passed. Each JIT contained the MC-generated
native sequence once. **16 rounds on each of four vCPUs for all six programs
passed: 384 executions**, checking both masked flags and data read through the
returned pointer. This is bounded execution evidence, not a formal proof of
all pointer kinds or lifetimes. The vanilla proof copies the pointer register,
so it grants no new pointer type or trust.

The same guest rejected scalar-as-pointer dereference, an output store beyond
the map value, and a pointer supplied as scalar flags. Its verifier log still
reports `bitwise operator &= on pointer prohibited` for that last case. The
descriptor also rejected unsupported mask five. Guest probe return and QEMU
exit were both zero. Earlier `ENOTSUPP` execution attempts on the minimal
image without networking, the shared-header Clang parser crash, the unresolved
VirtIO link, and the superseded configuration attempt remain in the raw logs.
No rejected attempt is counted as execution success.

## Matching-image admission replay

Nine four-vCPU KVM batches reloaded the frozen Q object corpus on the pinned
matching census image: **871 compiled / 146 ordinary admissions** among 1,031
roots, identical to the prior Q corpus, with **zero changed verdicts**.
The source-presence audit is **77 source-bearing / 69 diagnostic probes**;
DWARF source presence does not prove full-body execution for native arguments.
Raw output: `results/q-pointer-tags-20261005/canonical-reload/`;
`summary.json` and `source-body-audit.tsv` record the result. The retained object
archive is `results/q-feature-effect-canonical-20261004/run/objects.tar.gz`.

This is a cached-object load replay, not fresh compilation or a new source
lowering. The private loader uses the frozen `cc0b` libbpf archive and has
SHA-256 `bde0a34745d7f7718f7beca67c77daeb697d0f37e53f8081a8c0515093f58c36`;
it differs from the earlier Q binary but reproduced every admission verdict.
The matching census image SHA-256 is
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
It predates this pair descriptor; the replay measures stability. One completed
batch halted at shutdown because this minimal image lacks poweroff support;
its complete case output was retained and parsed, and later batches use reboot.
An incomplete attempt against mutable shared `selected222` objects is excluded
and retained with its reason in the raw output.

Measured movement: **compiled +0, ordinary admissions +0, source-bearing +0,
assigned system hubs unblocked +0, composed BusyBox functions +0**.
`switch_mm_irqs_off` and both TLB flush hubs still require verifier-visible
CR3/CR4 authority and interrupt-scope contracts. The pair operation supplies
neither. The raw `assigned-hub-verdicts.json` still records unmapped machine
operations for `switch_mm_irqs_off`, `flush_tlb_mm_range` and `handle_mm_fault`
in this Q corpus. No arena result is included; arena compat provides isolation, not
verification.
