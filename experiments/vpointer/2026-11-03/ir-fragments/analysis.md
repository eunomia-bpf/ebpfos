# Native IR scalar fragments missing from DWARF storage

The full replay of all **3,471** original pointer_provenance roots verifies
**132 -> 133**, with **one newly verified function, zero verified losses and
zero native outcomes**. Pointer failures move **2,064 -> 2,063**. The focused
comparison of both roots referencing the new cell verifies 0 -> 1. This is a
class replay, not a new whole-image M2 count.

## Mechanism and proof

Native optimization retained a separately allocated integer with a
`DW_OP_LLVM_fragment` source witness, while native DWARF supplied no usable
location for the storage completer. The native LLVM definition still identifies
its actual ELF symbol and the original C member. Previously source completion
handled whole scalar definitions, but not their exact integer fragments.

Source completion now accepts a pure fragment expression on a concrete native
integer definition only when its width equals the physical LLVM integer width.
The existing source projection must select one entire integer member. Its full
original C parent must match the native BTF layout, and the existing native
integer projection must select the same member. Unknown native/source contracts,
wrong offsets or widths, padding, unions, bitfields and pointer cells do not
establish this proof. Exact ELF identity/extent, linkage, persistent lifetime and
the existing source/native scalar checks still apply.

The source projection implementation is shared in `btf_object_layout.h` by the
producer and source binder. Its behavior is unchanged. The native integer
projector enables its existing ABI-alignment-only projection mode for both of
its public entry points. There is no pointer-field non-NULL inference, verifier
change, typed-store change, runtime check, extra call or named-function rule.
The binder retains its read-only fragment-use requirement.

## Focused real-load comparison

All 3,471 retained class modules were checked with LLVM symbol inventories.
Exactly two reference the one additional native VAR. Selection precedes verdicts.
The retained Native49 machine object, configuration, frozen globals SDK, BPF
backend, original-verdict exporter, source roots and constant-pool preparation
are common. The new kernel incrementally completes the last compatible BTF;
no C kernel or whole BPF image is rebuilt. Guests use 2048 MiB.

| Both original-class roots | Verified | Trusted | Native | pointer_provenance |
| --- | ---: | ---: | ---: | ---: |
| Previous image and binding | 0 | 2 | 0 | 2 |
| New metadata, previous binding | 0 | 2 | 0 | 2 |
| New metadata and recovered binding | 1 | 1 | 0 | 1 |

`get_max_files` clears `R1 invalid mem access 'scalar'` at instruction 2 and
verifies. `files_maxfiles_init` still fails `R2 invalid mem access 'scalar'` at
instruction 23. Its store does not receive a read-only fragment binding; its
rejection is not hidden or moved to native. There is no later rejection after
the one cleared pointer failure: that root verifies. Both executable section
sets are byte-identical before and after. Names here identify observations only.

The focused host suite passes **2 tests in 64.29 seconds**, with no new pytest
node. The existing scalar-fragment test now covers native IR definitions whose
DWARF locations were stripped, matching parent layouts and member contracts,
unchanged getter instructions, wrong source fragment offset/width, and native
parent layout/unknown-contract negative controls. Existing pointer, write,
escape and scalar-definition controls remain. The actual KVM loads above supply
admission evidence; host checks are not counted as verified functions.

## Whole-class result

| Same 3,471 original definitions | Verified | Trusted | Native |
| --- | ---: | ---: | ---: |
| Retained completed daily control | 132 | 3339 | 0 |
| IR fragment recovery | 133 | 3338 | 0 |

The before arm is the completed `../source-definitions/` after-arm; its exact
root objects are the before entries in this run. The after arm receives **55
fresh real KVM batches**, at most 64 roots per 2048-MiB guest. No root is filtered.
The same Native49 machine object, configuration, globals SDK, BPF codegen and
original-verdict exporter are retained. Native metadata and the corresponding
source binding are the repair variables.

The actual new image preserves all **73,699** prior BTF type IDs, every prior
non-section schema, and prior section entries at the same coordinates. The
checker reports zero changed non-section types and zero rebased sections. It
adds one VAR. Symbol inventories cover every class module: 3,469 reference none
of that new name and reuse their exact objects under unchanged prior type
graphs. Both affected roots are rebound; only the getter's module changes.
Every after-arm root still receives an actual verifier/JIT load. All **3,471
before/after executable section sets are byte-identical**.

The only newly verified root is `get_max_files`, with zero verified losses.
Its pointer rejection clears directly to verified; no intermediate rejection
is counted as a gain. `files_maxfiles_init` retains scalar R2 at instruction 23.
All other class counts are unchanged: native_call_contract 399, btf_metadata 335,
field_authority 289, memory_write_authority 89, offset_bounds 57, memory_bounds 51,
and the remaining 55 smaller-class rejections. No function is moved to native.
`whole-class-results.csv`, rejection/transition CSVs and the config retain the
actual before/after verdicts, source identities, preparation reuse and raw KVM
receipts. The preceding daily comparison was 128 -> 132; this step's gain is one.

## Remaining class and next work

At the daily control, 2,064 remaining pointer failures divide into 1,000 scalar
bases, 950 nullable bases and 114 arithmetic/other failures. The existing verifier
requires a checked writer fact before a component's loaded pointer field becomes
non-NULL. This repair preserves that rule. VERIFY's native-call contracts and
the other workstreams' classes are not modified. The remaining memory_bounds and
offset_bounds successors stay explicit.


## Follow-up survey and cleanup

A host-only survey found 57 missing encoded-integer definitions, of which 45
occupy persistent storage and are referenced by 39 original-class roots.
`next-encoded-candidates.csv` records them; the config retains affected functions.
For example, `check_tsc_unstable` retains an `i1` cell and an affine source value
expression for a 32-bit C int, while the native image has no VAR for that cell.
This differs from the byte-wide C Boolean definitions fixed previously. It needs
an explicit representation contract, not a guessed Boolean type or relaxed
store rule. This is a next-mechanism survey only: no code or KVM gain is claimed.

After live-file and current configuration/script-reference checks, three
superseded, rebuildable prototype files were removed, reclaiming **7,618,560
allocated bytes**. The strict producer, current images, receipts and referenced
inputs are retained. This cleanup is separate from the previous step's larger
cleanup; its receipt is embedded in the whole-class config.
