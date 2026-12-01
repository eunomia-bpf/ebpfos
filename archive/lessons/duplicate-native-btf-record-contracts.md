# Matching layouts did not resolve a native BTF argument

The [October 13 scoped readback and CSV](../../experiments/v-verifier/WK-TYPE-READBACK-20261013.md)
find three L1 `vm_area_struct` records with the same name and 192-byte size.
All match the source layout, but their pointer-member type graphs differ.
The container argument rule therefore refuses nominal selection; WK's original
rotate still rejects beyond `rb_node`. Anon/vmap contracts instead stop at
their actual callers. Raw: `results/v-container-boundary-readback-20261013/`.

Inspect every candidate before calling a missing contract a layout mismatch.
Equal layout grants no unique native identity. The kernel's
`btf_get_ptr_to_btf_id()` also requires one CO-RE candidate; no new KVM check
of that hypothetical ambiguous contract was executed. Preserve the refusal
until a source-bound interface establishes the actual type. Existing safety
rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).

The [user-address caller repair/CSV](../../experiments/v-verifier/USER-ADDRESS-CALLERS-20261013.md)
finds the related capability-query trap: two retained `bpf_subprog_arg_info`
layouts both contain buffer/address fields, but an exactly-one-name gate
disabled early caller construction. Forty saved regressions passed kernel
buffers where later BTF recovery required address values. Requiring the fields
in every candidate repairs feature discovery without equating nominal types.
Exact parameter `dbg.value` also preserves the domain after argument promotion.
Five host controls, forty unchanged-body caller checks and 2,048 separate-native
pairs pass; whole-image recovery remains for WK. A reused REP control's frozen
literal BTF ID rejected before execution; rebuilding the address-only family
avoids relying on that other image's instruction binding.

The [container-reader repair/CSV](../../experiments/v-verifier/CONTAINER-READERS-20261013.md)
finds a second contract-selection trap in the same saved regression cohort:
source container views selected nominal enclosing objects even when the complete
argument graph already had the checked reader ABI. Fifteen views across fourteen
of twenty-four roots now keep that sufficient ABI; ten roots retain their
obligations. Reuse the existing complete read proof independently per argument;
a mixed writer must not strengthen a reader's precondition. Eight globals verify
and 2,048 separate-native pairs match; original recovery still needs WK.

The [returned-reader follow-up/CSV](../../experiments/v-verifier/CONTAINER-RETURNED-READERS-20261013.md)
reuses the existing returned-address proof before nominal container selection.
Four more source interfaces then use caller-owned address words. Real callee
bodies close five further earlier reader proofs; the refcount writer retains
its obligation. A ten-root/twelve-callee source check and 2,048 separate-native
pairs pass, with no original admission claim. Returned bits grant no pointer
capability; bare escaping views and writes remain outside this selection.

The [late-writer repair/CSV](../../experiments/v-verifier/LATE-ENCLOSING-WRITERS-20261013.md)
finds the remaining selection trap: whole-image preparation sees an unresolved
atomic use and marks a nominal container view, but existing instruction binding
later closes the bounded writer graph. Re-check that proof at type selection;
the refcount writer establishes 504 bytes and keeps unchanged instructions.
Declarations without bodies retain the prepared obligation. A generic atomic
family needs the actual native field types: a same-width `word` typedef did not
match native `unsigned long`, so its first matching differential did not exercise
baseline nominal selection. Corrected source selects the old contract only on
baseline; 2,048 separate-native pairs match and the 40-byte map caller rejects.
Raw retains both source versions, initial comparison and final verdicts.

The [VMA real-caller check/CSV](../../experiments/v-verifier/VMA-REAL-CALLERS-20261013.md)
finds two further causes on that same path. Mixing old header-dependent objects
with only newer `btf.o`/`verifier.o` retained incompatible verifier layouts;
rebuilding the 19 actual Kbuild header dependents leaves one native VMA identity.
Even then, top-level capability lookup missed `btf_offset` in an anonymous union
and emitted no enclosing contract. Follow anonymous records for member visibility.
The check then required support in every retained layout while keeping nominal
identity separate.
The corrected contract emits, but the map caller lacks its required enclosing
object at offset 136. Both real callbacks still stop earlier on nullable memory
and scalar child-pointer loads. Two focused KVM checks admit zero originals;
feature discovery is not caller provenance or admission.

The [bulk native-provider replay/CSVs](../../experiments/p-asm-files/native-provider-bulk-20261015.md)
find38 strict graph differences when92 actual exports lack the rest of the
image's definitions. First differences are full records versus FWDs
(rwsem_waiter, mnt_idmap, module_param_attrs), not established ABI changes.
Ordinary libbpf dedup in the existing full type context gives92 unchanged
graphs; deliberately enlarging device still rejects38. Keep this host
diagnostic separate from final linked-image registration and preserve the
nominal graph comparison. Raw results/p-native-provider-bulk-20261015/
retains isolated checks, first differing paths and the mutation control.

