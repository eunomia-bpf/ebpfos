# Native IR scalar fragments missing from DWARF storage

The generic storage repair gains **one newly verified function** in the original
pointer_provenance class. Every original class module was inventoried: two roots
reference the newly described cell. Their matched KVM replay moves **0 -> 1
verified, 2 -> 1 trusted, and 0 -> 0 native**. A full-class replay is recorded
separately when it finishes; this focused result is not a whole-image M2 count.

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

The previous completed daily 3,471-root comparison, in `../source-definitions/`,
was 128 -> 132 verified with zero losses and zero native. The new full replay
uses that completed after-arm as its control. No 133-function whole-class total
is inferred from this focused result.

## Remaining class and next work

At the daily control, 2,064 remaining pointer failures divide into 1,000 scalar
bases, 950 nullable bases and 114 arithmetic/other failures. The existing verifier
requires a checked writer fact before a component's loaded pointer field becomes
non-NULL. This repair preserves that rule. VERIFY's native-call contracts and
the other lanes' classes are not modified. The remaining memory_bounds and
offset_bounds successors stay explicit.
