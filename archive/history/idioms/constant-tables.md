# Scalar table reads

`constant_table_loads.cpp` selects initialized scalar values from immutable
LLVM arrays. For narrow power-of-two integer widths it packs several logical
cells into each 64-bit constant, selects the word and shifts out the cell.
The integer limit remains 32 selectable words per load; one-dimensional pointer
tables retain 32 entries. Nested pointer arrays permit at most 128 cells, selecting
only their existing constant data addresses or NULL in CFG/PHI form. Adjacent
equal cells share a branch. The masked workstream keeps every shift below 64,
independently of byte order.

Run this pass before native global binding discards source initializers, and
again during refinement for tables exposed later. For an immutable integer
table with more than eight cells, a single unit-scale index and zero constant
offset, a proven unsigned index bound permits a private read-only literal pool.
Known bits or a dominating unsigned comparison supply that bound; narrow
sign-extended indices must also exclude negative values. The pool contains only
the matched integer constants, shares identical initializers, and carries the
existing generated-program-storage role. Source address uses keep their actual
Linux allocation. No pointer values, mutable initializers, new checks or pointer
authority enter this rule. Unproved indices retain scalar selection; repeated
passes leave generated program storage alone. The
[scheduler paired checks](../../archive/experiments/sch-file-link/table-prebind-20261017/analysis.md)
record six admitted named bodies, one admitted complete graph and zero new
links; five real tracing callees retain their argument-contract rejection.

Fixed, nonvolatile `memcpy` operations can materialize initialized integer
bytes directly at their original destination. The complete source GEP chain
must have a constant byte displacement into one definitive, immutable,
non-TLS allocation in address space zero. Every byte in the copied range is
resolved through the actual array strides and record offsets. Padding,
undefined or poison bytes, pointer representations and partial-byte integer
types do not supply values, even inside a zero aggregate. A range may cross
initialized integer fields or select part of an integer; its bytes follow
the target's endianness. Mutable, interposable, externally initialized,
volatile, dynamic and unsupported-address-space transfers retain their
source operations. The existing inline-copy ceiling is 1,024 bytes; larger
transfers keep the memory/loop path. This is a compiler expansion limit,
not a changed verifier budget.

`constant_copy_bytes.h` emits scalar stores covering precisely the original
destination range, with its alignment, debug location and applicable alias
metadata. It adds no map allocation, pointer fact, field invariant or runtime
check. Every other use of the original source allocation still requires its
real kernel binding. Destination authority and stored-value checks run as
usual on the resulting stores. The
[scoped storage comparison](../../archive/experiments/u-imports/constant-storage-20261018/analysis.md)
records the complete class and its independent native/compiled controls.

Packed integer results retain the initializer's actual unsigned maximum.
When it is below the type's full range, the compiler emits an identity
remainder by `maximum + 1`; every packed workstream, including fallback workstreams,
already lies in that range. This changes no defined result and lets the
verifier bound a subsequent indexed read. Zero folds to zero; a full-width
maximum adds no remainder. This supplies no fact about mutable initializers.

Nested indices are sign-extended or truncated individually to the GEP index
width, multiplied by their array strides, added and normalized as one modular
offset. A GEP to a row base may load its first scalar cell without spelling
trailing zero indices. No separate row/column clamp is imposed: defined LLVM
addresses that cross a row or wrap back into the allocation retain their values.
Planned indices follow LLVM value replacement when another table folds first.

A scalar read through a pointer select between two immutable allocations can
be distributed over the two complete GEP address chains (at most eight GEPs).
The same rule accepts a two-input pointer PHI whose incoming addresses are
constants: a Boolean PHI preserves the original predecessor choice, while
all index computations remain at the original load. Predecessor-local
computed pointers and PHIs with more inputs remain excluded.
Both arms must pass the existing array, dense-storage or scalar-field matcher;
each retains its own allocation extent and 32-word budget. The pass folds both
temporary reads before returning, then selects their scalar values with the
original condition. It emits no speculative memory access to the unselected
allocation. Different lengths and wrapped addresses preserve every defined
source read. Mutable, unknown, interposable, volatile, atomic or undefined
arms exclude the whole transformation. This adds no pointer contract.

Integer loads may also use a chain of GEPs into a row or record. The compiler
collects each GEP's byte offset at the index width, adds them modulo that width,
and converts the complete aligned offset into a cell index. An unsized source
array view may address a complete linked definition: offsets use the view's
actual arithmetic, while storage checks use the real global. Arrays and records can be flattened
only when every leaf has the exact loaded integer type, every field begins
at the next cell and the allocation has no intervening or trailing padding.
All constant and variable byte offsets must be multiples of the cell stride.
The same 32-word selection budget applies. This flattening excludes mixed
records, partial scalar loads and misaligned offsets.

The dense-storage check also applies to pointer loads, with the same 128-cell
limit and equal-cell sharing as nested pointer arrays.
LLVM may represent an immutable pointer array as a packed record containing
pointer fields and pointer arrays. Every leaf must have the exact loaded
pointer type and be NULL or an existing constant data address; all field offsets
and the complete allocation must remain dense. The complete modular GEP address
selects those original constants through the existing pointer CFG/PHI lowering.
Function addresses, integer-to-pointer constants and undefined cells are excluded.

