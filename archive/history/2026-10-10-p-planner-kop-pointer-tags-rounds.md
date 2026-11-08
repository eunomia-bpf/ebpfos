# p-planner-kop-pointer-tags — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="status"></a>

## Original report: `archive/experiments/p-planner/kop-pointer-tags/STATUS.md`

<a id="status-typed-pointertag-pair-batch"></a>
# Typed pointer/tag pair batch

<a id="status-contract-and-source-rank"></a>
## Contract and source rank

The MC-generated `AND64ri8` family accepts a typed pointer and scalar flags
that are already separate. It returns the identical pointer and writes the
masked scalar flags to a verifier-checked eight-byte output. Masks 1, 3 and 7
have four vanilla BPF proof instructions and bound x86 bytes. The stock
verifier retains the input pointer state; this operation cannot manufacture a
pointer from an encoded integer. See [interface.md](../archive/experiments/p-planner/kop-pointer-tags/interface.md).

[cut-rank.tsv](../archive/experiments/p-planner/kop-pointer-tags/cut-rank.tsv) ranks source mask candidates by **existing cut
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

This pair batch added no source lowering. Kernel-memory tagged words require a storage
contract covering their writers and lifetime before their pointer half can
be recovered. This pair primitive alone does not unblock mutex, rwsem, folio
or xarray source bodies. No scalar-to-pointer cast, runtime-check substitute,
manual Linux rewrite or verifier change was introduced.

<a id="status-four-vcpu-native-execution"></a>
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

<a id="status-matching-image-admission-replay"></a>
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

<a id="status-current-task-numeric-uses-2026-10-05"></a>
## Current-task numeric uses (2026-10-05)

The compiler now retains the typed current-task value for pointer uses and
ordinary ADD/SUB offsets, while direct 64-bit bitwise, shift, multiply, divide
and remainder uses read its scalar address through stock helper 35. This
applies to both P's helper fallback and bound MC-generated current-task
KOperation. The two representations come from the same current task; there
is no scalar-to-pointer recovery or new kernel/verifier operation. See
[interface.md](../archive/experiments/p-planner/kop-pointer-tags/interface.md) and [task-address/README.md](../archive/experiments/p-planner/kop-pointer-tags/task-address/README.md).

The original matching-image IR has five root bodies with direct current-task
OR uses. [task-address/cut-rank.tsv](../archive/experiments/p-planner/kop-pointer-tags/task-address/cut-rank.tsv) joins them to
the same retained 891-object cut admission/source-presence tables used above:
**zero existing admissions and zero source-bearing admissions**. This is a
confirmed current-address idiom; the broader mask inventory above remains a
candidate rank. This source rule preserves the already typed current pointer;
it does not resolve tagged memory words lacking storage/lifetime contracts.

The final current P plugin and the frozen Q plugin plus only this rule passed
the IR regression. A real four-vCPU KVM fixture using the reused image above
admitted both variants and passed **384 executions** (two variants, four CPUs,
three masks, sixteen rounds). The helper fallback had no bound GS load; the
bound variant had one. Both numeric addresses matched, OR results matched,
and the typed pointer read the caller's PID correctly. Raw final output is
`results/q-task-address-20261005/fixture-kvm-final/`. This is bounded fixture
execution, not composed source-body execution.

The five roots were recompiled with the exact frozen Q compiler/plugins and
the repaired entry-inline pass, using the old P plugin as control and that
plugin plus this rule as trial. Both variants compiled all five and admitted
**zero of five** in four-vCPU KVM. Their raw first verifier errors are:

| Root | Control | Trial |
|---|---|---|
| `mutex_trylock` | pointer OR prohibited | infinite loop at instruction 21 |
| `downgrade_write` | pointer OR prohibited | `_raw_spin_lock_irqsave` not allowed |
| `down_read_trylock` | infinite loop at instruction 24 | same |
| `down_read_killable` | `rwsem_down_read_slowpath` not allowed | same |
| `down_read` | `rwsem_down_read_slowpath` not allowed | same |

The frozen driver's broad `verifier_pointer_type` classification also matches
pointer state text preceding these later errors. It is not the actual error
for the trial rows; the raw verifier logs in `frozen-{control,trial}/guests/0/`
under `results/q-task-address-20261005/` retain the failures shown here. A
separate current-P seven-root paired diagnostic admitted one root in each
variant and also gained no admissions.

Nine four-vCPU KVM batches replayed the matching-image 1,031-root Q census,
substituting those five freshly compiled trial objects and reusing 866 cached
objects: **871 compiled / 146 ordinary admissions**, with no admission verdict
changes. This is an incremental object replay, not a fresh full compilation.
The unchanged admission set retains the prior source-presence audit of
**77 source-bearing / 69 probes**; the audit was not rerun on the rejected
trial bodies. Raw results are in
`results/q-task-address-20261005/canonical-replay/`. The image and private
loader are the same pinned census image and loader identified above.

