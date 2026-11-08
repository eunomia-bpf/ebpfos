# Exact helper effects at constructor calls

**Neither allocator function newly admits.** `pcpu_next_md_free_region`
still rejects arithmetic on possibly NULL `pcpu_chunk.md_blocks`, after60
processed instructions. Its real caller `pcpu_chunk_refresh_hint`, linked
with the actual scan and update helpers, still rejects the outer restart
at instruction40, after53 processed instructions. WK140427 lists846 and845
overlapping BusyBox paths respectively; containing WK184705 remains pending.
No whole-image batch was run by U. Registration work is parked.

The compiler now shares exact source-call effects between returned-object
field summaries and constructor summaries instantiated at actual caller
storage. Previously the latter discarded a saved value at every writable
helper call, even when the actual write was to an adjacent member. The
fixture's constructor call changes from an unresolved field value to the
actual NULL value after its disjoint marker helper. This is one sequential
value fact; it grants no read permission or published non-null field.

## Compiler behavior

[`source_call_field_writes.h`](../../../tools/componentizer/idioms/source_call_field_writes.h)
accepts the consumer's exact source-to-actual address mapping and the actual
caller that owns its alias analysis. Constructor arguments map to existing
static stack or defined global objects. Nested helpers reuse that mapping,
including actual argument aliases and constant offsets. An excluded write
to known storage must fit completely inside it. Different actual objects
use BasicAA after that bound check; source formal noalias and TBAA supply
no separation. Opaque allocation roots remain unknown.

[`image_field_construction.h`](../../../tools/componentizer/idioms/image_field_construction.h)
uses the shared rule rather than declaring every writable call a clobber.
Overlapping or partial writes, out-of-bounds actual spans, dynamic or loaded
child pointers, opaque calls, assembly, recursion and lifetime ends of the
queried storage retain an unresolved value. This changes no source IR,
physical prototype, caller requirement, field authority or effective
nullability. Exclusive construction, initialized pointees, modeled lifetime,
publication and concurrent stability remain separate obligations.

One matched before/after field-tool build uses the frozen source commit in
`results/u-mapped-construction-20261013/build-receipt.json.gz`; only the two
rule headers differ. Six selected inputs retain exact scalar authority,
load authority, writer rows, source sites and nullable tables. Both original
constructors and the constructor linked with its real initialization helper
also retain exact postconditions and call summaries. Their seven/six returned
field results remain unresolved. Loaded-child writes in the initializer and
unmodeled allocation/alias effects are still missing proof; a successful
allocation check alone cannot promote the field.

## Verification

Host diagnostics pass67 actual-call controls,36 source-effect controls,
26 returned-object controls and25 existing postcondition controls. Added
cases cover adjacent and overlapping helper writes, separate stack/global
storage, complete write bounds, loaded children, nested private storage,
aliased actual arguments despite formal noalias, and lifetime ends. The
67-call suite checks that its source IR is byte-identical after analysis.
All cases keep read promotion zero.

One scoped KVM guest checks the two unchanged original objects together,
with matching authority tables and real callees. Limits stay1,000,000
processed instructions. Rejected originals are never executed.

| Original | Load result | Processed | Remaining stop |
|---|---:|---:|---|
| `pcpu_next_md_free_region` | -EACCES |60| `md_blocks` reload is `untrusted_ptr_or_null_pcpu_block_md`; arithmetic rejects at63 |
| `pcpu_chunk_refresh_hint` | -EINVAL |53| outer restart repeats at40; metadata lengths and progress are unproved |

The representative constructor fixture runs in two separate KVM guests:
native Linux runs its original C implementation; L1 runs the compiled eBPF
implementation through libbpf. All2,048 complete records match, including
failure/success selection, source result, prefix count, marker, pointer slot
and both neighboring words. The slot begins NULL; this test makes no claim
about publishing a live allocated pointer or running the Linux allocator.
Both guests finish with zero execution errors. The fixture supplies a valid
private object; it does not establish a live Linux producer protocol.

The first CSV extraction expected a processed-count JSON key the loader
does not emit; the repaired observer reads the verifier's final count. Its
next comparison included two libbpf ELF-section messages in only the BPF
output. The final comparison retains those raw messages and compares every
complete result and completion record, while requiring both guest exits0.
Neither observer issue changed executable code or triggered another guest.

LLVM18.1.3/BPFv3; L1 image SHA256 `533673dfcfd0`, separate native image
`b068d04e3e74`; each guest four vCPUs/1GiB, KVM. Exact commands, image hashes,
serial logs, verifier failures and selected sources are under
`results/u-mapped-construction-20261013/`. The adjacent [CSV](mapped-construction-20261013.csv)
has2,122 rows/375,803 bytes. The final publication archive overlays the corrected
observer and LF-terminated CSV on the selected input/tool archive.
Annotation additions **0**, U total **1**;
new KOperations **0**, original admission gain **0**. Both allocator stops
remain open; next WK acceptance is required before any containing credit.

```sh
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py controls
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py prepare
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py tables
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py scope
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py native
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py bpf
python3 -I archive/experiments/u-imports/mapped-construction-20261013.py analyze
```
