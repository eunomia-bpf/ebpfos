# Diagnostic map root for a synthetic component entry

`pass.cpp` replaces eligible null pointer arguments at `f_probe_entry`'s call
to `P_ROOT_TARGET` with checked `bpf_map_lookup_elem` results. Set the
zero-based `P_ROOT_ARG_INDEX` or a selection mode; an explicit index fails if
that argument is neither null nor a preceding checked lookup from the entry map.
Compile `map.c` with `P_ROOT_BYTES` set to the accessible byte extent and
link it with the source closure before running `p-entry-root,verify`.
`P_ROOT_ARG_INDEX=first-output` selects the first null pointer argument used
for stores within `P_ROOT_BYTES`. `first-input` selects a scalar read, allowing
bounded stores to the same root; `first-bounded` tries output first, then input.
The pass follows constant offsets and indexed GEPs only when ScalarEvolution
proves their entire accessed byte range fits the map. It also accepts
constant-length memcpy and memset within that range. It does not follow loaded pointers,
ordinary calls, or escapes. These modes leave the module unchanged when no
argument qualifies. The stock kernel verifier still checks the emitted BPF.
Reads from the diagnostic map are not native Linux state; a live component
needs an input ownership contract.
`all-bounded` binds every eligible null argument to a distinct map value,
using the argument index as the key. Compile `map.c` with
`P_ROOT_ENTRIES` at least as large as the number of candidate arguments and
set the same value in the pass environment. Distinct diagnostic roots do not
establish native pointer aliasing.
If no argument passes the static range walk, this mode can bind the first null
argument with a conditional direct scalar access and no null check. It leaves
loaded pointers outside this fallback. The stock verifier checks the actual
BPF accesses to the map value; this fallback makes no static range claim.
Required-path locked inline assembly also qualifies when LLVM's indirect
operand constraints identify memory rooted in the argument. Direct register
outputs and clobbers do not consume argument operands. This normalizes the
same root requirement as an LLVM atomic instruction; P's lowering and the
stock verifier still check the actual operation and its memory access.
The whole-kernel load census uses this mode by default with 16 values of
4096 bytes. Pass `--checked-output-root 0` to measure the unbound entry.
`archive/history/retired-experiments/p-planner/entry-root/build-current.sh` records one exact build;
`run-current-kvm.sh` replays it on the saved current kernel image.
`build-timer-current.sh` uses the same pass for a saved `hrtimer_active`
closure. With `P_ROOT_INTERNALIZE_TARGET=1`, the pass internalizes the target
and remaps its LLVM debug subprogram to local linkage so BTF marks the function
static. LLVM 18 leaves the original debug flag global after changing IR
linkage alone. The pass remaps debug locations and variables with LLVM's
metadata mapper; it does not edit LLVM instructions. This replaces the
earlier text diagnostic.
`run-timer-current.sh` replays either object on the saved image.

The map value is initialized compat state. It does not establish Linux object
identity, aliasing, lifetime, synchronization, or equivalence to a native
caller's argument. The verifier bounds-checks its accesses; it does not
type-check its contents. Arena compat safety is isolation, not verification.
This diagnostic must not be used as a component takeover binding.

Whole-kernel `--entry-pointer-fields` (pass environment
`P_ROOT_POINTER_FIELDS=1`) optionally constructs a shallow diagnostic object
for an already selected argument. The pass derives aligned pointer-field
slots and the direct access extent from the target's LLVM loads, stores and
atomics. It copies the original map contents into an eight-byte-aligned
caller stack object, then fills each pointer slot with a separately checked
map lookup. Scalar contents remain unknown to the verifier. Child keys start
after all argument keys; set `P_ROOT_ENTRIES` and `P_ROOT_BYTES` in the pass
environment to match the map. The callee's instructions, pointer loads and
branches stay unchanged. Pointer spills on the caller stack let the stock
verifier retain the child pointers' types across those loads.