RT's [135-entry scheduler group](../../experiments/rt-live/cohort-analysis.md)
finds the same distinction at two layers. A metadata pointer cell is ambiguous
by nominal matching until its pointee is tied to the real named VAR and full
storage layout; endpoint, qualifiers and contracts still matter. That repairs
image relocation, but P's newer native catalog independently causes the stock
checker's `task_struct` candidate ambiguity at297 instructions. Keep the actual
KVM refusal; compiler metadata relocation cannot waive native candidate identity.

The [October 16 native field/alias identity rule/CSVs](../archive/experiments/u-imports/anchored-native-storage-20261016/analysis.md) distinguishes selecting a type by name from retaining the exact native child ID already fixed by a matched field or unique named typedef. It recovers nine representative bindings and preserves the refusal of an unanchored ambiguous pointer, incompatible layouts, contracts and duplicate complete roots. Native completion adds74 Linux descriptions and two existing prototype captures; the full113-root storage group advances6 past7 errors with0 observed admissions/0 losses. All827 scheduler bodies and existing writer facts retain meaning. init_struct_pid now matches its type graph but still refuses its144-byte allocation against a128-byte C type with a structured flexible tail; field identity supplies neither that missing bound nor pointer lifetime.


SCH's [callback field identity/CSVs](../archive/experiments/sch-file-link/callback-identities-20261016/analysis.md)
finds the same ambiguity in ten anonymous callback signatures: the field,
named methods and generated dispatchers are equal calling shapes but distinct
native records. Resolve a callable only through an already identified complete
C owner and its actual member, preserving qualifiers, tags and argument
contracts; all such owner fields must agree. Choosing the lowest equal ID is
not identity. The complete30-caller image-relocation class advances, but26
callers then retain dispatch-target obligations and4 native ABI refusals.
Two wrappers still need the blocked provider. All99 host controls pass; no
new object emits, no fresh KVM run or admission is claimed, and the scheduler's
last measured237/827 count remains. The separate actual memory, entry and
lifetime obligations stay intact.

The October16 [scheduler vocabulary comparison/CSVs](../archive/experiments/u-imports/container-vocabulary-20261016/analysis.md) refines that older unanimity check: the real verifier entry reaches the current argument record, while an unrelated older namesake remains in BTF. For mixed vocabulary, follow every retained `btf_prepare_func_args` prototype through its actual environment/subprogram/argument arrays; a new unused record cannot enable an older active verifier. Nominal enclosing-object layout and every caller obligation remain separate. Nine controls and the existing enclosing suite pass. The complete26-root/102-body comparison removes one body-trust diagnostic but exposes its earlier map-caller offset refusal: advanced0/admitted0/lost0, with no callee-body or native-entry claim. All source instructions retain meaning; loaded-field lifetime and write authority stay unresolved.


The [October17 three-interface registration/CSVs](../experiments/p-asm-files/null-dispatch-registration-20261017/analysis.md) repeats this in an actual KVM integration:blind graph append makes char/seq_file ambiguous and prevents the retained scheduler object loading. Unique source-FWD completion and whole retained-graph comparison,including callbacks/qualifiers/declaration annotations,then stock split-BTF dedup add12 function/prototype records without renumbering8518 existing bindings. All78237 old records retain except final-link rodata DATASEC coordinates. Eleven metadata controls refuse changed layouts,callbacks and annotations;the final KVM run restores all9 retained scheduler links. Equal C sizes alone remain insufficient. Both failed boots and final verdicts remain explicit;no new original admission or closed-ops acceptance follows.


## Exact duplicate primitive IDs have one value ABI, 2026-10-18

The [pipe/exec application preparation and controls](../experiments/eval/pipe-exec-global/analysis.md)
finds two unsigned-int records with identical name,size and encoding after the
task image's callable-table append. The generic debug matcher returned0 on a
second ID,so an unchanged scalar function failed its ABI audit. For integers,
compare all storage/encoding bits,offset and width before treating repeated
IDs as equivalent. Keep nominal record identity,qualifiers and differing scalar
encodings distinct;no pointer capability follows. Eighteen paired controls
recover only the identical primitive case. The actual auditor is rebuilt with
the changed shared header;the application/verifier result remains separate.
The first raw-BTF fixture lacks a64-bit pointer-size witness;the corrected
fixture retains unsigned long before ImageTypes construction. Its failed and
final host logs remain with the analysis;neither is a KVM execution claim.


The [October19 current V regression replay/CSVs](../experiments/v-verifier/INFERRED-NUMERIC-REGRESSIONS-20261019/analysis.md) separates nominal type failure from a changed body. The exact capable_wrt_inode_uidgid object admits in a cold guest,while privileged_wrt_inode_uidgid retains an arg1 FWD mnt_idmap refusal. Loading the FWD object first makes the unchanged complete-record object fail too. Current kernel candidate-cache lookup compares names without kinds;the scoped ordered replay establishes the cross-load effect without changing that cache or verifier semantics. Both source arguments only observe address bits. Rechecking their complete numeric graphs lets the existing scalar-word ABI drop inferred nominal roles,while reads,writes,escapes and stronger declaration contracts retain their interfaces. Both candidates admit and link again;768 compiled calls witness the capable representative. Both names were already in the linked union,so recovery adds0 headline names andstill needs WK's containing full run.