A separate projection selects a complete integer field of an immutable array
with at most 32 rows. Other fields may have different types or padding; each
selected initializer must be a defined integer of the exact loaded type.
Constant member indices must name real aggregate elements. The address matcher
and row-stride proof are shared with the mutable-field rule below. This exposes
the field's actual values to scalar bounds analysis without interpreting other
fields or supplying pointer authority. Pointer fields remain outside this rule.

A sole zero/nonzero test, optionally after a constant bit mask, selects the
initializer's exact Boolean predicate before packing. Power-of-two word counts
use scalar bit masks for the word mux. No input bound or pointer fact is inferred.

For an immutable record walk starting at row zero, a mandatory latch read of
the next row's i8/i16/i32/i64 zero or NULL sentinel may become a scalar row
test against the first concrete zero in the actual initializer (up to 4,096
rows). Every preceding initializer must be provably nonzero; an unresolved
weak address, undef or poison supplies no termination bound. The original
load stays when another use consumes its value. Missing,
mutable, volatile or unknown sentinels, middle starts and non-unit strides are
excluded. The cursor stays a GEP from that same global and scalar recurrence.
A nested read-only exit predicate may be outlined with LLVM CodeExtractor into
an ordinary independently verified global: at most 512 source instructions
and five scalar/pointer inputs; regions needing stores or output slots stay
inline. Its physical prototype and complete debug scopes are preserved, and
pointer reads use the existing read-address ABI. Source exits and updates remain.

Each valid source element returns its exact integer value. GEP index arithmetic
is normalized modulo the pointer/index width, including wrapped valid addresses.
Out-of-object loads are undefined; their replacement adds no valid source behavior
requirement. Source allocation, not a cast's array spelling, determines the table.
Volatile/atomic reads, mutable or interposable storage, undefined initializers,
unsupported storage widths and mismatched actual storage/load types remain unchanged.
This grants no pointer or write contract. WK measures admissions; the
[type-rule table](../../../experiments/v-verifier/WHOLE-IMAGE.md) records focused checks and differential execution.

For mutable globals, a separate lowering retains the actual loads instead of
selecting initializer values. A dynamic read of a complete i8/i16/i32/i64 cell
in an actual array of at most 32 elements becomes branches to constant-address
loads and a result PHI. Constant field indices may select complete scalar
fields of padded or mixed records, including an implicit first field. The
field's exact type and complete byte extent must lie within its row.
Power-of-two row strides preserve defined modular GEP addresses by normalizing
the row index. Other strides require a nonnegative index and proof that
the complete unsigned byte offset cannot wrap. Known bits or the original
dominating source guards and loop ranges supply that proof; a guard after
the load supplies none. Unproved or possibly negative ranges retain the load.
Out-of-allocation source reads are undefined;
the default arm reads the existing first cell. Every defined source execution
still reads exactly its original cell once, with its load metadata intact.
Known nonnegative indices already bounded within the array stay unchanged
only for storage explicitly marked as program-owned. Real kernel globals
retain constant-address selection even with a bounded index: a finite range
does not make a variable BTF offset legal. The original scalar loads still
observe current kernel values, with ordinary symbol/type checks; no cached
initializer, field read invariant or write permission is inferred.
Pointer cells, partial/mismatched fields, variable field indices, weak or
externally initialized storage, TLS, volatile/atomic reads and larger arrays
retain their source loads.
Shared storage and writes remain intact; no pointer or write contract is added.
The [complete113-root offset comparison](../../archive/experiments/u-imports/array-access-20261018/analysis.md)
advances3/admits3/loses0 and adds two named in-place links; all15 prior
admissions remain. The17 scheduler controls gain0; their indexed atomics and
non-global typed objects retain their existing obligations.

For an existing `.ksyms` allocation of exactly eight bytes, an i64 load or
store through a variable stride-eight GEP can instead check its effective
displacement at the actual access and use a constant-zero address on success.
The complete IR allocation and the GEP element allocation must both be eight
bytes. Atomic accesses, escaping addresses and vector GEPs remain unchanged;
volatile accesses keep their original width, count, order and metadata. The
normal path reads or writes the same live kernel bytes; it copies no data.

For a pointer index width of N bits, the effective displacement is
`8 * sext_or_trunc(index, N) mod 2^N`. It is zero exactly when the low N−3
index bits are zero. Narrower indices need only a zero test. Thus a defined
non-inbounds address wrapping back to byte zero, such as i64 index2^61,
retains that address. Checking the raw index instead would incorrectly
reject it. Pointer index widths at most three bits and non-eight-byte
allocation strides are excluded. Once every memory use is replaced, the
unused variable GEP is removed. Source pointer types, write declarations,
bounds and lifetime checks remain with their existing compiler/verifier paths.

The failure arm returns -ERANGE bits for a32–64-bit integer interface outside
callback closure; other interfaces use the image's existing terminal
operation. This is an explicit out-of-allocation error policy, not proof of
caller error propagation or equivalence on every source error path.
`checked_global_words.cpp` implements the rule. The scoped scheduler evidence
and controls are in `archive/experiments/sch-file-link/global-bounds-20261016/`.
