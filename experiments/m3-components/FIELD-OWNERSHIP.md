# Generated field ownership for lane U

Generated from `experiments/m3-components/manifest.json.gz` and matching BTF `/workspaces/canonical/20261004-f696333e3/vmlinux.btf`.

- Observed field/offset rows: **9708**.
- Single-source owner candidates: **6444**.
- Ambiguous rows with no selected owner: **2390**.
- Resolved fields without observed writers: **874**.

| Ambiguity | Rows |
| --- | ---: |
| `ambiguous_source_type` | 291 |
| `multiple_writer_sources` | 1862 |
| `overlapping_btf_members` | 4 |
| `unresolved_btf_field` | 233 |

`field-ownership.tsv` keys each row by `(object_type, type_version, field)`.
It includes the exact BTF field type, bit offset, bitfield width and BTF type
IDs, plus writer functions and sources. Anonymous aggregate members are
resolved recursively. Unresolved `@bit` offsets remain ambiguous; excluded
out-of-bounds accesses remain in `out-of-bounds-offsets.tsv`.
Fixed-array element boundaries map to the named array field only when no
other BTF member matches that offset. Overlapping union members remain
ambiguous; flexible arrays and unknown element sizes cannot establish a
fixed-array match. Repeated element accesses merge into one field row.
Named members with overlapping BTF ranges also remain ambiguous, even when
each name separately has one writer source. Equal starts detect aliases
even when BTF omits a pointer's size; other overlaps use BTF sizes and
bitfield widths. Unknown-size interiors are not established by this analysis.
The matching ELF `/workspaces/canonical/20261004-f696333e3/vmlinux` supplies the 8-byte pointer width,
including typedef-qualified pointers and fixed arrays of pointers.

Empty structs and zero-length arrays occupy no bytes and do not create aliases.
`overlapping_fields` lists those other BTF member names, including members
without an observed writer. Their bytes cannot be attributed to one name
without further alias or active-union analysis.
Rows without a detected overlap use `<none>` in that column.

A field with exact writers from one known source names its discovered object
component as a **candidate** owner. A struct may still have fields written
by other sources, so a candidate field owner does not imply an exclusive
struct owner. Multiple or unknown writer sources, missing field layouts and
conflicting field layouts leave `owning_component` empty. Fields absent
from the table have no observed ownership declaration.
Writers with conflicting or layout-mismatched source pointer debug types
remain ambiguous with reason `ambiguous_source_type` and no selected owner.

Lane U can read the TSV directly or use
`write_candidates(path, component, type_version)` from `field_ownership.py` for its field
write declarations. This accessor selects only single-source candidates for that version;
it does not select an owner for ambiguous rows. U must bind the declaration
to the component and type version and check actual BTF offsets, access sizes
and types. BTF IDs are local to the input image; consumers resolve the layout
for the target image. This table does not authorize arbitrary writers or
establish alias, synchronization, lifetime or exclusive ownership proofs.

The underlying component census, layout hashes and BusyBox assignments are
unchanged by this publication. No verifier admission or live execution gain
is claimed. The latest four-vCPU G migration/publication/rollback evidence
is in `results/m3-bulk-ownership-20261004/kvm/`; arena compat provides
isolation, not verification of the exported graph.