Measured movement: **compiled +0, ordinary admissions +0, source-bearing +0,
assigned system hubs unblocked +0, composed BusyBox functions +0**. Clearing
two pointer-OR failures is not credited as unblocking a root. The removed
Python KOperation generators were used only through frozen experiment inputs
for this completed diagnostic; this source rule and its fixture depend on
the C++ P plugin, not those generators.

<a id="status-c-mc-data-generation-2026-10-05"></a>
## C++ MC data generation (2026-10-05)

The three Python product generators were removed by `bf36c005`. Their C-data
outputs now come from `koperation_data.h`, included by the C++ instruction
lifter and invoked through `p-x86-koperation-data`. LLVM MCInsts feed
MCCodeEmitter directly while their context is alive. Source literal bytes use
MCDisassembler; unresolved fixups and multi-instruction source encodings are
rejected. The [P/Q interface](../../tools/componentizer/plan/koperation-data.md)
documents the pass and its source requirements. No regular-expression source
classifier or Python product generator was restored.

All **eleven headers** retain exactly the pinned C data, with only the
generated-by comment changed: 20 system/hint recipes, atomic32/64, bit64,
xadd64, compiler barrier/pause, tzcnt64, load32, current-task, compare masks,
and pointer/tag masks 1/3/7. Four host tests check descriptor compatibility,
control-register operand binding, source/scope readiness, rejected raw-byte
and relocation mismatches, and pointer/tag native semantics. The current-task
source regression also passes with this rebuilt plugin. These are compiler
diagnostics, not source-body execution.

The pointer/tag KVM runner now consumes the C++ header directly. The existing
stock verifier admitted six programs, and their JITs matched the newly
generated native sequences. All **384 executions on four vCPUs** passed and
the four negative cases remained rejected. The image was reused unchanged
(SHA-256 `2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`).
Raw compiler output, host diagnostics and guest output are under
`results/q-kop-cxx-20261005/`. The image embeds the prior byte-identical data;
this run checks the C++ output against that stock-verified native execution.

No new opcode semantics or source lowering was added by this data port. The
last canonical incremental replay above remains **871 compiled / 146 ordinary
admissions (77 source-bearing, 69 probes)**; a new canonical compilation was
not claimed for this port. Measured source movement across this run is
**compiled +0, ordinary admissions +0, source-bearing +0, assigned system hubs
unblocked +0, composed BusyBox functions +0**. The IRQ/CR authority and tagged
memory storage/lifetime requirements remain unresolved.

<a id="status-isolated-compiler-snapshot-integration-2026-10-05"></a>
## Isolated compiler snapshot integration (2026-10-05)

The whole-kernel harness omitted `koperation_data.h` from its compiler
snapshot. The reproduced build failed at that include before compiling any
roots. `snapshot_plugin` now copies the header from the same requested git
revision as the pass, and removes it when reusing the directory for an older
revision without the header. Python only copies compiler inputs and invokes
the compiler; C++ remains responsible for every generated data byte.

An isolated snapshot of `ec641617` builds and passes all four C++ data tests,
including byte compatibility of all eleven headers. Reusing that directory
for `736ba225` builds and loads the historical plugin with the newer header
absent. Data from the isolated C++ build passed another four-vCPU KVM run:
six admissions, **384 executions**, JIT/native byte agreement, and four
negative cases rejected. The unchanged image has SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`.
Raw failures, builds, generated headers, tests and guest output are in
`results/q-kop-cxx-integration-20261005/`.

This is a build integration repair with no new opcode semantics or source
lowering. No new canonical compilation was run; the last Q incremental
replay remains **871 compiled / 146 ordinary admissions**. Measured movement:
**roots unblocked +0, admissions +0, composed BusyBox functions +0**.

<a id="status-pointertag-recipes-bind-live-mcinsts-2026-10-05"></a>
## Pointer/tag recipes bind live MCInsts (2026-10-05)

The C++ data emitter's pointer/tag definitions now live in a shared
`PointerTagRecipe` catalog. `bindPointerTagMCInstruction` accepts P's live
MCInst, encodes it with MCCodeEmitter and selects a recipe by opcode and
complete operand encoding. It returns mask 1, 3 or 7, the bound native
sequence, four vanilla BPF proof instructions and the existing
`separate_typed_pointer_and_scalar_flags` requirement. The
[P/Q note](../../tools/componentizer/plan/koperation-data.md) records
normalization to the scalar RCX half and the image-ID/mask payload interface.
The native pointer is still copied unchanged; this API does not establish
a typed pointer from an integer or prove tagged-memory writers/lifetimes.
No new source lowering, native descriptor or verifier rule was added.

All nineteen generator/binding host tests pass. The direct-MC test accepts
three reviewed masks; rejects seven concrete wrong-mask, wrong-register or
wrong-width encodings; and rejects an unresolved relocation. This exercises
MCInst callers directly, without passing caller assembly through a parser.
All eleven headers from canonical C++ data generation match recorded output
byte-for-byte, and the pointer/tag manifest is unchanged.

The emitted header was exercised in real four-vCPU KVM. All six positive
programs pass the stock verifier and contain one expected native sequence
per JIT. All 384 executions pass (three masks, map-value/task pointers,
four CPUs, sixteen rounds); four negative cases remain rejected with
errno 13/13/13/22. The unchanged image is Linux 7.1.8+, SHA-256
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`;
LLVM is 18.1.3. This is bounded primitive execution, not source substitution
or a general proof of pointer-tag reconstruction.

