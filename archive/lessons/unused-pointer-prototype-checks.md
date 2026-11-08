# An unused pointer still imposed a stock global prototype check

A function can ignore a pointer completely while its independently checked BTF prototype still asks the stock verifier to determine the pointee's size. Empty tracepoint bodies therefore failed for unknown reference types even though no source operation needed an address or capability. Restricting unused-argument lowering to wide prototypes left this smaller-arity case uncovered.

## What happened

On 2026-10-10 [6f97305a](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a) applied the existing unused-pointer zero-word ABI at every arity and retained BTF type tags in the logical signature. Baselines for `__probestub_percpu_free_percpu` and `__probestub_percpu_alloc_percpu` rejected `UNKNOWN` reference size; an initial tagged candidate still rejected. Final focused bodies independently admitted with 9/33 processed instructions. [Analysis and CSV](../../experiments/v-verifier/UNUSED-PROTOTYPES-20261010.md) retain those attempts in `results/v-unused-prototype-20261010.tar.gz`. The generic control matched 4,096 separate native/eBPF KVM pairs across six words and 512 returns; its three globals admitted with 40 processed instructions. LLVM was 18.1.3, BPF used stock image #108, and native booted the separate canonical image. Six positive/seven negative host shapes, declarations, changed bodies, annotations, native preservation and repeat runs passed. WK's 108 reference-size failures are a screening cluster, not 108 predicted gains; full-image credit remained pending.

## Root cause

The [October 24 entry refresh/CSV](../experiments/p-asm-files/entry-refusals-refresh-20261024/analysis.md)
finds the same unnecessary extent check after packet inlining: two shrink-slab
stubs retain only debug uses of opaque address fields. Keep the nominal source
check, then skip the field-use proof for an actually unused word. Observed
fields still require the existing proof; the paired 673-unit check changes
only those two entries. This is cold preparation, with no new KVM or link credit.

The [five-register shared regression/CSVs](../archive/experiments/sc-static-calls/FIVE-REGISTER-DISPATCH-20261013.md)
repeats the emitted-name harness stop: the program loads, but its runner looks
for plain source names while BTF retains `__wk_btf_` names. Exact encoding of
the expected source names restores the complete-body audit. The first object
matches the repaired run byte for byte; its successful load and runner failure
remain separate from the 8,704 executed pairs. Generated dispatcher ordinals
also shift when an earlier switch is inlined; tests retain actual target and
reader checks while deriving the helper from the caller's recorded edge.

The [October 13 table-identity repair/CSV](../../experiments/v-verifier/IDENTITY-TABLE-ABI-20261013.md)
finds the same six-argument body retained by a constant operation table in
`xattr_resolve_name`. A standalone unused-input ABI did not survive its
address-taken linked context. Closing every table consumer to equality permits
that existing ABI while retaining the table, dependencies, source prototype
and argument-producing effects; loads, publication and unknown invocations
still refuse. Scoped codegen clears, and 2,048 separate-native pairs match.
Original admission remains pending WK. The control never reads the table's
code values: libbpf skips their data relocation. Its first execution selection
missed the emitted BTF name after both globals admitted; the corrected run is
separate from that harness stop. Raw: `results/v-identity-table-20261013/`.

On 2026-10-11 the new typed-object pass reintroduced this boundary: it added
`arg:untrusted` declaration tags to five completely unused record pointers in
`bad_inode_rename2`. Those compiler-added tags prevented the existing zero-word
lowering, so WK's unchanged source unit went from a five-slot admitted body to
`stack arguments are not supported`. The type pass now skips inputs with only
debug uses, retaining explicit source annotations and all observed inputs.
The [repair and CSV](../../experiments/v-verifier/UNUSED-OBJECT-ABI-20261011.md)
retain the paired compiler failure/restoration and named independent KVM
success; whole-image recovery remains WK's measurement. Check the composition
of contract recovery and physical argument lowering, not just either pass
alone.

An observed callback value is a separate problem: its stores/equality need the actual code bits, so the unused-input zero-word rule cannot apply. The [stored-code argument lesson](observed-code-value-argument-abi.md) owns the 2026-10-10 `6cc328d2` transport rule and its focused admissions/differential evidence. Neither transport closes an invocation target set or supplies writable-object authority.

