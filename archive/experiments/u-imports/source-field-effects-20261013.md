# Source calls and constructor field values

The generic compiler now proves that a direct source helper leaves an exact
caller field unchanged when every write is disjoint. In the original
`pcpu_chunk_refresh_hint` body, its two `pcpu_next_md_free_region` calls and
one `pcpu_block_update` call preserve the `md_blocks` slot. This is a sequential
source effect, not a non-null, lifetime or publication guarantee.

There are **zero new original admissions**. The four-object scoped KVM group
retains `_find_next_bit`/`find_next_clump8` admission at430/433 processed
instructions. `pcpu_next_md_free_region` still rejects arithmetic on nullable
`md_blocks` at60. Its real `pcpu_chunk_refresh_hint` caller still rejects the
outer restart loop at53. The field's incoming value, child-object aliasing,
metadata ranges, lifetime and publication remain unproved. Manual annotations
added **0**, total **1**; generated argument requirements added **0**. No
KOperation, kernel, verifier budget, source IR or program BTF is changed.

## Rule

`source_call_field_writes.h` extends the existing field-postcondition analysis.
It follows exact direct callee bodies and maps each callee formal to its actual
caller address. Constant offsets and full store widths can exclude a write to
another field of that same object. A complete write inside a current caller's
or callee's static local object can also be disjoint. Pointer loads, dynamic
offsets, opaque producers and unbounded writes stay unknown; no type-based
aliasing or opaque allocator/noalias return assumption supplies a proof.

Nested calls compose the same actual addresses. Recursion, indirect or
interposable calls, varargs, operand bundles and mismatched prototypes refuse.
Inline assembly, volatile/atomic accesses and unmodeled effects refuse.
Readonly declarations retain the existing ordinary LLVM memory-effect fact.
Lifetime markers are disjoint only with exact bounded storage; ending the
queried object's lifetime or an unknown lifetime extent invalidates its value.
Signed offset addition and both byte intervals are checked for overflow;
non-64-bit pointer-index arithmetic refuses. No work cap supplies any proof.

The result only preserves an already established field value in the existing
normal-return dataflow. Every writer/nullability/authority table stays unchanged.
It grants neither object allocation nor exclusive ownership, pointer validity,
concurrent stability or permission to reload a stored pointer. Every
`read_promotion` remains0. These obligations stay in the
[approved memory model](../../docs/idioms/memory-model.md).

## Actual allocator effects

All seven non-debug calls in the original caller preserve the pointer slot:
three real source helpers and four lifetime markers for its private output
integers. The helper's outputs address the caller's bounded local integers;
`pcpu_block_update` writes the separate embedded chunk-hint fields at exact
offsets. This proof does not establish that the metadata array is separate
from those hint fields, so it supplies no restart bound.

One additional selected extraction supplies the actual `pcpu_init_md_blocks`
body to `pcpu_create_chunk`. Its chunk-hint writes have exact disjoint offsets,
but its metadata-array writes use a loaded child pointer. Those writes can
still alias the queried slot in the present model. The call therefore remains
a possible clobber. The allocator and trace declarations also stay unknown.
The original constructors' seven/six pointer-field results remain unresolved;
their nullable tables stay exact. No NULL construction store is suppressed.

The diagnostic C++ query names the selected source slot at byte80. Its ordinal
column describes source instructions, not verifier instructions. For the caller
only, a temporary non-executed GEP names that slot; the query removes it and
does not write an IR module. The constructor already has its slot expression.
The caller's diagnostic ordinals include that temporary GEP.
The compiler rule itself contains no function name or allocator case.

## Checks

Thirty-six new C++ controls check disjoint fields, overlapping byte stores,
loaded pointers, dynamic addresses, complete and out-of-bounds private writes,
nested calls, recursion, bulk writes, opaque producers, global aliasing,
volatile/atomic effects, lifetime changes, offset overflow, index width and
callee-only `noalias` with aliased actual arguments. All pass. Existing suites
also pass:25 field postconditions,10 returned-layout writers,26 returned-field
paths and55 actual-construction-call controls. An initial host build lacked
the explicit ScopeExit include; that include is fixed. No failed guest or
admission is hidden by this host correction.

Eight selected module comparisons cover both constructor originals, the
constructor with its actual initializer body, four original core/caller
modules and a new constructor fixture. Scalar, writer-site, pointer-writer,
authority/load and effective-nullability tables are identical before/after.
Only the fixture's optional field result changes: unknown before, literal
NULL after a source helper writes the neighboring marker. The final compiler's
six outputs per module equal the initially measured candidate's outputs.

The new fixture retains its real helper call. Two separate four-vCPU/1-GiB
KVM guests compare original code on native Linux with compiled code on L1.
All **2,048 complete records** match: input, return result and prefix, pointer
field, marker and neighboring words. The source helper writes the marker;
the NULL field and neighboring words stay intact on both success and NULL
constructor exits. This is private global storage, not execution of Linux's
chunk constructors or proof of a published non-null field. Rejected originals
are never executed.

LLVM/Clang18.1.3; scoped L1 image `533673dfcfd0`, separate native image
`b068d04e3e74`. Limits unchanged. Raw commands, selected sources, full tables,
final compiler/controls, source effects, guest logs and complete records are
compressed under `results/u-source-field-effects-20261013/`.
[CSV](source-field-effects-20261013.csv):2,152 rows; the extract is below1MiB.
Canonical IR/BTF/images were read in place; only the selected initializer was
extracted. No whole-image batch was run.

WK completed `140427Z` while this step was running:3231 own-body,2987 closed,
BusyBox60/1012. Its overlapping allocator blockers are846/845. This rule is
later and has no containing-run credit. WK also routes three registration
losses to U: `pci_biosrom_size`/`romsignature` reference existing
`bpf_ebpfos_kop_buffer_fault_load64_address_seed`; `copy_uabi_from_kernel_to_xstate`
references existing `bpf_ebpfos_kop_user_access_open`. Source-effect work adds
none of these declarations. `tnum_sbin`'s scoped recovery is already recorded;
its containing run remains pending. Registration regression checking follows
this verified step.

Replay the selected inputs and executables from the compressed archive, then:

```sh
python3 archive/experiments/u-imports/source-field-effects-20261013.py prepare
python3 archive/experiments/u-imports/source-field-effects-20261013.py final_summaries
python3 archive/experiments/u-imports/source-field-effects-20261013.py scope
python3 archive/experiments/u-imports/source-field-effects-20261013.py native
python3 archive/experiments/u-imports/source-field-effects-20261013.py bpf
python3 archive/experiments/u-imports/source-field-effects-20261013.py analyze
```

Use a fresh raw directory for new observations. Python orchestrates C++/LLVM
and libbpf tests; it performs no product transformation.