A fresh canonical inventory compared against the preceding recorded
inventory covers all 1,031 roots with the same matching-image IDs and
lowering table. Form and readiness records are identical: 893 roots still
have an unmapped form in their same-IR closure, 138 have none, and 120
blocking forms remain. No full codegen/admission/composed census was repeated.
Measured movement: **roots unblocked +0; no admission or composed-function
gain established**. The new interface does not itself lower source idioms.

Raw compiler/data output, direct-MC test source, host tests, canonical reports
and guest output: `results/q-kop-pointer-mc-20261005/`. Temporary image,
VM filesystem and initramfs were removed; paired TSVs compressed. No removed
Python generator was restored, copied or invoked.

<a id="status-matching-image-discovery-includes-the-pointertag-descriptor-2026-10-05"></a>
## Matching-image discovery includes the pointer/tag descriptor (2026-10-05)

The live-MC pointer/tag API exposed a preparation gap: `btf-bindings.tsv` and
image-ID discovery omitted its descriptor. The C++ emitter now includes one
`PTR_TAG_PARTS` row, naming the three MC-encoded AND mask variants, the
`ptr_tag_parts` ID key and exact `void*(void*,u64,u64*)` ABI. Its service is
`-`: the descriptor expands directly to four vanilla BPF instructions, with
no separate simulation kfunc. The shell orchestrator checks that descriptor's
ABI through the libbpf C reader. The reader now handles void pointers,
including typedefs and qualified void, while rejecting integer/typed pointers
and wrong results, widths or arity. Native/proof data is unchanged.

All nineteen generator/binding tests and all 34 BTF ABI cases pass. The first
void-pointer test exposed that libbpf's `btf__resolve_type` rejects type zero;
its failed output is retained. The final reader follows only modifiers and
typedefs to void for this ABI. The real whole-kernel preparation and unified
build regressions also pass; both now expect twenty binding rows. All eleven
headers remain byte-identical to recorded C++ output.

Recorded development-image discovery has 28 IDs and omits the pointer/tag
operation. New pass-based and bootstrap discovery both return 29, adding only
`ptr_tag_parts=34890`. The KVM fixture now receives that discovered ID from
the preparation script. Six programs pass the stock verifier and contain the
expected native sequences; all 384 executions across four vCPUs pass, while
four negative cases remain rejected (errno 13/13/13/22). Image SHA-256:
`2977faaf2c0bbb4e1af4dc11ccdc8a6fa902ebfd7d3d7c79e457569cec97cb9e`,
Linux 7.1.8+, LLVM 18.1.3. This is bounded primitive execution, not source
substitution or a general pointer-tag proof.

M2 repinned the canonical cohort during this run (`c3cbc63f`), from 1,031 to
1,015 matching-image roots. The initial old-IR report attempt failed because
it used the new cohort; that diagnostic remains in the raw output and is not
credited. Measurement then used the new `20261005-de109b8a1` IR, image,
inventory and recorded matching BusyBox names, with the same recorded
lowering table in both variants. Its frozen ID table has 28 entries; explicit
discovery adds only `ptr_tag_parts=29800`. The frozen table itself was not
modified. Both inventories have identical form/readiness records: 879 roots
retain an unmapped form in their same-IR closure, 136 have none. These new
absolute counts reflect a different cohort; they are not gains from this fix.
The earlier 1,031-root image still omits the descriptor and retains its 24 IDs.

Measured movement: **roots unblocked +0; no admission or composed-function
gain established**. This adds descriptor availability, not source lowering;
no full codegen/admission/composed census was repeated. Source pointer/storage
requirements remain mandatory. No kernel or verifier code changed and no
removed Python generator was restored, copied or invoked.

Raw code/data, BTF tests, discovery comparisons, fresh matching-cohort
inventories and guest output: `results/q-kop-pointer-ids-20261005/`.
The temporary image, VM filesystem and initramfs were removed after the run;
paired raw TSVs compressed.