Dynamic or negative offsets, unaligned pointer slots, insufficient map keys,
root memory intrinsics or inline assembly, and objects exceeding the remaining
504-byte stack allowance retain the ordinary map binding. The allowance
reserves eight bytes for the lookup key; it does not prove the entire emitted
frame fits. Calls and nested child pointer fields are not summarized. The
stock verifier still rejects missing initialization, excessive stack usage,
pointer escape, alias-dependent accesses and unsupported nested pointers.
This is a synthetic caller input contract, not a layout or ownership proof for
live Linux objects. It does not establish native aliasing or lifetime, and
arena compat isolation remains distinct from verification.

Whole-kernel `--entry-pointer-graph` implies pointer-field construction and
also sets `P_ROOT_POINTER_GRAPH=1`. It follows constant-offset loads through
nested child objects and direct calls to defined source functions, including
interior pointers passed to a callee. Repeated loads of the same field share
one child. Objects containing pointer fields live on the caller stack;
scalar-only leaves without negative accesses retain map storage. Each stack object receives its own
unknown map contents before its child pointers are stored, so the source
bodies and scalar-dependent branches remain intact. No typed pointer is
stored into a map value.

For a small fixed array, a positive affine loop index with SCEV's signed
nonwrapping guarantee can use the range between its initial and exact final
values. The loop must have a single exiting block, and the GEP must be inside
it. Intersecting these endpoint ranges with the ordinary SCEV range preserves
correlations that the latter can lose. The existing eight-slot limit and
array bounds still apply; unknown, empty or oversized ranges keep fallback.
This changes only the diagnostic layout: source GEPs, loops and memory
operations stay intact, and the stock verifier checks their actual bounds.
The host regression is `test_loop_indices.py`.

A bounded negative constant offset gets an aligned prefix before the passed
pointer. The entire stack object receives unknown map contents, then the
caller passes an interior pointer at that prefix. Child slots retain their
original signed offsets. This does not infer a native container identity.
Nonvolatile, constant-length memory intrinsics at nonnegative constant
offsets contribute their complete byte extent. The source copy or fill is
preserved; stock verification still checks its pointer spills and accesses.

Layout discovery uses actual constant integer arguments at the entry and
propagates them through direct calls and constant integer expressions.
GEP indices can use those constants even when the source index is a callee
argument or an instruction. LLVM integer simplification also recognizes
identities such as `unknown & 0`; it does not assume unknown map bytes are
constant. LLVM's constant-offset accumulator retains overflow checks, and
the existing map extents, key count and stack allowance still apply. Source
GEPs and memory operations remain intact. The host regression is
`test_constant_gep.py`.

The whole-kernel runner binds basic roots before machine imports and P
lowering, then enriches those roots with graphs afterward when
`--root-after-lowering` is enabled. Memory assembly has then become ordinary LLVM
loads, stores and atomics for layout discovery. The early binding preserves
root requirements that opaque emitted assembly no longer exposes. A later
pass reuses the original checked parent lookup rather than creating it again. If
codegen fails, the compiler retries the established early-root ordering and
keeps the first attempt's raw diagnostics in `lowered-root-attempt/`.
`--no-root-after-lowering` selects the old ordering for comparison. This
changes diagnostic caller construction, not native ownership or verifier
semantics.
Pointer selects controlled by those actual constants also contribute only
the chosen arm's offset and root to layout discovery. This works across
direct calls, including interior and negative offsets. An unknown condition
does not select an arm. The source select stays intact, along with every
source memory operation; scalar map contents remain unknown. The host
regression is `test_pointer_select.py`; stock admission still requires KVM.
If the existing graph cannot fit, construction retries without allocating
child maps for pointer fields with no inferred content accesses. Their bits
remain unknown copied map data; fields with inferred memory accesses retain
typed children. Graphs that already fit keep their existing bindings. This
can save keys and avoid stack copies of objects containing only opaque
pointer bits. Key and stack allowances stay unchanged. Unmodeled aliases
and external pointer contracts remain outside this diagnostic inference;
the stock verifier checks actual accesses in the unchanged source body.
The host regression is `test_opaque_leaf_fallback.py`.
Branches and switches with a known condition restrict the discovered layout;
unknown conditions keep every successor. Loads, globals and pointer values
are never assumed constant. This avoids constructing child objects on paths
that the diagnostic caller's arguments cannot reach, while preserving every
source block and instruction for normal compilation and stock verification.

