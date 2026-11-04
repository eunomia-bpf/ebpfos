# A source local is not a loop spill

## Question

Can the unchanged loop cut handle `acpi_ps_get_arg` when its prefix uses an
original local object's address, although that object's lifetime ends before
the argument walk? The idle-state prototype listed this next target.
Completed WK `163930Z` records a jump-limit blocker on **841 overlapping
BusyBox paths**; [priority.csv](priority.csv) retains that selection.
Native-aware admission and re-ranking remain pending.

## Setup

The canonical body already inlines opcode lookup and stack bookkeeping.
Before opcode validation, it compares the address of an eight-byte local with
`acpi_gbl_lowest_stack_pointer` and may store that address. It also updates
the deepest nesting count. The local's lifetime ends before opcode lookup
and the sole list loop. These are real source effects, including on early exits.

Retain the actual immutable short/extended opcode tables and opcode records.
A C++ dependency walk keeps one source definition, two lifetime declarations
and 136 required globals, including strings. Only this function is compiled;
no whole-image batch. Native mutable globals have private backing. Compiled
readers use matching fixture addresses and preserve the known-global pointer
store as a typed store. No source effect is suppressed and no encoding refined.

Separate four-vCPU, 1-GiB KVM guests run the original natively and load the
uncut fixture. Native checks 4,776 cases across all 256 short opcode values,
137 valid extended values and five invalid-family/boundary values; lists of
zero, one or seven arguments; indices 0, 1, 7 and `UINT_MAX`; and both stack
minimum update paths. Model selection uses real table metadata and independent
list positions. Final source bytes and unsigned nesting maximum are checked.
Stack addresses are retained as opaque native observations, not normalized
into a claimed live pointer correspondence.

## Result

| Form | Measured result | Compiled executions |
|---|---|---:|
| Uncut, corrected pointer store | rejects at 8,193 jumps; 114,674 processed | 0 |
| Cut requested for one step | LLVM abort: `Unexpected spill user` | 0 |
| Cut requested for sixteen calls | same construction refusal; no group emitted | 0 |

The cut enumerates the original source alloca alongside compiler-created
spills. Its rewrite handles load/store users of a spilled value, whereas this
object has lifetime, address comparison and address-store uses. Both attempts
stop before emitting a module. **There is no accepted split form, saved-record
measurement or compiled/native differential comparison.** No new encoding is
attempted.

All **4,776 original-native cases** match the argument model and preserve
bookkeeping/input checks, zero errors, on each of two attempts. The final
extract includes 360 selected arguments and 4,416 NULL results; 2,868 unknown
class cases, 468 known opcodes without arguments and 1,440 argument-bearing
cases. All 1,194 maximum-index cases terminate on their finite list. The
stored argument-length byte is deliberately unrelated to list length.

The first uncut attempt rejects after 17 processed instructions because its
scalar-only writer interface receives a stack pointer. This is a fixture
contract error, not a direct-store verdict. The retry keeps that source pointer
typed in its fixed global slot and restores public wrapper visibility. It
reaches the actual loop limit with the prefix intact: 2,060 total/peak states,
1,000,000-instruction limit unchanged. Neither uncut object executes.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0/binutils
2.42, SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3/BPF `v3`. This existing dirty image differs from pristine upstream
and WK's current L1 image; verifier/JIT and budgets are unchanged.

## Exact compiler shape and boundary for U

The intended cut is the taken self-edge of `.preheader`
(`acpi_ps_get_arg.bb.10`), one depth-1 loop. First decrement the remaining
unsigned i32 index, read the current argument's next pointer and select the
successor PHIs. Only a non-NULL successor with nonzero remaining index takes
the backedge. Index zero returns the current argument; a NULL link ends the
search. Opcode-class/has-arguments gates and bookkeeping precede this loop.

A successful cut would resume at that saved next argument and remaining count,
without replaying the prefix or opcode lookup. The unchanged rule saves PHIs,
cross-block values and exit values before pending. Here it stops on the
original address-valued object, so no record or resumption is produced; no
byte size or admission is claimed. The object's lifetime end dominates the
loop header. Separating original storage from demoted SSA values is a different
question from changing the representation of carried values.

The uncut wrapper has a six-cell argument description: cells 0/1 supply the
source object and low 32-bit argument index. Its original static local remains
at the wrapper's entry, with source lifetime markers preserved. Source layout:
common object 80 bytes, opcode at 10, next at 24 and argument head at 40;
opcode records 24 bytes, flags at 16 and class at 19.

## What it teaches

An original object whose address matters cannot be rewritten as an ordinary
value spill just because its allocated type fits in a cell. A lifetime ending
before suspension does not authorize dropping the earlier address effects.
The [lesson](../../../archive/lessons/source-objects-versus-loop-spills.md) records
this boundary. Distinguishing those objects would not itself prove admission
of all their pointer effects.

Live parse-object lifetime, metadata authority, source prefix handling and
compiled runtime entry remain open. No product change, registration, new
KOperation, WK gain or timing. Next distinct BusyBox candidate:
`trace_probe_compare_arg_type`, subject to re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv), [native](native.csv),
[coverage](coverage.csv), [attempts](attempts.csv), [priority](priority.csv).
Compressed raw: `results/proto-acpi-argument-20261013-preflight/`, `-01/`, `-02/`.

```sh
python3 experiments/proto/acpi-argument-local-prefix-boundary/run.py --out results/<fresh-run>
python3 experiments/proto/acpi-argument-local-prefix-boundary/extract.py --raw results/proto-acpi-argument-20261013-02 --prior results/proto-acpi-argument-20261013-01
```

Canonical IR/BTF/images are not copied. Python orchestrates/reports; C++ closes
LLVM dependencies, constructs attempted forms and controls libbpf. Expanded
work is removed; compressed evidence remains untracked.
