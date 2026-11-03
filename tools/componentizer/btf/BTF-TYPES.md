# Matching-image BTF recovery

Build and run the C++ LLVM pass with the matching native BTF:

```sh
python3 tools/compiler.py btf build-btf-types .build/v-btf-types
EBPFOS_TYPE_BTF=/path/to/matching/vmlinux.btf opt \
  -load-pass-plugin=.build/v-btf-types/btf-types.so \
  -passes=ebpfos-btf-types,verify source.bc -o typed.bc
python3 tools/componentizer/tests/test_btf_types.py \
  --plugin .build/v-btf-types/btf-types.so
```

LLVM 18 and libbpf development headers/library are required. The default
libbpf build is `.build/libbpf-syscall-probe/build`; the build script accepts
another library directory as its second argument. Tests also use Clang and
pahole to make native fixture BTF. Python invokes the compilers and reads
results; it does not produce product source, IR or ELF.

Run recovery before compiled-entry/defined-call lowering, while source names and
signatures still exist. Missing source prototypes become ordinary LLVM debug
types only when the unique matching BTF function has the actual LLVM ABI.
Existing complete definition prototypes are retained. An outer forward-only
definition parameter can be completed from its exact matching native FUNC.
When its prototype changes, the C++ pass updates both
retained parameter variables and debug-value uses to the new parameter types.
It retains their names, scopes, source locations, flags and annotations;
otherwise the global-call contract consumer can miss the recovered pointer.
Source declarations with absent prototypes, wrong/erased pointees,
lost qualifiers, incomplete records
or missing pointer type tags recover the
matching BTF signature after their actual LLVM ABI is checked. Declarations match
their actual source symbol; compiler adapters do not inherit another
function's prototype through its debug name. Precise source declarations are
retained. Recovered recursive records,
qualifiers, pointer type tags and bitfields reach LLVM's normal BTF emitter
and ordinary compiled-call type checking. Unsupported signature declaration tags cause
prototype recovery to be skipped, rather than silently losing annotations.
The function-level, non-value `bpf_kfunc` registration marker is exempt;
parameter, value and unknown declaration annotations remain unsupported.
Recovering an existing native source declaration retains its source scope,
locations, flags, function annotations and parameter annotations. LLVM requires
declaration subprograms to be uniqued, so recovery creates a new declaration
node and updates its retained parameter types/scopes without mutating the
shared source node. An inherited adapter scope is not treated as that native
source declaration. The emitted-BTF regression covers registered imports,
parameter/unknown markers, wrong ABI and repeat idempotence:

```sh
python3 tools/componentizer/test_btf_registered_imports.py \
  --plugin .build/v-btf-types/btf-types.so
```

Aggregate ABI coercions, variadics and ambiguous names are skipped.

Import comparisons follow native type graphs, including anonymous records,
arrays, enums and callback signatures. BTF callback parameter names do not
distinguish C function types. Imported record identities remain separate,
and callback prototypes use temporary debug nodes to preserve recursive
edges. Unsupported members also invalidate graphs reached through cached
types. Tagged source pointers seed descriptions only when their native tags
and pointee qualifiers agree. See the
[graph recovery measurement](../../../experiments/v-verifier/BTF-GRAPH-RECOVERY.md).

Source record and typedef descriptions also require a unique full native
graph match. A name and storage size alone do not establish layout; duplicate
native names are resolved by their fields and recursive pointees, and aliases
cannot bypass the layout comparison. The source-only regression checks both
direct and typedef-wrapped pointers against distinct native translation units:

```sh
python3 tools/componentizer/tests/test_btf_source_records.py \
  --plugin .build/v-btf-types/btf-types.so
```

See the [source-record measurement](../../../experiments/v-verifier/BTF-SOURCE-RECORDS.md).

For native arguments, source debug values, constant address arithmetic,
pointer field loads and homogeneous joins, the pass records:

| IR location | Description |
| --- | --- |
| Argument `ebpfos.btf.pointee` attribute | Matching-image pointee type ID |
| Instruction `ebpfos.btf.pointee` metadata | Pointee ID and signed byte offset |
| Load/store `ebpfos.btf.access` metadata | Root object ID, byte offset and exact field type ID |
| `ebpfos.btf.container` metadata | `enclosing-allocation-required` |

Full pointer-width integer conversions retain descriptions. Truncations,
unknown integer addresses, conflicting debug descriptions, mixed joins and
ambiguous union fields do not establish a type. A negative container offset
can describe its enclosing type only when the source destination and the
matching BTF member layout agree. Descriptions are recomputed on each run.

Source global storage declarations and definitions can seed address descriptions.
The unique native VAR, actual LLVM storage size, every physical field/array
bound and all available source fields/qualifiers must agree. Explicit LLVM
byte padding is accepted only outside native fields; record names alone do
not establish layout. A full-sized union representation can match a native
alternative, but an ambiguous union pointer load still receives no fact.
Nested source forward declarations are anchored to this exact VAR; missing
source descriptions, reconstructed-value expressions, incompatible storage
and ambiguous native VARs are skipped. The pass reports `global_storage_roots`.