A complete layout containing only scalar accesses also qualifies as a
checked map input. This includes an otherwise unbound argument accessed by a
defined callee or conditionally beside an already selected output. Its byte
extent must fit the existing map value; it needs neither a stack mirror nor
child keys. Explicitly null-tested arguments keep the caller's null input.
Unknown offsets, recursion and empty layouts do not qualify. The source body
stays intact, and the stock verifier checks every actual memory operation.
The host regression is `test_scalar_callees.py`.

If an internal diagnostic target's finite graph exceeds the dense stack
estimate, the pass can retry using the union of accessed eight-byte words as
a selection hint. Pointer uses must stay modeled: constant GEPs, memory
operations, comparisons and defined calls qualify; returned aliases, pointer
merges, integer casts and unknown calls do not. This applies only after the
existing dense and opaque-leaf choices have failed.

The caller still copies each complete logical object from its unknown map
contents. It does not leave untracked padding uninitialized. The target is
then inlined and ordinary LLVM scalar replacement, common-expression,
instruction-combine, CFG and dead-store passes remove unused padding. The
word count is not a proof of the emitted stack size; the stock verifier still
checks the actual frame and every remaining operation against its unchanged
limits. Existing map extents and key allowances stay intact. The host
regression is `test_sparse_mirrors.py`. Ordinary optimization can also remove
unobserved writes into private mirrors and their unused input loads. This
diagnostic contract does not establish native object ownership or live
replacement semantics.

The complete graph must fit the existing map keys and remaining 504-byte
caller stack allowance, using the dense extent or the sparse selection hint.
Dynamic offsets, recursive direct calls, unsupported root memory intrinsics
or assembly, and oversized access sets fall back to the established shallow
contract. Merged pointer paths, returned aliases,
indirect calls and native object ownership are not inferred. The stock
verifier still checks initialization, every access, spills, complete frame
usage, loops and effects. This remains diagnostic input construction; it
cannot supply a native takeover contract.

Whole-kernel `--entry-graph-arguments` implies graph construction and sets
`P_ROOT_GRAPH_ARGUMENTS=1`. In `all-bounded` mode it preserves the existing
direct and fallback root selections, then also binds each required null
argument for which a finite graph can be constructed. A required access
occurs on every returning path through the entry, or through one direct
callee on such a path. An already selected scalar output therefore cannot
suppress a required pointer input. Arguments that may return without being
dereferenced stay outside this additional rule. Every argument still gets
its own checked map key; graph construction shares the existing key and
stack allowances, and the stock verifier checks the complete emitted frame.

`pointer_graph.cpp` is a conservative IR report for one pointer argument. It
follows constant-offset GEPs and pointer loads, records scalar accesses, and
stops at dynamic offsets and calls. It follows PHI/select merges only as
uncertain candidates, marked with `?` in the path and
`candidate_after_merge` on later accesses. It does not infer aliasing or
ownership. Build and run it on saved LLVM IR with:

```sh
clang++-18 -std=c++17 -O2 tools/componentizer/plan/entry_root/pointer_graph.cpp \
  -o results/<run>/pointer-graph \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader support --system-libs)
results/<run>/pointer-graph SOURCE.bc FUNCTION ARGUMENT_INDEX
```

A `pointer_load` row is a nested root that needs a typed binding before the
source can dereference it. The path suffix `+OFFSET*` denotes a pointer load;
the row's offset is relative to that loaded pointer. Repeated rows are
distinct IR accesses, even when they share a source line.
