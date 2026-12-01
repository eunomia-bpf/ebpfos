# Nominal object inputs through scalar-address choices

## Question and setup

Can the existing nominal-object inference retain an incoming kernel-record
read contract when source control flow chooses between scalar field addresses?
The input's own field must match its native layout; the choice must not confer
any authority on other pointer origins or turn pointer bits into a capability.

The first cohort is the parent experiment's fixed 32 pointer_provenance roots
from passing Native49/AOT51. The second is a structural diagnostic selection:
read the retained Native49 LLVM, intersect with the original 3,471-root class,
find pointer PHIs/selects used by integer loads and a pointer NULL comparison,
then choose the first 12 roots by instruction count/name among bodies without
non-intrinsic calls or stores. This selection is fixed before any load; it is
not random and supplies no estimate of the full class. Its exact predicates
and selected names are in config.json.

Both arms reconstruct the selected bodies using the frozen extraction and
lowering paths, then use the current type rules with/without this change.
The native image, configuration, source bodies, v6 emitter, census/pool-binding
path and VERIFY rejection-only diagnostic exporter are shared. Two compiler
workers and 2048-MiB KVM guests perform the small replays. No function name
appears in the repair and no whole-image build or measure runs.

## Generic repair

The nominal-object use walk rejected every pointer PHI/select, including a
choice between already identified scalar field addresses. For example,
`__blk_mq_get_tag` selects a scalar counter from two native records. Rejecting
that read-only layout graph erases the outer input's nominal contract, so an
earlier pointer field load becomes a scalar.

For a PHI/select, inspect its downstream choice graph without asserting one
shared base object. Every load reachable from this incoming origin must be an
integer load from a native integer/enum field at this origin's checked offset.
Joins can be cyclic but add no offsets, so the visited-value walk terminates.
Pointer cells, writes, arithmetic, calls, escapes and other unknown uses retain
the old derivation refusal. Other origins and every actual bound, loaded
pointer, permission and lifetime remain subject to normal verification.
This changes source contract derivation only; the typed-store rule is unchanged.

The existing focused definition-parameter unit control is extended with scalar
PHI/select cases and pointer-cell/escape negatives. The before plugin fails
its new positive select control; the after plugin passes all ten controls.
The LLVM bodies and executable BPF sections remain unchanged in these cases.
An initial fixture expected a select where Clang emitted a PHI; the final
fixture uses an original volatile read to retain a real select and exercises
both IR forms. Failed diagnostic builds and the corrected unit outputs are
retained under the owned input/raw directories.

## Results and successors

| Current-rule comparison, 44 original class roots | Before | After |
| --- | ---: | ---: |
| First invalid memory access from scalar | 25 | 24 |
| pointer_provenance, all subcauses | 35 | 35 |
| field_authority | 4 | 4 |
| memory_write_authority | 2 | 2 |
| native_call_contract | 1 | 1 |
| no_diagnostic / EPROTOTYPE | 2 | 2 |
| verified | 0 | 0 |
| trusted | 44 | 44 |
| native / missing | 0 | 0 |

The sole changed first diagnostic is `__blk_mq_get_tag`: R3 scalar memory
access becomes R3 untrusted_ptr_or_null_ memory access. Its entry now retains
the nominal object read contract; the next nested pointer's non-nullness
remains unproved. The umbrella class therefore does **not** shrink from this
patch, and there is **zero verified-share gain**. All 12 additional roots keep
their prior pointer rejection. results.csv records every root's actual tiers,
errno, instruction, first cause and successor without reclassifying the nullable
failure or crediting a native transfer.

A separate refresh in this work shows why the frozen compiler must not be
mistaken for current main. Before this new change, current type rules already
advance seven of the retained 32 roots beyond their former pointer rejection:
four to field authority, two to write authority and one to native-call
contracts. The two EPROTOTYPE successors from the prior root-ABI repair remain.
These are existing-main effects, including the non-null/object-contract
composition implemented in eab1807338; this is not isolated credit for that
commit, this new patch, or an updated image-wide NUMS result. The additional
12 roots do not change that partition.

## Validation and limits

The focused unit controls pass. All 44 roots complete actual KVM load/export
in each arm, with no native or missing root. All 44 final BPF executable
section byte sequences compare equal before/after. The raw load records and
unit outputs are named in config.json and results/vpointer-2026-11-02/.

The class remains open. Next is proving the source-derived non-null condition
for the remaining typed pointer, while preserving its untrusted provenance and
all typed-store checks. The field/write/native-call successors remain with
their owning workstreams. No protected design file or kernel code was edited.