Constant-expression GEPs, full pointer-width casts and constant add/subtract
are resolved in load/store operands with the same signed-offset and overflow
rules as instructions. This preserves native field and loaded-pointer types
when LLVM folds global addresses. Truncations and field loads outside the
record/array receive no pointer-field type. Existing BTF/debug declarations
and executable operations are unchanged. The emitted-BTF/LLVM fixture checks
positive, forward-only, integer-address and incompatible cases:

```sh
python3 tools/componentizer/test_btf_native_storage.py \
  --plugin .build/v-btf-types/btf-types.so
```

These annotations describe C layout; they supply no verifier provenance,
allocation bounds, ownership, pointer trust or access authority. Their IDs
belong to the supplied native BTF, not LLVM's newly emitted object BTF.
Current consumers of recovered prototypes are the LLVM BTF emitter and
compiled-call type analysis. Original global definitions can carry
named source struct-pointer parameters through global BPF calls
using the stock `arg:untrusted` declaration tag. Original definitions match
their actual LLVM symbol and source debug name to a unique native FUNC; their
native record names must also be unique. Compiler adapters with an inherited
debug name are skipped. Source-only modules receive no call contract.
Without this contract the stock checker treats the pointer as a generic
memory span and can reject a whole-record access before reaching the body.
The actual LLVM ABI and available source/native parameter graph must match.
The exact native function and parameter index can anchor nested source
forward declarations, omitted pointer tags and zero-sized flexible arrays
represented by LLVM's unknown count. Every available field, offset, qualifier
and explicit tag still has to agree. This recovery requires a complete named
outer source record and a unique native record name, including CO-RE flavors;
it retains the source prototype instead of importing the entire native graph.
Standalone value descriptions still require the complete graph comparison.
Existing argument contracts are retained; anonymous, erased and incompatible
types are skipped. A function-level, non-value `bpf_kfunc` declaration marker
from upstream `resolve_btfids` does not change its parameter types and does
not block this checked call-type recovery. Parameter markers, value tags and
other native declaration annotations remain unsupported. The marker stays
on the native function; recovery does not register compiled BPF functions as
kfuncs or change native call authority. Source annotations remain intact.
The registration-marker regression reads actual emitted BTF:

```sh
python3 tools/componentizer/tests/test_btf_kfunc_marker.py \
  --plugin .build/v-btf-types/btf-types.so
```

The `arg:untrusted` contract grants no pointer trust, ownership or write
permission, and the stock checker validates callers and field accesses.
Unused pointer parameters keep their complete native BTF signature but receive
no generated non-null `arg:untrusted` contract. The C++ pass follows direct
argument forwarding through defined callees; dereferences, comparisons,
unknown calls and other uses retain the ordinary contract. Direct compiled
calls pass NULL for an unused pointer operand, avoiding stock's whole-record
memory-argument check without removing the published argument. Explicit source
argument contracts, LLVM non-null/dereferenceable parameters and by-value
copies remain unchanged. Reports distinguish `unused_pointer_operands` from
new `call_parameters` tags. This is a dead-argument compiler optimization;
the stock verifier checks the resulting program normally.
This runs automatically in `ebpfos-btf-types`; the separate
`ebpfos-btf-call-types` pass applies only the call descriptions.
The `ebpfos-btf-native-object-arguments` pass composes existing native
argument requirements before read outlining and loop captures hide their
establishing source accesses. WK runs it immediately after memory lowering.
It retains checked trusted/nullable entry requirements; every actual caller
still has to satisfy them. It grants no trust, non-nullness or lifetime to
loaded fields. Later type recovery composes the same requirements again for
newly generated functions. Compare both first failures and admissions when a
later provenance check still prevents admission.
See the [global-call measurement](../../../experiments/v-verifier/BTF-CALL-TYPES.md).
The [original-global measurement](../../../experiments/v-verifier/BTF-SOURCE-GLOBALS.md)
records the definition-side recovery and its full canonical stock load.

Multiple records with the same essential name do not establish a unique
global struct-pointer contract. A closure may instead use private functions
verified in its compiled caller context; it still needs complete admission
and a closure test. No native caller entry, argument helper or result channel
is generated. [Earlier native-context measurements](../../../experiments/v-verifier/BTF-D93-CONTEXT.md)
are historical evidence, not an available admission route.

The additional value/access metadata is an analysis interface; no
stock-verifier refinement consumes it yet. Type recovery itself changes only
descriptions; the admission-module dead-argument rule above can change direct
call operands. `EBPFOS_TYPE_BTF` selects the matching source BTF input.
Python only invokes the compiler and records its output. The deleted native
dispatch and private ABI recipes are documented by the historical
[unified measurement](../../../experiments/v-verifier/BTF-UNIFIED.md) and
[earlier standalone trial](../../../experiments/v-verifier/BTF-LLVM-PASS.md).

The import regression verifies actual emitted native pointer types, qualifiers
and tags, a skipped ABI mismatch, and repeated-pass idempotence:

```sh
python3 tools/componentizer/test_btf_imports.py \
  --plugin .build/v-btf-types/btf-types.so
```

See the [import and retargeting measurement](../../../experiments/v-verifier/BTF-IMPORT-PROTOTYPES.md).