Global argument validation sees the physical prototype before the body's absence of pointer uses can discharge its reference-size requirement. The previous arity condition and tag filter retained that unnecessary pointer interface. The [C++ pass and controls](https://github.com/eunomia-bpf/ebpfos/commit/6f97305a) distinguish unobserved inputs from observed pointers and retain the logical linking contract; this is not CPU-instance resolution or a general scalar-to-pointer conversion.

## Options and trade-offs

Keeping the pointer interface preserves its spelling and retains the measured rejection. Inlining can avoid a global boundary but enlarges callers and couples their proof work. Passing scalar zero for a proved unobserved value needs use/effect analysis and logical/physical ABI separation, avoids transporting address authority, and leaves argument-producing calls and their ordering intact. Deleting those producers would change Linux effects even when their results are ignored. Observed tagged pointers, unknown annotations, declarations with incompatible contracts and escaped callables remain excluded. The KVM control's producer/consumer state also matches the explicit order in all 4,096 pairs. Calls, code size and runtime speed need separate measurement. This generic lowering fits [Design P2/P3/P4/P6](../../docs/design.md) without changing stock checks or kernel source.

## Decision and rule location

[The tagged-pointer idiom](../history/idioms/tagged-pointers.md) and [C++ argument pass](../../tools/componentizer/idioms/address_value_arguments.h) own the unobserved-input proof and retained source signature. Logical BTF types/tags still govern linking; a zero physical word grants no pointer permission. WK owns full-image admission accounting.

## Notice it early

