# Preserve the chunk's fields across calls before publication

**Both allocator functions still reject in the scoped KVM check.**
`pcpu_next_md_free_region` stops on nullable `md_blocks` arithmetic at63,
after60 processed instructions. Its real caller `pcpu_chunk_refresh_hint`,
linked with the actual scan and block-update helpers, stops on its restart
loop at40, after53 processed instructions. Neither rejected body executes.
WK184705 still ranks these at846/845 overlapping BusyBox paths. No whole-image
batch, new KOperation, verifier change or registration work was run by U.

The compiler now recovers a needed construction fact: with the real metadata
initializer present, all seven pointer fields of `pcpu_create_chunk` retain
their exact source values on its two successful return paths. Six values,
including `md_blocks`, have explicit source NULL checks. `base_addr` has no
such proof. Previously all seven results were unresolved at later VM-area
and trace calls. The six first-chunk constructor results remain unresolved.
All effective writer, field-read and nullability tables remain unchanged;
no field reads acquire a non-null contract.

## Generic source rule

[`source_call_field_writes.h`](../../../tools/componentizer/idioms/source_call_field_writes.h)
distinguishes self-links from publication of an ordinary source allocation
return. It requires an existing return `noalias` attribute, an explicit
source NULL branch, dominance, and an allocation and queried call outside
loops. It walks every potentially earlier address use. Only source inbounds
addresses, non-address-observing operations and stores back into that same
object can preserve confinement. Passing any derived address into the
queried call, publication elsewhere, integer address conversion, pointer
joins, unknown offsets, operand bundles and assembly refuse.

Earlier helpers receiving the object must have exact, non-interposable,
void-returning source bodies without nested calls, pointer-valued stores,
address conversions, atomic or volatile accesses. The analysis also checks
their complete reads and writes against each self-link cell, using the
existing exact address mapping and checked source-cell forwarding. A helper
marked `nocapture` that reloads the self-link cannot bypass this check.
Caller byte or pointer reads of a self-link likewise refuse, including partial
integer reads. No call is assumed harmless just from its name or prototype.

This is ordinary LLVM source effect analysis. Return `noalias` supplies source
storage separation; it supplies no verified allocation extent, pointee type,
trust, lifetime or linked phase. [LLVM18 language reference](https://releases.llvm.org/18.1.8/docs/LangRef.html#parameter-attributes).
The remaining publication, every-writer, destruction and lifetime checks must
precede any non-null field-read promotion under the approved memory model.
The rule inserts no instructions, NULL checks, bounds or loop cap.

| Source observation | Before | After |
|---|---:|---:|
| Real metadata initializer may change `md_blocks` |0|0|
| Later VM-area call may change the still-private slot |1|0|
| Later trace call may change the still-private slot |1|0|
| Successful constructor pointer results retained |0/7|7/7|
| Constructor retained values with source NULL checks |0|6|
| Effective non-null field reads added |0|0|
| Original allocator admissions gained |0|0|

## Checks and execution

All210 host controls pass:34 new confinement cases,22 cell-forwarding cases,
36 source effects,67 constructor calls,26 returned-object cases and25 existing
postconditions. The new tests distinguish the narrow confinement property
from facts BasicAA already establishes. They initially conflated those
properties in three assertions; the input effects were correct, and the
assertions were corrected to test confinement directly while requiring field
preservation for positives. The initial test compile also omitted a required
LLVM header; no guest or product assertion depended on that failed build.
All34 input modules remain byte-identical after analysis. Negative controls
include direct/conditional publication, derived pointers, integer/partial
self-link reads, misleading `nocapture`, opaque helpers, assembly, bundles,
missing source guards and re-entry. Existing source analyses still pass.

The representative fixture allocates a private record with two self-links,
initializes its six scalar words through a real helper, calls a scalar-only
stage that writes a global marker, checks the self-links, words and guards,
and releases the allocation. Native Linux uses `calloc/free`; eBPF uses the
existing `bpf_obj_new_impl/bpf_obj_drop_impl` with their checked contracts.
One standard test-only `malloc` attribute describes the allocation provider.
Production type/field annotations added:0; U's existing total remains1.

Both separate KVM guests exit0 and all2,048 complete outer records match,
including1,638 allocated records. This tests the private construction shape,
not Linux's per-CPU allocator or its publication protocol. The complete BPF
stage body is verified and executed. A separately selected analysis unit
retains only that stage's declaration: its before effect is unresolved and
the new source confinement rule preserves the slot. The full-body query was
already preserved by existing effect analysis and receives no causal credit.
The declaration-only analysis unit is never loaded or executed.

Six selected field-tool inputs retain byte-identical effective scalar/load
authority, source-site, pointer-writer, nullability and construction-call
tables. The linked constructor's postcondition table alone gains seven source
values. The actual allocator objects and helpers are unchanged and rechecked
together with newly generated, matching-image authority tables.

Raw compressed evidence: `results/u-private-construction-20261013/`.
[Key CSV](private-construction-20261013.csv) contains2,199 rows,390,648 bytes.
LLVM18.1.3/BPFv3; four-vCPU,1GiB KVM. L1 image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`;
separate canonical Linux SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Fixture BPF object SHA256
`19cea0ea3199c21e4be280b70d4ad5e5c9872f0273e6c08af9783f999449e79d`.
Source/tool receipts and selected small inputs are archived without copying
canonical IR, BTF or images. No admission or BusyBox closure gain is claimed.

The next required work remains on this pair: close the first-chunk and
published `md_blocks` contracts, then establish the caller's metadata ranges
and restart progress. The source constructor result is one obligation on that
path, not approval to treat every live chunk as initialized.
