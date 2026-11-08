# Per-CPU pointers

Linux per-CPU areas, layouts, template addresses and dynamic allocations stay
put. This CPU's typed base is the original `__per_cpu_start` plus the
`this_cpu_off` relocation delta, selected by one GS ADD KOperation. The
stock per-CPU helper/JIT already supplies that operation. A zero-storage
linker alias has a BTF struct containing the original DATASEC members with
unchanged pointee layouts, offsets and extent. The DATASEC describes that area once;
listing overlapping alias and member allocations violates stock BTF rules.
No instance array, wrapper allocation or pointer-to-DATASEC is used.

Stock `BPF_PSEUDO_BTF_ID` types the area template as `MEM_PERCPU`;
original aliases retain that address space from the actual linker section,
even when the DATASEC lists only the containing area. `this_cpu_ptr` returns its bounded `PTR_TO_BTF_ID`. Field addresses use that base
plus the original section offset. Scalar variables remain scalar fields.
Pointer reloads remain nullable under the [memory rule](memory-model.md);
a source NULL condition is required before a nullable destination is used.
Another CPU's address is its original template plus `__per_cpu_offset[cpu]`;
stock remote selection remains nullable, so unchecked scalar-delta uses and
dynamically allocated per-CPU pointers still need sound producers.

The original offset expression may pass through an acyclic graph of PHIs or
selects. Every leaf must remain a nonvolatile, nonatomic i64 load from the
same bound offset array, with the existing CPU-index width proof. Only the
matching native table's read-only-after-initialization property permits this
lowering. Equal indices reuse their original SSA value; differing indices
retain the original predecessor edges and select condition as scalar CPU-index
PHIs/selects. The existing checked producer then selects that same CPU's
original template. Cycles, foreign tables, unknown leaves and arithmetic on
offset values remain unresolved. No offset becomes pointer provenance, no
index is clamped and no lifetime or writer permission is added. Dead old
offset expressions are removed only when ordinary LLVM dead-code analysis
permits it. [Core/fair paired checks](../../archive/experiments/sch-file-link/cpu-offset-joins-20261017/analysis.md)
retain complete admission and actual linking as separate results.

Image relocation also retains the allocation of already-selected CPU bases
through pointer PHIs and selects. It starts at actual area templates and stock
CPU-selection calls, follows their merge users, then removes every merge with
an unrelated input and its dependent merges. Thus grounded loop PHIs may keep
their original selected CPU, while NULL, unknown pointers and ungrounded cycles
establish no allocation. Existing coordinate metadata must still identify the
area at offset zero. Each subsequent field address binds by its original
allocation name, relative displacement, C layout and contracts. The source
selection, NULL check and memory operation remain unchanged; no index bound,
lifetime, non-null fact or write permission follows from this allocation
tracking. [Eight real scheduler graphs and separate-native KVM control](../../archive/experiments/u-imports/cpu-root-merges-20261017/analysis.md)
retain own-body admission and real-callee refusals separately.

Loaded/formal GS operands may contain variable source pointer arithmetic.
The compiler retains that expression as the descriptor operand and peels
only outer constant field displacements into its payload. Stock pointer
arithmetic and CPU selection must still prove a non-null template root;
binding supplies no bounds, field span, lifetime or nullability fact. The
native effect remains one GS instruction. The source's existing conditions
remain; the compiler inserts no NULL or bounds check.
[Scoped source bindings, refusals and separate-native differential](../../archive/experiments/u-imports/variable-cpu-addresses-20261012.md)
cover the new operand handling; zone and ring admission remain open.

Writes use the exact function's IR field authority and the generic typed-store
checks, including pointee, nullability and modeled lifetime. Bounds and
padding are checked; unknown or overlapping layouts grant nothing. Direct GS
reads/writes/RMW keep their original width, flags and single memory effect.
Selection occurs at the source instruction and is never cached across a
source re-selection. Retained pointers keep their original CPU identity after
migration. Switching preserves Linux's exclusion/lifetime discipline; changed
layouts require quiescence and migration of all users.