Compare source uses, physical global BTF and the exact failing argument, including prototypes below five arguments. Keep effectful input producers, tagged and observed negatives, changed-body rechecks and incompatible logical linking controls. Check extracted names before using numeric IDs from another prepared module; that separate selection error produced no valid load evidence.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [observed code arguments](observed-code-value-argument-abi.md), [annotation operands](llvm-debug-containers.md#llvm-debug-annotation-operand-shape), [prepared-module IDs](px2-prepared-inventory.md), [logical versus physical results](physical-void-result-btf.md), [unused native metadata](unused-native-extern-metadata.md).

## Separate component imports, October14

The [RT real-entry differential/CSVs](../archive/experiments/rt-component-runtime/rseq-entry/analysis.md)
found the same zero-word ABI at a separate-compilation boundary: original
`__x64_sys_rseq` had an unused integer physical argument, but its caller still
passed a pointer. The importer now binds zero only after inspecting the actual
provider definition for absence of value uses and checking the complete source
prototype and register ABI. Observing the value, escaping the import and changing
the source layout refuse. Passing the address bits would lose the unused-input
argument and could leak pointer authority; readnone alone is insufficient.
Separate native/compiled KVM matches129 installed entries, including65 BusyBox
startup calls; the original subprogram independently admits at12 processed
instructions for the complete entry. This is a stateless, nonzero-result entry
attachment, not general live file-object replacement or a new WK admission.


## Metadata-only code-value users, 2026-10-15

The [remaining regression ABI audit/CSV](../../experiments/p-asm-files/compiled-unit-helpers-20261015.md)
finds __probestub_hrtimer_cancel in one ConstantStruct whose only consumer is
metadata, with zero direct runtime calls in the retained terminal unit. The
existing compiled importer correctly refuses its direct-call-only rewrite:
physical pointer/zero-word interfaces differ although complete logical source
records and register contracts agree. A constant User is not necessarily a
runtime escape, and a source witness is not permission to invent a callable
mapping. The source-value ABI mapping must preserve that witness without adding a
zero-word call where none exists; the checked repair is recorded below. Raw host-only use
walk and actual importer refusal: results/p-binding-regressions-20261015/abi-poc/.


The [metadata-only import repair/CSVs](../archive/experiments/sc-static-calls/METADATA-CALL-ABI-20261015.md) walks every constant user and permits only graphs ending in metadata alongside checked direct calls. Reject global storage even with no local readers, and reject a witness that is also stored or whose code address appears as a call argument. Retarget the symbol leaf only after the existing complete source/register checks and actual-provider unused-input proof; preserve the constant witness and logical ABI. No runtime call is invented. The original hrtimer body compares unchanged;14 metadata and5 prior direct controls pass, with admission left to WK. The first negative test changed the physical hrtimer debug record but left its separate logical-source record intact; mutate both actual complete encodings to test a source-layout conflict. Raw failures and final controls: `results/sc-metadata-call-abi-20261015/`.


The [compiled-unit integration/CSVs](../archive/experiments/sc-static-calls/COMPILED-CODE-ABI-20261015.md) finds that standalone importer success did not reach WK's ordinary unit join. Both now consume one checked proof, before joining either definition/declaration order. Retain every existing physical register distinction before changing the declaration, including ByRef and SwiftAsync. All8 reported regression roots replay: one metadata binding disappears, seven load objects remain byte-identical. The new first stop is an actual scalar-tail packet versus typed hrtimer-object contract; equal LLVM pointer spelling does not justify stripping that packet marker.24 ABI/24 pointee comparisons and2,049 host pairs pass; no KVM admission is inferred. Raw: `results/sc-compiled-abi-20261015/`.


## Observed callback addresses, October15

The [callback-import repair/CSVs](../archive/experiments/sc-static-calls/CALLBACK-IMPORTS-20261015.md) distinguishes real callback storage/forwarding from metadata-only witnesses in both remaining scheduler address-stop pairs. Replacing caller pointer arguments with zero cannot repair a function value's original prototype. With full matching source/register contracts and an actual unobserved definition formal, restore that public pointer formal; preserve provider annotations, unchanged instructions and argument-producing effects. Scalar direct callers use NULL only at the proved unused slot. Combined units expose another trap: pointer/scalar declarations may meet before their provider, or a scalar caller may arrive after restoration. Lazily prepare the selected real provider for that conflict, retain its physical debug signature on adapted declarations and reconcile both orders; do not preload the image or guess from declarations alone.59 controls include four composed orders,8,738 native host differential pairs and1,028 composition cases. Both real provider instruction bodies compare unchanged;31 previous objects are byte-identical. The initial reverse-order harness assigned units to the wrong roots and failed before linking; its corrected inputs and all diagnostics remain compressed in `results/sc-callback-imports-20261015/`. This ordinary compiled-definition proof does not make the standalone importer mutate unknown providers or supply native/eBPF address publication. Original admission/closure remain WK's measurements.

The [packet callback follow-up/CSV](../experiments/p-asm-files/packet-callbacks-20261020/analysis.md) extends the same unused-formal proof through matching overflow argument packets. Retained transport types and the checked register map identify each physical slot; the packet pointer, reads, checks and provider instructions stay intact. Matched relinking advances53 first refusals;20 KVM load attempts still stop at missing imports, yielding no admission or closure gain.

The [compound import follow-up/CSV](../experiments/p-asm-files/compound-abi-20261020/analysis.md) composes unused-pointer restoration with an independent narrow-scalar extension proof. A pointer/word mismatch must not prevent checking an unchanged scalar input, but the actual unused formal, complete source record and register map still govern restoration; native boundaries, result promises and storage contracts retain their checks. Relinking all 75 remaining captured ABI refusals advances 29, including the largest 23-root class; 28 next require state bindings and one KVM load stops at a missing import. Admission and closure gain remain zero.

## Unused forward declarations at real native entries, 2026-10-17

The [RT opaque-address cut](../../experiments/rt-live/layout-frontier-analysis.md) finds three original task-group no-op bodies whose unused pointers were already erased to64-bit scalar formals. The native-entry audit still required complete task_group layout,although the retained source declares it only as a forward record. One read-only compiler rule checks its nominal identity/qualifiers only when the word has no executable users and the declaration has no size or members. It neither restores a pointer capability nor changes caller operands or their producing effects;readnone alone is not the proof. Physical pointers,observed words,wrong source types,widths,qualifiers,address spaces and malformed forwards retain refusal.

Same-header before/after checkers compare identical real IR:three advance and the cpu_idle_poll result-register control stays refused. Thirteen typed controls give26 paired results;all final object/IR/authority bytes match the executed inputs. Separate native/normal/forced-failure KVM links/restores362 functions (259 scheduler),+3 configuration-disabled no-op entries,with5774 entry-byte checks and zero errors. BusyBox membership134/1012 stays unchanged;no new entry hit,individual differential,timing or scheduler task-group behavior is claimed. Existing verifier/L1 checks remain unchanged. This recurrence is a compiler ABI audit repair,not a new verifier rule or general permission to ignore pointee layouts.


## An unused address retained a different image record variant, 2026-10-18

The [eight file-entry audits and controls](../experiments/wk-whole-kernel/entry-abi-refresh/analysis.md)
first reproduce every refusal with the current auditor;an old binary was not
the cause. The actual image's function prototypes still refer to a160-byte
file record,while the retained complete source matches a second168-byte file
record in that same image. All eight arguments are already integer64 words
without executable users. For this existing unused-address case only,the
compiler can check the full source layout against the complete same-nominal
image variant. It keeps kind,name,qualifiers,tags and the no-use proof;it grants
no pointer capability. Used words and physical pointers keep the selected
prototype's full check. Thirty-four paired controls reject altered layout,
qualifier,width,address-space and executable uses. All eight pre-audit units
remain byte-identical;five entries emit and three reach missing sites. The3 real KVM arms subsequently link/restore5 entries with50 matching entry
words and0 errors;the3 missing sites remain native. No new sampled call or
application benefit is established. Actual admission,binding and execution
retain separate tables in that analysis.


## The inferred-nonnull marker blocked an unused native input, October18

The [RT full-class replay](../../experiments/rt-live/unused-marker-analysis.md)
includes all233 argument-zero contract refusals and171 earlier emissions.
Only hid_parser_reserved has a changed load object under a same-tool paired
repair:the compiler-added inferred-nonnull string had excluded its wholly
unobserved pointers from the existing zero-word ABI. Accept that fact only
when no executable uses remain;keep explicit declaration contracts and all
argument-producing effects. The live-marker control remains excluded.
Both404-root arms compile337 and admit336 complete objects;111→112 entries
emit,38 link together and the checked union grows3,380→3,381. The remaining
incoming-object contracts stay refused. Sixty earlier emissions do not emit
under this fresh source recipe;they are not paired-rule losses or new links.
Initial full-suite checks also confused different bitcode containers with
changed IR and expected an optional packet where the existing pass retains a
checked16-byte memory input. Complete canonical IR and that exact extent are
checked;the before plugin reproduces both old harness stops.26 positive/39
excluded final controls pass;the before arm excludes the new marker case.
No call witness,individual differential or per-call price is inferred.


## An unused user-address contract survived to the native prototype, October18

The [RT112-entry replay](../../experiments/rt-live/file-entry-20261018-02-analysis.md)
reproduces read_null/write_full/write_null complete admissions followed by
L1-EPROTOTYPE. Their wholly unused user buffers retain arg:address metadata,
which blocked the existing zero-word ABI. Allow that annotation only when
there are no executable argument uses;retain logical source types,argument
producer effects,and all used or context-tagged arguments. Both112-root
arms admit/emit112;only those3 load objects change. Shared switching grows
38→41 active together and the checked union3,381→3,384,with32 actual ordinary
BusyBox calls to each new function.27 positive/41 excluded argument cases and
11 reader controls pass. The native/kernel/verifier contract is unchanged.
The shared reporter also keeps successful candidate-verifier transcripts
separate from a later cold-link errno;the previous no_diagnostic labels for
these3 refusals were an attribution bug,not a verifier failure.

## Packet restoration checked an unused address before suffix removal, October19

The [complete50-name entry replay](../archive/experiments/u-imports/entry-registers-20261019/analysis.md)
finds the same unused-address case inside native packet restoration. Its
early logical-layout check rejected an incomplete mnt_idmap before reaching
the existing physical-register and dead-suffix checks. Apply the same nominal
address rule there only for an integer64 physical register with no executable
uses. Keep the later argument annotations, native binding and ordinary cold
load checks. This grants no object access or new field authority.

The before tool reproduces the refusal. The repaired CLI/pass passes25
controls and16,835 host return/state pairs; used-word variants remain refused
without mutation. The complete paired cut advances one entry and preserves
all six earlier entry objects and authority tables byte for byte. Actual KVM
switching links seven, restores all seven, checks35 entry words and matches
six BusyBox windows. The newly restored bad_inode_rename2 has zero observed
calls; linking is not an execution witness or a cost measurement. The earlier
six-name delivery applies an already-landed suffix rule and is reported
separately from this one-name compiler delta.


## A stored pointer needed identity but no pointee extent, October19

The [P full entry-layout cut and CSVs](../experiments/p-asm-files/pointer-transport-entry-20261019/analysis.md) finds tty_port_link_wq copying its incoming workqueue pointer into a typed field. Native BTF retains only a forward declaration; requiring the complete pointee layout blocks that valid ABI. The read-only auditor now checks nominal identity only after the complete use graph proves pointer-value stores, equality and representation-preserving copies. Dereferences, arithmetic, calls, returns, qualifiers, nominal conflicts and special ABI arguments still refuse; ordinary stored-value verification and cold argument contracts remain unchanged. No IR, tag or field permission is rewritten.

All33 compiled bodies in the complete44-name cut receive paired audits: layout refusals9→8, compatible23→24, five earlier entry objects/authorities identical. KVM adds one scoped link with5 matching byte checks and6 equal BusyBox windows; observed tty calls0. One userspace native-backend ABI family passes4096 state pairs in each window, separately from BPF body execution. The first family attempt omitted the explicit workload.sh input and stopped before switching; its failed receipts remain under results/p-entry-layouts-20261019/transport-after/runtime/, while family-runtime/ holds the corrected accepted run.

## Native packet restoration recreated an erased void pointer, October19

The [RT same-source KVM replay](../../experiments/rt-live/unused-entry-20261019-01-analysis.md) finds an independently admitted integer64 unused input reconstructed as void* during native-register restoration. Its emitted entry passed the cold audit but live global-call loading rejected UNKNOWN reference size. Preserve the already-scalar physical register,debug/BTF type and attributes while retaining the logical native signature. Require no executable users and retain the existing additional-contract and special-ABI refusals; do not supply pointee authority. Both standalone and automatic restoration use the same rule.38 host controls/25,220 native state pairs pass;KVM grows0→1 linked entry,observes16 real BusyBox unmount calls and restores native through1→0→1→0. The complete89-name historical result class still contains86 unsupported pointer results and two earlier source stops. Aggregate workload equality does not establish an individual differential or per-call price.


The [October19 complete residual-entry application/CSVs](../experiments/v-verifier/ENTRY-UNUSED-REGISTERS-20261019/analysis.md) reproduces all5 remaining UNKNOWN reference-size entries with a borrowed CLI that predates b0da5edeb. Rebuilding the current compiler pass alone is insufficient:the actual entry-restoration executable recreates their ignored void pointers. A matched CLI build reverses only b0da5edeb in the same complete header tree;linked1→6 includes the unchanged address-word control. All5 residuals link with no added NULL guard and one extra BPF slot each;64 actual input_seq_stop calls accompany192 separate-native-equal procfs readbacks. Current-source dependency mtimes and77 committed-source hash records identify what was built. The LZ4 address-word application adds the sixth new name;its body is cold. Raw: `results/v-entry-bounds-20261019/`;no new verifier,argument privilege or hint follows.

The [October21 RT terminal operations batch](../experiments/rt-live/terminal-operations-batches-20261021/analysis.md) retains a separate entry-ABI refusal for the no-op console open/close callbacks. Both native and compiled signatures have two arguments, but only one address formal erases; logical_argument_layout stops preparation before any guest load. A no-op body does not justify forcing the remaining signature match. Three independent helpers publish, with 1,024 observed pseudoterminal write-space calls; the two callback refusals retain their original diagnostics.

The static side-field KVM run repeats the prototype duty for an unused integer:
Clang passes `poison` to the unobserved scalar formal, leaving R1 as a context
pointer and causing "R1 is not a scalar". Component packaging chooses zero
only for a poison/undef integer operand whose defined callee has no uses of
that formal. Observed operands, declarations and source argument-producing
effects stay unchanged. `results/v-l5/guest04` retains the refusal and
`results/v-l5/guest05` the executing replacement/update path.