For a source GS offset read added to one matching constant template, the
compiler can retain additional equality/inequality tests against zero by
comparing the same selected pointer with NULL. Every other use of the sum
must be its single pointer conversion. Numeric escapes, ordered comparisons,
nonzero comparison constants and extra conversions retain the original
expression. The existing typed selector replaces the GS read at that exact
point; it never samples the CPU later. No new bounds, permission, lifetime or
source branch follows from this change. The [paired scheduler replay](../../archive/experiments/sch-file-link/current-cpu-tests-20261016/analysis.md)
records the actual remaining verifier stops and linked-in-place counts.

[Original-area compiler/KVM control and CSVs](../../archive/experiments/u-imports/percpu-area-effects-20261011.md):
77 instruction controls pass; five families match 5,120 private record effects
in separate native/candidate guests. Canonical `bpf_preempt_disable` admits
independently; WK's full-run increase is pending. The L1 view is now the default
and bindings/write tables migrate together; `VMLINUX_PERCPU_LAYOUT=0` retains
the old inventory for stock comparisons. No new instance arrays are allocated.

**One field annotation**: `__percpu_layout.current_task: nonnull`, protecting
the stock helper's existing promise at every typed store. NULL/maybe-NULL stores
reject, and compiler bindings check static initialization against `init_task`'s
actual layout. Ordinary area reloads still remain nullable. An unsafe NULL-store
then helper control admitted before repair and was never executed; it now
rejects before the helper. [Counterexample and messages](memory-model.md#per-cpu-helper-counterexample-and-correction-2026-10-11).
[Earlier controls](../2026-10-10-memory-model-strict-control-history.md#intermediate-cpu-bindings-and-effects-2026-10-11).

[Byte and halfword arithmetic](../../archive/experiments/u-imports/core-cpu-counters-20261011.md)
uses the same original-area field checks and one unlocked GS ADD/SUB/INC/DEC
as the wider forms. Narrow proof arithmetic is masked to the source width
before the field store and ZF/SF result; native byte INC/DEC uses FE. Field
permission, nullability and modeled lifetime are unchanged. A dynamic zone
index still requires a source bound and a valid producer; width support does
not supply either fact. No annotation is added.

[Byte and halfword exchange-and-add](../../archive/experiments/u-imports/narrow-gs-xadd-20261012.md)
extends the same original-area rule to GS XADD at all four scalar widths.
The stock proof selects the typed CPU object, loads and stores exactly that
width, returns the zero-extended old value and retains the full input-plus-old
scratch sum. Native execution keeps one unlocked GS XADD; MOVZX and LEA
establish those register results without changing its flags. LLVM declares
the scratch clobber. Numeric templates, missing authority, wrong fields and
partial pointer accesses remain rejected or unbound. Binding grants no
nonnull or allocation fact. Original node increment/decrement now compile;
their nullable entry arguments still reject before CPU storage is reached.

[Scalar compare-and-exchange](../../archive/experiments/u-imports/gs-compare-20261012.md)
uses one unlocked GS CMPXCHG at all four widths. The stock proof checks an
exact-width store on success and failure, because failed x86 CMPXCHG still
requires write permission. It returns the zero-extended old word, retains the
desired and normalized expected words in registers 6 and 7, and clears
registers 3–5; native register moves preserve its flags, and LLVM declares
both scratch clobbers. The source success flag uses old versus expected
without another load. Pointer exchanges remain outside this scalar rule.
Original `mod_node_page_state` now compiles but its nullable entry argument
still rejects before CPU storage. No annotation or read promotion is added.

[Finite compare operands](../../archive/experiments/u-imports/cpu-compare-choices-20261015/analysis.md)
can dispatch a compiler-proved source index range to exact original-area
offsets. The entire range must fit the source object; the sixteen-choice
expansion limit changes no source loop bound. Each path executes the existing
descriptor once and retains its ordinary load/store/type checks. Both current
CPU-cache bodies compile; neither gains admission. Their remaining byte-memory
input and typed writer-interface failures require checked source contracts.

[Publication input contracts](../../archive/experiments/u-imports/pointer-publication-20261015/analysis.md)
preserve an unchanged source pointer carried through the scalar assembly ABI
as a checked trusted-or-NULL argument requirement. Only the desired stored
value participates; comparing an expected word supplies no publication
requirement. The native slot type and complete source layout must match,
and every caller/store keeps its actual type and lifetime checks. A literal
NULL caller verifies the unchanged cache body, while the actual task-field
caller still rejects its untrusted pointer. Both normal cache loads remain
unadmitted; no loaded field or scalar becomes trusted.

[Indexed original-global stores](../../archive/experiments/u-imports/indexed-gs-stores-20261012.md)
retain every source index. The constant symbol/field displacement goes into
the existing GS MOV payload; its template operand retains only variable byte
adjustments. Stock CPU selection still rejects unproved or modified template
roots, and unbounded writers receive no field span. A source zero-index
condition admits the bounded test path; the compiler adds no condition.
The original local-storage cache body now compiles, with its real slow-path
callee still required before admission can be measured. Pointer lifetime,
field nullability and the source's lock/counter invariants remain obligations.

[Indexed original-global arithmetic](../../archive/experiments/u-imports/indexed-cpu-arithmetic-20261012.md)
uses the same displacement/variable-operand rule for scalar GS RMW when a
finite address choice is unavailable. Exact duplicate GEP memory operands
bind before CSE; different offsets and distinct loads do not. The lost
`account_system_index_time` compilation is recovered, but the actual verifier
still rejects its unbounded signed index. A source-guarded private GS addition
matches 1,024 separate-native records; removing that source check rejects.
CPU selection, field authority and source preemption/interrupt discipline
remain independent obligations. Annotations added 0 / total 1.

## Checked NULL templates at lifted instructions

In the existing explicit-check mode, a lifted per-CPU store, arithmetic or
compare-and-exchange consumes the same non-NULL template as its stock
CPU-selector proof. `checked_null_uses.cpp` reuses `percpuStoreFootprint` to
recognize the actual matching-image descriptor, operand count, width and
footprint before checking operand zero. A metadata marker alone is
insufficient. Existing source guards are reused; a loaded nullable template
gets a comparison immediately before its first consuming instruction.

The successful path uses the identical pointer SSA value, descriptor,
payload, arithmetic, flags and memory ordering. The check neither reloads
the template nor moves CPU selection. NULL takes the existing checked-mode
failure exit; it supplies no substitute address or continuation. The ordinary
verifier still establishes per-CPU provenance, type, bounds, modeled lifetime
and exact source write permission. No annotation, permission or trusted
pointer fact is introduced. General Linux cleanup/error-path equivalence is
not established by this check. The scoped scheduler comparison and its
limits are recorded in
[the SCH analysis](../../archive/experiments/sch-file-link/percpu-null-20261016/analysis.md).

## Checked fixed-array instruction displacements

`checked_percpu_arrays.cpp` handles an existing scalar per-CPU arithmetic
instruction whose sole-use byte GEP scales a sign- or zero-extended index of
at most32 bits. The pointer index width must be64, so scaling by the1–8-byte
scalar width cannot wrap. The matching image must describe a complete fixed
integer array beginning at the instruction's existing displacement. The rule
follows inline struct members, never pointed-to storage or unions. Arrays
larger than64 remain unchanged; this is a compiler expansion limit, not a
shortened source array or a verifier budget. Observed tied outputs, separate
symbolic source-offset witnesses and displacement overflow also stay out.

A switch on the unscaled index selects exactly the real array indices. Each
arm uses the original template and amount with one existing instruction at
`old displacement + index * element size`. Operation identity, high payload
flags, result shape, register constraints, memory clobber and ordering remain.
Only the first result may be observed; its values join at the original
continuation. Source effects before the update occur once and stay before it.
No CPU selection is moved and no address is made into a pointer capability.
The default uses the existing checked-mode failure exit, with the same open
cleanup/error-propagation limits as other explicit checks.

The normal source-write analysis runs on these instructions before loading.
Its per-element rows cover exactly the original array's possible scalar
writes, retaining the function's other source writes. The verifier checks each
instruction against those rows and the actual CPU object; no authority is
added after admission. The product replay, unchanged-byte missing-permission
control and per-file counts are in
[the SCH analysis](../../archive/experiments/sch-file-link/percpu-array-20261016/analysis.md).
